"""Bounded ZIP inspection. Never extract member paths to disk."""
import io
import struct
import time
import zipfile
import zlib
from pathlib import PurePosixPath

RISKY = {'.exe', '.scr', '.js', '.vbs', '.lnk', '.iso', '.html', '.htm', '.bat', '.cmd',
         '.com', '.jar', '.ps1', '.msi', '.dll', '.reg', '.hta'}


class InspectionLimit(Exception):
    pass


class Budget:
    def __init__(self, entries=256, member=8*1024*1024, total=32*1024*1024, depth=3, ratio=100, seconds=5):
        self.max_entries, self.max_member, self.max_total = entries, member, total
        self.max_depth, self.max_ratio = depth, ratio
        self.entries = self.expanded = 0
        self.deadline = time.monotonic() + seconds

    def check(self):
        if time.monotonic() > self.deadline:
            raise InspectionLimit('inspection_timeout')

    def consume(self, count):
        self.check()
        self.expanded += count
        if self.expanded > self.max_total:
            raise InspectionLimit('expanded_size_limit')


def preflight(stream):
    stream.seek(0, 2)
    size = stream.tell()
    stream.seek(max(0, size - 65557))
    tail = stream.read(65557)
    index = tail.rfind(b'PK\x05\x06')
    if index < 0 or len(tail) - index < 22:
        raise InspectionLimit('archive_invalid')
    _, disk, start_disk, local_count, count, directory_size, offset, comment = struct.unpack_from('<4s4H2IH', tail, index)
    if disk or start_disk or local_count != count:
        raise InspectionLimit('multidisk_unsupported')
    if count == 65535 or offset == 0xffffffff or directory_size == 0xffffffff:
        raise InspectionLimit('zip64_unsupported')
    if count > 256 or directory_size > 512*1024:
        raise InspectionLimit('directory_limit')
    if index + 22 + comment != len(tail) or offset + directory_size > size:
        raise InspectionLimit('archive_invalid')
    stream.seek(0)


def inspect_zip(stream, budget=None):
    budget = budget or Budget()
    result = {'status': 'ok', 'format': 'zip', 'encrypted': False, 'entries': 0,
              'expanded_bytes': 0, 'nesting_depth': 0, 'risky_members': 0, 'unsafe_paths': 0,
              'vba_project_parts': 0, 'office_kind': None, 'root_names': [], 'limits_reached': []}

    def walk(handle, depth):
        budget.check()
        result['nesting_depth'] = max(result['nesting_depth'], depth)
        if depth > budget.max_depth:
            raise InspectionLimit('nesting_limit')
        preflight(handle)
        with zipfile.ZipFile(handle) as archive:
            infos = archive.infolist()
            names = [info.filename.replace('\\', '/') for info in infos]
            # Scan encryption and macro-part metadata before stopping at a size limit.
            if depth == 0:
                result['root_names'] = names
                for folder, kind in [('word/', 'word'), ('xl/', 'excel'), ('ppt/', 'powerpoint')]:
                    if '[Content_Types].xml' in names and any(name.startswith(folder) for name in names):
                        result['office_kind'] = kind
                        break
            is_office = '[Content_Types].xml' in names and any(name.startswith(('word/', 'xl/', 'ppt/')) for name in names)
            if is_office:
                result['vba_project_parts'] += sum(PurePosixPath(name).name.lower() == 'vbaproject.bin' for name in names)
            if any(info.flag_bits & 1 for info in infos):
                result['encrypted'] = True
                result['status'] = 'inconclusive'
                if 'encrypted_archive' not in result['limits_reached']:
                    result['limits_reached'].append('encrypted_archive')
            for info, name in zip(infos, names):
                budget.check()
                budget.entries += 1
                result['entries'] = budget.entries
                if budget.entries > budget.max_entries:
                    raise InspectionLimit('entry_count_limit')
                parts = PurePosixPath(name)
                if parts.is_absolute() or '..' in parts.parts or ':' in name:
                    result['unsafe_paths'] += 1
                if parts.suffix.lower() in RISKY:
                    result['risky_members'] += 1
                if info.is_dir() or info.flag_bits & 1:
                    continue
                if info.file_size > budget.max_member:
                    raise InspectionLimit('member_size_limit')
                if info.file_size + budget.expanded > budget.max_total:
                    raise InspectionLimit('expanded_size_limit')
                if info.file_size > 1024*1024 and info.file_size / max(1, info.compress_size) > budget.max_ratio:
                    raise InspectionLimit('compression_ratio_limit')
                if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    result['status'] = 'inconclusive'
                    result['limits_reached'].append('compression_unsupported')
                    continue
                content = bytearray()
                with archive.open(info) as entry:
                    while True:
                        chunk = entry.read(64*1024)
                        if not chunk:
                            break
                        budget.consume(len(chunk))
                        content.extend(chunk)
                        if len(content) > budget.max_member:
                            raise InspectionLimit('member_size_limit')
                if content.startswith((b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08')):
                    walk(io.BytesIO(content), depth + 1)

    try:
        walk(stream, 0)
    except InspectionLimit as error:
        result['status'] = 'inconclusive'
        result['limits_reached'].append(str(error))
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, ValueError, EOFError, zlib.error):
        result['status'] = 'inconclusive'
        result['limits_reached'].append('archive_invalid')
    result['expanded_bytes'] = budget.expanded
    result['limits_reached'] = sorted(set(result['limits_reached']))
    return result
