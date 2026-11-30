"""Memory-only multipart handling for the default Flask deployment."""
from io import BytesIO

from flask import Request

MIB = 1024 * 1024
IMAGE_REQUEST_LIMIT = 101 * MIB
SMALL_REQUEST_LIMIT = 128 * 1024
PRESENTATION_PATH = '/scan/link/presentation'
PRESENTATION_REQUEST_LIMIT = 2048
UPLOAD_LIMITS = {
    '/tools/image': IMAGE_REQUEST_LIMIT, '/tools/image/scrub': IMAGE_REQUEST_LIMIT,
    '/tools/file': 16 * MIB + 4096, '/tools/auto': 16 * MIB + 4096,
    '/tools/auto-file': 16 * MIB + 4096,
    **{f'/tools/{name}': 5 * MIB + 4096 for name in ('qr', 'email', 'message/extract')},
}


def body_limit(path, content_type):
    if path == PRESENTATION_PATH:
        return PRESENTATION_REQUEST_LIMIT
    if content_type.partition(';')[0].strip().lower() == 'multipart/form-data':
        return UPLOAD_LIMITS.get(path.rstrip('/'), SMALL_REQUEST_LIMIT)
    return SMALL_REQUEST_LIMIT


class MemoryUploadRequest(Request):
    def _get_file_stream(self, total_content_length, content_type, filename=None, content_length=None):
        stream = BytesIO()
        self.__dict__.setdefault('_upload_streams', []).append(stream)
        return stream

    def close(self):
        try:
            super().close()
        finally:
            for stream in self.__dict__.pop('_upload_streams', []):
                stream.close()
