---
title: "Global Linux Discovery and Teardown Across BARN_HOME"
linkTitle: "Global ps and nuke"
description: "Why switching BARN_HOME strands shared host IPs and SSH aliases, and how barn ps and barn nuke recover every Linux VM without a brittle project index."
date: 2026-12-09
lastmod: 2026-12-09
weight: 78
categories: [Design]
tags: [Architecture, Lifecycle, CLI]
icon: fa-solid fa-layer-group
---

Setting `BARN_HOME` isolates a Linux lab's persistent state and short-path QMP sockets, so automation jobs and parallel branches often point `BARN_HOME` at temporary directories. Because the host private network and the invoking user's SSH fragment remain shared across every `BARN_HOME`, a forgotten VM in an old directory blocks the next `barn up` on the same private IP while `barn status` only inspects the active `BARN_HOME`.

Barn 1.6.0 includes this feature. The cross-home teardown tests below ran on December 9, 2026.

## Shared host resources across isolated data roots {#shared-resources}

Each `BARN_HOME` owns its own `state.json`, `nodes/`, `disks/`, `keys/`, `images/`, and compact runtime socket namespace (`$XDG_RUNTIME_DIR/b<11-hex>/barn/<node>` or `/private/tmp/b<11-hex>/barn/<node>`). Four Linux host and user integrations remain singletons:

| Resource | Scope | Cross-`BARN_HOME` failure mode before 1.6.0 |
|---|---|---|
| Private network (`10.10.10.0/24` on `socket_vmnet` or `barn0`) | Host-wide | `FilterRecordedAddresses` only exempted the current `BARN_HOME`, so `barn up` failed with `10.10.10.10 already answers on port 22` without naming the owning `BARN_HOME`; `barn network uninstall` also checked only the current `BARN_HOME` |
| `~/.ssh/barn_config` | Current Unix user | `barn up` and `barn purge` replaced or deleted the single Linux SSH fragment without recording which `BARN_HOME` wrote it |
| `barn time auto` (`com.pgsty.barn.time` / `barn-time-sync.timer`) | Current Unix user | Bound to one `BARN_HOME_BASE64` path |
| `/etc/hosts` (`# barn:begin` … `# barn:end`) | Host-wide | Managed explicitly through `barn hosts install/uninstall` |
{.wide .expand}

Native macOS guests under `barn mac` do not share the Linux private network or `~/.ssh/barn_config`; each Mac VM runs inside its own `barn-mac-runner` network session and writes `~/.ssh/barn-mac_config`. `barn ps` and `barn nuke` therefore govern Linux QEMU deployments exclusively and never stop `barn-mac-runner` or touch `$BARN_HOME/mac` or `~/.ssh/barn-mac_config`.

## Dual-source discovery without a corruptible index {#dual-source-discovery}

Barn reads the invoking user's process table to find running guests. A separate ledger supplies paths for stopped deployments.

1. **Kernel process table as live truth**: `internal/process.ListUserProcesses` enumerates processes owned by the invoking UID through Darwin `sysctl` (`kern.proc.uid` and `kern.procargs2`) or Linux `/proc/<pid>/{cmdline,stat}`, sandwiching `argv` between two identical birth-timestamp reads without spawning `ps`. A process counts as a Barn Linux VM only when four structural facts agree: a `qemu-system-*` executable or the RHEL-family `/usr/libexec/qemu-kvm`, valid `-name <node>` and `-uuid <uuid>`, `-qmp` and `-pidfile` inside a `runtimepath.Validate` directory, and `-serial file:<root>/nodes/<node>/serial.log` whose `<root>` hashes to that exact `b<11-hex>` runtime namespace. Hand-launched QEMU VMs, Lima, UTM, Podman Machine, and `barn-mac-runner` never match.
2. **Orphan classification**: When a live QEMU process satisfies all four Barn invariants after its `BARN_HOME` or `nodes/<node>/state.json` was deleted by hand, Barn classifies it as `orphaned`, recovering its fixed private IPv4 directly from Barn's deterministic `02:4d/02:50` NIC MAC encoding (`identity.AddressFromMAC`) alongside its QMP socket path, PID, UUID, resources, and original `BARN_HOME` so `barn ps`, preflight attribution, and `barn nuke` handle it without a state file.
3. **Directory identity for stopped labs**. Mutating lifecycle commands record the data root and its random `.barn-home-id` in the user's `homes.json`. Discovery checks that identity before including loose keys or disks from a registered path. It skips missing and replaced directories. An unreadable ledger produces an error. Listing leaves deployment state and the ledger untouched.

## CLI contracts {#cli-contracts}

### `barn ps` and `barn status --all` {#barn-ps}

```bash
barn ps
barn status -a
barn ps --all
barn --json ps
```

`barn ps` (also reachable as `barn status -a` / `barn status --all`) is strictly read-only: on a clean account it creates neither `~/.barn` nor `~/.ssh`. By default it lists every `BARN_HOME` holding an applied deployment (`running`, `stopped`, `degraded`, `broken`), retained persistent disks or keys (`residual`), or live untracked QEMU processes (`orphaned`), marking the active `$BARN_HOME` with `*` and printing active `~/.ssh/barn_config` and `barn time auto` ownership below the tables. Passing `barn ps --all` (`-a`) also includes registered roots that currently hold only cached images.

### Conflict attribution and `network uninstall` protection {#conflict-attribution}

During `barn up`, `barn reload`, `barn recreate`, and `barn network install`, preflight checks active Linux nodes across every `BARN_HOME` (including booting VMs whose guest port `22` is not listening yet) and rewrites `address.in_use` findings with the exact owner and recovery command:

```text
error: 10.10.10.10 is in use by running Barn node el10 (pid 62476) in BARN_HOME=/Users/vonng/.barn; fix: stop it with BARN_HOME=/Users/vonng/.barn barn stop el10, or discard all Linux VMs with barn nuke
```

`barn network uninstall` uses `GlobalDeploymentInUse` to inspect the active `BARN_HOME`, every live Barn Linux QEMU process, `~/.barn`, and every registered `BARN_HOME`, failing closed if any Linux node is still running or unreadable.

### `barn nuke` {#barn-nuke}

> [!CAUTION]
> `barn nuke` powers off and deletes every Linux VM, root disk, persistent data disk, deployment SSH key, orphaned Barn Linux QEMU process, `~/.ssh/barn_config`, and `barn time auto` timer across every `BARN_HOME` of the current Unix user without asking. Pass `--ask` to inspect the global scope and confirm with `y`/`yes` first.

```bash
barn nuke --ask
barn nuke
barn --json nuke
```

`barn nuke` mirrors `barn purge`'s prompt contract: immediate execution is the default on both terminals and pipes, `--yes` / `-y` / `--force` are rejected with exit `2`, and `--ask` cancels with exit `130` on anything other than `y` or `yes`. Running VMs stop immediately through verified QMP `quit` without waiting for guest ACPI shutdown. Image caches (`$BARN_HOME/images`), Mac VMs (`$BARN_HOME/mac` and `~/.ssh/barn-mac_config`), `/etc/hosts`, the host network, and the `BARN_HOME` directories themselves stay intact, so the next `barn up` runs immediately without `sudo` or image downloads. Unexpected files inside a node directory fail closed with exit `5` (`partial`) or `7` (`integrity`).

During cleanup, Barn takes the deployment lock and checks the directory, node records, processes and disk identities against the preview before deleting files. A changed scope requires a new preview. If the top-level `state.json` is missing, Barn uses the committed node records to count attached persistent disks in the preview and recover the nodes during cleanup. It counts a disk that also has a retention record once. An incomplete disk inventory stops discovery before confirmation. Files of uncertain ownership remain for inspection.

## Verification evidence {#verification}

| Check | Evidence |
|---|---|
| Process enumeration and QEMU fingerprinting | [`internal/process/identity.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/process/identity.go), [`internal/linuxvm/global_test.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global_test.go) (`TestListUserProcessesFindsSpawnedChildWithVerifiedIdentity`, `TestParseBarnQEMUProcessDistinguishesBarnFromForeignVMs`) |
| Soft ledger, macOS `/tmp` symlink alignment, and Mac/image preservation | [`internal/state/homes.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/state/homes.go), [`internal/linuxvm/global.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global.go), [`cmd/barn/global_test.go`](https://github.com/pgsty/barn/blob/v1.6.0/cmd/barn/global_test.go) (`TestDiscoverAndNukeGlobalPreservesMacAndImagesWhileReapingLinuxAndOrphans`, `TestPSAndNukeAcrossMultipleBarnHomesPreserveMacAndImages`) |
| Unexpected-file fail-closed disposal | [`internal/linuxvm/global_test.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global_test.go) (`TestNukeGlobalPreservesUnexpectedNodeArtifactAndReportsPartial`) |
| Live Apple Silicon host check (2026-12-09) | With 7 Linux arm64 guests (`el9`, `el10`, `d12`, `d13`, `u22`, `u24`, `u26`) running in `~/.barn` on `bridge100` (`10.10.10.0/24`), invoking `barn ps`, `barn up` (exit `6` naming `el10` PID `62476` in `BARN_HOME=/Users/vonng/.barn`), and declined `barn nuke --ask` (exit `130`) from a separate temporary `BARN_HOME` verified live discovery, attribution, and scope preview without disturbing the running lab |
| Scope and discovery regressions | [Global lifecycle regression tests](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global_regression_test.go) cover replaced homes and disks, missing records, stale ledger paths, an unreadable ledger, cross-shell orphan discovery and read-only inspection. |
| Linux arm64 teardown, 2026-12-09 | On an isolated nested-KVM host, `barn up` booted three Debian 13 guests in separate homes. With one complete deployment, one missing its deployment record, and one whose home had been moved, `nuke --ask` listed one persistent disk in each of the first two homes and only the orphan in the third. Entering `n` cancelled with exit 130. A subsequent `nuke` returned `nuked`, removed two persistent disks, reaped the orphan and removed the Linux SSH fragment and active timer. All three PIDs and runtime directories disappeared. Both accessible home directories and their image caches survived. Mac sentinel files and `/etc/hosts` matched their original hashes, `barn0` retained its address, and a second cleanup returned `unchanged`. |
{.wide .expand .evidence-table}
