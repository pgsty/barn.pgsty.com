---
title: Debian 与 Ubuntu 双架构镜像验收
linkTitle: 2026-12-26 镜像验收
description: Debian 12、13 和 Ubuntu 22.04、24.04、26.04 的双架构镜像已发布。记录包含启动测试、实测内核、镜像摘要和签名目录的验收结果。
date: 2026-12-26
weight: 56
categories: [Design]
tags: [images, Debian, Ubuntu]
icon: fa-solid fa-compact-disc
---

`d12`、`d13`、`u22`、`u24` 和 `u26` 的 amd64、arm64 镜像已于 2026 年 12 月 26 日进入 `stable` 通道。默认镜像仍是 Debian 13。Ubuntu 22.04（`u22`）保留 `deprecated` 状态，另外四个系列均为 `supported`。

## 上游原盘与离线构建 {#inputs}

Debian 的两种架构均使用 `generic` 原盘。我们逐一核对了 Debian 的 SHA-512 清单，并将原盘的 SHA-256 摘要锁定在构建矩阵中。Ubuntu 使用正式发布的服务器云镜像，先验证 Canonical 对 SHA-256 清单的签名，再按清单校验原盘。

| 实测系统 | 上游校验清单 | Barn 镜像引用 | `xfsprogs` |
|---|---|---|---|
| Debian 12.15 | [20261217-2695](https://cloud.debian.org/images/cloud/bookworm/20261217-2695/SHA512SUMS) | `d12@20261217.2695.1` | `6.1.0-1` |
| Debian 13.8 | [20261217-2695](https://cloud.debian.org/images/cloud/trixie/20261217-2695/SHA512SUMS) | `d13@20261217.2695.1` | `6.13.0-2+deb13u1` |
| Ubuntu 22.04.5 LTS | [20261213](https://cloud-images.ubuntu.com/releases/jammy/release-20261213/SHA256SUMS) | `u22@20261213.0.1` | `5.13.0-1ubuntu2.2` |
| Ubuntu 24.04.5 LTS | [20261213](https://cloud-images.ubuntu.com/releases/noble/release-20261213/SHA256SUMS) | `u24@20261213.0.1` | `6.6.0-1ubuntu2.1` |
| Ubuntu 26.04.1 LTS | [20261212](https://cloud-images.ubuntu.com/releases/resolute/release-20261212/SHA256SUMS) | `u26@20261212.0.1` | `6.18.0-3` |

Debian 按配方离线安装锁定的 XFS 工具及其依赖。Ubuntu 使用 `base` 配方，保留原盘自带的 XFS 工具。每个目标都从原盘完成两次独立构建，定制期间禁用网络。同组两次构建的原盘摘要、配方、工具版本、软件包输入和客机归一化标记一致，生成的 qcow2 文件摘要不同。我们逐份核对了 20 个构建包中的 SPDX 物料清单和 SLSA 来源声明，确认每份记录都与该次构建的输入和制品摘要相符。

构建这 5 份 arm64 镜像时，临时的 libguestfs 环境通过嵌套 KVM 直接启动内核，以缩短检查时间。其中 `d12`、`d13`、`u24` 在读回时超时。重试时，我们只在隔离构建目录里将 `virt-cat` 的超时上限从 300 秒调至 1,200 秒。调整后 `recipe-v1.json` 的 SHA-256 为 `e9b5401d4625ddc77c2758b56bc6497095d15589107dc58406913b0b21f7b23c`。归一化脚本和读回检查保持不变，所有候选镜像均以 UEFI 启动验收。

## 实测镜像 {#artifacts}

每组取首次成功构建的制品。启动测试、候选仓库和正式发布使用的是下表中同一批文件。

| 镜像 | 架构 | 客机内核 | 字节数 | SHA-256 |
|---|---|---|---:|---|
| `d12` | amd64 | `6.1.0-59-amd64` | 761462784 | `bf23911f32b44ef616601428925c3600119eadf690404503a8755246e139e463` |
| `d12` | arm64 | `6.1.0-59-arm64` | 714342400 | `0e10cdca5a777c9c66eecec37b77fbd9594232e1c24bf034fb4172bfeb83d706` |
| `d13` | amd64 | `6.12.122+deb13-amd64` | 540999680 | `f50fccd89ec6f398739834f25d6ba68bbc24269e1a84f86ea6d5ea13fb4a870f` |
| `d13` | arm64 | `6.12.122+deb13-arm64` | 609157120 | `a781c7568129c35df73048a9c8fb6e75e14042e3c313ee8860cab101e5a1e89f` |
| `u22` | amd64 | `5.15.0-208-generic` | 707854336 | `94679e9ce68d2b68648130b078d84f0c4f48d9f5beb03525e4798ba79c1ef603` |
| `u22` | arm64 | `5.15.0-208-generic` | 680656896 | `c281ad083c24c3cebb1334b9c2f4873fcb2d1ba38abb0c2822540aaa3266973a` |
| `u24` | amd64 | `6.8.0-155-generic` | 612499456 | `d0d4d55011d718a5f0d116ad35471abb6a136be0f05bea40dea66ef555a1d25c` |
| `u24` | arm64 | `6.8.0-155-generic` | 609288192 | `41c613320c5cbcf561086f8a0c1ed710d9c3e6ee9de00ab5db733d76eb612796` |
| `u26` | amd64 | `7.0.0-48-generic` | 850919424 | `1fa44f0de55e50953c477e79c54c997cfbcc632a61ceb48503fad3f0f665c042` |
| `u26` | arm64 | `7.0.0-48-generic` | 933822464 | `09dbe51f87a02e89cba7fd41f7c5650986bb67fc66b6f5ca62a5bf7182d2b314` |
{.wide .expand}

## 首次启动与重启 {#acceptance}

5 个 amd64 客机使用 Linux KVM，5 个 arm64 客机使用 Apple Silicon HVF。每台客机都以 UEFI 和 Barn 生成的 NoCloud 配置启动两次。20 次启动中，cloud-init 均顺利完成，Barn 就绪检查均无警告。

- 管理网卡和私有网卡均可通过 SSH 密钥登录 `dba`（UID 88），主组为 `admin`（GID 88）。SSH 生效配置禁用了 root 登录、密码认证和键盘交互认证。
- 默认区域设置为 `C.UTF-8`，`C.UTF-8` 和 `en_US.UTF-8` 均返回 UTF-8 字符集。每次启动后，Barn 都通过 VirtIO 从客机校时服务读取了时钟样本。
- 根文件系统已在 8 GiB 根盘上扩容。我们分别向根文件系统和挂载到 `/data` 的 1 GiB XFS 数据盘写入标记。关机后复用这两块磁盘重启，两个标记都能读回。启动 ID 已变化，机器 ID、SSH 主机密钥和 XFS UUID 保持不变。

arm64 的 `u22` 初次测试因单次 SSH 探测超过 8 秒而中止。测试脚本改为在原有 400 秒就绪期限内重试探测，随后用全新的磁盘跑完首次启动和重启。上述 20 次启动只统计完整通过的测试。

## 仓库验收 {#repository}

本地候选目录 `2026122601` 使用 `candidate` 通道和 `testing` 状态，未签名。仓库通过 `barn repo build` 和 `barn repo verify` 后，CLI 在全新的 `BARN_HOME` 中激活该目录，拉取了全部 10 份镜像，共 7,021,002,752 字节。缓存文件的 SHA-256、字节数和 qcow2 虚拟容量均与实测镜像一致。

候选目录的 SHA-256 摘要为 `5c41c81a10d76849cd46b22dfcd7110cc32980da703caa7c6c7a3ec177882768`。

## 签名与正式发布 {#publication}

发布前，我们从 [国际源](https://repo.pigsty.io/barn/catalog.json) 和 [国内源](https://repo.pigsty.cc/barn/catalog.json) 分别下载 10 份新镜像，核对大小和 SHA-256。公网仓库与内网仓库各自保留了不同的历史版本，因此我们为两者分别构建、校验并签署了目录。两份目录都使用 ML-DSA-87 签名，密钥 ID 为 `583F7D5BAA0D16C5`。

| 目录 | 修订号 | 镜像总数 | 目录 SHA-256 |
|---|---|---:|---|
| 公网 | `2026122602` | 53 | `774845b295c26b5dc5e651eebb00cef7d7475a0d3dbdf7f635298075a30b5dad` |
| 内网 | `2026122603` | 36 | `7125cebc116b3864d45680ef46511619658cd20be9dd84ff94a060b275e28550` |
{.wide .expand}

发布后，我们通过 Barn 从两个公网源各拉取了全部 17 份 `stable` 镜像，每个源共 14,725,873,664 字节。每份文件的大小、SHA-256 和虚拟容量都与签名目录一致。我们也从公网源站和内网仓库分别通过 HTTP 完整读回了这 17 份镜像，逐一核对摘要。

使用 `v1.5.0`、`v1.6.0`、`v1.7.0` 标签构建的客户端均能在全新的 `BARN_HOME` 中验签并激活两个公网源的目录。Barn 1.7.0 内置的目录仍为 `2026121302`，运行 `barn update` 后，默认镜像更新至 `d13@20261217.2695.1`。在新目录中按原版本号和架构查询，公网原有的 43 份镜像和内网原有的 26 份镜像都保留了原来的 SHA-256。

我们将验签后的公网目录原始字节同步到 Barn 源码，更新了内置修订号、日期和 `repo.yaml`。`make catalog-check`、17 份本地实盘的集成测试、`make check` 和 `make release-snapshot` 均通过。本次只发布镜像，未发布新版 CLI。

## 实现与测试依据 {#implementation}

我们在 Barn `569ecf1` 的隔离副本中更新 Debian 输入和矩阵测试，运行了 `make check`、`make release-snapshot` 和 `make catalog-check`，三项检查均通过。两种架构还分别用 Ubuntu 24.04 原盘通过了原生离线定制测试。

[build-official.py](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/packaging/image-pipeline/build-official.py) · [pipeline.py](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/packaging/image-pipeline/pipeline.py) · [normalize-guest.sh](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/packaging/image-pipeline/normalize-guest.sh) · [cloudinit.Render](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/internal/cloudinit/render.go) · [RunVirtIO](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/internal/timesync/virtio.go) · [image-pipeline-native-test.sh](https://github.com/pgsty/barn/blob/569ecf1f4c04f8adb8833b70249158bfc38336c6/tests/image-pipeline-native-test.sh)
