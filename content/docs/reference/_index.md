---
title: Reference
linkTitle: Reference
description: Exact syntax, options, defaults, output formats, and file layouts for every part of Barn.
weight: 20
lastmod: 2026-11-27
icon: fa-solid fa-book-open
no_list: true
cascade:
  type: docs
---

Look things up here once you know what you want to do. The [Guides](../start/) explain how to do it.

- [Command Reference](commands/) — Every Linux and macOS command with its options, defaults, examples, and the version that added it.
- [Linux Configuration](configuration/) — The inventory format, every `vm_*` variable and default, data disks, shares, and drift rules.
- [CLI Contracts](cli/) — Output modes, the JSON envelope, lifecycle results, and exit codes shared by all commands.
- [Mac Runtime Reference](mac/) — The `barn mac` machine model, networks, JSON schemas, failure reasons, and files on disk.
- [Linux Images](images/) — The image catalog, aliases, signature checks, local imports, and cache pruning.
- [Image Pipeline](image-pipeline/) — Contributor tooling for validating and normalizing new `qcow2` images.
{.cards}

Barn's public interface is the `barn` command; Go packages under `internal/` may change between releases. `barn COMMAND --help` shows the options of the build you have installed.
