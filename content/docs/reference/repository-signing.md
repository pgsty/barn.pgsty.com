---
title: Self-hosted repositories and official signatures
description: Build a repository from local qcow2 images and verify official Barn releases.
weight: 32
lastmod: 2026-12-03
icon: fa-solid fa-key
---

Share a lab repository by distributing its images and catalog. The unreleased `main` branch supports filename-based builds and ML-DSA-87 verification. Stable Barn 1.4.0 uses `repo.yaml` for builds and Minisign for official catalogs.

## Create and use a lab repository {#user-repository}

Place your images under `repo/images/`, for example `lab-pg-1-arm64.qcow2`. Run these commands on a host with `qemu-img`:

```bash
barn repo build ./repo
barn up --repo ./repo -I lab-pg
```

The first command writes `catalog.json`. Barn takes the image name, version and architecture from each filename and defaults to UEFI. An existing `repo.yaml` still selects the repository contents. A local repository can be unsigned and use your original image files.

To share it, serve `catalog.json` and `images/` over HTTPS. Set the address on the client and activate the catalog. Run the same `barn update` when the repository changes.

```bash
export BARN_REPO=https://images.example.org/lab
barn update
barn up -I lab-pg
```

`barn update --repo ./repo` refreshes only that directory. Explicitly selected local and custom HTTPS repositories can be unsigned. Plain HTTP retains the 1.x signature requirement. Both clients check image SHA-256 digests and byte counts from a schema 3 catalog.

## Official images and packages {#bootstrap}

Use `barn up` or `barn update` with the official repository as usual. New clients verify `catalog.json.sig` with their built-in key. The maintainer publishes a separate `catalog.json.minisig` over the same catalog for 1.4.0 clients.

Initial script installations rely on HTTPS. For independent verification, get the public key through a trusted channel and use OpenSSL 3.5 or later to check the release manifest. Then check the installer and platform archive against that manifest. Use your existing installation channel for upgrades.

```bash
openssl pkeyutl -verify -rawin -pubin -inkey /trusted/official-key.pem \
  -pkeyopt context-string:barn/release/v1 -in checksums.txt -sigfile checksums.txt.sig
shasum -a 256 -c checksums.txt --ignore-missing
```

On December 3, 2026, both official mirrors still served only the Minisign sidecar. A build of `main` uses its embedded catalog until the release owner installs the official public key and both mirrors publish the matching catalog with both signatures. The release gate checks this with `make catalog-check`. The implementation and tests are in `internal/image/keys.go`, `internal/image/manifest_baseline_test.go` and `tools/catalogcheck/`.
