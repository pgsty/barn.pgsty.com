---
title: Barn documentation
linkTitle: Docs
description: What Barn is, the problem it solves, how it works, and where to start.
weight: 10
lastmod: 2026-12-02
icon: fa-solid fa-book
cascade:
  type: docs
---

Barn (**Bootstrap And Run Nodes**) runs local virtual machines for development and testing. It does two jobs with one CLI:

- **Linux labs on macOS or Linux.** Describe your machines — names, fixed IP addresses, OS image, CPU, memory, disks — in one Ansible inventory. `barn up` boots them with QEMU and reads each guest’s readiness marker over SSH.
- **macOS VMs on Apple Silicon.** `barn mac up` creates a disposable macOS machine with an admin account, SSH, a desktop window, shared folders, and clipboard sharing.

The current release is **1.4.0** ([what's new](../release/1.4.0/)). Barn is open source under Apache-2.0 and built by the [Pigsty](https://github.com/pgsty/pigsty) team; it does not depend on Pigsty.

## Why Barn {#why}

Software that runs on several machines has to be tested on several machines. A PostgreSQL cluster with Patroni, an etcd quorum, a load balancer with a floating VIP, or an Ansible playbook all expect each node to have its own kernel, disks, and an IP address that its peers can reach across reboots. Containers share the host kernel. Forwarding a port gives the host access to one guest service. A private subnet also lets guests connect directly to one another at fixed addresses.

Barn gives each node a real VM on a private `/24`, at the address your inventory names. Because that inventory is ordinary Ansible YAML, the file that builds the lab is the same file your playbooks run against — Pigsty uses it unchanged. When you are done, `barn destroy` removes the VMs and keeps any persistent data disks. A later `barn up` rebuilds the VMs from the same file.

What you get in practice:

- **Hardware acceleration.** Same-architecture Linux guests normally use HVF on macOS and KVM on Linux. Cross-architecture guests and Rocky Linux 8 arm64 on Apple Silicon use QEMU emulation. [Runtime policy](reference/images/#runtime-policy)
- **Verified images.** Ubuntu, Debian, and Rocky Linux images come from a signed catalog. Barn checks the signature and each file's digest before a VM boots from it.
- **No surprise deletions.** `barn plan` shows what `barn up` will do. Removing a node from the file does not delete its VM, and changing an image does not silently rebuild a disk; removing or replacing a VM takes an explicit `destroy`, `purge` or `recreate`.
- **Scriptable.** Lifecycle and inspection commands accept `--json`, write progress to stderr, and return documented exit codes, so CI jobs and AI agents can drive it without parsing text.

## How a Linux lab works {#how-it-works}

```mermaid
flowchart LR
  inv["barn.yml<br/>Ansible inventory"] -->|barn plan / barn up| barn["barn"]
  barn --> meta["meta<br/>10.10.10.10"]
  barn --> n1["node-1<br/>10.10.10.11"]
  barn --> n2["node-2<br/>10.10.10.12"]
  meta --- lan(("lab subnet<br/>10.10.10.0/24"))
  n1 --- lan
  n2 --- lan
  host["your host"] --- lan
```

- **Desired state is the inventory.** `barn plan` compares `barn.yml` with what is running; `barn up` creates missing nodes and starts stopped ones. Changes that would replace a disk wait for an explicit `barn recreate`.
- **Each node has two network interfaces.** The management interface uses QEMU's built-in NAT for internet access and a loopback SSH port, so no firewall rules are needed. The lab interface carries the fixed address on a host bridge (`socket_vmnet` on macOS, `barn0` on Linux), so nodes and your host reach each other directly. VMs run as your user. Host package installation, network configuration and publishing names to `/etc/hosts` can require `sudo`.
- **Disks are cheap copies.** Each root disk is a thin copy-on-write overlay on a shared, read-only base image, and the default inventory adds a separate data disk at `/data`. A new node costs almost no space until it writes data.
- **State lives in `~/.barn`.** Each user has one lab, stored under `BARN_HOME` (default `~/.barn`), so `barn status` and `barn ssh` work from any directory.

macOS VMs are managed separately: they use Apple's Virtualization framework, each VM gets its own NAT subnet, and their state lives under `$BARN_HOME/mac` (default `~/.barn/mac`). The [design page](about/design/) explains the reasoning behind each of these choices.

## Start here {#start-here}

- [Install Barn](start/installation/) — Homebrew on macOS, an installer script or DEB/RPM on Linux.
- [Linux quick start](start/tutorial/) — Boot one Ubuntu VM, log in, and grow it into a four-node lab.
- [macOS VMs](start/macos/) — Create a macOS machine on Apple Silicon and open its desktop.
- [Use with Pigsty](start/automation/#pair-the-lab-with-pigsty) — Boot the VMs a Pigsty inventory describes, then deploy PostgreSQL onto them.
- [Command reference](reference/commands/) — Every command, option, default, and example.
- [Troubleshooting](start/troubleshooting/) — Fix host setup, networking, SSH, and image problems.
{#common-tasks .cards}

## Browse by section {#browse-by-section}
