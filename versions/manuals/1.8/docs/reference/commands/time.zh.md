---
title: Linux 客机时钟
linkTitle: 时间同步
description: 检查客机相对宿主机的时间偏差，立即校时，或在日期测试期间关闭单节点同步。
weight: 35
date: 2026-11-19
lastmod: 2026-12-26
---

如果测试时要把日期调到过去或将来，请先关闭目标节点的自动校时，并单独检查[客机里的 NTP](#ntp)。在 Barn 1.8.0 中，macOS 和 Linux 宿主机默认都为 Linux 客机自动校时。

## 测量与校准时钟 {#commands}

```bash
barn time status meta
barn --json time status meta node-1
barn time sync meta --timeout 30s
barn time auto status
```

| 命令 | 效果 |
|---|---|
| `barn time status [node...]` | 实时测量相对宿主机的偏差、采样不确定度和客机 NTP 状态。 |
| `barn time sync [node...]` | 立即将客机时间向前或向后调整到宿主机时间，随后验证。关闭自动校时后仍可使用。 |
| `barn time auto status` | 显示用户级开关、当前目录的节点例外、定时任务状态和最近检查记录。此命令不会重新采样。 |
| `barn time auto disable [node...]` | 省略节点名时，关闭当前用户所有部署的自动校时。指定节点名时，只排除当前目录里的这些节点。 |
| `barn time auto enable [node...]` | 省略节点名时，开启全局校时并保留原有例外。指定节点名时，取消这些节点的例外。策略开启时会触发一次后台检查。 |
{.wide .expand}

`status` 和 `sync` 接受 `--timeout`，控制全部选中节点共用的总超时，默认 `1m`，范围为 `1s` 到 `10m`。省略节点名时，选中当前已应用的部署。已关机节点会跳过，无法连接的节点单独报告失败。用 `--json` 或 `--yaml` 查看逐节点结果。

## 启动和恢复 {#startup}

启动类命令会在后台检查时钟，带 `--no-wait` 也会触发。客机启动较慢、首次采样前连接失败时，后台任务会在超时前有限重试。重试之间会释放锁，每次都重新读取校时策略。脚本若依赖准确时间，请在客机就绪后显式运行 `barn time sync`，再执行依赖日期的命令。

平时自动校正的门槛是偏差超过两秒。[恢复快照](../snapshot/#roll-back)后门槛是 500 毫秒，还会按硬件时钟（RTC）的整秒精度核对当前宿主机 UTC 时间。关闭自动同步时，待检查标记会保留。冷启动仍会用宿主机时间初始化 RTC。做日期测试时，请先启动客机，再设置测试日期。

新客机使用专用 VirtIO 端口。从 1.6 升级后执行 `barn up` 安装客机助手。正在运行的虚拟机可以继续通过管理 SSH 校时，下次冷启动时才会添加端口。SSH 回退需要 Python 3 和免密 sudo。查看各节点结果的 `transport` 字段可确认传输方式。

## 定时检查与关闭同步 {#auto}

```bash
barn time auto disable meta
barn time auto status
barn time auto enable meta

barn time auto disable
barn time auto enable
```

每位用户共用一个任务，覆盖已登记的 Linux 部署。macOS 使用 launchd，Linux 使用 systemd 用户服务。任务每分钟检查一次宿主机是否刚从休眠中恢复，平时每五分钟测量一次运行中的客机。`ssh`、`exec` 和 `provision` 也可触发到期检查，无需等校时完成。Barn 对比包含休眠时长和排除休眠时长的两种宿主机时钟来识别唤醒。

全局开关优先。节点例外在重启和恢复快照后继续有效，并按 Barn home ID 注册，因此迁移 home 后仍能沿旧路径链接找到。降级到 1.7.0 时请按发布说明迁移。关闭同步会等已开始的自动校时完成。注册定时任务失败时，`time auto enable` 会保留已设置的策略，并以非零状态退出。请用 `barn time auto status` 检查，在用户调度器正常运行的会话里重试。策略开启时，命令触发的检查仍然有效。

在没有 systemd 用户总线的 Linux 宿主机上，`barn --json time auto status` 仍可返回已保存的策略。要判断定时器是否正常运行，请同时检查 `active` 和 `scheduler_error`。查询成功只能说明读取到了状态。实际更改定时器失败时，命令会返回非零退出码。

## 客机 NTP {#ntp}

Barn 不修改客机里的 NTP 配置。故意偏移时钟前，请另行停用客机中的其他校时服务。如果已同步的 NTP 时间源反复抵消校时，Barn 会报告 `source-conflict`。请让 NTP 与宿主机采用一致的时间源，或显式运行 `barn time sync`。单次校时不会让 NTP 服务显示为已同步。

## 实现依据 {#implementation}

[command_time.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/cmd/barn/command_time.go) · [time.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/time.go) · [VirtIO](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/timesync/virtio.go) · [timejob](https://github.com/pgsty/barn/tree/637bec036c89300590899e25416ccb90aaae791e/internal/timejob) · [time_test.go](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/time_test.go)
