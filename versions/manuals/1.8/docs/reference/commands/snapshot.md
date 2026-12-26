---
title: Linux snapshots and disk usage
linkTitle: Snapshots and storage
description: Save a running VM, verify a disk snapshot, roll back the original nodes and check host disk usage.
weight: 25
date: 2026-12-13
lastmod: 2026-12-26
---

Take a snapshot before trying a change in a Linux guest. You can save while the guest runs. To roll back, stop the saved nodes, restore their disks in place and start the same VMs again.

## Roll back one guest {#roll-back}

```bash
barn snapshot save baseline meta
barn snapshot verify baseline
barn stop meta
barn snapshot restore baseline --dry-run
barn snapshot restore baseline
barn start meta
```

`baseline` is a name you choose. Names are unique within the current `BARN_HOME`. Use 1–63 lowercase ASCII letters, digits and hyphens, with a letter or digit at each end. The example rolls back `meta` alone. Saving without a node list captures the entire applied deployment. A restore always uses the saved group. A full-deployment snapshot also depends on the original membership.

**Keep the original VMs, keys and cached base images.** A snapshot belongs to this Barn home. `purge` deletes all managed snapshots in the home. `nuke` does so across the user's discovered deployments. Never use either command to prepare for a restore.

## Commands {#commands}

| Command | Local options | Effect |
|---|---|---|
| `barn snapshot save NAME [node...]` | `-d` / `--dry-run` | Capture disk state. Keep running VMs online and stopped VMs stopped. |
| `barn snapshot list` | None | List saved groups. An unreadable record can yield a partial list and a nonzero status. |
| `barn snapshot show NAME` | None | Inspect identities, images, files, excluded shares and current restore blockers. |
| `barn snapshot verify NAME` | Use `--all` instead of a name to check all snapshots | Check compatibility, SHA-256 digests, disk structure and base images without stopping guests. Any failed check returns a nonzero status. |
| `barn snapshot restore NAME` | `-d` / `--dry-run`, `-y` / `--yes`, `--expect-plan HASH`, `--restore-persistent` | Replace the original nodes' disk sets and leave the nodes stopped. |
| `barn snapshot delete NAME` | `-d` / `--dry-run`, `-y` / `--yes`, `--expect-plan HASH` | Delete this saved snapshot and keep the current guest disks. |
| `barn snapshot quarantine ID` | `-d` / `--dry-run`, `-y` / `--yes`, `--expect-plan HASH` | Move a damaged record to `BARN_HOME/snapshot-quarantine/ID` and keep its files. |
| `barn df` | `--details` | Show storage by category. Add details for individual files sorted by allocated bytes. |
{.wide .expand}

All switches default to off. Use `-d` or `--dry-run` separately from `-y` or `--yes`. A dry run reports scope and performs checks without capturing or replacing disks. For restore, delete and quarantine, an interactive prompt confirms the preview. Noninteractively pass `--yes`. `--expect-plan` defaults to unset and rejects changes to the reviewed plan.

## What a snapshot contains {#scope}

Barn saves the root overlay, all attached data disks including persistent disks, the cloud-init seed and UEFI variables when present. The base image is referenced. Guest memory, processes and files on host shares stay outside the snapshot. Changes to CPU count and RAM survive restore. Operations that would invalidate a saved disk mapping or replace a protected VM require you to delete the relevant snapshots first.

Live capture needs guest SSH and QEMU backup support. Run `barn doctor` to check the host. Stop the affected nodes first if online capture is unavailable. A live snapshot is crash-consistent per VM. Pause application writers and coordinate checkpoints across nodes when you need a cluster-wide recovery point.

## Scripted restore {#script}

This example assumes a snapshot of `meta` with no persistent disks. Inspect `persistent_disks` and the file list in the preview. If any persistent disks are attached, unattended restore also requires `--restore-persistent`. Only pass that flag after approving the rollback of those disks.

```bash
set -eu
barn stop meta
plan=$(barn --json snapshot restore baseline --dry-run)
hash=$(printf '%s\n' "$plan" | jq -er '.plan_hash | select(length > 0)')
barn snapshot restore baseline --yes --expect-plan "$hash"
barn start meta
barn time sync meta
```

A failed plan check requires a new preview. Startup checks clocks in the background. The final [time sync](../time/#commands) waits for the current clock before continuing.

## Damaged snapshots {#damage}

Run `barn --json snapshot verify --all` and inspect each entry in `checks` even on a nonzero exit. A healthy snapshot can still be inspected and restored if a different record is damaged. For a damaged file set, take its UUID from `checks[].id`, then run `barn snapshot quarantine ID --dry-run` before moving it. A missing base image or an incompatible guest needs separate attention. Barn refuses quarantine of intact snapshots and unrecognized layouts. Quarantined files survive `purge` and `nuke` and no longer protect nodes or cached images.

## Read disk usage {#barn-df}

`barn df` is read-only and works while guests run. It covers the current home, excluding `mac/` and symlinks. `VIRTUAL` sums qcow2 capacity. `FILE SIZE` includes sparse regions. `ALLOCATED` counts filesystem blocks once per inode. Clones can share storage, so deleting one can free less than its allocated count. Use `barn --json df --details` for byte counts and inspection warnings.

## Implementation {#implementation}

[command_snapshot.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/cmd/barn/command_snapshot.go) · [snapshot_plan.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/snapshot_plan.go) · [snapshot_verify_test.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/snapshot_verify_test.go) · [transaction_test.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/snapshot/transaction_test.go) · [usage_test.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/usage_test.go)
