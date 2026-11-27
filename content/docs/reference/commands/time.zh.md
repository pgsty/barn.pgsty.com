---
title: 客机时间同步
linkTitle: 时间同步
description: 测量 Linux 客机与宿主的时差，并启用可选的定时校准。
weight: 35
date: 2026-11-19
---

Barn 1.3.0 引入了 `barn time` 命令，用于测量并同步 Linux 客机时钟。本页说明该命令在 Barn 1.4.0 中的行为。[版本记录](/zh/docs/reference/commands/#versions)所有命令继承[全局选项](/zh/docs/reference/commands/#global-options)。

Barn 以宿主系统时间为基准，通过管理 SSH 操作，客机可以保持断网。官方 Linux 镜像已具备所需的 Python 3 和免密 sudo。客机脚本支持 Python 3.6 及以上版本。这些命令管理 `BARN_HOME` 所选部署中的 Linux 客机。

## 测量与校准时钟 {#commands}

```bash
barn time status
barn --json time status meta node-1
barn time sync
barn time sync meta node-1 --timeout 30s
```

省略节点名时检查整个已应用部署；在部署锁下收敛运行态后，跳过已关机、已退出和未创建的节点。偏差为正表示客机比宿主快。结果包含偏差、往返耗时一半所代表的不确定度，以及调整前采集的 NTP 同步状态、服务名与时间源。

`sync` 强制调整时钟，允许向前或向后调整。向后调整会使应用看到的系统时间回退；客机运行对时间敏感的负载时，应明确选择执行时机。Barn 校验虚拟机进程、实例 SSH 身份和客机就绪标记，在认证后采样三次，选择往返耗时最短的一次，利用客机单调时钟补偿传输耗时，并在设置后重新测量。

三次往返均超过 250ms 时测量失败；设置后的剩余偏差超过 500ms 时校验失败。某个节点失败后，其他节点继续执行。失败时返回非零退出码并列出逐节点错误；跳过关机节点不算失败。

| 命令 | 参数 | 默认值 | 含义 | 可用版本 |
|---|---|---|---|---|
| `time status [node...]` | `--timeout` | `1m` | 整次操作的期限，范围为 `1s` 至 `10m` | 1.3.0 |
| `time sync [node...]` | `--timeout` | `1m` | 整次操作的期限，范围为 `1s` 至 `10m` | 1.3.0 |
{.wide .expand}

所有命令都接受 `--json`、`--yaml` 等 [全局输出参数](/zh/docs/reference/commands/#global-options)。

## 启动时检查 {#startup}

`up`、`start`、`restart` 等启动命令会在返回前检查所选且已就绪的客机，偏差超过两秒时校准。失败写入生命周期结果顶层的 `warnings[]`，代码为 `time_sync`；管理 SSH 的就绪含义保持一致。`--no-wait` 跳过检查。随后执行 `barn provision`，其顺序位于校时检查之后，但客机中已启用的服务可能在启动过程中更早运行。

## 定时检查 {#auto}

使用已安装的程序，或其他长期保留的可执行文件路径：

```bash
barn time auto enable
barn time auto status
barn --json time auto status
barn time auto disable
```

启用时记录可执行文件路径、`BARN_HOME` 和 `PATH`；移动程序或更换数据目录后，应重新执行 enable。每个 Unix 用户使用一个显式启用的定时任务，检查所有运行中的 Linux 客机，不依赖当前目录或清单文件。

| 宿主 | 调度机制 | 任务文件 |
|---|---|---|
| macOS | launchd 日历任务 | `~/Library/LaunchAgents/com.pgsty.barn.time.plist` |
| Linux | systemd 用户 timer 和 oneshot service | `${XDG_CONFIG_HOME:-~/.config}/systemd/user/barn-time-sync.{timer,service}` |

每分钟检查一次；日历调度会在宿主恢复后补跑错过的事件，不会主动唤醒宿主。对应用户会话或管理器需要仍在运行。每次调用最多运行 45 秒，随后退出；部署繁忙时跳过，等待后续检查。部署锁防止校时操作重入，并避免与生命周期操作交错。

自动检查仅校准超过两秒的偏差。如果校准后十分钟内客机连续运行期间偏差再次出现，且客机 NTP 报告已同步，Barn 会报告 `source-conflict` 并暂停该节点的自动校准；宿主休眠、虚拟机挂起和客机重启会通过客机单调时钟区分，因此连续休眠恢复仍会正常校准。出现冲突时应将 NTP 时间源与宿主统一，或显式执行 `barn time sync`；后续检查发现偏差回到阈值内或客机重启时也会解除冲突。

status 分别显示任务文件是否安装、系统调度是否已激活，并展示 `$BARN_HOME/time-last.json` 中的最近一次定时检查结果，新结果覆盖旧结果。校准历史保存在 `$BARN_HOME/time-sync.json`，在销毁节点或整个部署时同步清理，`barn purge` 也会一并删除 `time-sync.json` 与 `time-last.json`。disable 会停止任务并删除其管理的任务文件，手动校时和启动检查仍然可用。

## 宿主 NTP 与离线 Pigsty {#ntp}

时钟对齐与 NTP 同步是两个独立结果。直接校准时钟不会建立 NTP 时间源，也不保证 `node_timex_sync_status` 变为 `1`。

离线实验环境需要持续同步时，可在宿主启用 NTP 服务，让客机 Chrony 指向宿主稳定的虚拟网络地址。macOS 自带 `sntpd`，默认禁用；Linux 可以使用 chronyd 提供服务。服务端应允许在上游不可达时使用本地时钟，并将访问限定在预期实验网络内。

Pigsty 部署 NODE 时会重新生成 Chrony 配置，应在 Pigsty 清单中设置 `node_ntp_servers`，指向预期且可达的时间源。Barn 将宿主和客机 NTP 配置交由管理员管理。Chrony 已提供持续同步后，可以关闭 Barn 定时任务，同时保留手动校时能力。

## 实现依据 {#implementation}

[command_time.go](https://github.com/pgsty/barn/blob/v1.4.0/cmd/barn/command_time.go) · [timesync](https://github.com/pgsty/barn/tree/v1.4.0/internal/timesync) · [timejob](https://github.com/pgsty/barn/tree/v1.4.0/internal/timejob)

发布源码与 1.1.0–1.4.0 的变化见[版本基线](/zh/docs/reference/commands/#versions)。
