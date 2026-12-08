import math
import re

from chitti_ai.datasets.text import text_hash
from chitti_ai.documents.models import ChunkDraft, ExtractedSegment

_TOKEN_PIECES = re.compile(r"\w+|[^\w\s]")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def estimate_tokens(text: str) -> int:
    """Conservative WordPiece/BPE token count without external tokenizer downloads."""
    if not text:
        return 0
    total = 0
    for token in _TOKEN_PIECES.findall(text):
        if len(token) <= 8:
            total += 1
        else:
            total += math.ceil(len(token) / 5)
    # Match subword + whitespace overhead conservatively.
    return max(1, total)


def _split_long_unit(unit: str, max_tokens: int) -> list[str]:
    words = unit.split()
    if not words:
        return []
    parts: list[str] = []
    current: list[str] = []
    for word in words:
        if estimate_tokens(word) > max_tokens:
            if current:
                parts.append(" ".join(current))
                current = []
            # Split an extreme unbroken token (e.g. long URL/base64) into safe slices.
            step = max(16, max_tokens * 4)
            for idx in range(0, len(word), step):
                parts.append(word[idx : idx + step])
            continue
        candidate = " ".join([*current, word])
        if current and estimate_tokens(candidate) > max_tokens:
            parts.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        parts.append(" ".join(current))
    return parts


def _segment_units(text: str, max_tokens: int) -> list[str]:
    units: list[str] = []
    for raw in _SENTENCE_SPLIT.split(text.strip()):
        piece = raw.strip()
        if not piece:
            continue
        if estimate_tokens(piece) <= max_tokens:
            units.append(piece)
        else:
            units.extend(_split_long_unit(piece, max_tokens))
    return units


def _overlap_tail(units: list[str], overlap_tokens: int) -> list[str]:
    if overlap_tokens <= 0 or not units:
        return []
    tail: list[str] = []
    running = 0
    for unit in reversed(units):
        tokens = estimate_tokens(unit)
        if tail and running + tokens > overlap_tokens:
            break
        if not tail and tokens > overlap_tokens:
            words = unit.split()
            slice_words: list[str] = []
            for word in reversed(words):
                cand = " ".join([word, *slice_words])
                if slice_words and estimate_tokens(cand) > overlap_tokens:
                    break
                slice_words.insert(0, word)
            if slice_words:
                tail.insert(0, " ".join(slice_words))
            break
        tail.insert(0, unit)
        running += tokens
        if running >= overlap_tokens:
            break
    return tail


def chunk_segments(
    segments: list[ExtractedSegment],
    *,
    min_tokens: int = 180,
    max_tokens: int = 220,
    overlap_tokens: int = 30,
) -> list[ChunkDraft]:
    """Chunk extracted segments within token limits while preserving provenance."""
    drafts: list[ChunkDraft] = []
    chunk_index = 0

    for segment in segments:
        units = _segment_units(segment.text, max_tokens)
        if not units:
            continue

        current_units: list[str] = []
        idx = 0
        while idx < len(units):
            unit = units[idx]
            candidate = " ".join([*current_units, unit]) if current_units else unit
            cand_tokens = estimate_tokens(candidate)

            if current_units and cand_tokens > max_tokens:
                content = " ".join(current_units).strip()
                digest = text_hash(content) or ""
                drafts.append(
                    ChunkDraft(
                        chunk_index=chunk_index,
                        locator_type=segment.locator_type,
                        locator_label=segment.locator_label,
                        page_number=segment.page_number,
                        slide_number=segment.slide_number,
                        section_id=segment.section_id,
                        content=content,
                        content_sha256=digest,
                        token_count=estimate_tokens(content),
                    )
                )
                chunk_index += 1
                overlap = _overlap_tail(current_units, overlap_tokens)
                # Ensure forward progress even if overlap + unit > max_tokens
                if (
                    overlap
                    and estimate_tokens(" ".join([*overlap, unit])) <= max_tokens
                ):
                    current_units = overlap
                else:
                    current_units = []
                continue

            current_units.append(unit)
            idx += 1

            # Emit once we hit target window [min_tokens, max_tokens] if units remain.
            if (
                idx < len(units)
                and estimate_tokens(" ".join(current_units)) >= min_tokens
            ):
                next_cand = " ".join([*current_units, units[idx]])
                if estimate_tokens(next_cand) > max_tokens:
                    content = " ".join(current_units).strip()
                    digest = text_hash(content) or ""
                    drafts.append(
                        ChunkDraft(
                            chunk_index=chunk_index,
                            locator_type=segment.locator_type,
                            locator_label=segment.locator_label,
                            page_number=segment.page_number,
                            slide_number=segment.slide_number,
                            section_id=segment.section_id,
                            content=content,
                            content_sha256=digest,
                            token_count=estimate_tokens(content),
                        )
                    )
                    chunk_index += 1
                    current_units = _overlap_tail(current_units, overlap_tokens)

        if current_units:
            content = " ".join(current_units).strip()
            digest = text_hash(content) or ""
            drafts.append(
                ChunkDraft(
                    chunk_index=chunk_index,
                    locator_type=segment.locator_type,
                    locator_label=segment.locator_label,
                    page_number=segment.page_number,
                    slide_number=segment.slide_number,
                    section_id=segment.section_id,
                    content=content,
                    content_sha256=digest,
                    token_count=estimate_tokens(content),
                )
            )
            chunk_index += 1

    return drafts
