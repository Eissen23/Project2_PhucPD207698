import io
import zipfile

from django.conf import settings
from django.core.exceptions import ValidationError

OLE2_SIGNATURE = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
OLE2_MIME_TYPES = {
    'application/msword',
    'application/vnd.ms-excel',
    'application/vnd.ms-powerpoint',
}
ZIP_MIME_ALIASES = {
    'application/zip',
    'application/x-zip-compressed',
}


def validate_file_size(uploaded_file):
    """Ensure the uploaded file is non-empty and within MAX_UPLOAD_FILE_SIZE."""
    max_size = getattr(settings, 'MAX_UPLOAD_FILE_SIZE', 10 * 1024 * 1024)
    size = getattr(uploaded_file, 'size', None)
    if size is None or size <= 0:
        raise ValidationError('Uploaded file cannot be empty.')
    if size > max_size:
        max_mb = max_size / (1024 * 1024)
        raise ValidationError(f'File size exceeds the maximum allowed limit of {max_mb:.1f} MB.')


def _detect_zip_or_ooxml_mime(uploaded_file):
    """Distinguish OOXML documents (.docx, .xlsx, .pptx) from plain .zip archives."""
    pos = uploaded_file.tell()
    try:
        uploaded_file.seek(0)
        data = uploaded_file.read()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = zf.namelist()
            if any(name.startswith('word/') for name in names):
                return 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            if any(name.startswith('xl/') for name in names):
                return 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            if any(name.startswith('ppt/') for name in names):
                return 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
            return 'application/zip'
    except zipfile.BadZipFile:
        return None
    finally:
        uploaded_file.seek(pos)


def _is_valid_text_sample(sample):
    """Check whether a byte sample is valid UTF-8 text without null bytes."""
    if not sample or b'\x00' in sample:
        return False
    try:
        sample.decode('utf-8')
        return True
    except UnicodeDecodeError:
        return False


def detect_mime_type(uploaded_file):
    """Detect the actual MIME type of an uploaded file from its content signature."""
    declared_mime = (getattr(uploaded_file, 'content_type', '') or '').split(';')[0].strip().lower()
    pos = uploaded_file.tell()
    try:
        uploaded_file.seek(0)
        header = uploaded_file.read(4096)
    finally:
        uploaded_file.seek(pos)

    if header.startswith(b'%PDF-'):
        return 'application/pdf'
    if header.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if header.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if len(header) >= 12 and header[:4] == b'RIFF' and header[8:12] == b'WEBP':
        return 'image/webp'
    if header.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        return _detect_zip_or_ooxml_mime(uploaded_file)
    if header.startswith(OLE2_SIGNATURE):
        if declared_mime in OLE2_MIME_TYPES:
            return declared_mime
        return 'application/msword'
    if _is_valid_text_sample(header):
        if declared_mime == 'text/csv':
            return 'text/csv'
        return 'text/plain'
    return None


def validate_file_mime_type(uploaded_file):
    """
    Validate both the declared Content-Type and detected MIME signature against
    settings.ALLOWED_UPLOAD_MIME_TYPES. Returns the canonical MIME type.
    """
    allowed_mimes = getattr(settings, 'ALLOWED_UPLOAD_MIME_TYPES', {})
    declared_mime = (getattr(uploaded_file, 'content_type', '') or '').split(';')[0].strip().lower()

    if declared_mime and declared_mime != 'application/octet-stream':  # noqa: SIM102
        if declared_mime not in allowed_mimes:
            raise ValidationError(f'MIME type "{declared_mime}" is not allowed.')

    detected_mime = detect_mime_type(uploaded_file)
    if not detected_mime or detected_mime not in allowed_mimes:
        raise ValidationError('Unsupported or unrecognized file MIME type.')

    if declared_mime and declared_mime != 'application/octet-stream':
        same_zip = declared_mime in ZIP_MIME_ALIASES and detected_mime in ZIP_MIME_ALIASES
        same_text = declared_mime in {'text/plain', 'text/csv'} and detected_mime in {'text/plain', 'text/csv'}
        if declared_mime != detected_mime and not same_zip and not same_text:
            raise ValidationError(
                f'File content ({detected_mime}) does not match declared MIME type ({declared_mime}).'
            )

    return detected_mime
