"""Obsidian Markdown parser — frontmatter, tags, links, headings."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from markdown_it import MarkdownIt


@dataclass
class ParsedNote:
    path: str
    relative_path: str
    content: str
    body: str
    title: str
    frontmatter: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    headings: list[dict[str, Any]] = field(default_factory=list)
    content_hash: str = ""


# Obsidian wiki-link: [[Note]] or [[Note|Alias]] or [[Note#Heading]]
WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")
TAG_RE = re.compile(r"(?:^|\s)#([a-zA-Z0-9_/\-]+)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)
FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    try:
        data = yaml.safe_load(match.group(1)) or {}
        if not isinstance(data, dict):
            data = {}
    except yaml.YAMLError:
        data = {}
    body = text[match.end() :]
    return data, body


def extract_tags(text: str, frontmatter: dict[str, Any]) -> list[str]:
    tags: set[str] = set()
    # From frontmatter
    fm_tags = frontmatter.get("tags") or frontmatter.get("tag") or []
    if isinstance(fm_tags, str):
        fm_tags = [fm_tags]
    for t in fm_tags:
        tags.add(str(t).lstrip("#"))
    # Inline tags
    for m in TAG_RE.finditer(text):
        tags.add(m.group(1))
    return sorted(tags)


def extract_links(text: str) -> list[str]:
    links: list[str] = []
    seen: set[str] = set()
    for m in WIKILINK_RE.finditer(text):
        raw = m.group(1)
        # Strip alias and heading
        target = raw.split("|")[0].split("#")[0].strip()
        if target and target not in seen:
            seen.add(target)
            links.append(target)
    return links


def extract_headings(text: str) -> list[dict[str, Any]]:
    headings = []
    for m in HEADING_RE.finditer(text):
        level = len(m.group(1))
        title = m.group(2).strip()
        headings.append({"level": level, "title": title})
    return headings


def parse_markdown(path: Path, vault_root: Path) -> ParsedNote:
    text = path.read_text(encoding="utf-8", errors="replace")
    relative = str(path.relative_to(vault_root))
    frontmatter, body = parse_frontmatter(text)
    title = frontmatter.get("title") or path.stem
    tags = extract_tags(text, frontmatter)
    links = extract_links(text)
    headings = extract_headings(body)
    return ParsedNote(
        path=str(path),
        relative_path=relative,
        content=text,
        body=body,
        title=str(title),
        frontmatter=frontmatter,
        tags=tags,
        links=links,
        headings=headings,
        content_hash=content_hash(text),
    )


def discover_markdown_files(vault_root: Path) -> list[Path]:
    files: list[Path] = []
    for p in vault_root.rglob("*.md"):
        # Skip hidden / system folders
        parts = p.relative_to(vault_root).parts
        if any(part.startswith(".") for part in parts):
            continue
        if "node_modules" in parts:
            continue
        files.append(p)
    return sorted(files)
