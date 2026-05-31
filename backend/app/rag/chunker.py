"""
Splits raw text into overlapping chunks suitable for embedding.
Target: ~400 tokens, 50-token overlap.
"""
import re

CHUNK_SIZE = 400   # target tokens (approx 4 chars/token)
OVERLAP = 50
CHARS_PER_TOKEN = 4

_CHUNK_CHARS = CHUNK_SIZE * CHARS_PER_TOKEN
_OVERLAP_CHARS = OVERLAP * CHARS_PER_TOKEN


def _split_sentences(text: str) -> list[str]:
    return re.split(r"(?<=[.!?])\s+", text.strip())


def chunk_text(text: str) -> list[str]:
    sentences = _split_sentences(text)
    chunks: list[str] = []
    current = []
    current_len = 0

    for sent in sentences:
        sent_len = len(sent)
        if current_len + sent_len > _CHUNK_CHARS and current:
            chunks.append(" ".join(current))
            # keep overlap
            overlap_buf, overlap_len = [], 0
            for s in reversed(current):
                if overlap_len + len(s) > _OVERLAP_CHARS:
                    break
                overlap_buf.insert(0, s)
                overlap_len += len(s)
            current = overlap_buf
            current_len = overlap_len

        current.append(sent)
        current_len += sent_len

    if current:
        chunks.append(" ".join(current))

    return [c for c in chunks if c.strip()]
