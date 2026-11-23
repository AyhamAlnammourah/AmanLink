"""Project embedded image metadata into bounded, request-only display rows."""
import io
import math
import struct
import zlib
from datetime import datetime

from PIL import ExifTags, Image, IptcImagePlugin
from PIL.TiffImagePlugin import IFDRational

BASE = ExifTags.Base
GPS = ExifTags.GPS
IFD = ExifTags.IFD
COMMON_FIELDS = {
    'ifd0': (BASE.Make, BASE.Model, BASE.Software, BASE.Artist, BASE.Copyright,
             BASE.ImageDescription, BASE.DateTime, BASE.Orientation),
    'exif': (BASE.DateTimeOriginal, BASE.DateTimeDigitized, BASE.OffsetTime, BASE.OffsetTimeOriginal,
             BASE.OffsetTimeDigitized, BASE.BodySerialNumber, BASE.LensModel, BASE.LensSerialNumber, BASE.UserComment),
    'gps': (GPS.GPSLatitude, GPS.GPSLatitudeRef, GPS.GPSLongitude, GPS.GPSLongitudeRef,
            GPS.GPSAltitude, GPS.GPSAltitudeRef, GPS.GPSDateStamp, GPS.GPSTimeStamp),
}
IPTC_NAMES = {5: 'ObjectName', 25: 'Keywords', 55: 'DateCreated', 60: 'TimeCreated', 80: 'Byline',
              90: 'City', 92: 'Sublocation', 95: 'ProvinceState', 101: 'CountryName',
              105: 'Headline', 110: 'Credit', 116: 'CopyrightNotice', 120: 'Caption'}
EXIF_ERRORS = (OSError, ValueError, TypeError, IndexError, KeyError, AttributeError, OverflowError, SyntaxError, struct.error)
MAX_DISPLAY_BYTES = 512 * 1024


class MetadataRows:
    def __init__(self):
        self.fields = []
        self.issues = set()
        self.remaining = MAX_DISPLAY_BYTES

    def add(self, group, name, value, *, unavailable=False):
        if isinstance(value, dict) and value:
            for key, item in value.items():
                self.add(group, f'{name} · {key}', item)
            return
        size = len(name.encode('utf-8', errors='replace')) + 120
        if size > self.remaining:
            self.issues.add('response_limit')
            return
        field = {'group': group, 'name': name, 'value': None}
        if isinstance(value, bytes) and value:
            field['status'] = 'binary'
            field['bytes'] = len(value)
        elif value is None or value == '' or value == b'':
            field['status'] = 'unavailable' if unavailable else 'empty'
        else:
            text = text_value(value)
            text_size = len(text.encode('utf-8', errors='replace'))
            if size + text_size <= self.remaining:
                field.update(status='value', value=text)
                size += text_size
            else:
                field['status'] = 'limited'
                self.issues.add('response_limit')
        self.remaining -= size
        self.fields.append(field)


def text_value(value):
    if isinstance(value, IFDRational):
        return f'{value.numerator}/{value.denominator}'
    if isinstance(value, (tuple, list)):
        return ', '.join(text_value(item) for item in value)
    text = str(value).encode('utf-8', errors='replace').decode('utf-8')
    return text.replace('\x00', '\u2400')


def tagged_text(tag, value):
    if tag in (BASE.XPTitle, BASE.XPComment, BASE.XPAuthor, BASE.XPKeywords, BASE.XPSubject):
        if isinstance(value, (bytes, tuple)):
            try:
                return bytes(value).decode('utf-16-le').rstrip('\x00')
            except (ValueError, TypeError):
                pass
    if tag == BASE.UserComment and isinstance(value, bytes):
        encoding = {b'ASCII\0\0\0': 'ascii', b'UNICODE\0': 'utf-16', b'JIS\0\0\0\0\0': 'shift_jis'}.get(value[:8])
        if encoding:
            try:
                return value[8:].decode(encoding).rstrip('\x00')
            except UnicodeError:
                pass
    return value


def gps_degrees(values, coordinate, reference, positive, negative, limit):
    ref = values.get(reference)
    degrees = values.get(coordinate)
    if ref not in (positive, negative) or not isinstance(degrees, (tuple, list)) or len(degrees) != 3:
        return None
    try:
        d, m, s = map(float, degrees)
    except (TypeError, ValueError, ZeroDivisionError, OverflowError):
        return None
    if not all(math.isfinite(part) and part >= 0 for part in (d, m, s)) or m >= 60 or s >= 60:
        return None
    decimal = d + m / 60 + s / 3600
    if decimal <= limit:
        return f'{decimal if ref == positive else -decimal:.8f}'
    return None


def read_exif(image, rows):
    exif = Image.Exif()
    present = 'exif' in image.info or 'Raw profile type exif' in image.info
    groups = {group: {} for group in ('ifd0', 'exif', 'gps', 'interop', 'thumbnail', 'maker')}
    unavailable = set()
    if present:
        try:
            raw = image.info.get('exif')
            if raw is None:
                raw = bytes.fromhex(''.join(image.info['Raw profile type exif'].splitlines()[3:]))
            exif.load(raw)
            groups['ifd0'] = dict(exif)
            if not groups['ifd0']:
                unavailable.update(('ifd0', 'exif', 'gps'))
            directories = (('exif', IFD.Exif, groups['ifd0']), ('gps', IFD.GPSInfo, groups['ifd0']),
                           ('thumbnail', IFD.IFD1, None))
            for group, pointer, parent in directories:
                read_directory(exif, groups, unavailable, group, pointer, parent)
            read_directory(exif, groups, unavailable, 'interop', IFD.Interop, groups['exif'])
            read_directory(exif, groups, unavailable, 'maker', IFD.MakerNote, groups['exif'])
        except EXIF_ERRORS:
            unavailable.update(('ifd0', 'exif', 'gps'))
    if unavailable - {'maker'}:
        rows.issues.add('exif_unreadable')
    gps = groups['gps']
    for name, tag, ref, positive, negative, limit in (
        ('Latitude', GPS.GPSLatitude, GPS.GPSLatitudeRef, 'N', 'S', 90),
        ('Longitude', GPS.GPSLongitude, GPS.GPSLongitudeRef, 'E', 'W', 180),
    ):
        value = gps_degrees(gps, tag, ref, positive, negative, limit)
        rows.add('gps', name, value, unavailable='gps' in unavailable or (value is None and tag in gps))
    names = {'gps': ExifTags.GPSTAGS, 'interop': {tag.value: tag.name for tag in ExifTags.Interop}, 'maker': {}}
    for group, values in groups.items():
        for tag in dict.fromkeys((*COMMON_FIELDS.get(group, ()), *values)):
            name = names.get(group, ExifTags.TAGS).get(tag, f'0x{tag:04X}')
            value = values.get(tag)
            if group in ('ifd0', 'exif'):
                value = tagged_text(tag, value)
            rows.add(group, name, value, unavailable=group in unavailable)
    return present


def read_directory(exif, groups, unavailable, group, pointer, parent):
    if parent is not None and pointer not in parent:
        return
    try:
        groups[group] = exif.get_ifd(pointer)
        if parent is not None and not groups[group]:
            unavailable.add(group)
    except EXIF_ERRORS:
        unavailable.add(group)


def read_png_time(source, rows):
    length = source.seek(0, io.SEEK_END)
    offset = 8
    while offset + 12 <= length:
        source.seek(offset)
        size, kind = struct.unpack('>I4s', source.read(8))
        end = offset + size + 12
        if end > length or kind == b'IEND':
            break
        if kind == b'tIME':
            try:
                if size != 7:
                    raise ValueError
                value = source.read(size)
                crc, = struct.unpack('>I', source.read(4))
                if zlib.crc32(kind + value) != crc:
                    raise ValueError
                year, month, day, hour, minute, second = struct.unpack('>H5B', value)
                datetime(year, month, day, hour, minute, min(second, 59))
                if second > 60:
                    raise ValueError
                rows.add('container', 'tIME', f'{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d} UTC')
            except ValueError:
                rows.issues.add('container_unreadable')
                rows.add('container', 'tIME', None, unavailable=True)
        offset = end


def inspect_metadata(image, source):
    rows = MetadataRows()
    exif_present = read_exif(image, rows)
    png_text = getattr(image, 'text', {})
    skip = {'exif', 'Raw profile type exif', 'xmp', 'XML:com.adobe.xmp', 'photoshop', 'comment'}
    for name, value in image.info.items():
        if name not in skip and name not in png_text:
            rows.add('container', name, value, unavailable=True)
    for name, value in png_text.items():
        if name not in skip - {'comment'}:
            rows.add('text', name, value)
            if getattr(value, 'lang', ''):
                rows.add('text', f'{name} · iTXt language', value.lang)
            if getattr(value, 'tkey', ''):
                rows.add('text', f'{name} · iTXt translated keyword', value.tkey)
    if image.format == 'PNG':
        read_png_time(source, rows)
        for kind, value, *_ in image.private_chunks:
            rows.add('container', kind.decode('ascii', errors='replace'), value)
    xmp = image.info.get('xmp', image.info.get('XML:com.adobe.xmp'))
    if isinstance(xmp, bytes):
        try:
            encoding = 'utf-16' if xmp.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
            xmp = xmp.decode(encoding).rstrip('\x00')
        except UnicodeError:
            rows.issues.add('container_unreadable')
    rows.add('xmp', 'XMP', xmp)
    if image.format == 'JPEG':
        for marker, value in image.applist:
            if marker == 'COM':
                rows.add('text', 'Comment', decode_text(value))
            elif not value.startswith((b'JFIF\0', b'Exif\0\0', b'ICC_PROFILE\0', b'Photoshop 3.0\0',
                                       b'http://ns.adobe.com/xap/1.0/\0', b'Adobe', b'FPXR\0')):
                rows.add('container', marker, value)
        for code, value in image.info.get('photoshop', {}).items():
            if code != 0x0404:
                rows.add('container', f'Photoshop 0x{code:04X}', value)
        read_iptc(image, rows)
    return {'metadata_fields': rows.fields, 'metadata_issues': sorted(rows.issues),
            'exif_present': exif_present,
            'other_metadata_keys': sorted(str(key) for key in image.info if key != 'exif')[:30]}


def decode_text(value):
    try:
        return value.decode('utf-8')
    except UnicodeError:
        return value.decode('latin-1')


def read_iptc(image, rows):
    if 0x0404 not in image.info.get('photoshop', {}):
        return
    try:
        records = IptcImagePlugin.getiptcinfo(image)
        if not records:
            raise ValueError
    except EXIF_ERRORS:
        rows.issues.add('container_unreadable')
        rows.add('iptc', 'IPTC', None, unavailable=True)
        return
    for (record, dataset), values in records.items():
        code = f'{record}:{dataset:02d}'
        name = IPTC_NAMES.get(dataset) if record == 2 else None
        for value in values if isinstance(values, list) else [values]:
            if record == 2 and all(byte >= 32 or byte in (9, 10, 13) for byte in value):
                value = decode_text(value)
            rows.add('iptc', f'{name} ({code})' if name else code, value)
