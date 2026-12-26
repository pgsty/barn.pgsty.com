---
title: Change vm_alias without replacing a VM
linkTitle: Update VM aliases in place
description: How barn up refreshes aliases on running nodes, preserves snapshots, and distinguishes alias edits from changes that need resize or recreate.
date: 2026-12-26
weight: 77
categories: [Design]
tags: [CLI, QEMU, Configuration]
icon: fa-solid fa-tags
---

As of December 26, 2026, Barn 1.8.0 supports in-place alias updates for Linux nodes. The [1.8.0 change classifier](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/diff.go) treats an alias-only edit as a non-destructive converge.

## Applying an alias edit {#apply}

To replace `[old.example]` with `[db.example]` in the `vm_alias` list for `meta`, save the inventory and run these commands.

```bash
barn plan -f pigsty.yml meta
barn up -f pigsty.yml meta
```

For an alias-only change, the plan reports `action` as `converge`, sets `destructive` to `false`, and lists affected **node names** in `aliases`. You can add, remove, replace or clear aliases. Reordering the list has no effect. Keep using `meta` as the selector. When moving an alias between VMs, select both nodes together to avoid a conflict with an unselected peer's existing alias.

`up` keeps running QEMU processes alive and starts selected nodes that are stopped. After a successful run, Barn best-effort updates the host SSH configuration, the managed `/etc/hosts` entries on every running guest, and the control node's SSH configuration. A refresh warning or timeout leaves the fixed IP, QEMU process, disks and VM identity usable. Stopped peers catch up at the next start. After `--no-wait` or a guest refresh failure, a normal `barn up` retries the refresh even if the plan shows no changes. An explicit `reload` still restarts selected nodes.

Publishing to the host's `/etc/hosts` requires a separate command. Use `barn hosts install` for applied node names and aliases. To include `vm_hosts`, use `barn hosts install -f pigsty.yml`. This reads the entire inventory, including names you have yet to apply.

## Other inventory changes {#scope}

| Change | Operation and limits |
|---|---|
| `vm_alias` | `up` updates name mappings and preserves VM identity, disks and SSH ports. |
| `vm_hosts` | Only used for host publication. It produces no VM drift. |
| `vm_cpu`, `vm_mem`, `vm_scale` | `resize` applies effective CPU and memory changes. Increases can run online when QEMU and the guest support hotplug. Other changes may require a restart. |
| `vm_disk` | `resize` grows the root disk offline and verifies the guest partition and filesystem. Shrinking in place is unsupported. |
| `vm_skip` | Use `up` to create a previously skipped node. Skipping an existing node marks it missing. Removal requires an explicit `destroy`. |
| `vm_image`, `vm_version`, `vm_arch` | A different effective image reference or guest architecture requires `recreate`. Deployment-wide changes must cover all existing nodes. |
| `vm_disks`, `vm_shares` | Changes to disk layout, shared paths or permissions still require `recreate` and remain subject to persistent disk and snapshot checks. |
{.wide}

When both resources and aliases change, run `resize` and then `up`. Resource changes commit per node. Alias edits commit together, so a swap never assigns the same alias to two nodes in the deployment record. A single `up` can create new nodes and update existing aliases.

Two possible follow-ups are offline share changes and data disk growth. Updating a share requires coordinating QEMU file descriptors, 9p tags and guest mounts. Growing a data disk requires disk identity checks, snapshot checks, filesystem handling and recovery after interruption. Node names, private addresses and control roles affect identity, networking or key access and stay outside the alias update path.

## State and snapshots {#identity}

[Change classification](https://github.com/pgsty/barn/blob/main/internal/linuxvm/diff.go) allows only aliases and supported resource changes in place. Under the exclusive deployment lock, the [commit path](https://github.com/pgsty/barn/blob/main/internal/linuxvm/commit.go) rechecks the deployment hash observed at preflight, checks existing node identities, and publishes the deployment record in one write. SSH refreshes run separately per guest. Some guests may retain old names temporarily if a refresh fails.

The [deployment and node hashes](https://github.com/pgsty/barn/blob/main/internal/spec/spec.go) serve different purposes. The deployment hash covers the current aliases. On the first edit, Barn records the original list and order in `identity_aliases` for the node hash and snapshot compatibility checks. An empty array records a VM created without aliases. Subsequent edits keep only that original list. The node state, boot seed and readiness marker need no rewrite.

**Downgrading** requires care. The strict 1.7.0 JSON reader rejects `identity_aliases`. Before returning to that version, use the newer binary to restore the initial alias sets, run `up`, and confirm the field is absent from deployment state. Avoid editing state files manually.

## Verification {#verification}

Two Debian 13 arm64 guests ran under QEMU/HVF on Apple Silicon. Swapping aliases online left both process IDs, guest boot IDs and node state files unchanged. Selecting only one side failed before publication. A stopped peer picked up the new aliases when started. After restoring a snapshot taken before the change and starting the VMs, the test file was intact and both guests used the current names. The host's `/etc/hosts` checksum stayed the same throughout.

A single `up` then added a third guest and changed an existing node's aliases. The new guest had the updated names on first boot. We checked the plan classifications for all 12 `vm_*` keys in that lab. For a combined CPU and alias edit, the deployment hash after `resize` and `up` matched the initial plan. An explicit recreation of the third guest established a fresh identity with its current aliases and preserved both peer processes.

Regression tests cover [alias and identity changes](https://github.com/pgsty/barn/blob/main/internal/linuxvm/aliases_test.go), [managed guest files](https://github.com/pgsty/barn/blob/main/internal/linuxvm/guest_metadata_test.go) and [CLI output](https://github.com/pgsty/barn/blob/main/cmd/barn/result_output_test.go).
