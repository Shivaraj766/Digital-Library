import hashlib
import re
import unicodedata


def clean_text(text: str) -> str:
    """Normalize whitespace without changing case, formulas, or line-end hyphens."""
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(
        char for char in text if char in "\n\t" or unicodedata.category(char) != "Cc"
    )
    lines = [re.sub(r"[^\S\n]+", " ", line).strip() for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def text_hash(text: str) -> str | None:
    return hashlib.sha256(text.encode("utf-8")).hexdigest() if text else None


class DuplicateIndex:
    """Keep fingerprints and first record IDs, never full page text."""

    def __init__(self) -> None:
        self._first: dict[str, str] = {}

    def register(self, digest: str | None, identifier: str) -> str | None:
        if digest is None:
            return None
        duplicate = self._first.get(digest)
        if duplicate is None:
            self._first[digest] = identifier
        return duplicate
