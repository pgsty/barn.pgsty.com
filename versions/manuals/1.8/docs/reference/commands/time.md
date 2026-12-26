---
title: Linux guest clocks
linkTitle: Time
description: Check time against the host, sync immediately, or exclude a guest during a date-sensitive test.
weight: 35
date: 2026-11-19
lastmod: 2026-12-26
---

Before a test that deliberately changes the date, disable automatic clock checks for that node and check [guest NTP](#ntp) separately. Barn 1.8.0 checks Linux guest clocks by default on both macOS and Linux hosts.

## Measure and correct clocks {#commands}

```bash
barn time status meta
barn --json time status meta node-1
barn time sync meta --timeout 30s
barn time auto status
```

| Command | Effect |
|---|---|
| `barn time status [node...]` | Measure the current offset from the host, sampling uncertainty and guest NTP state. |
| `barn time sync [node...]` | Immediately set the guest clock to the host, forwards or backwards, and verify it. Works even with automatic checks off. |
| `barn time auto status` | Show the user-wide policy, node exceptions in this home, scheduler health and latest recorded checks. This does not take a new measurement. |
| `barn time auto disable [node...]` | Without names, disable automatic writes for all the user's homes. With names, exclude those nodes in the current home. |
| `barn time auto enable [node...]` | Without names, re-enable checks while keeping exclusions. With names, remove those exclusions. An enabled policy queues a background check. |
{.wide .expand}

`status` and `sync` accept `--timeout`, a total deadline for the selected nodes. The default is `1m` and the range is `1s` to `10m`. Omit names to select the applied deployment. Stopped guests are skipped. An unreachable guest can fail independently. Use `--json` or `--yaml` to inspect each result.

## Startup and restore {#startup}

Startup commands queue a background check, including with `--no-wait`. If a guest boots slowly and the connection fails before the first sample, the worker can retry within its deadline. It releases its locks between attempts and rereads the clock policy each time. For a script that depends on the correct date, wait for guest readiness and run `barn time sync` before the date-sensitive command.

Automatic correction normally requires an offset above two seconds. After a [snapshot restore](../snapshot/#roll-back), Barn uses 500 ms and checks the guest hardware clock (RTC) against current host UTC at whole-second precision. Disabled nodes keep their pending restore check. Cold boot still initializes the RTC from the host. For a date test, start the guest first and then set the test date.

New guests use a dedicated VirtIO port. After upgrading from 1.6, run `barn up` to install the guest helper. Already-running VMs can use management SSH until their next cold boot adds the port. The fallback needs Python 3 and passwordless sudo. Check each result's `transport` field.

## Scheduled checks and opt-out {#auto}

```bash
barn time auto disable meta
barn time auto status
barn time auto enable meta

barn time auto disable
barn time auto enable
```

One user task covers registered Linux deployments. It runs under launchd on macOS or the systemd user manager on Linux. The task checks for resume every minute and normally measures running guests every five minutes. `ssh`, `exec` and `provision` can request an overdue check without waiting for it. Barn detects sleep when the host's clocks that include and exclude suspend diverge.

The global switch wins over individual preferences. Exceptions survive restart and snapshot restore. They are registered by Barn home ID, so they follow a moved home through its old-path link. A 1.7.0 downgrade needs the migration sequence in the release notes. Disabling waits for an in-flight automatic adjustment to finish. If scheduler registration fails, `time auto enable` returns a nonzero status and retains the policy. Inspect `barn time auto status` and retry in a session with a working user scheduler. Command-triggered checks remain available with an enabled policy.

On a Linux host without a user systemd bus, `barn --json time auto status` still returns the saved policy. Check `active` and `scheduler_error` to find out whether the timer runs. A successful status query alone does not establish that the scheduler is available. A failed timer change returns a nonzero exit code.

## Guest NTP {#ntp}

Barn leaves guest NTP configuration unchanged. Stop other time services separately before testing a deliberate clock offset. If a synchronized NTP source repeatedly undoes a correction, Barn reports `source-conflict`. Align NTP with the host or explicitly run `barn time sync`. A Barn correction alone does not make an NTP service report synchronized.

## Implementation {#implementation}

[command_time.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/cmd/barn/command_time.go) · [time.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/time.go) · [VirtIO](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/timesync/virtio.go) · [timejob](https://github.com/pgsty/barn/tree/637bec036c89300590899e25416ccb90aaae791e/internal/timejob) · [time_test.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/time_test.go)
