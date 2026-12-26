---
title: Linux 快照与磁盘用量
linkTitle: 快照与存储
description: 在线保存虚拟机磁盘，校验快照，原地回滚指定节点，查看宿主机上的磁盘用量。
weight: 25
date: 2026-12-13
lastmod: 2026-12-26
---

在 Linux 客机里试验前，先保存一份快照。保存时可以保持开机。回滚时先停止快照里的节点，在原虚拟机上恢复磁盘，再启动这些节点。

## 回滚一个节点 {#roll-back}

```bash
barn snapshot save baseline meta
barn snapshot verify baseline
barn stop meta
barn snapshot restore baseline --dry-run
barn snapshot restore baseline
barn start meta
```

`baseline` 是自取的名字。在当前 `BARN_HOME` 中，每份快照的名称都要唯一。名称由 1 到 63 个小写英文字母、数字或连字符组成，首尾只能是字母或数字。上例只回滚 `meta`。保存时省略节点列表会选中整个已应用的部署。恢复时沿用快照保存的节点组，整组一起回滚。保存了整个部署的快照还要求部署成员保持不变。

**请保留原虚拟机、密钥和缓存的基础镜像。** 快照属于当前 Barn 目录。`purge` 会删除这个目录里由 Barn 管理的快照，`nuke` 会在当前用户发现的所有部署里做同样的事。恢复前请勿执行这两个命令。

## 命令 {#commands}

| 命令 | 局部选项 | 效果 |
|---|---|---|
| `barn snapshot save NAME [node...]` | `-d` / `--dry-run` | 保存磁盘状态。运行中的节点继续运行，已关机的节点保持关机。 |
| `barn snapshot list` | 无 | 列出快照。记录损坏时可能只列出部分快照，并以非零状态退出。 |
| `barn snapshot show NAME` | 无 | 查看节点身份、镜像、文件、排除的共享目录和当前恢复阻塞项。 |
| `barn snapshot verify NAME` | 用 `--all` 代替名称可检查全部快照 | 不停机检查兼容性、SHA-256 摘要、磁盘结构和基础镜像。任一检查失败都会返回非零退出码。 |
| `barn snapshot restore NAME` | `-d` / `--dry-run`、`-y` / `--yes`、`--expect-plan HASH`、`--restore-persistent` | 原地替换快照内节点的磁盘，完成后保持关机。 |
| `barn snapshot delete NAME` | `-d` / `--dry-run`、`-y` / `--yes`、`--expect-plan HASH` | 删除这份快照，保留虚拟机当前的磁盘。 |
| `barn snapshot quarantine ID` | `-d` / `--dry-run`、`-y` / `--yes`、`--expect-plan HASH` | 将损坏记录移至 `BARN_HOME/snapshot-quarantine/ID`，保留文件。 |
| `barn df` | `--details` | 按类别汇总存储用量。加上明细选项后，按实际分配的字节数降序列出文件。 |
{.wide .expand}

开关默认都关闭。预览选项 `-d` / `--dry-run` 与确认选项 `-y` / `--yes` 不能同时使用。`--dry-run` 会检查条件并报告范围，保留现有磁盘和快照。交互式恢复、删除或隔离会先预览再确认，非交互式执行要加 `--yes`。`--expect-plan` 默认不指定，传入上次预览的哈希后，计划变化会阻止执行。

## 快照覆盖范围 {#scope}

Barn 保存系统盘的写入层、所有挂载的数据盘（含持久盘）、cloud-init 种子和已有的 UEFI 变量。快照引用原基础镜像，不保存内存、进程和宿主机共享目录里的文件。恢复后沿用当前 CPU 和内存配置。更换受保护的虚拟机或执行会改变快照磁盘映射的操作前，需要先删除相关快照。

在线保存要求客机 SSH 可用，且 QEMU 支持在线备份。用 `barn doctor` 检查宿主机。无法在线保存时，先停止目标节点。每台虚拟机的在线快照具有崩溃一致性。需要整个数据库集群处于同一恢复点时，请先暂停应用写入，在各节点间协调检查点。

## 在脚本中恢复 {#script}

下例假设快照只包含 `meta`，且没有持久盘。先查看预览中的 `persistent_disks` 和磁盘清单。有持久盘时，非交互式恢复还需显式传入 `--restore-persistent`。只有在接受持久盘上的数据一起回滚时才加这个选项。

```bash
set -eu
barn stop meta
plan=$(barn --json snapshot restore baseline --dry-run)
hash=$(printf '%s\n' "$plan" | jq -er '.plan_hash | select(length > 0)')
barn snapshot restore baseline --yes --expect-plan "$hash"
barn start meta
barn time sync meta
```

计划校验失败后，请重新预览。启动时会在后台检查时间，最后的 [time sync](../time/#commands) 会等到本次校时完成再继续。

## 损坏的快照 {#damage}

运行 `barn --json snapshot verify --all`。即使命令返回非零退出码，也要查看 `checks` 中的逐项结果。一份记录损坏时，仍可单独查看和恢复健康的快照。对文件损坏的记录，从 `checks[].id` 取出 UUID，先用 `barn snapshot quarantine ID --dry-run` 预览隔离范围。基础镜像缺失或客机不兼容需要单独处理。Barn 会拒绝隔离完好的快照或无法识别的目录结构。隔离文件会在 `purge` 和 `nuke` 后保留，但失去对节点和缓存镜像的引用保护。

## 查看磁盘用量 {#barn-df}

`barn df` 可以在虚拟机运行时只读检查当前目录，跳过 `mac/` 和符号链接。`VIRTUAL` 汇总 qcow2 虚拟容量。`FILE SIZE` 包含稀疏文件的空洞。`ALLOCATED` 按文件系统分配的块统计，同一个 inode 只算一次。克隆文件可能共享磁盘块，删除文件实际释放的空间可能更少。用 `barn --json df --details` 查看字节数和检查警告。

## 实现依据 {#implementation}

[command_snapshot.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/cmd/barn/command_snapshot.go) · [snapshot_plan.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/snapshot_plan.go) · [snapshot_verify_test.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/snapshot_verify_test.go) · [transaction_test.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/snapshot/transaction_test.go) · [usage_test.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/usage_test.go)
