"""Bounded image inspection and metadata removal entirely in memory."""
import io
import struct
from typing import BinaryIO
from PIL import Image, ImageOps, UnidentifiedImageError
from core.image_metadata import EXIF_ERRORS, inspect_metadata

MAX_IMAGE_PRIVACY_BYTES = 100 * 1024 * 1024
MAX_IMAGE_PRIVACY_REQUEST_BYTES = MAX_IMAGE_PRIVACY_BYTES + 1024 * 1024
MAX_IMAGE_PRIVACY_PIXELS = 100_000_000
MAX_CLEAN_PNG_BYTES = 16 * 1024 * 1024


class ImagePrivacyError(ValueError):
    def __init__(self, code, en, ar):
        self.detail = {'code': code, 'en': en, 'ar': ar}
        super().__init__(en)


class CleanPngBuffer(io.BytesIO):
    def write(self, data):
        if self.tell() + len(data) > MAX_CLEAN_PNG_BYTES:
            raise ImagePrivacyError('output_size', 'The cleaned PNG exceeds 16 MB. Resize the image and try again.',
                                    'تتجاوز نسخة PNG المنظّفة 16 ميغابايت. صغّر الصورة وحاول مجددًا.')
        return super().write(data)


def open_image(data: bytes | BinaryIO, *, max_bytes: int, max_pixels: int = 20_000_000):
    source = io.BytesIO(data) if isinstance(data, bytes) else data
    if source.seek(0, io.SEEK_END) > max_bytes:
        raise ImagePrivacyError('size', 'The image exceeds the upload size limit.', 'تتجاوز الصورة الحد الأقصى للرفع.')
    image = None
    try:
        image = Image.open(source, formats=['JPEG', 'PNG', 'WEBP'])
        if image.format not in ('JPEG', 'PNG', 'WEBP') or image.width * image.height > max_pixels or getattr(image, 'is_animated', False):
            raise ValueError('Unsupported image format or dimensions')
        image.load()
        return image
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, struct.error, Image.DecompressionBombError):
        if image is not None:
            image.close()
        megapixels = max_pixels // 1_000_000
        raise ImagePrivacyError('invalid_image', f'The image could not be decoded. Use a still JPEG, PNG, or WebP up to {megapixels} megapixels.',
                                f'تعذّرت قراءة الصورة. استخدم صورة ثابتة بصيغة JPEG أو PNG أو WebP حتى {megapixels} ميغابكسل.') from None


def inspect_image(data: bytes | BinaryIO) -> dict:
    source = io.BytesIO(data) if isinstance(data, bytes) else data
    with open_image(source, max_bytes=MAX_IMAGE_PRIVACY_BYTES, max_pixels=MAX_IMAGE_PRIVACY_PIXELS) as image:
        return {'format': image.format, 'width': image.width, 'height': image.height,
                **inspect_metadata(image, source)}


def scrub_image(data: bytes | BinaryIO) -> bytes:
    with open_image(data, max_bytes=MAX_IMAGE_PRIVACY_BYTES, max_pixels=MAX_IMAGE_PRIVACY_PIXELS) as image:
        mode = 'RGBA' if 'A' in image.getbands() or 'transparency' in image.info else 'RGB'
        try:
            ImageOps.exif_transpose(image, in_place=True)
        except EXIF_ERRORS:
            raise ImagePrivacyError('invalid_metadata', 'The image orientation could not be read safely.',
                                    'تعذّرت قراءة اتجاه الصورة بأمان.') from None
        with image.convert(mode) as clean, CleanPngBuffer() as output:
            clean.info.clear()
            clean.save(output, format='PNG')
            return output.getvalue()
