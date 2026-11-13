"""Small harmless in-memory format fixtures, never runnable payloads."""
import io
import struct
import zipfile
import zlib


def zip_bytes(entries, compression=zipfile.ZIP_STORED):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=compression) as archive:
        for name, contents in entries.items():
            archive.writestr(name, contents)
    return buffer.getvalue()


def pdf_bytes(extra=b'', compressed=False):
    # A minimal catalog and valid xref/trailer; no executable script payload.
    payload = b'<< /Type /Catalog ' + extra + b' >>'
    if compressed:
        encoded = zlib.compress(payload)
        payload = b'<< /Type /ObjStm /Filter /FlateDecode /Length ' + str(len(encoded)).encode() + b' >>\nstream\n' + encoded + b'\nendstream'
    output = bytearray(b'%PDF-1.7\n')
    offset = len(output)
    output.extend(b'1 0 obj\n' + payload + b'\nendobj\n')
    xref = len(output)
    output.extend(b'xref\n0 2\n0000000000 65535 f \n' + f'{offset:010d} 00000 n \n'.encode())
    output.extend(b'trailer\n<< /Size 2 /Root 1 0 R >>\nstartxref\n' + str(xref).encode() + b'\n%%EOF\n')
    return bytes(output)


def encrypted_flag_zip():
    # Metadata-only encryption declaration; contents remain inert and are never read.
    value = bytearray(zip_bytes({'note.txt': b'harmless fixture'}))
    for signature, offset in [(b'PK\x03\x04', 6), (b'PK\x01\x02', 8)]:
        at = value.index(signature) + offset
        struct.pack_into('<H', value, at, struct.unpack_from('<H', value, at)[0] | 1)
    return bytes(value)
