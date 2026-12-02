---
title: 客机时间同步
linkTitle: 时间同步
description: 以宿主时钟为基准测量并校准 Linux 客机时钟，并可启用定时检查。
weight: 35
date: 2026-11-19
lastmod: 2026-12-02
---

宿主休眠或虚拟机暂停期间，客机并不运行，它的时钟因此落后于宿主；离线实验环境里，客机 NTP 没有时间源来纠正偏差。`barn time` 以宿主时钟为基准测量每台 Linux 客机，并通过管理 SSH 直接设置客机时钟，客机断网时同样有效。Barn 在三个时机检查时钟：执行 `barn time sync` 时；`up`、`start`、`restart`、`reload`、`recreate` 使客机就绪时；以及显式启用后，由系统定时任务每分钟检查一次。

客机端需要 Python 3.6 及以上版本和免密 `sudo`。`barn time` 是 1.3.0 新增的命令（见[版本基线](/zh/docs/reference/commands/#versions)），作用于 `BARN_HOME` 所选的部署，并接受[全局选项](/zh/docs/reference/commands/#global-options)。

## 测量与校准时钟 {#commands}

```bash
barn time status
barn --json time status meta node-1
barn time sync
barn time sync meta node-1 --timeout 30s
```

`status` 只测量；`sync` 将客机时钟向前或向后设为宿主时间，然后重新测量。不指定节点名时，两者都覆盖整个已应用部署，并跳过已关机、已退出和未创建的节点，跳过不算失败。结果包含偏差（正值表示客机比宿主快）、不确定度（往返耗时的一半），以及调整前采集的客机 NTP 同步状态、服务名和时间源。

向后调整会让应用看到的系统时间同样回退，客机运行时间敏感的负载时，请谨慎选择执行时机。

| 命令 | 参数 | 默认值 | 含义 | 可用版本 |
|---|---|---|---|---|
| `time status [node...]` | `--timeout` | `1m` | 整次操作的期限，范围为 `1s` 至 `10m` | 1.3.0 |
| `time sync [node...]` | `--timeout` | `1m` | 整次操作的期限，范围为 `1s` 至 `10m` | 1.3.0 |
{.wide .expand}

Barn 先校验虚拟机进程、实例 SSH 身份和客机就绪标记，再采样三次，取往返耗时最短的一次，并用客机单调时钟补偿传输耗时。三次往返均超过 250 ms 时测量失败；调整后偏差仍超过 500 ms 时 `sync` 失败。各节点独立判定，失败逐节点报告，只要有失败，命令就以非零退出码结束。

## 启动时检查 {#startup}

`up`、`start`、`restart`、`reload`、`recreate` 在返回前检查它们启动到就绪状态的客机，偏差超过两秒即校准，因此随后执行的 `barn provision` 看到的已是校准后的时间；客机中已启用的服务则可能在启动过程中更早运行。检查失败不会让命令失败：失败写入生命周期结果顶层的 `warnings[]`，代码为 `time_sync`，其 `next` 建议对相关节点执行 `barn time sync`。`--no-wait` 跳过这项检查。

## 定时检查 {#auto}

宿主经常休眠，或虚拟机常在两次使用之间保持暂停时，建议启用定时任务：

```bash
barn time auto enable
barn time auto status
barn --json time auto status
barn time auto disable
```

`enable` 为当前 Unix 用户安装定时任务，并记录可执行文件路径、`BARN_HOME` 和 `PATH`。请从已安装的程序执行它；移动 Barn 或改用其他 `BARN_HOME` 后需重新执行。定时任务检查所记录 `BARN_HOME` 下所有运行中的 Linux 客机，与当前目录和清单无关。

| 宿主 | 调度机制 | 任务文件 |
|---|---|---|
| macOS | launchd 日历任务 | `~/Library/LaunchAgents/com.pgsty.barn.time.plist` |
| Linux | systemd 用户 timer 和 oneshot service | `${XDG_CONFIG_HOME:-~/.config}/systemd/user/barn-time-sync.{timer,service}` |

每分钟检查一次，每次最长 45 秒，只校准超过两秒的偏差；其他 `barn` 命令持有部署锁时跳过该部署。宿主恢复后会补跑错过的检查，但定时任务不会唤醒宿主，并且需要该用户的 launchd 会话或 systemd 用户管理器处于运行状态。

如果校准后十分钟内，客机持续运行、NTP 报告已同步，偏差却再次出现，说明客机的 NTP 时间源与宿主不一致。Barn 会报告 `source-conflict` 并停止自动校准该节点，避免双方反复拉扯时钟。宿主休眠、虚拟机暂停和客机重启不计入冲突，客机单调时钟可以区分这些情况。要解除冲突，可让客机 NTP 时间源与宿主一致，或执行 `barn time sync`；偏差回到阈值以内或客机重启也会解除冲突。

`status` 显示任务文件是否已安装、调度器是否已激活，以及 `$BARN_HOME/time-last.json` 中的最近一次结果，每次运行都会覆盖它。校准历史保存在 `$BARN_HOME/time-sync.json`；销毁节点或部署时 Barn 会同步清理，`barn purge` 会将它与 `time-last.json` 一并删除。`disable` 停止定时任务并删除其任务文件，手动校时和启动检查照常可用。

## 宿主 NTP 与离线 Pigsty {#ntp}

`barn time` 能校准时钟，但不会给客机提供 NTP 时间源，因此 Pigsty 的 `node_timex_sync_status` 不一定会变为 `1`。离线实验环境需要持续同步时，请由宿主提供时间服务：macOS 自带 `sntpd`（默认禁用），Linux 可以用 chronyd。让服务端在上游不可达时回退到本地时钟，并只允许实验网络访问。Pigsty 部署 NODE 时会重写 Chrony 配置，因此请在 Pigsty 清单的 `node_ntp_servers` 中让客机指向宿主在实验网段 `/24` 上的 `.1` 地址。Chrony 能持续同步客机后，可以关闭 Barn 定时任务，保留 `barn time sync` 用于手动校准。

## 实现依据 {#implementation}

[command_time.go](https://github.com/pgsty/barn/blob/v1.4.0/cmd/barn/command_time.go) · [timesync](https://github.com/pgsty/barn/tree/v1.4.0/internal/timesync) · [timejob](https://github.com/pgsty/barn/tree/v1.4.0/internal/timejob)
