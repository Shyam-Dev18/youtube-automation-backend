"""Tests for the metadata sanitizer (no AI, pure regex)."""
from app.services.processing.sanitizer import sanitize_metadata


def test_strips_urls():
    result = sanitize_metadata(
        title="Great Video",
        description="Check out https://example.com and http://spam.link/free for more",
    )
    assert "https://" not in result["description"]
    assert "http://" not in result["description"]


def test_strips_subscribe_phrases():
    result = sanitize_metadata(
        title="Great Video",
        description="Don't forget to like and subscribe! Also check the link in description.",
    )
    desc = result["description"].lower()
    assert "subscribe" not in desc
    assert "link in description" not in desc


def test_strips_watermark_from_title():
    result = sanitize_metadata(
        title="My Video © 2024 SomeCompany",
        description="Normal description",
    )
    assert "©" not in result["title"]
    assert "SomeCompany" not in result["title"]


def test_appends_extra_description():
    result = sanitize_metadata(
        title="Title",
        description="Original desc",
        extra_description="Follow me on my other channel!",
    )
    assert "Original desc" in result["description"]
    assert "Follow me on my other channel!" in result["description"]


def test_merges_tags_deduped():
    result = sanitize_metadata(
        title="Title",
        description="Desc",
        tags=["python", "AI"],
        extra_tags=["Python", "tutorial", "ai"],
    )
    tag_lower = [t.lower() for t in result["tags"]]
    assert tag_lower.count("python") == 1
    assert tag_lower.count("ai") == 1
    assert "tutorial" in tag_lower


def test_title_exceeds_100_raises_error():
    long_title = "A" * 101
    import pytest
    with pytest.raises(ValueError, match="100 character limit"):
        sanitize_metadata(title=long_title, description="")

def test_description_exceeds_5000_raises_error():
    long_desc = "A" * 5001
    import pytest
    with pytest.raises(ValueError, match="5000 character limit"):
        sanitize_metadata(title="Valid", description=long_desc)


def test_empty_input():
    result = sanitize_metadata(title="", description="")
    assert result["title"] == ""
    assert result["description"] == ""
    assert result["tags"] == []
