---
title: Barn 1.7.0 acceptance and Linux lab recovery
linkTitle: Barn 1.7 acceptance
description: Real upgrade, interrupted snapshot, delayed boot and host clock checks on three QEMU hosts.
date: 2026-12-13
weight: 59
categories: [Design]
tags: [Linux, QEMU, snapshots, time]
icon: fa-solid fa-clipboard-check
---

Can you restore one VM after an experiment and leave its peer running? We tested that workflow on **13 December 2026** with the Barn 1.7 release candidate. The tests also covered a failed save, a CLI killed during disk replacement and a guest that started too slowly for the first clock check.

## Test systems {#systems}

| Host | QEMU | What ran |
|---|---|---|
| Apple Silicon macOS with HVF | 11.1.4 | Two Debian 13 guests, including live save and launchd checks |
| Linux amd64 with KVM | 10.2.1 | Two Debian 13 guests, including live save and startup without a user systemd bus |
| Ubuntu 24.04 arm64 with nested KVM | 8.2.2 | The arm64 deb, a rebuilt Debian 13 guest, offline snapshots and a real systemd user timer |
{.wide .expand}

We created the two-node labs with 1.6.0. After upgrading the CLI, `barn up` kept the VM IDs, processes, pinned images and existing data. The next cold boot added the VirtIO clock port. A comparison of public help on both platforms found no removed command, option, shorthand or flag type. The preview adds node names to `time auto enable` and `time auto disable`.

## Disk recovery {#recovery}

We saved a running VM, changed its root and persistent data disks, and reverted it in place. The other VM kept its process and later writes. Restoring retained the current CPU and memory allocation. A changed plan or missing consent for the persistent disk prevented a restore. We also saved both VMs together while one was stopped.

Interrupting a live save left no published partial snapshot. The next write detached unfinished backup jobs and could save again. During restore we killed only the CLI at three points.

| Last durable step | Next startup |
|---|---|
| Staging a replacement | Kept the active files |
| Moved one of four originals | Recovered the original set, including both disks |
| Wrote the commit marker | Kept the complete restored set |
{.wide .expand}

On QEMU 10.2.1 a backup notification sometimes arrived before the QMP greeting. The client now handles those events without replaying the command. The fix passed 60 consecutive interrupted-save and recapture pairs. A deliberately truncated saved disk also failed `snapshot verify --all`. The intact snapshot remained usable, and quarantining the damaged one kept its files.

The 8.2.2 build lacked the live backup error policy Barn requires. `barn doctor` warned about it. An online save was refused without stopping the VM. Offline save, verification and restore succeeded on the [rebuilt Debian image](../image-refresh-20261213/).

## Clock checks {#clock}

With guest NTP off, we moved the clocks seven days forward and back. The real host schedulers corrected enabled guests over VirtIO and respected node exclusions. With global checks disabled, guest time stayed offset. After re-enabling checks, we compared the system time and the whole-second RTC against the host.

Pausing the agent held the clock exchange open while `up` and `exec` returned. The SSH fallback completed afterwards. Resuming the same agent restored VirtIO. For a separate test we delayed both guest services by 16 seconds and removed the user scheduler from the test environment. `start --no-wait` returned in under a second. A background retry verified the clocks about 31 seconds after launch. Disabling checks between retries left the restore check pending until re-enabled.

The wake test simulated eight hours of suspended host time in the isolated test history. We did not put a physical laptop to sleep.

## Build and evidence {#evidence}

The candidate passed `make check`, `make mac-native-test` and `make catalog-check`. In an isolated Ubuntu 24.04 arm64 container, all 45 packages with tests passed `go test -race ./...`. We also ran `go vet ./...` there.

We verified the checksums of all 19 trial assets. GoReleaser derived the trial version `1.6.1-next` from the last release. On macOS and Linux arm64, we ran the packaged `install.sh` twice with local copies of the archives and checksum list. Each run left one installed copy, with the CLI and hosts helper byte-identical to the archive. On Apple Silicon the native runner started and the app passed ad hoc signature verification. We checked the Intel Mac archive and binary architecture without running it on Intel hardware.

The trial builds above preceded release signing. The checks below cover the final release.

[Snapshot transaction tests](https://github.com/pgsty/barn/blob/382e86e/internal/snapshot/transaction_test.go) · [QMP regression](https://github.com/pgsty/barn/blob/447e29a/internal/qmp/qmp_test.go) · [Clock retry tests](https://github.com/pgsty/barn/blob/382e86e/internal/linuxvm/time_channel_test.go) · [Disk usage tests](https://github.com/pgsty/barn/blob/382e86e/internal/linuxvm/usage_test.go)

## Final release {#final-release}

[Version 1.7.0](https://github.com/pgsty/barn/releases/tag/v1.7.0) points to [`4b2773b`](https://github.com/pgsty/barn/commit/4b2773bc87bbea5b0f7be5ef3505db29e2e14a6e). [Source CI](https://github.com/pgsty/barn/actions/runs/49044468250) passed on Linux, Apple Silicon and Intel Mac. The [packaging check](https://github.com/pgsty/barn/actions/runs/49044468343) passed on the same commit. We built the release locally, signed the Apple Silicon components with Developer ID and verified Apple's notarization ticket. The CLI and hosts helper in the Linux tar, DEB and RPM packages matched byte for byte within each architecture.

On an Apple Silicon Mac, the packaged app passed all 15 automated checks with macOS 27.2.1 guests. They covered two concurrent guests, isolated disks and networks, a writable host share, shutdown, resource changes, recreation and deletion. A separate upgrade from 1.6.0 preserved the instance ID, machine ID, client public key, pinned SSH host key and a file written inside the guest. We saw the Finder desktop and closed the window. The VM kept the same process ID and answered over SSH. Clipboard sharing was disabled for the desktop check.

The two public mirrors serve the [same signed image catalog](../image-refresh-20261213/#acceptance). The release checksum manifest has its own ML-DSA-87 signature. We verified it against the files downloaded from the GitHub draft before publishing.

After publication we downloaded all 21 files anonymously. Their names, sizes and SHA-256 digests matched the local release. We also verified the manifest signature again. On Apple Silicon, the public `install.sh` selected 1.7.0 without a version override. The installed CLI activated the signed catalog from each official mirror with a fresh data directory. In a separate Homebrew prefix, we upgraded from 1.6.0 and ran `brew test pgsty/infra/barn`. The [tap formula](https://github.com/pgsty/homebrew-infra/commit/cc693348eac3513f58ee54c86dd4060b9a786961) matched the published `barn.rb`. The installed binaries and app matched the notarized payload.

In isolated Linux containers, we extracted the public amd64 and arm64 DEB, RPM and tar packages. We checked the CLI version, commit, command help and `barn time auto status`, and ran the hosts helper with `--help`. These checks exercised the packaged executables. We did not install the system dependencies in those containers.
