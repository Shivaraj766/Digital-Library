import io
import re
import unicodedata
import zipfile
from pathlib import PurePosixPath, PureWindowsPath

from chitti_ai.core.errors import payload_too_large, unprocessable, unsupported_media
from chitti_ai.documents.models import FileType

SUPPORTED_TYPES: dict[str, tuple[FileType, str]] = {
    ".pdf": ("pdf", "application/pdf"),
    ".docx": (
        "docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
    ".txt": ("txt", "text/plain"),
    ".pptx": (
        "pptx",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ),
}

_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_MAX_ZIP_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
_SAFE_CHAR = re.compile(r"[^A-Za-z0-9._() -]+")


def sanitize_filename(raw_name: str | None, fallback_ext: str = "") -> str:
    """Return a safe display filename free of traversal segments and control chars."""
    candidate = (raw_name or "").strip()
    if candidate:
        # Handle both POSIX and Windows path separators before normalizing.
        candidate = PureWindowsPath(candidate).name
        candidate = PurePosixPath(candidate).name
    candidate = unicodedata.normalize("NFC", candidate)
    candidate = "".join(ch for ch in candidate if unicodedata.category(ch) != "Cc")
    candidate = _SAFE_CHAR.sub("_", candidate).strip(" .")
    if not candidate or candidate in (".", ".."):
        return f"document{fallback_ext}"
    if len(candidate) > 180:
        stem, _, ext = candidate.rpartition(".")
        if stem and ext and len(ext) <= 12:
            candidate = f"{stem[: 180 - len(ext) - 1]}.{ext}"
        else:
            candidate = candidate[:180]
    return candidate


def _check_ooxml_zip(raw_bytes: bytes, required_member: str, label: str) -> None:
    if raw_bytes.startswith(_OLE_MAGIC):
        raise unprocessable(
            "encrypted_document",
            f"Encrypted or legacy password-protected {label} files are not supported.",
        )
    if not raw_bytes.startswith(b"PK"):
        raise unprocessable(
            "corrupted_document",
            f"The uploaded {label} file is corrupted or not a valid {label} archive.",
        )
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as archive:
            infos = archive.infolist()
            total_uncompressed = sum(info.file_size for info in infos)
            if total_uncompressed > _MAX_ZIP_UNCOMPRESSED_BYTES:
                raise unprocessable(
                    "corrupted_document",
                    f"The {label} archive exceeds safe uncompressed size limits.",
                )
            names = {info.filename for info in infos}
            if "EncryptedPackage" in names or "EncryptionInfo" in names:
                raise unprocessable(
                    "encrypted_document",
                    f"Encrypted {label} documents are not supported.",
                )
            if required_member not in names:
                raise unprocessable(
                    "corrupted_document",
                    f"The uploaded file is not a valid {label} document.",
                )
    except zipfile.BadZipFile:
        raise unprocessable(
            "corrupted_document",
            f"The uploaded {label} file appears corrupted or unreadable.",
        ) from None


def decode_text_bytes(raw_bytes: bytes) -> str:
    if b"\x00" in raw_bytes:
        raise unsupported_media(
            "Binary content detected. Only valid UTF-8/text .txt files are supported."
        )
    for encoding in ("utf-8-sig", "utf-8"):
        try:
            text = raw_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        try:
            text = raw_bytes.decode("cp1252")
        except UnicodeDecodeError:
            raise unprocessable(
                "corrupted_document",
                "The text file could not be decoded as UTF-8 or Latin text.",
            ) from None

    # Reject binary garbage disguised with a .txt extension.
    if text:
        control_chars = sum(
            1
            for ch in text[:8192]
            if ch not in "\n\r\t" and unicodedata.category(ch) == "Cc"
        )
        if control_chars > max(8, len(text[:8192]) // 20):
            raise unsupported_media(
                "The uploaded .txt file contains unsupported binary control data."
            )
    return text


def validate_upload(
    raw_bytes: bytes,
    filename: str | None,
    *,
    max_bytes: int,
) -> tuple[FileType, str, str]:
    """Validate upload size, extension, magic header, and return safe metadata."""
    if not raw_bytes:
        raise unprocessable("empty_file", "The uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        limit_mb = max(1, round(max_bytes / (1024 * 1024)))
        raise payload_too_large(
            f"File exceeds the maximum allowed size of {limit_mb} MB."
        )

    safe_name = sanitize_filename(filename)
    ext = PurePosixPath(safe_name).suffix.lower()
    if ext not in SUPPORTED_TYPES:
        raise unsupported_media(
            "Unsupported file type. Upload a PDF, DOCX, TXT, or PPTX document."
        )

    file_type, mime_type = SUPPORTED_TYPES[ext]

    if file_type == "pdf":
        if b"%PDF-" not in raw_bytes[:1024]:
            raise unprocessable(
                "corrupted_document",
                "The uploaded PDF file header is invalid or corrupted.",
            )
    elif file_type == "docx":
        _check_ooxml_zip(raw_bytes, "word/document.xml", "DOCX")
    elif file_type == "pptx":
        _check_ooxml_zip(raw_bytes, "ppt/presentation.xml", "PPTX")
    elif file_type == "txt":
        decode_text_bytes(raw_bytes)

    return file_type, mime_type, safe_name
