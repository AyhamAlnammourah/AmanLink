"""Bounded content-signature inspection; files are never executed or extracted."""
import io
import os
import struct
import zipfile
from core.file_archives import InspectionLimit


def inspect_signature(data: bytes, archive_names=None) -> dict:
    if data.startswith(b'MZ') and len(data) >= 64:
        offset = struct.unpack_from('<I', data, 60)[0]
        if offset <= len(data) - 4 and data[offset:offset+4] == b'PE\0\0':
            return {'mime': 'application/vnd.microsoft.portable-executable', 'kind': 'Windows executable', 'extensions': ['.exe', '.dll', '.scr'], 'executable': True}
    signatures = [
        (b'\x7fELF', 'application/x-elf', 'ELF executable', ['.elf', '.so'], True),
        (b'%PDF-', 'application/pdf', 'PDF document', ['.pdf'], False),
        (b'\x89PNG\r\n\x1a\n', 'image/png', 'PNG image', ['.png'], False),
        (b'\xff\xd8\xff', 'image/jpeg', 'JPEG image', ['.jpg', '.jpeg'], False),
        (b'GIF87a', 'image/gif', 'GIF image', ['.gif'], False),
        (b'GIF89a', 'image/gif', 'GIF image', ['.gif'], False),
        (b'{\\rtf', 'application/rtf', 'RTF document', ['.rtf'], False),
        (b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1', 'application/x-ole-storage', 'OLE compound document', ['.doc', '.xls', '.ppt', '.msi'], False),
        (b'L\x00\x00\x00\x01\x14\x02\x00\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00F', 'application/x-ms-shortcut', 'Windows shortcut', ['.lnk'], True),
        (b'7z\xbc\xaf\x27\x1c', 'application/x-7z-compressed', '7z archive', ['.7z'], False),
        (b'Rar!\x1a\x07', 'application/vnd.rar', 'RAR archive', ['.rar'], False),
        (b'\x1f\x8b', 'application/gzip', 'GZIP archive', ['.gz', '.tgz'], False),
    ]
    for signature, mime, kind, extensions, executable in signatures:
        if data.startswith(signature):
            return dict(mime=mime, kind=kind, extensions=extensions, executable=executable)
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return dict(mime='image/webp', kind='WebP image', extensions=['.webp'], executable=False)
    if data[32769:32774] == b'CD001':
        return dict(mime='application/x-iso9660-image', kind='ISO disk image', extensions=['.iso'], executable=False)
    if data[257:262] == b'ustar':
        return dict(mime='application/x-tar', kind='TAR archive', extensions=['.tar'], executable=False)
    if data[:4096].lstrip(b'\xef\xbb\xbf\x00\t\r\n ').lower().startswith((b'<!doctype html', b'<html', b'<script')):
        return dict(mime='text/html', kind='HTML content', extensions=['.html', '.htm', '.hta'], executable=True)
    if data.startswith((b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08')):
        try:
            if archive_names is None:
                from core.file_archives import preflight
                buffer = io.BytesIO(data)
                preflight(buffer)
                with zipfile.ZipFile(buffer) as archive:
                    names = set(archive.namelist())
            else:
                names = set(archive_names)
            for folder, extension, mime in [('word/', '.docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'), ('xl/', '.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'), ('ppt/', '.pptx', 'application/vnd.openxmlformats-officedocument.presentationml.presentation')]:
                if '[Content_Types].xml' in names and any(name.startswith(folder) for name in names):
                    if any(name.rsplit('/', 1)[-1].lower() == 'vbaproject.bin' for name in names):
                        macro_extension, macro_mime = {
                            '.docx': ('.docm', 'application/vnd.ms-word.document.macroEnabled.12'),
                            '.xlsx': ('.xlsm', 'application/vnd.ms-excel.sheet.macroEnabled.12'),
                            '.pptx': ('.pptm', 'application/vnd.ms-powerpoint.presentation.macroEnabled.12'),
                        }[extension]
                        return dict(mime=macro_mime, kind='Office ZIP container with VBA part', extensions=[macro_extension], executable=False)
                    return dict(mime=mime, kind='Office ZIP container', extensions=[extension, {'.docx': '.docm', '.xlsx': '.xlsm', '.pptx': '.pptm'}[extension]], executable=False)
            return dict(mime='application/zip', kind='ZIP container', extensions=['.zip', '.jar', '.apk'], executable=False)
        except (zipfile.BadZipFile, ValueError, OSError, InspectionLimit):
            return dict(mime='application/octet-stream', kind='Unverified ZIP-like data', extensions=[], executable=False)
    return dict(mime='application/octet-stream', kind='Unknown / no supported signature', extensions=[], executable=False)
