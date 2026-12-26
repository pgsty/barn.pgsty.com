---
title: Platforms and Limits
linkTitle: Platforms and Limits
description: Which hosts Barn runs on, which guests it supports, and the limits worth knowing before you plan a lab.
weight: 10
lastmod: 2026-12-26
icon: fa-solid fa-laptop-code
---

Use Barn to run local development and test environments. Check host and guest support, storage requirements and the limits of each virtualization backend before creating your lab.

## Version covered {#documentation-baseline}

The tables describe **Barn 1.8.0**. Run `barn version` to check your installation. The Linux image catalog can change independently through `barn update`. See the [CLI option history](../../reference/commands/#versions).

## Hosts {#hosts}

| Host | Linux guests | macOS guests |
|---|---|---|
| macOS on Apple Silicon | Yes — QEMU 8.2.1+ with HVF | Yes — macOS 27 or later on the host, `Barn.app` |
| macOS on Intel | Yes — QEMU 8.2.1+ with HVF | No |
| Linux on `amd64` or `arm64` | Yes — QEMU 6.2+ with KVM, NetworkManager or systemd-networkd | No |
| Windows | No native release; run Barn on a Linux host instead ([options](/blog/design/windows-host-boundary/)) | No |
{.platform-table .wide .expand}

Release binaries cover all four macOS and Linux targets. Day-to-day testing on real hypervisors runs on Apple Silicon Macs and `amd64` Linux. `barn doctor` checks a host's readiness, and `barn setup --dry-run` shows what Barn would install.

## Linux guests {#linux-guests}

The built-in image catalog offers nine distribution families, each built for both CPU architectures unless noted. New labs in 1.8.0 default to Debian 13. Select it explicitly with `barn init -I d13` when you want the image recorded in a generated inventory.

| Family | Name | Architectures | Notes |
|---|---|---|---|
| Debian 13 | `d13` | `amd64`, `arm64` | Default in 1.8.0 |
| Debian 12 | `d12` | `amd64`, `arm64` | |
| Ubuntu 26.04 LTS | `u26` | `amd64`, `arm64` | |
| Ubuntu 24.04 LTS | `u24` | `amd64`, `arm64` | |
| Ubuntu 22.04 LTS | `u22` | `amd64`, `arm64` | Deprecated |
| Rocky Linux 10 | `el10` | `amd64`, `arm64` | |
| Rocky Linux 9 | `el9` | `amd64`, `arm64` | |
| Rocky Linux 8 | `el8` | `amd64`, `arm64` | Deprecated; on Apple Silicon the `arm64` image runs under emulation, because its 64 KiB page kernel cannot run on HVF |
| CentOS 7 | `el7` | `amd64` | Deprecated, end of life; native `amd64` Linux hosts only |
{.wide .expand}

Deprecated images still run, for compatibility testing, but support for them is being phased out. Exact versions, aliases, and how the catalog is updated are in [Linux Images](../../reference/images/).

Limits:

- **One lab per `BARN_HOME`.** Each home manages one Linux deployment. A user can register multiple homes. Nodes in one deployment share a private `/24`, so its size is limited by that subnet and the host memory.
- **One guest architecture per lab.** A guest of the other architecture runs under QEMU's TCG emulation. It works for compatibility testing but is much slower, so do not use it for performance numbers.
- **Host shares need 9p.** `vm_shares` mounts host directories over Virtio-9p, which needs 9p support in both QEMU and the guest kernel. Where that is missing, copy files over SSH instead ([Storage and Access](../../start/storage/)).
- **Disk snapshots.** [`barn snapshot`](../../reference/commands/snapshot/) captures running or stopped guests. Restore requires a stop. Suspend, memory snapshots and atomic multi-VM capture are unavailable.

## macOS guests {#macos-guests}

`barn mac` needs an Apple Silicon Mac running macOS 27 or later, a logged-in desktop session, and `Barn.app` from the same release as the CLI. It does not use QEMU or the Linux lab's host network, and it does not need `sudo`. Guests run macOS 27. On a fresh installation, Barn 1.8.0 selects macOS 27.2.1 (`26B131`) by default. You can choose a compatible local IPSW or select a newer base with `barn mac image update`.

Limits:

- **Two running VMs per Mac.** Apple's framework allows at most two macOS VMs running at once, across all apps on the Mac, including a base image being installed. You can keep any number stopped.
- **Disk space.** The first VM needs about 65 GiB free for Apple's restore image and the base installation. [Details](../../start/macos/#requirements)
- **Framework features.** USB passthrough, VM snapshots, and suspend/resume are not available. macOS may restrict Apple Account sign-in inside a virtual machine.

Mac VMs are separate from the Linux lab: `barn status`, `barn destroy`, and `barn purge` never touch them. Use `barn mac ls` and `barn mac doctor` instead. [macOS VMs guide](../../start/macos/)

## Your data {#data-and-lifecycle}

`recreate` replaces the root disk and `destroy` deletes it. Only data disks marked `persistent: true` survive both operations. Managed snapshots block both commands on the nodes they cover. Keep a separate copy of anything you cannot regenerate. [What survives each operation](../../start/storage/#what-survives-each-operation)
