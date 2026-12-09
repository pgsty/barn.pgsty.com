---
title: 宿主网络命令
description: 检查、安装、修复和移除让 Linux 节点彼此互通的固定 IP 网络。
weight: 60
date: 2026-11-11
lastmod: 2026-12-09
---

每个 Linux 节点都有两张网卡：一张经 QEMU 内置 NAT 访问互联网，另一张接入固定的 `/24` 网段，宿主和其他节点通过清单中写明的地址访问它（见[为什么是两张网卡](/zh/blog/design/fixed-ip-two-nics/)）。这些命令管理第二个网络在宿主侧的部分：macOS 上是 `socket_vmnet`，Linux 上是 `barn0` 网桥。`barn setup` 和在终端中首次执行的 `barn up` 会自动安装它（见[宿主准备](../setup/#barn-setup)）；检查、修复、调整或移除它时再用这些命令。

宿主上所有 Linux 客机共用一个网络，原生 Mac 虚拟机另有自己的网络。`install` 和 `uninstall` 先打印需要提权的计划，在终端中会先询问再执行。没有终端或使用 `--json`、`--yaml` 时只打印计划；`--yes` 不经询问直接执行，不过 `sudo` 仍可能要求输入密码。

`barn network` 也可以写作 `n` 或 `net`。所有命令都接受[全局选项](/zh/docs/reference/commands/#global-options)；**可用版本** 列从 1.1.0 起标注各选项的可用版本（见[版本基线](/zh/docs/reference/commands/#versions)）。

## `barn network status` {#barn-network-status}

```text
barn network status [flags]
```

显示后端、已安装的 CIDR、归属、健康状态，以及生命周期命令在改动前检查的预检结果。本命令只读。`--cidr` 按预期子网检查，省略时检查已安装的子网。结果为 `partial` 或 `invalid` 时，请参阅[故障排查](../../../start/troubleshooting/#network-is-partial-or-invalid)。

在 Linux 上，1.5.0 检查 KVM 访问权限、网桥所需组件和已配置的私网。完整的 QEMU 能力检查请运行 [`barn doctor`](../setup/#barn-doctor)。

别名：`st`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-c, --cidr string` | 可选的预期私有 `/24`；省略时检查已安装子网 | 1.1.0 |
{.wide .expand}

```bash
barn network status
barn --json network status --cidr 10.10.10.0/24
```

## `barn network install` {#barn-network-install}

```text
barn network install [flags]
```

按 `--cidr` 安装或修复后端：macOS 上是 `socket_vmnet`，可选 `host` 或 `shared` vmnet 模式；Linux 上通过当前活动的网络管理器配置 `barn0`，只接受 `host`。已有网络必须与所选子网和模式一致，修改任一项之前先用 `status` 检查。

全新的 Mac 请改用 `barn setup`。首次安装需要锁定版本的 `socket_vmnet` 压缩包和新的 vmnet 接口 UUID，这两者由 setup 提供；不同时提供 `--archive` 和 `--interface-id` 时，`network install` 以退出码 `3` 失败，原因为 `network_absent`，并建议执行 `barn setup`。这两个选项仅适用于 macOS。

别名：`i`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-a, --archive string` | macOS 专用：锁定版本的本地 `socket_vmnet` 压缩包，仍需通过摘要校验 | 1.1.0 |
| `-c, --cidr string` | 规范的 RFC1918 IPv4 `/24` 子网；模板与网络安装默认 `10.10.10.0/24` | 1.1.0 |
| `-i, --interface-id string` | macOS 专用：持久化的 vmnet UUID | 1.1.0 |
| `-m, --mode string` | macOS 的 `socket_vmnet` 模式：`host`（默认）或 `shared` | 1.1.0 |
| `-y, --yes` | 确认并执行显示的计划；系统 `sudo` 仍可能要求密码 | 1.1.0 |
{.wide .expand}

```bash
barn network install --json
barn network install --cidr 10.10.10.0/24 --yes
```

### macOS 互联网共享 {#macos-internet-sharing}

开启互联网共享时也可以安装或修复网络，前提是其 vmnet 配置既没有设置自定义子网地址，也没有设置掩码。预览时若无法读取这些配置，会注明这一点，Barn 在你批准后、写入网络文件或重启 `socket_vmnet` 之前再检查。子网与现有网卡、路由或节点地址冲突时，预览阶段就会阻止该计划。批准后若发现配置不可读、存在冲突或只设置了其中一项，操作会在改动宿主之前停止。

## `barn network uninstall` {#barn-network-uninstall}

卸载前会检查当前用户在其他目录中的部署和孤儿 QEMU。仍有客机在运行或无法核对占用状态时，Barn 会停止卸载。用 `barn ps` 定位占用者。

```text
barn network uninstall [flags]
```

移除 Barn 管理的网络配置，并恢复安装时记录的宿主设置。请先停止 Linux 节点；只要有节点在运行，卸载就会拒绝执行。终端提问 `Remove the Barn network? [y/N]` 默认为否。虚拟机磁盘和原生 Mac 虚拟机的网络保持原样。

别名：`u`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-y, --yes` | 确认并执行显示的计划；系统 `sudo` 仍可能要求密码 | 1.1.0 |
{.wide .expand}

```bash
barn stop
barn network uninstall --json
barn network uninstall --yes
```

## 实现依据 {#implementation}

1.5.0 的状态检查见 `cmd/barn/command_network.go` 和 `internal/doctor/network.go`。
