"""
Metadata sanitizer: deterministic text cleaning without AI.

Removes URLs, watermark text, "subscribe"/"follow" spam phrases,
then appends user-provided tags and extra description.
"""

import re
from typing import Optional


# Patterns to strip from title and description
_URL_PATTERN = re.compile(r'https?://\S+', re.IGNORECASE)
_SUBSCRIBE_PATTERNS = re.compile(
    r'(?i)\b(subscribe|sub|like and subscribe|hit the bell|follow us|follow me'
    r'|join.*channel|click.*link|check.*link|link in (the )?description'
    r'|tap.*subscribe|smash.*like)\b.*?[.!?\n]?'
)
_WATERMARK_PATTERNS = re.compile(
    r'(?i)(©.*?\d{4}\s*\S*|all rights reserved|powered by \S+|made with \S+|'
    r'created (?:with|by|using) \S+|\.com\b|\.net\b|\.io\b|@\w+)',
)


def _clean_text(text: str) -> str:
    """Remove URLs, subscribe spam, and watermark patterns from text."""
    text = _URL_PATTERN.sub('', text)
    text = _SUBSCRIBE_PATTERNS.sub('', text)
    text = _WATERMARK_PATTERNS.sub('', text)
    # Collapse multiple blank lines / extra spaces
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'  +', ' ', text)
    return text.strip()


def sanitize_metadata(
    title: str,
    description: str,
    tags: Optional[list[str]] = None,
    extra_tags: Optional[list[str]] = None,
    extra_description: Optional[str] = None,
) -> dict:
    """
    Clean title/description and append user-provided extras.

    Returns dict with keys: title, description, tags.
    """
    clean_title = _clean_text(title) if title else ""
    clean_desc = _clean_text(description) if description else ""

    # Append extra description
    if extra_description and extra_description.strip():
        clean_desc = f"{clean_desc}\n\n{extra_description.strip()}" if clean_desc else extra_description.strip()

    # Merge tags: keep existing (cleaned) + append extras, deduplicated
    merged_tags: list[str] = []
    seen: set[str] = set()
    for tag_list in (tags, extra_tags):
        for tag in (tag_list or []):
            tag_lower = tag.strip().lower()
            if tag_lower and tag_lower not in seen:
                seen.add(tag_lower)
                merged_tags.append(tag.strip())

    if len(clean_title) > 100:
        raise ValueError(f"Title exceeds YouTube's 100 character limit ({len(clean_title)} chars).")
    if len(clean_desc) > 5000:
        raise ValueError(f"Description exceeds YouTube's 5000 character limit ({len(clean_desc)} chars).")

    return {
        "title": clean_title,
        "description": clean_desc,
        "tags": merged_tags,
    }
