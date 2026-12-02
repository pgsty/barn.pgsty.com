<h1 align="center">
  <a href="https://barn.pgsty.com/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="static/images/barn-logo-dark.svg">
      <img src="static/images/barn-logo.svg" alt="Barn" width="360">
    </picture>
  </a>
</h1>

<p align="center"><strong>Barn documentation and blog</strong></p>

<p align="center">
  <a href="https://barn.pgsty.com/">Website</a> ·
  <a href="https://barn.pgsty.com/docs/">Documentation</a> ·
  <a href="https://barn.pgsty.com/blog/">Blog</a> ·
  <a href="https://github.com/pgsty/barn">Source Code</a> ·
  <a href="https://barn.pgsty.com/zh/">中文</a>
</p>

This repository contains the bilingual documentation and blog site for Barn, published in English at `/` and Simplified Chinese at `/zh/`. Hugo builds the site with the [OINK `v1.8.0` theme](https://oink.pgsty.com/).

Paper is the default visual preset. Readers can switch between Paper, Slate, GitHub, Ink, News, and Terminal independently of light or dark mode from the Appearance menu.

Current guides and command references cover **Barn 1.4.0**, released on 2026-11-27. This version adds `barn image update`, ships Debian 13.8 on amd64 and arm64 in signed catalog `2026112601`, and powers off running Linux VMs immediately during purge. See the [release notes](content/release/1.4.0.md), [command reference](content/docs/reference/commands/_index.md), and [validation history](content/docs/about/history.md).

Earlier release notes and validation records in [content/release/](content/release/) and [content/docs/about/history.md](content/docs/about/history.md) retain their original version numbers and test evidence.

## Brand assets

Barn uses **03 / Compute Barn** from `BARN-visual-concepts-v1.zip`: the iron-oxide circular barn with three server bays, paired with the path-drawn BARN wordmark and its copper `A`.

| Asset | File | Use |
| --- | --- | --- |
| Graphic mark | [barn-mark.svg](static/images/barn-mark.svg) | Navbar, sidebar, favicon, and application icons |
| Wordmark | [light](static/images/barn-wordmark.svg) · [dark](static/images/barn-wordmark-dark.svg) | Path-drawn text SVG on a transparent background |
| Combined logo | [light](static/images/barn-logo.svg) · [dark](static/images/barn-logo-dark.svg) | README and horizontal placements |
| Dusk hero | [SVG](static/images/barn-hero.svg) · [PNG](static/images/barn-hero.png) | Homepage hero (SVG), default release-note cover and social preview (PNG) |

The brand palette pairs iron oxide `#A9573B`, slate `#344F60`, copper `#AF8250`, and warm ivory `#FFF9EB`. Both logo variants use transparent backgrounds and vector paths (no font installation required), with ivory lettering on the dark variant selected automatically by the site theme toggle.

The source repository's `.github/barn-logo.svg` and `barn-logo-dark.svg` mirror these combined logos, and its native `Barn.icns` and this site's favicon/touch icons derive from the same mark (with simplified silhouettes at `16px` and `32px`). The English and Chinese Release Notes archives use `images/barn-hero.png` as their default cover. An individual note can supply its own `images` front matter or a featured image in its page bundle.

## Local development

`go.mod` pins the published OINK module. To preview or validate against a sibling `../oink` checkout during theme development, run:

```bash
make dev
make check-local
```

To build and verify against the pinned `go.mod` dependency:

```bash
make build
make check
```

Both targets build in production mode with the pinned theme. They clear `HUGO_MODULE_REPLACEMENTS` and set `GOWORK=off` and `HUGO_MODULE_WORKSPACE=off`. `make check` also verifies Go modules and runs `bin/check_internal_links.py public` to check links, anchors, and assets. To select a local Hugo binary, set `HUGO=/path/to/hugo`.

When auditing CLI behavior or configuration examples against the `v1.4.0` source tag or the source commit named by a release note, point `BARN_HOME` at a temporary directory for `validate` and `plan` so you do not touch an active local lab.

GitHub Actions installs the standard Hugo binary from the `latest` channel. For Cloudflare Pages, `wrangler.toml` specifies `HUGO_VERSION=0.171.0` and `GO_VERSION=1.27.4` for both production and preview. OINK and the site stylesheet (`assets/css/project.css`) use plain CSS.

The site overrides OINK’s `content/render.html` and `print/page-content.html` to preserve literal image selectors such as `u24@20261017.0.1` in article and print HTML. Both call `content/literal-code.html`, which wraps code elements in Cloudflare’s `email_off` comments. Keep `minify.tdewolff.html.keepComments` enabled, compare both partials with the pinned theme on upgrade, and check a public example after deployment. [Cloudflare email obfuscation](https://developers.cloudflare.com/waf/tools/scrape-shield/email-address-obfuscation/#prevent-cloudflare-from-obfuscating-email)

## Content policy

Store each English page beside its Simplified Chinese counterpart as `page.md` and `page.zh.md`. Follow [STYLE_GUIDE.md](STYLE_GUIDE.md) for writing style, terminology, and OINK component usage. Place blog articles under `content/blog/article/`, design notes under `content/blog/design/`, and release notes under `content/release/`.

Lead with the user's task in `docs/start/`, keep exhaustive flag and schema tables in `docs/reference/`, explain architectural trade-offs in `docs/about/` and `blog/design/`, and preserve dated test evidence and release history in `docs/about/history` and `release/`.
