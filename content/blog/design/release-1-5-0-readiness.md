---
title: "Barn 1.5.0 release acceptance"
linkTitle: "1.5.0 acceptance"
description: "Linux guest and upgrade tests, the documentation change log, signed packages and public installation checks."
date: 2026-12-03
weight: 59
categories: [Design]
tags: [Release, Testing]
icon: fa-solid fa-clipboard-check
---

On December 3, 2026, the local acceptance run used source commit `258b7e5` plus the pending catalog, image-recipe and dependency changes. The CLI used for the Linux lifecycle test reported `1.5.0-rc.1`. The published GitHub release and tag were still `v1.4.0`. [Candidate changes](../../../release/1.5.0/)

## Software, catalogs and guests {#checks}

| Check | Result |
|---|---|
| Source | The pinned Go 1.27.4 toolchain passed `make check`, including race tests, four-target builds, installer and image-pipeline tests. `govulncheck` reported no findings. The image and catalog-check packages also passed with the Go test cache disabled. |
| Global and China repositories | `make catalog-check` verified ML-DSA-87 and the 1.4.0 Minisign sidecar, matched the embedded bytes and checked the sizes of all 17 stable artifacts on each mirror. The candidate and installed 1.4.0 each activated revision `2026120302` on both mirrors using fresh data directories. |
| Local lab repository | A directory containing only `images/lab-1-arm64.qcow2` passed scan, build and verify. A second build preserved the catalog bytes. The CLI read the local catalog before an explicit refresh, then updated just that repository and pulled its image. |
| New Linux deployment | On Apple Silicon HVF, `barn init` selected Debian 13. The candidate booted Debian 13.8 arm64 and reached SSH as UID 88. Both locales returned UTF-8. The XFS marker and machine ID survived stop/start, the boot ID changed, and purge removed the test node. The guest also executed the CLI extracted from the Linux arm64 snapshot DEB. |
| Upgrade from 1.4.0 | The published CLI created an Ubuntu 24.04 guest from an inventory with no `vm_image`. The candidate reopened the running guest with its existing QEMU PID, backing image, machine ID and XFS marker. Both `validate` and `plan` selected `u24` for a new peer in the same lab. |
| Packaging | `make release-snapshot` verified four platform archives, Linux amd64/arm64 DEBs and RPMs, the embedded helper digests, SPDX files and the ad-hoc native payload. GoReleaser derived the internal snapshot name `1.4.1-next` from the preceding tag. A clean, isolated rehearsal commit also passed snapshot assembly and all 19 draft manifest digests. |
| Native macOS | `make mac-native-test` passed the bridge, image, runtime and menu component checks. The live test stopped at network preflight because host routes covered all three RFC 1918 ranges. The release owner excluded further macOS guest boot and SSH testing from this acceptance run. |

The catalog SHA-256 was `43c01556d2f7939bb1c4e80e864057561aad42ce5430a381395fc08bc2c1f8c4`, with default `d13:stable/native`. The earlier December 3 image run recorded full SHA-256 reads on both mirrors and native Debian amd64/KVM and arm64/HVF boot tests. [Image acceptance](../image-refresh-20261203/)

Changes since source tag `v1.4.0` include the Linux lifecycle and host-preparation refactor, shared process and SSH handling, image-store locking, dependency updates and architecture checks. The native runner changed its socket reader and Homebrew CLI lookup. The Go Mac manager changed its runner transport and SSH material handling. The candidate’s source tests cover these paths. For the reviewed build inputs, SHA-256 of `git diff --binary HEAD -- cmd internal go.mod go.sum packaging tests` at `258b7e5` was `799888967670938d31c2d0d02ea61be2c49625c7bfed6b589142e497ed715e0e`.

## Documentation changes {#documentation}

The site builds the published 1.4 articles, release history, landing data and assets from site commit `9b230406a930a7d2e33f89021e92653a900ab8bb`. English and Chinese retain their original addresses. The separately built 1.5 manual is under `/v1.5/docs/` and `/v1.5/zh/docs/`. The shared manual sources match the earlier local editorial baseline `82cd797`, including the bilingual corrections in `c246d3e`. The 1.5 build overrides 24 English/Chinese page pairs under `versions/manuals/1.5/docs/`. Other guides use their existing source. The release notes and this record are published with the 1.5 manual.

| Changed behavior or release item | Documentation updated |
|---|---|
| Debian 13 default, saved defaults for existing deployments | Manual and guide indexes, quick start, templates, lifecycle commands, configuration, platforms, design, automation and agent examples |
| Revision 2026120302 and Debian image preparation | Image selection, reference table, pipeline and storage guides, plus the dated Debian image acceptance record |
| Filename-based repositories, automatic revisions and signatures | Repository and image commands, image guides, key instructions, security and maintainer references |
| Installation and release checks | Release notes in both languages, installation and upgrade instructions, release manifest and native package handbook, version picker, homepage and agent skill |
| Linux network diagnostics and native runner | Network status and doctor reference, desktop-stop fix in the release notes, native component test scope in this record |
| Two-edition site build | `bin/build_versions.py`, Hugo content mounts and `versions/menu.yml` build both sites. The Makefile and Pages CI run the version-aware checks in `bin/check_internal_links.py`. The site README and contributor instructions record the preview and deployment commands. |
| Home pages and terminal recording | The two site home URLs redirect to 1.5. Its quick start shows the Debian 13 plan. The 1.1.0 installation recording retains its version on the release page, with the recording scripts under `bin/first-run-cast/`. |
| Source release material | Dated changelog, README status and upgrade link, tagged source-build example and English GitHub release note |

The historical multi-version handoff for 0.1–1.4 remains a separate collection. This build uses its `v<major>.<minor>` URL convention. [Command reference](../../../docs/reference/commands/) · [Release and signature procedure](../../../docs/reference/repository-signing/#maintainer-sign)

## Manual and preview acceptance {#manual-checks}

- All 74 published guide source files matched the Git objects at `9b23040`. Their 74 rendered Markdown pages matched a separate build of that revision byte for byte. The 1.4 quick start still uses Ubuntu 24.04. The 1.5 quick start uses Debian 13. The candidate release note, signing guide and acceptance record appear only in 1.5.
- Recursive CLI help returned the same 73 nodes for 1.4.0 and the candidate. Each language documents 63 operational commands plus help, all 181 command-local option entries and their short forms. The audit checked the command and option spelling in 736 shell example lines. The candidate ran `validate` and `plan` on 14 complete inventory examples, 8 fragments with a sample node and the 4 named templates. Four repository examples passed scan, build and verify.
- The pinned OINK 1.8.0 build produced 699 HTML pages. Interactive-page links, assets, fragments, candidate Markdown links and all four search indexes passed `make check`. Each language indexed 80 stable entries and 87 candidate entries. The edit and history actions for all 76 candidate guide pages point to their actual source paths. A checkout without the stable Git object also built successfully using the pinned public commit. An injected link from a candidate article to the stable manual failed the check and preserved both previous previews.
- Headless Chromium at widths of 1440 and 390 pixels switched between releases in both languages, opened the translation of the same signing-guide page and followed an offline search result within the selected edition. On mobile the version selector is in the footer.

## Formal publication {#publication}

GitHub published `v1.5.0` as its latest stable release on December 3, 2026 at 23:24:16 (UTC+8). The annotated tag points to `a137e84deafab5c3885907b7c9f1deb00d6c1e0b`. Source and packaging CI passed on that commit. The release was built locally from the tag with the pinned toolchain. Apple accepted notarization submission `7fc13229-27e3-44b0-99f1-cb6accc98228`. The installed app’s stapled ticket validated, and Gatekeeper returned `Notarized Developer ID`. [Source CI](https://github.com/pgsty/barn/actions/runs/47136535637) · [Packaging CI](https://github.com/pgsty/barn/actions/runs/47136535778) · [Tag workflow](https://github.com/pgsty/barn/actions/runs/47137801500)

All 21 draft attachments matched the local release by size and SHA-256. After publication, anonymous downloads of the same 21 files matched byte for byte. The ML-DSA-87 signature verified, as did all 19 entries in `checksums.txt`. Its SHA-256 is `33ca8b40df8259da8e6ce435e0a93d31d51008d308c693a1b943b9552b34beff`. The release includes four archives, four DEB/RPM packages and an SPDX document for each. [GitHub Release 467941880](https://github.com/pgsty/barn/releases/tag/v1.5.0) · [Signed checksum manifest](https://github.com/pgsty/barn/releases/download/v1.5.0/checksums.txt)

On Apple Silicon, the public latest installer passed a fresh install, an upgrade from the published 1.4.0 and a repeat install. All three reported the tagged commit. The repeat install kept the same active release directory. The installed CLI activated catalog `2026120302` from each official mirror in a separate empty data directory. The four URLs and digests in the published Homebrew formula matched the public archives. In a separate Homebrew installation with QEMU 11.1.3, `brew upgrade pgsty/infra/barn` upgraded 1.4.0 to the tagged 1.5.0. `brew test` verified the CLI, its paired helper and the Developer ID app. The installed app also passed `stapler validate`. [Homebrew formula commit](https://github.com/pgsty/homebrew-infra/commit/4842723046c6a1dfb7977d1612398a33562573ad)

On Linux arm64, APT installed the public DEB with its dependencies in a Debian 13 container, and DNF installed the public RPM with its dependencies in a Rocky Linux 9 container. Both CLIs reported the tagged commit. An unprivileged Debian user also installed and ran the same release with the public installer.

The 74 archived guide Markdown files and both 1.4.0 release notes downloaded from the production domain matched their pre-deployment bytes. All 76 published 1.5 guides and six bilingual release and acceptance pages matched the validated site build. The two home pages redirect to 1.5. On desktop and mobile Chromium, the language and edition selectors and offline search opened the expected pages in both languages. The root `robots.txt` advertises both editions’ sitemaps. [Versioned site sources](https://github.com/pgsty/barn.pgsty.com/commit/d4cf681781fcb6095a9900dd99d1a37ab175b25a) · [Documentation CI](https://github.com/pgsty/barn.pgsty.com/actions/runs/47138918634)
