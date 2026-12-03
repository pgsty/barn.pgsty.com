#!/usr/bin/env python3
"""Build the archived 1.4 site at / and the 1.5 release at /v1.5/."""

import argparse
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_COMMIT = "9b230406a930a7d2e33f89021e92653a900ab8bb"
PREFIX = "/v1.5"
FENCE = re.compile(r"^(?:\s*>)*\s*(`{3,}|~{3,})(.*)$")
# Preserve inline code, and only match authored Markdown destinations.
LINK = re.compile(
    r"(?P<ticks>`+).*?(?P=ticks)|"
    r"(?P<link>\]\(\s*<?|^ {0,3}\[[^\]^]+\]:\s*<?)/"
    r"(?P<root>(?:zh/)?(?:docs|blog|release|images|skill(?:\.zh)?\.md))(?=[/#)?>]|$)"
)


def scope_links(source, *, markdown=False):
    def replace(match):
        root = match["root"]
        if not root:
            return match[0]
        if root == "images" and not markdown:
            # OINK scopes image sources during HTML rendering. Ordinary links
            # to downloads in the same directory still need the edition prefix.
            inline_image = re.search(r"!\[[^\]]*$", match.string[:match.start()])
            if inline_image or match["link"].lstrip().startswith("["):
                return match[0]
        return f"{match['link']}{PREFIX}/{root}"

    lines = source.splitlines(keepends=True)
    fence = ""
    for index, line in enumerate(lines):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
        else:
            lines[index] = LINK.sub(replace, line)
    return "".join(lines)


def scope_pages(directory, *, markdown=False):
    for page in directory.rglob("*.md"):
        original = page.read_text()
        scoped = scope_links(original, markdown=markdown)
        if scoped != original:
            page.write_text(scoped)


def build(hugo, site, destination, config, flags):
    subprocess.run(
        [hugo, "build", "--config", f"{config},{ROOT / 'versions/menu.yml'}",
         "--destination", str(destination), "--minify", *flags],
        cwd=site, check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hugo", default="hugo")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    flags = ["--printPathWarnings", "--printI18nWarnings"] if args.check else []
    with tempfile.TemporaryDirectory(prefix="barn-doc-editions-", dir=ROOT) as temporary:
        work = Path(temporary)
        archived, current, output = work / "archived", work / "current", work / "public"
        archived.mkdir()
        current.mkdir()
        archive = work / "archived.tar"
        history = ROOT
        if subprocess.run(["git", "cat-file", "-e", f"{ARCHIVE_COMMIT}^{{commit}}"], cwd=history, capture_output=True).returncode:
            # Pages may supply a shallow checkout. Fetch only the published
            # commit in a temporary repository, leaving the checkout untouched.
            history = work / "published.git"
            subprocess.run(["git", "init", "--bare", "--quiet", str(history)], check=True)
            subprocess.run(["git", "fetch", "--quiet", "--no-tags", "--depth=1",
                            "https://github.com/pgsty/barn.pgsty.com.git", ARCHIVE_COMMIT], cwd=history, check=True)
        subprocess.run(
            ["git", "archive", "-o", str(archive), ARCHIVE_COMMIT, "content", "data", "static", "layouts", "hugo.yml"],
            cwd=history, check=True,
        )
        with tarfile.open(archive) as files:
            files.extractall(archived, filter="data")
        for site in (archived, current):
            for filename in ("go.mod", "go.sum"):
                shutil.copyfile(ROOT / filename, site / filename)
            shutil.copytree(ROOT / "assets", site / "assets")

        stable_config = archived / "hugo.yml"
        # The published site's old menu metadata still said 1.3.0.
        stable_config.write_text(stable_config.read_text().replace("  version: 1.3.0\n", "  version: 1.4.0\n"))
        build(args.hugo, archived, output, stable_config, flags)

        for directory in ("content", "layouts", "data", "static"):
            shutil.copytree(ROOT / directory, current / directory)
        overlay = Path("versions/manuals/1.5")
        shutil.copytree(ROOT / overlay, current / overlay)
        scope_pages(current / "content")
        scope_pages(current / overlay)
        edition = output / PREFIX.strip("/")
        build(args.hugo, current, edition, ROOT / "hugo.yml", flags)
        # Markdown output preserves authored image syntax, bypassing OINK's HTML hook.
        scope_pages(edition, markdown=True)
        (edition / "_redirects").replace(output / "_redirects")
        # Crawlers read robots.txt at the origin root for both editions.
        with (output / "robots.txt").open("a") as robots, (edition / "robots.txt").open() as current_rules:
            robots.writelines(line for line in current_rules if line.startswith("Sitemap:"))
        if args.check:
            subprocess.run(["python3", str(ROOT / "bin/check_internal_links.py"), str(output)], check=True)

        # Publish only a complete tree. A failed build or check keeps the previous preview.
        target = ROOT / "public"
        previous = work / "previous-public"
        if target.exists():
            target.rename(previous)
        try:
            output.rename(target)
        except OSError:
            if previous.exists():
                previous.rename(target)
            raise


if __name__ == "__main__":
    main()
