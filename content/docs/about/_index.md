---
title: Project
linkTitle: Project
description: Supported platforms, design decisions, security model, contributing, and release records.
weight: 30
lastmod: 2026-12-02
icon: fa-solid fa-circle-info
no_list: true
cascade:
  type: docs
---

Barn is open source under the Apache-2.0 license and developed on [GitHub](https://github.com/pgsty/barn). Bug reports and pull requests are welcome; please report security vulnerabilities privately through the [security policy](https://github.com/pgsty/barn/blob/main/SECURITY.md).

## Understand Barn {#understand}

- [Platforms and Limits](status/) — Supported hosts and guests, and the limits to plan around.
- [Design](design/) — Why one inventory, explicit destruction, two NICs, and identity checks.
- [Security and Trust](security/) — What runs as root, what happens to your SSH config, and how images are verified.
{.cards}

## Contribute {#contribute}

- [Contributing](engineering/) — Repository map, build and test gates, docs, and catalog maintenance.
- [Mac Release](mac-release/) — Maintainer runbook for signing, notarizing, and publishing `Barn.app`.
{.cards}

## Records {#records}

Version changes are in the [release notes](/release/), and longer design discussions in [design essays](/blog/design/). Dated verification records are kept here for maintainers: [Validation History](history/), [1.1.0 Local Acceptance](local-acceptance-1.1.0/), and [0.9.3 Changes](0.9.3-changes/).
