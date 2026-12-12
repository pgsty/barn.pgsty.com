---
title: "Save a running Linux lab and restore it offline"
linkTitle: "Linux snapshot proposal"
description: "Named disk snapshots for Pigsty rehearsals, with live and offline capture, multi-disk consistency, persistent disk rollback, and failure handling."
date: 2026-12-12
lastmod: 2026-12-12
weight: 79
categories: [Design]
tags: [QEMU, CLI, Pigsty, Storage]
icon: fa-solid fa-camera
---

After deploying Pigsty, run `barn snapshot save baseline` while the lab is running. Each upgrade rehearsal, failure drill, or point-in-time recovery tutorial can then start from the same baseline, saving the time it takes to rebuild the cluster. **Save keeps each node in its current power state. Stop the affected nodes before overwriting their disks on restore.**

**Design proposal dated December 12, 2026.** Barn 1.6.0 and the local development revision reviewed here (`d26ebe4`) both lack a `barn snapshot` command. The examples illustrate the proposed interface. The experiments used isolated QEMU processes and temporary disks. See [the Vagrant replacement gaps](../vagrant-replacement-gaps/#snapshots) for the use case.

## Rehearse an upgrade {#workflow}

The first version would support QEMU Linux guests on macOS and Linux hosts. For a crash-consistent recovery point, save during normal writes. Each target must have booted at least once and have an SSH host key on record with Barn.

For a repeatable application baseline, check cluster health, coordinate a pause in writes, let transactions finish, flush data, and wait for replicas to catch up. Progress output should indicate when all running nodes have established capture points and application writes can resume. The save succeeds only after background copying and verification finish.

```bash {title="Save a running lab (proposed)"}
barn status
barn snapshot save baseline --dry-run
barn snapshot save baseline
barn snapshot list
```

Wait for `save` to succeed before starting the experiment. QEMU copies the disks of running nodes while Barn clones files directly for stopped nodes. Live capture can increase I/O latency and briefly block operations. When safe live capture is unavailable, Barn should list the affected nodes before starting and leave them unchanged. The operator can choose to run `barn stop` and retry the same save command.

Stop the target VMs before rollback. A running kernel and database still hold newer data in memory. Swapping in older disks would leave those caches out of sync with storage. Preview the restore scope once the VMs stop. To keep the result of the upgrade, save it separately as `after-upgrade`.

```bash {title="Inspect the restore scope (proposed)"}
barn stop
barn snapshot show baseline
barn snapshot restore baseline --dry-run
barn snapshot save after-upgrade
```

> [!WARNING]
> Restoring discards changes since the snapshot to the selected root disks, data disks, and UEFI variables, **including changes to attached persistent data disks**. Host shares, external databases, and object stores keep their current contents. Check that the restored guests can safely reconnect to those services.

```bash {title="Confirm the restore and start the lab separately (proposed)"}
barn snapshot restore baseline
barn status
barn start
```

A restore leaves the selected nodes stopped and keeps `baseline` available for reuse. After startup, check mount points, database timelines, cluster membership, and service health. Run `barn up` if the guests need configuration changes. Host disk failure can destroy the lab and its local snapshots together. Keep independent backups of important data.

## What a running VM can save {#consistency}

Capturing a running VM, preserving memory, and coordinating disk writes are three separate decisions. Common platforms offer different guarantees.

| Product | Capturing a running machine |
| --- | --- |
| [VirtualBox](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/working-with-vms.html) | Pauses the VM during capture and resumes it afterwards. A running VM's snapshot includes memory, so execution can resume at the saved point. |
| [Hyper-V](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/checkpoints) | Standard checkpoints include memory. Production checkpoints coordinate writes with VSS or Linux filesystem freeze and omit memory. |
| [AWS Backup and EBS](https://docs.aws.amazon.com/aws-backup/latest/devguide/multi-volume-crash-consistent.html) | Can capture multiple EBS volumes on a running EC2 instance at one crash-consistent point. [EBS guidance for individual snapshots](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-creating-snapshot.html) still recommends pausing writes and stopping the instance when capturing its root volume. |
| [Google Compute Engine](https://docs.cloud.google.com/compute/docs/machine-images) | Machine images capture disks on one instance at a consistent point in time and omit memory. Application consistency requires [coordinating writes in the guest](https://docs.cloud.google.com/compute/docs/disks/snapshot-best-practices). |

**Barn would guarantee crash consistency across the disks of each VM by default.** Imagine a sudden power loss. An online disk snapshot preserves the state the disks would present at the next boot. Unsaved data in RAM, processes, SSH sessions, and TCP connections do not resume. Even a memory snapshot cannot roll back remote peers or host directories.

PostgreSQL imposes one hard requirement. If data, WAL, and tablespaces span multiple virtual disks, capture all of them at the same point. PostgreSQL may replay WAL on startup. If any of these files live in host shares, the guarantee no longer covers the whole database. See [PostgreSQL file system level backup](https://www.postgresql.org/docs/current/backup-file.html).

**Publish and restore a node group as one snapshot.** Separate QEMU processes give individual nodes distinct capture points. Preflight all targets first, send requests concurrently, record each request and response time, and report the capture window for the group. A failure on any node prevents publication. Even a successful four-node capture cannot establish a common application commit across PostgreSQL, etcd, and external services.

A future option could use [guest filesystem freeze](https://www.qemu.org/docs/master/interop/qemu-ga-ref.html). Freeze local filesystems only while establishing the capture point, then thaw immediately while copying continues in the background. Recovery must thaw them on a deadline even if the CLI dies. The applications still coordinate database writes and distributed state.

## Commands and automation {#cli}

[Vagrant](https://developer.hashicorp.com/vagrant/docs/cli/snapshot) relies on provider support for snapshots and offers named snapshots, `push` / `pop`, and startup options after restore. Barn can adopt familiar verbs and focus the first version on saving a group, restoring it repeatedly, and cleaning up.

| Proposed command | Behavior |
| --- | --- |
| `barn snapshot save NAME [NODE...]` | Save the entire applied deployment by default. An explicit selection such as `barn snapshot save before-ddl node-1 node-2` fixes the restore group. Reject duplicate names and refuse the whole save if any target fails the checks. |
| `barn snapshot save NAME [NODE...] --dry-run` | Show `live` or `offline` per node, disks, shares, space requirements, and blockers. Missing live capture support returns 3 without shutting down or creating files. |
| `barn snapshot list` | Read names, timestamps, nodes, persistent disk counts, and total file lengths in the current `BARN_HOME`. Flag missing or damaged records separately. |
| `barn snapshot show NAME` | Show the snapshot ID, capture method per node, time window, consistency guarantees, identities, image releases and digests, disk capacities, external shares, and current compatibility. This quick view leaves full content verification to the preflight. |
| `barn snapshot restore NAME --dry-run` | Run a read-only preflight. List files to overwrite, exclusions, and blockers. A running target allows inspection but causes a restore conflict. |
| `barn snapshot restore NAME` | Restore the entire saved group. Show the scope and ask the operator to type `restore NAME`. Shutdown, startup, and provisioning remain separate actions. |
| `barn snapshot delete NAME` | Confirm removal of this snapshot alone. Leave the active disks and other snapshots intact. |
{.wide}

Names must be unique in the Linux deployment and contain 1–63 lowercase letters, digits, or hyphens. Both ends must be alphanumeric. Random internal IDs determine storage paths. Restore and delete must reject a same-name replacement that appeared while waiting for confirmation. Interactive restores list every persistent disk to overwrite and require separate confirmation of that list.

Automation would use the global `--json` option. Proposed fields include `id`, `scope`, `nodes`, `disks`, `persistent_disks`, `file_bytes`, `blockers`, and `operation_id`. Restore preflight also returns a `plan_hash` covering the snapshot ID, manifest digest, target identities, and each current file’s device number, inode, length, and modification time. Exclude access time, which a read can change. Pass it to `--expect-plan` to catch replacements between commands. Suggested exit codes are 2 for invalid arguments, 4 for a running restore target or an identity change, 6 for insufficient space, 7 for an integrity failure, and 130 for cancellation. The preflight makes no changes. The operation must repeat its checks.

> [!CAUTION]
> Noninteractive restore and delete require `--yes`. Overwriting persistent disks also requires `--restore-persistent`. Without that acknowledgment Barn must reject the whole restore, including the root disks. This example assumes `baseline` includes persistent disks and the host has `jq`.

```bash {title="Automated restore with targets stopped (proposed)"}
set -euo pipefail
plan=$(barn --json snapshot restore baseline --dry-run | jq -er '.plan_hash | select(length > 0)')
barn --json snapshot restore baseline --expect-plan "$plan" --yes --restore-persistent
```

## Read a restore preview {#preview}

Suppose `barn snapshot save before-ddl node-1 node-2` saved two database nodes, each with a persistent disk at `/data`. A separate node, `meta`, manages the lab. Running `barn snapshot restore before-ddl --dry-run` while `node-2` is still up can show the recorded scope and return 4. The preview reads capacities from the manifest and skips offline inspection of active disks.

```text {title="Illustrative preview (proposed output)"}
Snapshot     before-ddl    scope=group    nodes=2
Replace      node-1        root 64 GiB    /data 128 GiB (persistent)    seed    NVRAM
Replace      node-2        root 64 GiB    /data 128 GiB (persistent)    seed    NVRAM
Keep         meta          outside the group
Keep         /workspace    9p host content
Requires     persistent disk confirmation (2)
Blocker      node-2        still running
```

The preflight leaves every node untouched. After quiescing writes, run `barn stop node-2`, repeat the preflight, then decide whether to overwrite both persistent disks. Monitoring data on `meta` and files in the share keep their current contents. If a missing base image blocks the restore, recover the original by digest. A newer release under the same alias cannot substitute for it.

## Snapshot contents {#scope}

Read node and artifact information from the [applied state](https://github.com/pgsty/barn/blob/v1.6.0/internal/state/state.go) on disk. The inventory in the current directory may already describe the next experiment. Save and restore should skip inventory discovery, image alias resolution, and downloads.

| Object | Proposed scope |
| --- | --- |
| Root disk | Save the current qcow2 root overlay. Pin the shared base image by its [absolute backing path](https://github.com/pgsty/barn/blob/v1.6.0/internal/disk/disk.go), format, virtual size, and SHA-256. Accept one verifiable overlay on a standalone base. |
| Data disks | Save all attached disks, ephemeral and persistent. Record the name, serial, size, mount point, filesystem, and persistence flag. Support disks under the node directory and at `disks/<node>/<disk>/disk.qcow2`. Verify and retain existing `ownership.json` records. Exclude detached retained disks. |
| Boot files and identity | Save `seed.iso` and, when present, `nvram.fd`. Record the VM UUID, generation, node spec hash, guest readiness hash, architecture, firmware type, image digest, control role, and deployment public key fingerprint. |
| Current host state | Keep the current SSH port, host configuration, key directory, applied spec, launch arguments, and share sources. Never replay old PIDs, QMP sockets, logs, locks, or transient state. |
| External data | Record only the 9p mappings. Files in host directories keep their current contents. Memory, live device state, host networking, and external services stay outside the snapshot. |

The [control node seed](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/seed.go) and root disk may contain the deployment private key. Restrict access to the current user with directory mode `0700` and file permissions no broader than `0600`. Keep the host private key out of the archive. Expose only fingerprints and necessary metadata in manifests and JSON.

**Restore to the same VMs.** Check the `BARN_HOME` identity, each selected VM's UUID, generation, creation time, [node hash](https://github.com/pgsty/barn/blob/v1.6.0/internal/spec/spec.go), guest readiness hash, disk mappings, and key fingerprints. After a live resize or control node change, `GuestSpecHash` can differ from `SpecHash`. Compare each against its own saved value. Keep valid next-boot arguments in `PendingInvocation`. A full snapshot requires the same membership. An explicit group constrains only its members and shared deployment settings. Other nodes may keep running. The operator coordinates their application state with the restored nodes.

Barn [derives an SSH host key alias from the VM UUID](https://github.com/pgsty/barn/blob/v1.6.0/internal/openssh/ssh.go). Restoring a pre-boot snapshot could let the guest generate new host keys that conflict with keys the host already trusts. The first version should require recorded host keys. Save the corresponding public key fingerprints and check them by alias on restore. Reject missing or changed records. Preserve the host's `known_hosts` file and existing trust checks.

An offline capture has limits too. After a forced shutdown, filesystems may need journal recovery. Stopping nodes in sequence gives no common application timestamp. Restoring a single node can leave its replication position and membership out of sync with its peers.

## Capture disks online {#online}

The live path uses [QEMU's `blockdev-backup`](https://www.qemu.org/docs/master/interop/live-block-operations.html). The guest can keep writing. Before overwriting a block the background job has yet to copy, QEMU saves the old content. The snapshot reflects the disk at job start. The amount of data determines how long the copy takes.

1. **Identify every writable device.** Compare [Barn's launch arguments](https://github.com/pgsty/barn/blob/v1.6.0/internal/qemu/argv.go) with the live block graph for nodes such as `root` and `data0`. Locate writable UEFI variable storage by device, canonical path, and format. Its generated node name may change across processes. Reject missing disks, unknown writers, and conflicting jobs. Copy the read-only seed separately.
2. **Protect guest writes first.** Probe [QMP's `on-cbw-error` capability](https://www.qemu.org/docs/master/interop/qemu-qmp-ref.html) and require `blockdev-backup` to support `break-snapshot`. QEMU introduced this parameter in 10.1. The default `break-guest-write` can pass a backup target error on to the guest. [Barn supports earlier QEMU versions](https://github.com/pgsty/barn/blob/v1.6.0/internal/platform/platform.go), so enable live capture based on runtime capabilities. Reserve space and limit concurrency to avoid filling a volume shared with active disks.
3. **Establish one capture point per VM.** Prepare targets in the private work directory. Use `sync=top` for the root overlay with the same verified base. Use `sync=full` for standalone data disks and writable UEFI variables, preserving their formats. Persist the operation ID, process identity, targets, and job IDs. Verify all targets, then submit every `blockdev-backup` action in a single `transaction` per VM.
4. **Confirm every job's outcome.** Use `completion-mode=individual` and `auto-dismiss=false`. Successful submission only starts the jobs. [Asynchronous copies can still fail](https://www.qemu.org/docs/master/interop/bitmaps.html). The current [QMP client](https://github.com/pgsty/barn/blob/v1.6.0/internal/qmp/qmp.go) reconnects for each command. Check each terminal state and error with `query-jobs`, persist the results, then dismiss jobs and detach targets. Verify and sync files offline only after QEMU releases them.
5. **Handle failure and interruption.** If one job fails, cancel outstanding jobs for this operation and clean up only after verifying release. On disconnect, query again by process identity and job ID. An uncertain outcome must preserve work files and block conflicting operations. Never blindly resubmit or kill the guest. Publish only after every node succeeds and passes verification.

## Use one storage layout for both paths {#storage}

Both paths produce independent snapshot files. Each active root overlay continues to point directly to its original base. Clone existing files directly for stopped nodes. On restore, create fresh writable copies from the saved files and keep the snapshot unchanged. Operators can delete any one snapshot independently. Repeated saves leave the backing chain at the same depth.

| Approach | Trade-offs |
| --- | --- |
| Host file cloning or sparse copying | Use for offline saves and restores. Prefer [`clonefile`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/clonefile.2) on macOS and [`FICLONE`](https://www.man7.org/linux/man-pages/man2/ioctl_ficlone.2.html) on Linux. Fall back to a copy that preserves holes only when the filesystem explicitly lacks cloning support. Reject hard links and unverified cross-volume replacement. |
| [`qemu-img snapshot`](https://www.qemu.org/docs/master/tools/qemu-img.html) | Applies to one image at a time. Interruption can leave disks at different points in time. Barn would still need to coordinate NVRAM, seed files, and recovery records. |
| [External overlays](https://www.qemu.org/docs/master/interop/live-block-operations.html) | Creating a new active layer is fast. Each layer adds a dependency, and deleting an intermediate snapshot requires handling child layers and merges. |
| Flattening with `qemu-img convert` | Removes the dependency on the base image, which is useful for a future export feature. Repeated saves copy the same shared content for every node. |
| [`savevm` and temporary `-snapshot` mode](https://www.qemu.org/docs/master/system/images.html) | The former includes memory and device state. The latter redirects writes to temporary files. The first version needs reusable named disk sets. |
{.wide}

Filesystem cloning reduces the cost of copying an individual file. Barn still has to verify the data, handle space exhaustion, and switch multiple files as a group. Show file lengths, a conservative estimate of space for copying, and free space separately. The amount of space exclusive to a clone is unknown. Later writes can still exhaust the volume.

## Save, restore, and recover from interruption {#transaction}

Keep new files under `$BARN_HOME/snapshots/` to respect the strict file lists in node and [persistent disk directories](https://github.com/pgsty/barn/blob/v1.6.0/internal/persistent/store.go). Each manifest stores a schema version, snapshot ID, name, UTC timestamp, scope, capture method per node, time window, consistency guarantees, node identities, and each artifact's role, relative path, length, and SHA-256. Use IDs as directory names. Scanning published manifests avoids maintaining a separate mutable index in the first version.

```filetree
$BARN_HOME/snapshots/
├── saved/<id>/
│   ├── manifest.json
│   └── nodes/<node>/          # Root overlay, data disks, seed, UEFI variables
├── work/<operation-id>/
│   ├── journal.json           # Expected identities, originals, candidates, commit phase
│   ├── stage/                 # Complete replacement files
│   └── undo/                  # Originals moved out of the way
└── trash/<id>/                # Unpublished, awaiting cleanup
```

1. **Confirm the scope.** Briefly hold a shared lock to read the snapshot ID, manifest digest, targets, disk identities, and change metadata. Release it while waiting for input. Follow the lock order used by [image pruning](https://github.com/pgsty/barn/blob/v1.6.0/internal/image/prune.go) and [`up`](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/up.go) for writes. Acquire `allocator.lock` for image references before the exclusive deployment lock. Holders must avoid requesting upstream image locks or contacting the remote catalog. Recheck the preview and abort even if a recreated node has the same name.
2. **Verify runtime and disks.** Save accepts fully committed `running` or `stopped` nodes. Restore requires `stopped` nodes. Verify identities with [process and QMP checks](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/audit.go) and global QEMU discovery. Rule out orphaned or ambiguous instances. Resolve unfinished preparation, resizing, persistent disk transfers, or restores first. Verify ownership, paths, links, formats, backing chains, and each distinct base image digest. Inspect active disks through QMP and never clone those files directly. Use [offline tools](https://www.qemu.org/docs/master/tools/qemu-img.html) such as `qemu-img check` only on released images. Avoid forced sharing, repair, or formatting. Verify the length and digest of every saved artifact before restore.
3. **Save.** Create all artifacts in the work directory using the appropriate method for each node, verify and sync them, then write the manifest and sync the directory. Publish with one directory rename on the same volume and sync both parents. An early failure leaves only work files. After publication, retries identify the outcome by ID. Delete requires proof of local snapshot ownership, a valid manifest, and verified file boundaries. Deletion can proceed with running nodes or without the original VMs and base images. Move the snapshot into the trash first, then clean up according to the manifest.
4. **Restore.** Derive permitted destinations from current state. Never execute commands or accept absolute write destinations supplied by a manifest. Stage and verify the complete set and confirm every rename stays on one volume. Write and sync a journal with all original and candidate file identities. For each file, move the original to `undo/` and the candidate into place. Sync the affected directories after each move. Verify the whole set again, then atomically publish and sync a single commit marker.
5. **Replay.** Check every file identity against the journal first. With a complete journal and a confirmed absence of the marker, roll back to the pre-restore set in reverse order. With a durable commit marker, keep the restored set and resume cleanup. Repeating recovery after another interruption must be safe. A corrupt marker or unexpected file identity should preserve the evidence and block startup. Read commands only report pending recovery. The next exclusive operation replays it first. An explicit `--dry-run` must never trigger replay.

A series of renames has no group atomicity on its own. Every entry point for startup, mutation, and cleanup must check the restore journal first, including global cleanup paths that bypass normal locking. Read-only status should report a busy operation or pending recovery during a switch. Copying can be cancelled. Once switching begins, commit or roll back before returning. If cleanup fails after commit, report that the restore took effect and cleanup is pending. Make cleanup and readiness updates retryable by operation ID, then move the whole work directory with its journal and marker out of the replay path. To go back to the result of the upgrade, restore the separate `after-upgrade` snapshot.

## Interactions with existing commands {#lifecycle}

| Operation | Proposed rules |
| --- | --- |
| Start, stop, `up`, and `plan` | Keep using current state. Restore leaves the inventory unchanged, clears stale readiness warnings and clock samples for the selected nodes, preserves event history, and records the restore. Startup rechecks identity, ports, and share sources as usual. |
| `resize` | Allow CPU and memory changes. Return them to the saved spec before restoring. Block root growth when a snapshot depends on the current size, list the dependencies, and preserve the [grow-only root disk rule](../root-disk-growth/). |
| `destroy` and `recreate` | Block ordinary operations on nodes with dependent snapshots and list snapshots to delete explicitly. A full snapshot blocks adding nodes. Even removing an unselected node must stop early if it would change a selected control role or shared settings. |
| `destroy --purge`, `purge`, and `nuke` | Include snapshots within each command's existing cleanup scope. Bind counts, scope, file identities, and manifest digests to confirmation and recheck them under lock. Preserve current `--ask` behavior. Unknown files or damaged records block deletion of the affected scope. |
| `ps`, image cleanup, and key cleanup | Discover homes that contain only snapshots. Extend [image reference checks](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/deployment.go) and [global cleanup](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global_nuke.go) to protect old base images and keys until the last reference disappears. |

These protections require a snapshot-aware CLI. Before shipping, test older binaries against a home with snapshots and define downgrade steps. Defer cross-deployment imports, restoring destroyed instances, automatic saves, snapshot stacks, live memory snapshots, and native `barn mac` support. Native Mac VMs need separate handling for Apple platform identities, auxiliary storage, and parent disk relationships.

## Local experiments and release criteria {#evidence}

### Live capture and error handling {#live-tests}

On December 12, 2026, an isolated QEMU 11.1.4 process ran on macOS arm64 with HVF. Devices included a root overlay, standalone data disk, writable 64 MiB UEFI variable store, read-only seed, and a 9p share. The experiment wrote markers through the QEMU monitor to the device backends, throttled the background jobs, and wrote new markers after submission.

- In three single-VM trials, all three snapshots kept the first writes and all active files received the later writes. The root overlay preserved its base reference and zero blocks overriding base data. The monitor received no `STOP` or `RESUME` events. A separate trial disconnected QMP, found all three jobs on reconnect, and verified the contents again.
- Simulating a write error at a particular backup target sector also failed the corresponding active write under the default policy. The old marker remained. With `break-snapshot`, the backup failed and the active disk retained the new marker. A separate three-device trial yielded two successes and one failure, showing why every result matters.
- Deliberately omitting the last target timed out twice with `completion-mode=grouped` on this host. With `completion-mode=individual`, QEMU returned an explicit error, left no jobs, and kept the active disk writable. This observation is specific to the tested version and setup.

These trials exercised block devices, firmware, and the control channel. They did not boot a full Linux system, run a database, or measure application stalls. The offline clone timings below apply only to the file experiments.

### Offline copy and restore {#offline-tests}

On December 12, 2026, a macOS arm64 host running APFS and QEMU 11.1.4 simulated four nodes. Each used the same 2 GiB virtual base image with 256 MiB written. Each had a 2 GiB root overlay and a standalone 1 GiB data disk with 32 MiB of additional writes apiece. The experiment copied eight files serially, syncing each file and the directory. It rotated the order of methods over three rounds, took the median of each column, and compared guest-visible contents with `qemu-img compare`.

| Method | Copy and sync | Total hashing time (SHA-256) | Eight offline checks | Sum of eight file lengths | Root chain depth |
| --- | ---: | ---: | ---: | ---: | ---: |
| APFS `clonefile` | 0.89 ms | 109.90 ms | 91.81 ms | 258.5 MiB | 2 |
| Sparse copy over data extents | 45.37 ms | 102.96 ms | 95.53 ms | 258.5 MiB | 2 |
| Flatten with `qemu-img convert -O qcow2` | 310.50 ms | 500.50 ms | 90.30 ms | 1,282.5 MiB | 1 |

The file lengths exclude the shared base image and do not measure exclusive APFS space. Timings exclude hashing the base, seed files, NVRAM, application shutdown, VM stop and start, and a full Barn transaction. This small workload may benefit from caches. Use it to compare mechanisms. The CLI should report copying and verification progress separately.

- The temporary file prototype forced an exit after each of eight moves of originals and eight installations of candidates, then tested an exit just after syncing the commit marker. It replayed each case twice. All 16 pre-commit cases returned to the previous set. The one post-commit case kept the restored set. Writing to the active disks after two successive restores left the baseline digests unchanged.
- With eight smaller disk samples, a second exit interrupted rollback in 72 combinations and post-commit cleanup in 8. Replaying twice more yielded the expected file identities and digests every time. Removing or replacing a single original in `undo/` stopped replay before any file moved. These tests simulate process exits. Power loss requires separate testing.
- Applying internal snapshots to the root and data disks one at a time exposed the old root and new data between operations. Adding three external overlays increased the root chain depth from 2 to 5.
- Removing the base made full backing-chain inspection fail. Changing its contents at the same path left chain depth unchanged and `qemu-img check` successful, while guest-visible bytes changed. Restore must verify the base image digest.

**Implementation order.** Start with read-only inventory and compatibility checks in `internal/linuxvm`. Implement copying, manifests, and transaction replay in a separate `internal/snapshot` package and add the live capture interfaces in `internal/qmp`. Connect all lifecycle guards and cache references before exposing commands in `cmd/barn`. Cover Linux filesystems with and without cloning, full disks, cancellation, repeated interruptions, host key changes, name reuse, retired images, persistent disk remounts, concurrent startup, and global cleanup. Finally, boot real multi-node labs on HVF and KVM and verify root and data markers, SSH identities, NVRAM, filesystems, application health, and unselected nodes after two restores. Test recovery under sustained database writes with WAL on its own disk. Measure write latency and behavior during failures.
