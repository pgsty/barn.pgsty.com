#!/usr/bin/env python3
"""Check internal HTML links, assets, and fragments in a built Hugo site."""

from __future__ import annotations

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit


def markdown_links(text: str):
    """The Markdown download retains authored links that Hugo resolves in HTML."""
    fence = ""
    for line in text.splitlines():
        marker = re.match(r"^(?:\s*>)*\s*(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
        else:
            prose = re.sub(r"(`+).*?\1", "", line)
            for match in re.finditer(r"(?:\]\(\s*<?|^ {0,3}\[[^\]^]+\]:\s*<?)([^\s<>)]+)", prose):
                yield match[1]


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.references: list[tuple[str, bool]] = []
        self.version_menu_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        classes = (values.get("class") or "").split()
        if tag == "div" and (self.version_menu_depth or {"td-version-menu", "td-nav-version-menu"}.intersection(classes)):
            self.version_menu_depth += 1
        if values.get("id"):
            self.ids.add(values["id"] or "")
        if tag in {"a", "area", "link"} and values.get("href"):
            self.references.append((values["href"] or "", self.version_menu_depth > 0 and tag == "a"))
        if tag in {"audio", "iframe", "img", "script", "source", "video"} and values.get("src"):
            self.references.append((values["src"] or "", False))
        if tag in {"img", "source"} and values.get("srcset"):
            for candidate in (values["srcset"] or "").split(","):
                reference = candidate.strip().split(maxsplit=1)[0]
                if reference:
                    self.references.append((reference, False))

    def handle_endtag(self, tag: str) -> None:
        if tag == "div" and self.version_menu_depth:
            self.version_menu_depth -= 1


ACTION_MANIFEST = re.compile(
    r"<script type=application/json id=td-action-manifest>(?P<json>.*?)</script>",
    re.DOTALL,
)


def public_url(path: Path, root: Path) -> str:
    rel = path.relative_to(root).as_posix()
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def target_file(path: str, root: Path) -> Path | None:
    clean = unquote(path).lstrip("/")
    candidate = root / clean
    choices = [candidate]
    if path.endswith("/") or not candidate.suffix:
        choices.append(candidate / "index.html")
    if candidate.suffix == ".html":
        choices.append(candidate)
    for choice in choices:
        if choice.is_file():
            return choice
    return None


EDITIONS = ("/v1.5", "/v1.6", "/v1.7", "/v1.8")


def edition_prefix(path: str) -> str:
    return next((prefix for prefix in EDITIONS if path.startswith(prefix + "/")), "")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir() or not (root / "index.html").is_file():
        parser.error(f"built site must contain index.html: {root}")
    pages: dict[Path, PageParser] = {}

    for path in sorted(root.rglob("*.html")):
        parsed = PageParser()
        parsed.feed(path.read_text(encoding="utf-8", errors="replace"))
        pages[path.resolve()] = parsed

    errors: list[str] = []
    for source, parsed in pages.items():
        source_url = public_url(source, root)
        # Oink's section-print output concatenates child articles into one
        # document. Their original page-relative links are meaningful in the
        # interactive pages and intentionally not a second print URL graph.
        if "/_print/" in source_url or source_url.startswith("/_print/"):
            continue
        base_url = "https://barn.pgsty.com" + source_url
        refs = list(parsed.references)
        html = source.read_text(encoding="utf-8", errors="replace")
        for manifest in ACTION_MANIFEST.finditer(html):
            try:
                actions = json.loads(manifest["json"])
            except json.JSONDecodeError as error:
                errors.append(f"{source_url}: invalid action manifest: {error}")
                continue
            for command in actions.get("commands", []):
                if command.get("url"):
                    refs.append((command["url"], False))
        markdown = source.with_suffix(".md")
        if edition_prefix(source_url) and source.name == "index.html" and markdown.is_file():
            refs.extend((url, False) for url in markdown_links(markdown.read_text()))
        for raw, version_switch in refs:
            split = urlsplit(raw)
            if split.scheme in {"mailto", "tel", "javascript", "data"}:
                continue
            if split.netloc and split.netloc != "barn.pgsty.com":
                continue
            absolute = urlsplit(urljoin(base_url, raw))
            if not version_switch and edition_prefix(source_url) != edition_prefix(absolute.path):
                errors.append(f"{source_url}: link crosses editions: {raw}")
            target = target_file(absolute.path, root)
            if target is None:
                errors.append(f"{source_url}: missing {raw}")
                continue
            if absolute.fragment and target.suffix == ".html":
                target_parser = pages.get(target.resolve())
                if target_parser is None:
                    target_parser = PageParser()
                    target_parser.feed(target.read_text(encoding="utf-8", errors="replace"))
                    pages[target.resolve()] = target_parser
                fragment = unquote(absolute.fragment)
                if fragment not in target_parser.ids:
                    errors.append(f"{source_url}: missing fragment {raw}")

    robots = (root / "robots.txt").read_text().splitlines()
    for prefix in ("", *EDITIONS):
        edition = root / prefix.lstrip("/")
        sitemap = f"https://barn.pgsty.com{prefix}/sitemap.xml"
        if f"Sitemap: {sitemap}" not in robots or not (edition / "sitemap.xml").is_file():
            errors.append(f"robots.txt: missing or unreachable sitemap {sitemap}")
        for language in ("en", "zh"):
            indexes = list(edition.glob(f"offline-search-index.{language}.*.json"))
            if len(indexes) != 1:
                errors.append(f"{edition}: expected one {language} search index, found {len(indexes)}")
                continue
            for entry in json.loads(indexes[0].read_text()):
                path = entry["ref"]
                expected = prefix + ("/zh/" if language == "zh" else "/")
                if (not path.startswith(expected) or edition_prefix(path) != prefix
                        or (language == "en" and path.startswith(prefix + "/zh/"))
                        or target_file(path, root) is None):
                    errors.append(f"{indexes[0].name}: wrong edition, language or missing page: {path}")

    if errors:
        for error in errors:
            print(error)
        print(f"internal link check failed: {len(errors)} error(s)")
        return 1

    print(f"internal links, assets, edition isolation and {2 * (1 + len(EDITIONS))} search indexes passed: {len(pages)} HTML page(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
