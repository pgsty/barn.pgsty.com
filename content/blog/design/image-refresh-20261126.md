---
title: "Debian 13.8 image acceptance"
linkTitle: "2026-11-26 Debian 13.8"
description: "Build inputs, final image digests, and native boot results for both d13 architectures."
date: 2026-11-26T22:00:00+08:00
weight: 60
categories: [Design]
tags: [images, Debian]
icon: fa-solid fa-compact-disc
---

On November 26, 2026, Barn built and tested `d13@20261123.2671.1` on both guest architectures for 1.4.0. Candidate catalog `2026112601` passed `barn repo build` and `barn repo verify`. Its Minisign signature verifies with the new active public key `B848292042883667`. Both official stores returned the SHA-256 digests listed below for the versioned images. At the time of testing, both public catalogs still served revision `2026112101` for Barn 1.3.0.

## Builds and digests {#build}

Both builds use the Debian 13.8 `generic` cloud image, build `20261123-2671`. Each source file was checked against Debian's SHA-512 list and pinned by SHA-256. The Barn `d13` recipe installs `xfsprogs 6.13.0-2+deb13u1` and its locked dependencies offline, assigns UID and GID 88 to `dba:admin`, disables password and root SSH login, and removes source credentials and instance identity. It sets the default locale to `C.UTF-8` and generates `en_US.UTF-8`. [Debian upstream build](https://cloud.debian.org/images/cloud/trixie/20261123-2671/) · [Barn image pipeline](/docs/reference/image-pipeline/)

| Architecture | Final qcow2 bytes | Final SHA-256 |
|---|---:|---|
| amd64 | 543883264 | `27f92ad31cb6119fb75c31a794697d06b784055179860043432b4884e6b420e4` |
| arm64 | 587923456 | `fcc690489358b0a59472365488458c9df78a322c46b41d6a65afec85fe999d0c` |
{.wide .expand}

Two independent builds per architecture produced matching source, package lock, recipe, and guest normalization marker. The resulting qcow2 digests differed. The table identifies the images used in the native boot tests.

## Native boot tests {#acceptance}

The amd64 image booted with UEFI on Linux KVM, and the arm64 image booted with UEFI on Apple Silicon HVF. Both used Barn-generated NoCloud data and reported Debian `13.8` with the architecture-specific `6.12.118+deb13` kernel. SSH worked through each of the management and private interfaces. Cloud-init completed without errors or warnings. Guest checks covered the account IDs, effective SSH settings, both locales, and root filesystem growth from the 3 GiB image to an 8 GiB virtual disk.

The tests wrote markers to the root and XFS data disks, powered off each guest, and booted it again with the same disks. Both markers survived. The boot ID changed while the machine ID, SSH host key, and XFS UUID stayed the same. [Barn guest initialization code](https://github.com/pgsty/barn/blob/v1.3.0/internal/cloudinit/render.go)

## Updating the cache with Barn 1.4.0 {#image-update}

The packaged `1.4.0-dev.1` CLI verified the signed candidate catalog in a fresh `BARN_HOME`. With no image selectors it activated the catalog only. Running `barn image update d13i` then fetched amd64 on an Apple Silicon host. After caching the preceding arm64 release, `--dry-run --prune` identified the arm64 update and left every file untouched. Applying the update retained the preceding cataloged image. Both resulting files matched the digests above, and a second run reused both files. [Image update command](/docs/reference/commands/image/#barn-image-update)
