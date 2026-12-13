---
title: Debian 12 与 13 镜像验收
linkTitle: 2026-12-13 镜像验收
description: 为 Barn 1.7 候选版本重建四份 Debian 云镜像，并在 KVM 与 HVF 上验证两次启动。
date: 2026-12-13
weight: 58
categories: [Design]
tags: [images, Debian, Ubuntu]
icon: fa-solid fa-compact-disc
---

2026 年 12 月 13 日，内网仓库启用了目录 `2026121303`，两个公网源启用了 `2026121302`。Barn 1.7.0 的内置目录与从两个源验签下载的原始字节一致。两个公网源均使用 `catalog.json.sig` 提供 ML-DSA-87 签名，已停用 Barn 1.4 的 Minisign 密钥。

## 上游检查 {#upstream}

[Debian 12](https://cloud.debian.org/images/cloud/bookworm/20261209-2687/) 和 [Debian 13](https://cloud.debian.org/images/cloud/trixie/20261209-2687/) 的 `generic` 镜像更新到了 `20261209-2687`。Ubuntu [22.04](https://cloud-images.ubuntu.com/releases/jammy/)、[24.04](https://cloud-images.ubuntu.com/releases/noble/) 和 [26.04](https://cloud-images.ubuntu.com/releases/resolute/) 的正式镜像仍分别为 20261109、20261017 和 20261129。Rocky 8、9、10 以及 CentOS 7 的输入也与现有稳定版相同。

## 离线构建 {#inputs}

四份 Debian 原盘分别核对了上游 SHA-512 清单和配方记录的 SHA-256。每个目标独立构建两次，核对原始输入、工具及软件包锁定信息和归一化检查结果。两次构建的输入和客机设置一致，最终 qcow2 制品各自计算摘要。Debian 12 安装 `xfsprogs` 6.1.0-1，Debian 13 安装 6.13.0-2+deb13u1。

| 镜像引用 | 架构 | 内核 | 字节数 | SHA-256 |
|---|---|---|---:|---|
| `d12@20261209.2687.1` | amd64 | `6.1.0-58-amd64` | 765198336 | `5e95e698598aec4cbba6b3791711a72b50d61b78a5438172141296bbcb45ab7f` |
| `d12@20261209.2687.1` | arm64 | `6.1.0-58-arm64` | 701956096 | `162ae2fa40afa9d1232eb588f058fb3a65553b4c3ef4e59afeda8f9fe447a86e` |
| `d13@20261209.2687.1` | amd64 | `6.12.121+deb13-amd64` | 608698368 | `2a2fdb123eb31a44047a16fcecfeb210ed598dc4381ba75f3dbadce25da4d5b7` |
| `d13@20261209.2687.1` | arm64 | `6.12.121+deb13-arm64` | 544800768 | `d3a9e2069ba0910185b0a5e1156d344989cdcee339d14b05d8f8deb4eb165a2a` |
{.wide .expand}

## 验收结果 {#acceptance}

四个目标都用 UEFI 和 Barn NoCloud 启动两次，amd64 使用 KVM，arm64 使用 Apple Silicon HVF。检查覆盖 `dba` 的 UID 88、`admin` 的 GID 88、双网卡 SSH、仅允许使用密钥登录、默认 UTF-8 环境、`en_US.UTF-8`、根盘扩容、客机校时服务和 XFS 数据盘。第二次启动时能读回两块盘上的标记，启动 ID 已变化，机器身份保持不变。

内网仓库保留了所有旧制品。26 份镜像和两个网络组件通过 SHA-256 校验。通过 HTTP 回读全部 17 份稳定制品的大小，并完整下载四份新镜像核对摘要。全新 Barn 目录成功激活已签名的目录。随后，使用 QEMU 8.2 和嵌套 KVM 的 Linux arm64 宿主机从该仓库拉取了 Debian 13.8，并完成停机快照回滚。

我们按已签名目录 `2026120902` 复核了两个公网源。每个源各有 17 份稳定版镜像，共 14,793,768,960 字节。一次传输中断后，我们分段读取剩余文件，按原始字节顺序计算每个完整文件的 SHA-256。所有路径、大小和摘要均与内置目录一致。目录 `2026121302` 保留了原有 39 份镜像，只新增了上面四份 Debian 镜像。

发布 `2026121302` 后，我们从两个公网源分别重新下载全部 17 份稳定版镜像。每个源共 14,772,142,080 字节，每份镜像的大小与 SHA-256 均符合签名目录。两个源的 `catalog.json.minisig` 均返回 HTTP 404。Barn 1.5.0、1.6.0 和 1.7.0 分别使用全新的数据目录，在两个源上都能通过 `catalog.json.sig` 验签并激活目录。

## 实现依据 {#implementation}

[official-v1.json](https://github.com/pgsty/barn/blob/5a10047/packaging/image-pipeline/official-v1.json) · [build-official.py](https://github.com/pgsty/barn/blob/5a10047/packaging/image-pipeline/build-official.py) · [pipeline.py](https://github.com/pgsty/barn/blob/5a10047/packaging/image-pipeline/pipeline.py) · [tests/image-pipeline-native-test.sh](https://github.com/pgsty/barn/blob/main/tests/image-pipeline-native-test.sh)
