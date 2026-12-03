---
title: Guides
linkTitle: Guides
description: Install Barn, boot your first Linux or macOS VM, then run, change, and script your lab.
weight: 10
lastmod: 2026-12-03
icon: fa-solid fa-rocket
no_list: true
cascade:
  type: docs
---

Task-by-task guides, roughly in the order you will need them. Linux labs and macOS VMs can run side by side on the same Apple Silicon Mac; each is managed on its own.

## Get started {#get-started}

- [Install Barn](installation/) — Homebrew, installer script, or DEB/RPM; host requirements and upgrades.
- [Linux Quick Start](tutorial/) — Boot a Debian 13 VM, log in, and grow it into a four-node fixed-IP lab.
- [macOS VMs](macos/) — Create a macOS machine on Apple Silicon with a desktop, SSH, shared folders, and clipboard.
{.cards}

## Run a Linux lab {#day-to-day-linux-operations}

- [Daily Operations](operations/) — Check status, stop and start nodes, and apply inventory changes safely.
- [Storage and Access](storage/) — Add data disks that survive rebuilds, copy files, and reach guest services.
- [Images](images/) — Choose Ubuntu, Debian, or Rocky Linux, use the China mirror, or bring your own `qcow2`.
- [Automation](automation/) — Drive Barn from scripts, CI, or AI agents, and pair it with Pigsty.
- [Use Barn with an AI agent](agent/) — Give a coding agent the Barn skill and specify the lab you need.
{.cards}

## Fix, build, and remove {#diagnostics-source-builds-and-cleanup}

- [Troubleshooting](troubleshooting/) — Symptoms, checks, and fixes for setup, networking, SSH, and images.
- [Build from Source](source-build/) — Build the CLI and `Barn.app` yourself to try unreleased changes.
- [Uninstall](uninstall/) — Remove VMs, cached images, the host network, and Barn itself.
{.cards}
