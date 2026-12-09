---
title: 平台与限制
linkTitle: 平台与限制
description: Barn 能在哪些宿主上运行、支持哪些客机，以及规划实验环境前值得了解的限制。
weight: 10
lastmod: 2026-12-09
icon: fa-solid fa-laptop-code
---

本页回答三个问题：Barn 能否在你的机器上运行、能启动哪些客机系统、有哪些限制可能影响你的实验环境。Barn 面向本地开发和测试，不用于承载生产服务。

## 适用版本 {#documentation-baseline}

下表列出 **Barn 1.6.0** 支持的平台。运行 `barn version` 可查看本机安装的版本。Linux 镜像目录可通过 `barn update` 独立更新。另见 [1.6.0 发布说明](/zh/release/1.6.0/)和[命令选项的版本记录](../../reference/commands/#versions)。

## 宿主 {#hosts}

| 宿主 | Linux 客机 | macOS 客机 |
|---|---|---|
| Apple Silicon 上的 macOS | 支持，QEMU 8.2.1+ 与 HVF | 支持，宿主需 macOS 27 及以上和 `Barn.app` |
| Intel 上的 macOS | 支持，QEMU 8.2.1+ 与 HVF | 不支持 |
| `amd64` 或 `arm64` 上的 Linux | 支持，QEMU 6.2+ 与 KVM，以及 NetworkManager 或 systemd-networkd | 不支持 |
| Windows | 没有原生版本，请在 Linux 宿主上运行 Barn（[可选方案](/zh/blog/design/windows-host-boundary/)） | 不支持 |
{.platform-table .wide .expand}

发布的二进制覆盖全部四个 macOS 与 Linux 目标平台；日常的真机虚拟化测试在 Apple Silicon Mac 和 `amd64` Linux 上进行。`barn doctor` 检查宿主是否就绪，`barn setup --dry-run` 显示 Barn 将要安装的内容。

## Linux 客机 {#linux-guests}

内置镜像目录提供九个发行版家族，除特别注明外均提供两种 CPU 架构的镜像。1.6.0 新建的环境默认使用 Debian 13。Barn 1.4.0 用户可用 `barn init -I d13` 选择同一镜像。

| 发行版 | 名称 | 架构 | 说明 |
|---|---|---|---|
| Debian 13 | `d13` | `amd64`、`arm64` | 1.6.0 的默认镜像 |
| Debian 12 | `d12` | `amd64`、`arm64` | |
| Ubuntu 26.04 LTS | `u26` | `amd64`、`arm64` | |
| Ubuntu 24.04 LTS | `u24` | `amd64`、`arm64` | |
| Ubuntu 22.04 LTS | `u22` | `amd64`、`arm64` | 已弃用 |
| Rocky Linux 10 | `el10` | `amd64`、`arm64` | |
| Rocky Linux 9 | `el9` | `amd64`、`arm64` | |
| Rocky Linux 8 | `el8` | `amd64`、`arm64` | 已弃用；其 `arm64` 镜像的 64 KiB 页内核无法在 HVF 上运行，因此在 Apple Silicon 上走软件模拟 |
| CentOS 7 | `el7` | `amd64` | 已弃用，已停止维护；仅限原生 `amd64` Linux 宿主 |
{.wide .expand}

已弃用的镜像仍可运行，用于兼容性测试，但对它们的支持正在逐步退出。确切版本、别名以及镜像目录的更新方式见 [Linux 镜像](../../reference/images/)。

限制：

- **每个用户一套实验环境。** 所有节点位于同一个私有 `/24`，节点数量只受该网段可用地址数和宿主内存限制。
- **每套环境一种客机架构。** 另一种架构的客机通过 QEMU TCG 软件模拟运行，适合兼容性测试，但速度慢得多，不要用来测性能。
- **宿主目录共享依赖 9p。** `vm_shares` 通过 Virtio-9p 挂载宿主目录，需要 QEMU 和客机内核都支持 9p。不支持时改用 SSH 复制文件（见[存储与访问](../../start/storage/)）。
- **没有快照和挂起。** `barn stop` 关闭客机，`barn start` 重新启动，不保存客机内存状态。

## macOS 客机 {#macos-guests}

`barn mac` 需要运行 macOS 27 及以上的 Apple Silicon Mac、一个已登录的桌面会话，以及与 CLI 同一版本的 `Barn.app`。它不使用 QEMU，也不使用 Linux 实验环境的宿主网络，不需要 `sudo`。客机运行 macOS 27。全新安装的 Barn 1.6.0 默认选择 macOS 27.2.1（`26B131`）。可以选用兼容的本地 IPSW，也可以用 `barn mac image update` 选择更新的基础镜像。

限制：

- **每台 Mac 最多同时运行两台。** Apple 的框架限制同一台 Mac 上所有应用合计最多同时运行两台 macOS 虚拟机，正在安装的基础镜像也算一台。停止状态的虚拟机数量不限。
- **磁盘空间。** 第一台虚拟机需要约 65 GiB 空闲空间，用于存放 Apple 恢复镜像和基础安装。[详情](../../start/macos/#requirements)
- **框架能力。** 不支持 USB 直通、虚拟机快照和挂起/恢复；macOS 可能限制在虚拟机内登录 Apple 账户。

Mac 虚拟机与 Linux 实验环境相互独立：`barn status`、`barn destroy`、`barn purge` 都不会碰它们，请改用 `barn mac ls` 和 `barn mac doctor`。[macOS 虚拟机指南](../../start/macos/)

## 你的数据 {#data-and-lifecycle}

Barn 的虚拟机就是用来重建的。`recreate` 会替换根盘，`destroy` 会删除根盘，只有标记为 `persistent: true` 的数据盘能在两者之后保留。无法重新生成的内容，请放在宿主上或纳入版本控制。[各操作保留哪些数据](../../start/storage/#what-survives-each-operation)
