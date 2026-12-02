"""Deterministic sentence and claim splitting utilities."""

from __future__ import annotations

import re

_ABBREVIATIONS = (
    "dr.",
    "mr.",
    "mrs.",
    "ms.",
    "prof.",
    "sr.",
    "jr.",
    "inc.",
    "ltd.",
    "corp.",
    "vs.",
    "etc.",
    "e.g.",
    "i.e.",
    "u.s.",
    "u.k.",
    "fig.",
    "no.",
    "vol.",
    "approx.",
)

# Placeholder used to protect dots inside abbreviations and decimal numbers.
_DOT_PLACEHOLDER = "\x00"
_LIST_PREFIX_RE = re.compile(r"^\s*(?:[-*•]+|\d+[.)])\s+")
_DECIMAL_DOT_RE = re.compile(r"(?<=\d)\.(?=\d)")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|;\s*")


def _protect_dots(text: str) -> str:
    """Replace non-terminating periods with a placeholder before splitting."""
    protected = _DECIMAL_DOT_RE.sub(_DOT_PLACEHOLDER, text)
    for abbr in _ABBREVIATIONS:
        pattern = re.compile(re.escape(abbr), re.IGNORECASE)
        protected = pattern.sub(lambda m: m.group(0).replace(".", _DOT_PLACEHOLDER), protected)
    return protected


def split_claims(text: str) -> list[str]:
    """Split text into individual, non-empty claim strings.

    Splits on newlines (preserving list items as separate claims), semicolons,
    and sentence-ending punctuation (`.`, `!`, `?`), while protecting decimal
    numbers and common abbreviations.
    """
    if not text or not text.strip():
        return []

    claims: list[str] = []
    for raw_line in text.splitlines():
        line = _LIST_PREFIX_RE.sub("", raw_line).strip()
        if not line:
            continue

        protected = _protect_dots(line)
        for segment in _SENTENCE_SPLIT_RE.split(protected):
            restored = segment.replace(_DOT_PLACEHOLDER, ".").strip()
            # Drop lone punctuation fragments.
            if restored and any(ch.isalnum() for ch in restored):
                claims.append(restored)

    return claims
