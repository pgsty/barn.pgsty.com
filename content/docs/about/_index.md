---
title: Project
linkTitle: Project
description: Supported platforms, design decisions, contribution, and release engineering for Barn.
weight: 30
icon: fa-solid fa-circle-info
no_list: true
cascade:
  type: docs
---

Barn (**Bootstrap And Run Nodes**) is an Apache-2.0 virtual machine manager for local database labs, Linux development, and macOS testing. The current stable release is **1.3.0**, published on **2026-11-22**, with binaries for macOS and Linux on arm64 and amd64. See [downloads and installation](../start/installation/#release-downloads).

- [Platforms and Limits](status/) — Host requirements, guest compatibility matrix, and storage rules in Barn 1.3.0
- [Design](design/) — Architecture of the single-inventory Linux lab and independent `barn mac` VMs
- [Security and Trust](security/) — Host privileges, SSH credentials, shared folders, and image verification boundaries
- [Contributing](engineering/) — Source layout, local build and test gates, packaging snapshots, and catalog maintenance
- [Mac Release](mac-release/) — Native payload pairing, Developer ID signing, notarization, and installation acceptance
- [Barn 1.3.0 Release](/blog/release/1.3.0/) — Guest time synchronization, shorthand image aliases, catalog `2026112101`, macOS 27.2.1 base, and upgrade steps
- [Catalog 2026112101 Refresh](/blog/design/image-refresh-20261121/) — Refreshed Debian, Rocky, and Ubuntu images, Rocky 10 kernel modules, and dual-mirror verification
- [Validation History](history/) — Dated release verification records and native hypervisor test matrices
{.cards}

Follow the [release notes](/blog/release/) for version updates and the [design essays](/blog/design/) for architectural trade-offs. Bug reports and pull requests are welcome on [GitHub](https://github.com/pgsty/barn); please report security vulnerabilities privately through the [security policy](https://github.com/pgsty/barn/blob/main/SECURITY.md).
