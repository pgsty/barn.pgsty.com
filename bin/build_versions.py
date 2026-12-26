#!/usr/bin/env python3
"""Build the 1.4 archive at / and the later manuals under versioned paths."""

import argparse
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_COMMIT = "9b230406a930a7d2e33f89021e92653a900ab8bb"
ARCHIVE_15 = "85dd0c4d32107b903380d984d60e3d9b4cdb45a8"
ARCHIVE_16 = "41a516dfbc063270c73b9510115e59efd72a3927"
ARCHIVE_17 = "9306274c9d83a067c6fb917d638d7e853efcec33"
PREFIX = "/v1.8"
FENCE = re.compile(r"^(?:\s*>)*\s*(`{3,}|~{3,})(.*)$")
# Preserve inline code, and only match authored Markdown destinations.
LINK = re.compile(
    r"(?P<ticks>`+).*?(?P=ticks)|"
    r"(?P<link>\]\(\s*<?|^ {0,3}\[[^\]^]+\]:\s*<?)/"
    r"(?P<root>(?:zh/)?(?:docs|blog|release|images|skill(?:\.zh)?\.md))(?=[/#)?>]|$)"
)
CONFIG_URL = re.compile(
    r"^(?P<indent>\s+)url:\s+/(?:(?P<language>zh)/)?"
    r"(?P<root>docs|blog|release|images|skill(?:\.zh)?\.md)"
    r"(?P<rest>(?:/.*)?)$",
    re.MULTILINE,
)


def scope_links(source, prefix, *, markdown=False):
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
        return f"{match['link']}{prefix}/{root}"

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


def scope_pages(directory, prefix, *, markdown=False):
    for page in directory.rglob("*.md"):
        original = page.read_text()
        scoped = scope_links(original, prefix, markdown=markdown)
        if scoped != original:
            page.write_text(scoped)


def scope_config(path, prefix):
    """Scope command-palette URLs in a versioned Hugo configuration."""
    original = path.read_text()

    def replace(match):
        language = "/zh" if match["language"] else ""
        return f"{match['indent']}url: {prefix}{language}/{match['root']}{match['rest']}"

    scoped = CONFIG_URL.sub(replace, original)
    if scoped != original:
        path.write_text(scoped)


def build(hugo, site, destination, config, flags):
    subprocess.run(
        [hugo, "build", "--config", f"{config},{ROOT / 'versions/menu.yml'}",
         "--destination", str(destination), "--minify", *flags],
        cwd=site, check=True,
    )


def export_site(work, destination, commit, *extra):
    archive = work / f"{commit}.tar"
    history = ROOT
    if subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=history, capture_output=True).returncode:
        # Pages may supply a shallow checkout. Fetch only the published
        # commit in a temporary repository, leaving the checkout untouched.
        history = work / f"{commit}.git"
        subprocess.run(["git", "init", "--bare", "--quiet", str(history)], check=True)
        subprocess.run(["git", "fetch", "--quiet", "--no-tags", "--depth=1",
                        "https://github.com/pgsty/barn.pgsty.com.git", commit], cwd=history, check=True)
    subprocess.run(
        ["git", "archive", "-o", str(archive), commit, "content", "data", "static", "layouts", "hugo.yml", *extra],
        cwd=history, check=True,
    )
    with tarfile.open(archive) as files:
        files.extractall(destination, filter="data")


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
        export_site(work, archived, ARCHIVE_COMMIT)
        editions = []
        for version, commit in (("1.5", ARCHIVE_15), ("1.6", ARCHIVE_16), ("1.7", ARCHIVE_17)):
            site = work / version
            site.mkdir()
            export_site(work, site, commit, "versions/manuals")
            if version == "1.7":
                # Keep the published 1.7 snapshot while allowing the tracked
                # bilingual overlay to carry corrections found after release.
                shutil.copytree(ROOT / "versions/manuals/1.7", site / "versions/manuals/1.7", dirs_exist_ok=True)
            editions.append((site, "/v" + version))
        editions.append((current, PREFIX))
        for site in [archived] + [directory for directory, _ in editions]:
            for filename in ("go.mod", "go.sum"):
                shutil.copyfile(ROOT / filename, site / filename)
            shutil.copytree(ROOT / "assets", site / "assets")

        stable_config = archived / "hugo.yml"
        # The published site's old menu metadata still said 1.3.0.
        stable_config.write_text(stable_config.read_text().replace("  version: 1.3.0\n", "  version: 1.4.0\n"))
        build(args.hugo, archived, output, stable_config, flags)

        for directory in ("content", "layouts", "data", "static"):
            shutil.copytree(ROOT / directory, current / directory)
        shutil.copytree(ROOT / "versions/manuals", current / "versions/manuals")
        for site, prefix in editions:
            scope_pages(site / "content", prefix)
            scope_pages(site / "versions/manuals", prefix)
            config = site / "hugo.yml"
            if site == current:
                shutil.copyfile(ROOT / "hugo.yml", config)
            scope_config(config, prefix)
            edition = output / prefix.lstrip("/")
            build(args.hugo, site, edition, config, flags)
            scope_pages(edition, prefix, markdown=True)
            # The origin root advertises the sitemaps of all published editions.
            with (output / "robots.txt").open("a") as robots, (edition / "robots.txt").open() as rules:
                robots.writelines(line for line in rules if line.startswith("Sitemap:"))
        (output / PREFIX.lstrip("/") / "_redirects").replace(output / "_redirects")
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
