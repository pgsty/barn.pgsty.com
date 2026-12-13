---
title: Debian 12 and 13 image acceptance
linkTitle: 2026-12-13 image acceptance
description: Rebuilding four Debian cloud disks and checking both boots on KVM and HVF for the Barn 1.7 candidate.
date: 2026-12-13
weight: 58
categories: [Design]
tags: [images, Debian, Ubuntu]
icon: fa-solid fa-compact-disc
---

On December 13, 2026, we activated revision `2026121303` on the private repository and revision `2026121302` on both public mirrors. Barn 1.7.0 embeds the exact bytes fetched from those mirrors. Both public mirrors now publish the ML-DSA-87 signature in `catalog.json.sig`. The Barn 1.4 Minisign keys are retired.

## Upstream check {#upstream}

The [Debian 12](https://cloud.debian.org/images/cloud/bookworm/20261209-2687/) and [Debian 13](https://cloud.debian.org/images/cloud/trixie/20261209-2687/) `generic` images advanced to `20261209-2687`. The released Ubuntu images for [22.04](https://cloud-images.ubuntu.com/releases/jammy/), [24.04](https://cloud-images.ubuntu.com/releases/noble/) and [26.04](https://cloud-images.ubuntu.com/releases/resolute/) remained at 20261109, 20261017 and 20261129 respectively. Rocky 8, 9 and 10 and CentOS 7 matched the existing stable inputs.

## Offline builds {#inputs}

Each Debian input matched the upstream SHA-512 list and the SHA-256 recorded for the recipe. Two independent builds per target used the same inputs, tool and package locks, and normalization checks. These checks establish repeatable inputs and guest settings. Each final qcow2 has its own digest. The Debian profiles install `xfsprogs` 6.1.0-1 on Debian 12 and 6.13.0-2+deb13u1 on Debian 13.

| Reference | Architecture | Kernel | Bytes | SHA-256 |
|---|---|---|---:|---|
| `d12@20261209.2687.1` | amd64 | `6.1.0-58-amd64` | 765198336 | `5e95e698598aec4cbba6b3791711a72b50d61b78a5438172141296bbcb45ab7f` |
| `d12@20261209.2687.1` | arm64 | `6.1.0-58-arm64` | 701956096 | `162ae2fa40afa9d1232eb588f058fb3a65553b4c3ef4e59afeda8f9fe447a86e` |
| `d13@20261209.2687.1` | amd64 | `6.12.121+deb13-amd64` | 608698368 | `2a2fdb123eb31a44047a16fcecfeb210ed598dc4381ba75f3dbadce25da4d5b7` |
| `d13@20261209.2687.1` | arm64 | `6.12.121+deb13-arm64` | 544800768 | `d3a9e2069ba0910185b0a5e1156d344989cdcee339d14b05d8f8deb4eb165a2a` |
{.wide .expand}

## Acceptance {#acceptance}

All four targets booted twice with UEFI and Barn NoCloud, using KVM for amd64 and Apple Silicon HVF for arm64. Checks covered `dba` UID 88, `admin` GID 88, SSH over both interfaces, key-only login, the default UTF-8 locale, `en_US.UTF-8`, root expansion, the guest clock agent and an XFS data disk. The second boot read the markers on both disks with a new boot ID and stable machine identity.

The private repository retained all prior artifacts. Its 26 images and two network components passed SHA-256 checks. The HTTP read-back checked all 17 stable sizes and hashed the four new downloads. A fresh Barn home activated the signed catalog. A Linux arm64 host using QEMU 8.2 and nested KVM then pulled Debian 13.8 and completed an offline disk rollback.

We compared both public mirrors against signed revision `2026120902`. Each served the expected 17 stable images, totaling 14,793,768,960 bytes per mirror. After a transfer stopped early, we fetched the remaining files in byte ranges and hashed the ordered bytes of each complete file. All paths, sizes and SHA-256 digests matched the embedded catalog. Revision `2026121302` retains all 39 previous images and adds only the four Debian disks above.

After publishing `2026121302`, we downloaded all 17 stable images again from each mirror. Each served 14,772,142,080 bytes. Every size and SHA-256 digest matched the signed catalog. Both mirrors returned HTTP 404 for `catalog.json.minisig`. Barn 1.5.0, 1.6.0 and 1.7.0 each verified `catalog.json.sig` and activated the catalog from both mirrors using fresh data directories.

## Implementation {#implementation}

[official-v1.json](https://github.com/pgsty/barn/blob/5a10047/packaging/image-pipeline/official-v1.json) · [build-official.py](https://github.com/pgsty/barn/blob/5a10047/packaging/image-pipeline/build-official.py) · [pipeline.py](https://github.com/pgsty/barn/blob/5a10047/packaging/image-pipeline/pipeline.py) · [tests/image-pipeline-native-test.sh](https://github.com/pgsty/barn/blob/main/tests/image-pipeline-native-test.sh)
