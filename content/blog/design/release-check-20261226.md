---
title: Barn 1.8.0 release verification
linkTitle: 2026-12-26 release verification
description: Verification record for Barn 1.8.0, including lifecycle safety, official images, packaging and documentation.
date: 2026-12-26
weight: 52
categories: [Design]
tags: [Release, Validation, CLI]
icon: fa-solid fa-clipboard-check
---

This release verification record covers Barn 1.8.0 from source commit `637bec0`. It records the source, image, lifecycle, packaging and documentation evidence for the release.

## Completed source and packaging checks {#source}

Barn 1.8.0 passed `make check`, `make mac-native-test`, `make release-snapshot`, the pinned toolchain audit, cross-compilation for Darwin amd64 and arm64 plus Linux amd64 and arm64, image-pipeline tests, installer tests, license checks and `govulncheck`. A follow-up source test after the boot-file preflight change passed `go test ./internal/linuxvm ./cmd/barn`.

The preflight change validates the qcow2 header, backing path and virtual capacity of the cached base image and attached data disks before a running VM is stopped for `restart`, `reload` or offline `resize`. Regression tests cover empty, invalid, truncated, externally backed and wrong-capacity base images. The VM stays running when any of these checks fails. The release-preparation commit passed the full source check after this change.

## Official catalog {#catalog}

`make catalog-check` passed against both official repositories. They served signed catalog revision `2026122602` with SHA-256 `774845b295c26b5dc5e651eebb00cef7d7475a0d3dbdf7f635298075a30b5dad` and key ID `583F7D5BAA0D16C5`. The embedded and remote catalog bytes matched. The default image is `d13@20261217.2695.1`, and all 17 stable artifacts passed the reachability and size checks. A fresh `BARN_HOME` activated the remote catalog and completed `barn update`.

The detailed image build and boot record is [Debian and Ubuntu image acceptance on amd64 and arm64](../image-refresh-20261226/).

## Lifecycle acceptance {#lifecycle}

An isolated Apple Silicon HVF lab covered an upgrade from 1.7.0, in-place alias edits, a moved `BARN_HOME`, clock policy migration, Linux arm64 guests and release packaging. Alias changes preserved VM processes, boot IDs, SSH ports, disk paths, persistent data and snapshots. A moved home remained usable through its old-path link. The new preflight rejected damaged cached base images before a restart stopped the healthy VM.

Intel Mac execution was omitted according to the repository policy. The Darwin amd64 target was cross-built and included in archive and checksum verification.

## Documentation and CI {#documentation}

The site publishes the Barn 1.8.0 manual at `/v1.8/`, with `/v1.7/` retained as an archive. The Hugo workflow is pinned to `0.171.0`, matching Cloudflare Pages and the local successful build. The full site check built five editions, 1,890 HTML pages, internal links, assets, version isolation and ten search indexes.

## Release artifacts {#artifacts}

The formal release contains the four platform archives, Linux DEB/RPM packages, SBOMs, the installer, `release.json`, `checksums.txt` and its detached ML-DSA-87 signature. The Darwin arm64 archive carries the signed and notarized `Barn.app`. The release workflow and local release path verify the complete inventory, CLI/helper pairing, package contents, checksums and native payload before publication.
