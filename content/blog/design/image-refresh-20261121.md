---
title: "November 2026 Image Refresh"
linkTitle: "2026-11-21 image refresh"
description: "Upstream comparison, offline normalization, native acceptance, and signed catalog promotion for twelve refreshed Barn images."
date: 2026-11-21T22:00:00+08:00
weight: 61
categories: [Design]
tags: [Images, Supply Chain, Releases]
icon: fa-solid fa-compact-disc
---

This record follows the 2026-11-21 refresh of Barn's Linux image repository. Published catalog `2026112101` updates six families on both `amd64` and `arm64`; all twelve artifacts passed native acceptance. The embedded catalog on `main` is synchronized. Barn 1.2.0 still embeds `2026110502`; run `barn update` to activate the new catalog.

## Upstream comparison {#upstream-comparison}

The comparison uses the same cloud image class and architecture as the existing catalog. The upstream directories and checksum files were checked on 2026-11-21; source downloads were verified before customization.

| Family | Previous `stable` | New `stable` | Upstream result |
|---|---|---|---|
| `d12` | `20261026.2643.1` | `20261117.2665.1` | Debian 12 generic cloud build `20261117-2665` |
| `d13` | `20261103.2651.1` | `20261116.2664.1` | Debian 13 generic cloud build `20261116-2664` |
| `el9` | `9.8.20260525.2` | `9.9.20261112.1` | Rocky Linux 9.9 GenericCloud Base `20261112.0` |
| `el10` | `10.2.20260525.0` | `10.3.20261112.1` | Rocky Linux 10.3 GenericCloud Base `20261112.0` |
| `u22` | `20261020.0.1` | `20261109.0.1` | Ubuntu 22.04 released cloud build `20261109` |
| `u26` | `20261016.0.1` | `20261108.0.1` | Ubuntu 26.04 released cloud build `20261108` |
| `u24` | `20261017.0.1` | unchanged | Current released build and both upstream SHA-256 values unchanged |
| `el8` | `8.10.20240528.3` | unchanged | Current GenericCloud Base build and both upstream SHA-256 values unchanged |
| `el7` | `7.9.20221112.0` | unchanged | Latest dated CentOS 7 GenericCloud archive remains `2211` |
{.wide .expand}

Sources: [Debian 12](https://cloud.debian.org/images/cloud/bookworm/20261117-2665/), [Debian 13](https://cloud.debian.org/images/cloud/trixie/20261116-2664/), [Rocky 9](https://dl.rockylinux.org/pub/rocky/9/images/), [Rocky 10](https://dl.rockylinux.org/pub/rocky/10/images/), [Ubuntu 22.04](https://cloud-images.ubuntu.com/releases/jammy/release-20261109/), [Ubuntu 24.04](https://cloud-images.ubuntu.com/releases/noble/release/), [Ubuntu 26.04](https://cloud-images.ubuntu.com/releases/resolute/release-20261108/), [Rocky 8](https://dl.rockylinux.org/pub/rocky/8/images/), and [CentOS 7](https://cloud.centos.org/centos/7/images/).

## Normalization and EL10 repair {#normalization}

Every changed image follows the existing [offline image pipeline](/docs/reference/image-pipeline/): normalize `dba:admin` to UID/GID 88, disable password and root SSH login, clear source credentials and instance identity, verify the resulting qcow2 structure, and calculate the final artifact digest. Debian retains the locked XFS package closure and both locale checks. Ubuntu uses the base profile, retaining upstream XFS tools and checking both locales during native acceptance.

Rocky 10.3 installs signed, digest-locked `kernel-modules` and `kernel-modules-extra` for its installed `kernel-core`, `6.12.0-264.16.1.el10_3`, on both architectures. The recipe verifies the RPM release and architecture and the `xt_addrtype`, `nft_compat`, `iptable_nat`, `iptable_filter`, `br_netfilter`, and `overlay` modules. Docker acceptance uses its default firewall configuration and exercises bridge networking, DNS, outbound connectivity, container name resolution, and a published port.

The [official input matrix](https://github.com/pgsty/barn/blob/main/packaging/image-pipeline/official-v1.json) advances Debian 12/13 and Rocky 9/10 together, including the new kernel package locks. This also resolves the older Debian 12 recipe drift described in [image update evidence](/blog/design/image-update-evidence/#recipe-drift).

## Acceptance and publication {#acceptance}

All twelve artifacts passed independent repeated builds with matching inputs and normalization markers, native Linux KVM acceptance for `amd64`, and Apple HVF acceptance for `arm64`. Guest checks cover first boot, disk-preserving restart, SSH, account IDs, two NICs, root expansion, cloud-init completion, and XFS data writes. Debian and Ubuntu also check `C.UTF-8` and `en_US.UTF-8`; Rocky 10 additionally exercises Docker. Repeated normalized outputs may differ at the filesystem byte level; each published artifact has its own final SHA-256.

Promotion preserves the 17 previously cataloged artifacts and adds 12 new immutable filenames: 29 artifacts in total, with 17 selected by the nine `stable` channels. The default remains `u24:stable`. The signed catalog marks `el8` and `u22` deprecated, matching the existing policy on `main`; `el7` remains deprecated. Existing pinned image identities remain available.

The repository passed `barn repo build` and `barn repo verify`, and the production key signed the new catalog on the repository host. All twelve new images were uploaded to R2 and COS and passed upload digest checks before the catalog and signature were published. `make catalog-check` verified signatures, activated the same catalog from both official endpoints, and checked availability and sizes for all 17 stable artifacts; both endpoints match the embedded catalog byte for byte. Fresh `BARN_HOME` runs of `barn update` also upgraded successfully from each endpoint. Source `make check` and `make release-snapshot` passed, including four-platform archives, Linux RPM/DEB packages, SPDX documents, and checksums. The companion site passed `make check`.

Evidence is recorded in the [catalog](https://github.com/pgsty/barn/blob/main/internal/image/default-catalog.json), [repository source](https://github.com/pgsty/barn/blob/main/packaging/image-repository/repo.yaml), [exact artifact tests](https://github.com/pgsty/barn/blob/main/internal/image/manifest_test.go), and [pipeline boundary tests](https://github.com/pgsty/barn/blob/main/tests/image-pipeline-test.sh). Raw build and guest logs remain outside Git.

The published catalog SHA-256 is `3179d231cd78bb071f051e0535d293e88326e0b4ef7d9fd15c0271dc3213a16d`, signed by key ID `4686B39A40F9B562`.
