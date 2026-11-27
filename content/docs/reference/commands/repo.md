---
title: Repository Commands
description: Scan, build, and verify a self-hosted static image repository from repo.yaml and qcow2 files.
weight: 50
date: 2026-11-11
lastmod: 2026-11-27
---

You need these commands only if you host your own Linux image repository, such as an internal mirror or a directory of custom images that other hosts use through `--repo`. A repository holds a hand-edited `repo.yaml`, a flat `images/` directory of `qcow2` files, and the `catalog.json` that Barn clients read. [Build a static repository](../../../start/images/#build-a-static-repository) walks through the workflow; [Static repository format](../../images/#static-repository-format) defines the files.

```bash
barn repo scan /srv/barn     # check which qcow2 files repo.yaml references
barn repo build /srv/barn    # write catalog.json
barn repo verify /srv/barn   # confirm catalog.json matches repo.yaml and the images
```

All three have been available since 1.1.0. Each takes one repository root and has no options beyond the [global options](/docs/reference/commands/#global-options).

## `barn repo scan` {#barn-repo-scan}

```text
barn repo scan <root> [flags]
```

Report the state of every `qcow2` file without changing anything or needing `qemu-img`:

| State | Meaning |
|---|---|
| `tracked` | Referenced by `repo.yaml` and present |
| `missing` | Referenced by `repo.yaml` but absent from `images/` |
| `untracked` | Present in `images/` but not referenced by `repo.yaml` |
| `unsafe` | Not a safe regular `qcow2` file |

`--json` returns `root` and the four arrays. The scan exits `0` whenever it completes, even with findings, so a script must check `missing` and `unsafe` itself:

```bash
barn --json repo scan /srv/barn | jq -e '(.missing + .unsafe) | length == 0'
```

## `barn repo build` {#barn-repo-build}

```text
barn repo build <root> [flags]
```

Validate `repo.yaml`, inspect each declared artifact with `qemu-img`, and atomically write `catalog.json` with the final digests and sizes. `repo.yaml` and the images are only read. A `missing` or `unsafe` artifact fails the build; `untracked` files are left out.

Increment `revision` whenever the catalog contents change, or the build stops with `bump revision first`. Keep artifact filenames immutable, and upload new images before the catalog that names them. `build` does not sign: a local directory or HTTPS repository may serve the catalog unsigned ([trust rules](../../images/#trust-and-verification)), and the official repositories are signed separately with the contributor signing tools.

```bash
barn repo build /srv/barn
barn --json repo build /srv/barn
```

## `barn repo verify` {#barn-repo-verify}

```text
barn repo verify <root> [flags]
```

Rebuild the catalog in memory from `repo.yaml` and the actual image bytes, and require a byte-for-byte match with the existing `catalog.json`. Requires `qemu-img`. Run it before publishing or after copying a repository. It checks consistency only; clients check signatures when they activate the catalog.

```bash
barn repo verify /srv/barn
barn --json repo verify /srv/barn
```

## Implementation {#implementation}

[command_repo.go](https://github.com/pgsty/barn/blob/v1.3.0/cmd/barn/command_repo.go) · [repo.go](https://github.com/pgsty/barn/blob/v1.3.0/internal/image/repo.go)
