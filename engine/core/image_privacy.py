"""Bounded image inspection and metadata removal entirely in memory."""
import io
from PIL import Image, ImageOps, ExifTags, UnidentifiedImageError


def open_image(data: bytes):
    if not data or len(data) > 5 * 1024 * 1024:
        raise ValueError('Choose a JPEG, PNG, or WebP image up to 5 MB.')
    try:
        image = Image.open(io.BytesIO(data))
        if image.format not in ('JPEG', 'PNG', 'WEBP') or image.width * image.height > 20_000_000 or getattr(image, 'is_animated', False):
            image.close()
            raise ValueError('Use a still JPEG, PNG, or WebP image up to 20 megapixels.')
        image.load()
        return image
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError('The image could not be decoded safely.') from None


def inspect_image(data: bytes) -> dict:
    with open_image(data) as image:
        exif = image.getexif()
        fields = []
        for key, value in exif.items():
            name = ExifTags.TAGS.get(key, str(key))
            if name == 'GPSInfo':
                fields.append({'name': 'GPS location metadata', 'value': 'Present (coordinates hidden)'})
            elif name in ('ExifOffset',):
                fields.append({'name': 'Extended EXIF metadata', 'value': 'Present'})
            else:
                fields.append({'name': name, 'value': str(value)[:200] if not isinstance(value, bytes) else '[binary metadata]'})
        return {'format': image.format, 'width': image.width, 'height': image.height,
                'metadata_fields': fields[:100], 'exif_present': bool(exif),
                'other_metadata_keys': sorted(str(key) for key in image.info if key not in ('exif',))[:30],
                'limits': 'Visible image content can still identify people or locations. No face or scene anonymization is performed.'}


def scrub_image(data: bytes) -> bytes:
    with open_image(data) as image:
        oriented = ImageOps.exif_transpose(image).convert('RGBA' if 'A' in image.getbands() or 'transparency' in image.info else 'RGB')
        clean = Image.new(oriented.mode, oriented.size)
        clean.paste(oriented)
        output = io.BytesIO()
        clean.save(output, format='PNG')
        if output.tell() > 16 * 1024 * 1024:
            raise ValueError('Cleaned PNG exceeds 16 MB. Resize the image before removing metadata.')
        return output.getvalue()
