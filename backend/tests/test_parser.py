"""Unit tests for Obsidian markdown parser."""

from app.integrations.obsidian.parser import (
    content_hash,
    extract_headings,
    extract_links,
    extract_tags,
    parse_frontmatter,
)


def test_content_hash_stable():
    assert content_hash("hello") == content_hash("hello")
    assert content_hash("hello") != content_hash("world")


def test_frontmatter():
    text = "---\ntitle: Test Note\ntags: [ai, brain]\n---\n\nBody content."
    fm, body = parse_frontmatter(text)
    assert fm["title"] == "Test Note"
    assert "ai" in fm["tags"]
    assert body.strip().startswith("Body")


def test_no_frontmatter():
    fm, body = parse_frontmatter("Just content")
    assert fm == {}
    assert body == "Just content"


def test_extract_tags():
    text = "Hello #ai and #knowledge/management"
    tags = extract_tags(text, {"tags": ["obsidian"]})
    assert "ai" in tags
    assert "knowledge/management" in tags
    assert "obsidian" in tags


def test_extract_links():
    text = "See [[Architecture]] and [[Roadmap|the roadmap]] and [[Note#Heading]]."
    links = extract_links(text)
    assert "Architecture" in links
    assert "Roadmap" in links
    assert "Note" in links
    assert len(links) == 3


def test_extract_headings():
    text = "# Title\n\n## Section\n\n### Sub"
    headings = extract_headings(text)
    assert len(headings) == 3
    assert headings[0]["level"] == 1
    assert headings[1]["title"] == "Section"
