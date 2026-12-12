---
title: "Debian 13 and Ubuntu 26.04 image acceptance"
linkTitle: "2026-12-09 image acceptance"
description: "Upstream inputs, candidate digests and native KVM and HVF boot results for four rebuilt images."
date: 2026-12-09
weight: 57
categories: [Design]
tags: [images, Debian, Ubuntu]
icon: fa-solid fa-compact-disc
---

Barn rebuilt the amd64 and arm64 candidates for Debian 13 and Ubuntu 26.04 from the upstream release images. The four artifacts below passed local acceptance on December 9, 2026, in candidate catalog `2026120901`. The public stable catalog at the time of testing was `2026120302`.

## Build inputs {#inputs}

- **Debian 13** used the `generic` qcow2 from build `20261208-2686`. Each source disk matched Debian's SHA-512. The `d13` profile installed the locked `xfsprogs 6.13.0-2+deb13u1` package and its dependencies offline and generated `en_US.UTF-8`. [Debian checksums](https://cloud.debian.org/images/cloud/trixie/20261208-2686/SHA512SUMS)
- **Ubuntu 26.04** used the released server cloud image from `20261129`. Each source disk matched Canonical's signed SHA-256 list. The `base` profile retained the upstream `xfsprogs 6.18.0-3` and locales. [Ubuntu checksums](https://cloud-images.ubuntu.com/releases/resolute/release-20261129/SHA256SUMS)

Each target was built twice from its original disk. The source, tools, recipe, package inputs and guest normalization marker matched across runs. The final qcow2 digests differed. The table identifies the first build, which underwent native acceptance.

| Candidate | Architecture | Guest kernel | qcow2 bytes | SHA-256 |
|---|---|---|---:|---|
| `d13@20261208.2686.1` | amd64 | `6.12.121+deb13-amd64` | 606208000 | `fac45a0613f0fde288880373ba3b3464249f44e276b0170fb9add9796dca9814` |
| `d13@20261208.2686.1` | arm64 | `6.12.121+deb13-arm64` | 532938752 | `4aedce5f4298e73bc3dfc98e5a7e3b6aebf43c919cbbef16c39ec5c1d64c199a` |
| `u26@20261129.0.1` | amd64 | `7.0.0-44-generic` | 850132992 | `be0bcae415ccb3e79415afee9e4589a789d65dccfd14a31f92fe634531bbaf00` |
| `u26@20261129.0.1` | arm64 | `7.0.0-44-generic` | 932970496 | `480d00757d92edfe777264ce4d016850f2b549b555c6b9e9d82ccccea0bcd92a` |
{.wide .expand}

## Native and repository checks {#acceptance}

Both amd64 guests booted under Linux KVM and both arm64 guests under Apple Silicon HVF, using UEFI and Barn-generated NoCloud data. On both boots, each guest completed cloud-init, reported ready with zero warnings, accepted key-based SSH over both NICs as `dba:admin` (UID/GID 88), and passed the effective SSH policy checks. The root filesystem expanded on an 8 GiB disk. Both locales reported UTF-8, with `C.UTF-8` as the default.

Each guest mounted a new XFS disk at `/data`, wrote a marker there and on the root disk, and powered off. The second boot read back both markers. The boot ID changed while the machine ID, SSH host key and XFS UUID stayed the same. The local repository passed `barn repo build` and `barn repo verify`. A client with a fresh `BARN_HOME` pulled all four candidates and verified their digests, sizes and qcow2 metadata. [Image pipeline](../../../docs/reference/image-pipeline/)

## Local repository and m0 {#staging}

The local repository and m0 activated signed catalog `2026120902` on December 9. It retains all 35 previous artifacts and adds the four accepted images. On these two repositories, `d13:stable` selects `20261208.2686.1` and `u26:stable` selects `20261129.0.1`.

The m0 HTTP endpoint served the same catalog bytes (SHA-256 `187d67d9512c1088fe23c656ed693105be5b18d8c40645047ed577f0eda42627`). Both the ML-DSA-87 signature and the Barn 1.4 Minisign signature verified. A fresh Barn client activated the catalog. All 17 stable artifacts had the cataloged length, and full HTTP downloads of the four new images matched their recorded digests. Both public mirrors continued to serve `2026120302`.
