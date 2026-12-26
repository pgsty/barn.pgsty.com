---
title: Debian and Ubuntu image acceptance on amd64 and arm64
linkTitle: 2026-12-26 image acceptance
description: Release and boot tests for Debian 12 and 13 and Ubuntu 22.04, 24.04 and 26.04 on amd64 and arm64, with tested kernels, disk hashes and signed catalog revisions.
date: 2026-12-26
weight: 56
categories: [Design]
tags: [images, Debian, Ubuntu]
icon: fa-solid fa-compact-disc
---

The amd64 and arm64 images for `d12`, `d13`, `u22`, `u24` and `u26` moved to `stable` on December 26, 2026. Debian 13 remains the default. Ubuntu 22.04 (`u22`) retains its `deprecated` status. The other four releases are `supported`.

## Upstream images and offline builds {#inputs}

We verified both architectures of each Debian `generic` disk against Debian’s SHA-512 list and pinned their SHA-256 digests in the build matrix. For Ubuntu, we verified Canonical’s signature on each SHA-256 list before checking the release images.

| Tested system | Upstream checksums | Barn reference | `xfsprogs` |
|---|---|---|---|
| Debian 12.15 | [20261217-2695](https://cloud.debian.org/images/cloud/bookworm/20261217-2695/SHA512SUMS) | `d12@20261217.2695.1` | `6.1.0-1` |
| Debian 13.8 | [20261217-2695](https://cloud.debian.org/images/cloud/trixie/20261217-2695/SHA512SUMS) | `d13@20261217.2695.1` | `6.13.0-2+deb13u1` |
| Ubuntu 22.04.5 LTS | [20261213](https://cloud-images.ubuntu.com/releases/jammy/release-20261213/SHA256SUMS) | `u22@20261213.0.1` | `5.13.0-1ubuntu2.2` |
| Ubuntu 24.04.5 LTS | [20261213](https://cloud-images.ubuntu.com/releases/noble/release-20261213/SHA256SUMS) | `u24@20261213.0.1` | `6.6.0-1ubuntu2.1` |
| Ubuntu 26.04.1 LTS | [20261212](https://cloud-images.ubuntu.com/releases/resolute/release-20261212/SHA256SUMS) | `u26@20261212.0.1` | `6.18.0-3` |

The Debian profiles installed the locked XFS packages and their dependencies offline. Ubuntu used the `base` profile and retained the preinstalled XFS tools. For each target, we completed two independent builds from the original disk with networking disabled during customization. The source digests, recipes, tools, package inputs and guest normalization markers matched within each pair. The two qcow2 files had different digests in every pair. For each of the 20 builds, we checked the upstream image, package inputs and output digest against the SPDX inventory and SLSA provenance.

All arm64 builds booted the temporary libguestfs kernel directly under nested KVM to reduce startup time. After `virt-cat` timed out on three arm64 targets (`d12`, `d13`, `u24`), we retried them in an isolated build directory with the readback timeout increased from 300 to 1,200 seconds. The adjusted `recipe-v1.json` has SHA-256 `e9b5401d4625ddc77c2758b56bc6497095d15589107dc58406913b0b21f7b23c`. The normalization script and readback checks stayed the same. The candidate disks themselves used UEFI in all boot tests.

## Tested disks {#artifacts}

We used the first successful build of each pair for the boot tests, the candidate repository and the release. The table identifies those exact files.

| Image | Architecture | Guest kernel | Bytes | SHA-256 |
|---|---|---|---:|---|
| `d12` | amd64 | `6.1.0-59-amd64` | 761462784 | `bf23911f32b44ef616601428925c3600119eadf690404503a8755246e139e463` |
| `d12` | arm64 | `6.1.0-59-arm64` | 714342400 | `0e10cdca5a777c9c66eecec37b77fbd9594232e1c24bf034fb4172bfeb83d706` |
| `d13` | amd64 | `6.12.122+deb13-amd64` | 540999680 | `f50fccd89ec6f398739834f25d6ba68bbc24269e1a84f86ea6d5ea13fb4a870f` |
| `d13` | arm64 | `6.12.122+deb13-arm64` | 609157120 | `a781c7568129c35df73048a9c8fb6e75e14042e3c313ee8860cab101e5a1e89f` |
| `u22` | amd64 | `5.15.0-208-generic` | 707854336 | `94679e9ce68d2b68648130b078d84f0c4f48d9f5beb03525e4798ba79c1ef603` |
| `u22` | arm64 | `5.15.0-208-generic` | 680656896 | `c281ad083c24c3cebb1334b9c2f4873fcb2d1ba38abb0c2822540aaa3266973a` |
| `u24` | amd64 | `6.8.0-155-generic` | 612499456 | `d0d4d55011d718a5f0d116ad35471abb6a136be0f05bea40dea66ef555a1d25c` |
| `u24` | arm64 | `6.8.0-155-generic` | 609288192 | `41c613320c5cbcf561086f8a0c1ed710d9c3e6ee9de00ab5db733d76eb612796` |
| `u26` | amd64 | `7.0.0-48-generic` | 850919424 | `1fa44f0de55e50953c477e79c54c997cfbcc632a61ceb48503fad3f0f665c042` |
| `u26` | arm64 | `7.0.0-48-generic` | 933822464 | `09dbe51f87a02e89cba7fd41f7c5650986bb67fc66b6f5ca62a5bf7182d2b314` |
{.wide .expand}

## First boot and restart {#acceptance}

All five amd64 guests used Linux KVM. The five arm64 guests used Apple Silicon HVF. Each booted twice with UEFI and a Barn NoCloud seed. Cloud-init completed successfully on all 20 boots, and Barn reported zero readiness warnings.

- Both network interfaces accepted SSH keys for `dba` (UID 88) in group `admin` (GID 88). The effective SSH configuration disabled root login, passwords and keyboard-interactive authentication.
- The default locale was `C.UTF-8`. Both `C.UTF-8` and `en_US.UTF-8` reported UTF-8. Barn’s VirtIO clock agent answered a measurement request on each boot.
- The root filesystem expanded on an 8 GiB disk. We wrote markers to the root filesystem and to a separate 1 GiB XFS disk mounted at `/data`, powered off, then booted with the same disks. Both markers survived. Each boot ID changed while the machine ID, SSH host key and XFS UUID stayed the same.

The first arm64 `u22` test stopped when one SSH probe exceeded eight seconds. We updated the test harness to retry SSH probes within the original 400-second readiness window and ran the entire test again with fresh disks. The 20 successful boots above include the completed rerun and exclude the interrupted attempt.

## Repository verification {#repository}

The unsigned local catalog `2026122601` used the `candidate` channel and `testing` status. The repository passed `barn repo build` and `barn repo verify`. With a fresh `BARN_HOME`, the CLI activated the catalog and pulled all ten files (7,021,002,752 bytes). We matched the cached files to the tested disks by SHA-256, byte count and qcow2 virtual size.

The candidate catalog SHA-256 was `5c41c81a10d76849cd46b22dfcd7110cc32980da703caa7c6c7a3ec177882768`.

## Signing and publication {#publication}

Before publishing the catalog, we downloaded all ten new images from the [global mirror](https://repo.pigsty.io/barn/catalog.json) and the [China mirror](https://repo.pigsty.cc/barn/catalog.json) and checked their sizes and SHA-256 digests. The public and LAN repositories retain different sets of older images. We built and verified separate catalogs and signed both with the ML-DSA-87 key `583F7D5BAA0D16C5`.

| Catalog | Revision | Total images | Catalog SHA-256 |
|---|---|---:|---|
| Public | `2026122602` | 53 | `774845b295c26b5dc5e651eebb00cef7d7475a0d3dbdf7f635298075a30b5dad` |
| LAN | `2026122603` | 36 | `7125cebc116b3864d45680ef46511619658cd20be9dd84ff94a060b275e28550` |
{.wide .expand}

After publication, we used Barn to pull all 17 `stable` images from each public mirror (14,725,873,664 bytes per mirror). Every file matched its signed size, SHA-256 and virtual size. We also streamed all 17 images over HTTP from both the public origin and the LAN repository and verified each digest.

Clients built from the `v1.5.0`, `v1.6.0` and `v1.7.0` tags verified and activated both public mirrors’ catalogs in fresh `BARN_HOME` directories. Barn 1.7.0 still embeds `2026121302`. Running `barn update` selected `d13@20261217.2695.1` as the default. Exact version and architecture lookups returned the original SHA-256 for all 43 previous public images and all 26 previous LAN images.

We copied the verified public catalog bytes into the Barn source tree and updated the embedded revision, date and `repo.yaml`. The integration test with 17 local disks, `make catalog-check`, `make check` and `make release-snapshot` all passed. This image release did not change the released CLI version.

## Implementation and tests {#implementation}

We ran `make check`, `make release-snapshot` and `make catalog-check` on an isolated copy of Barn `569ecf1` with the updated Debian inputs and matrix tests. All three passed. Both architectures also passed the native offline image test with an Ubuntu 24.04 source disk.

[build-official.py](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/packaging/image-pipeline/build-official.py) · [pipeline.py](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/packaging/image-pipeline/pipeline.py) · [normalize-guest.sh](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/packaging/image-pipeline/normalize-guest.sh) · [cloudinit.Render](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/internal/cloudinit/render.go) · [RunVirtIO](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/internal/timesync/virtio.go) · [image-pipeline-native-test.sh](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/tests/image-pipeline-native-test.sh)
