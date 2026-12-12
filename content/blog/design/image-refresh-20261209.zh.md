---
title: "Debian 13 与 Ubuntu 26.04 镜像验收"
linkTitle: "2026-12-09 镜像验收"
description: "四个双架构候选镜像的上游输入、制品摘要，以及 KVM 和 HVF 真机启动结果。"
date: 2026-12-09
weight: 57
categories: [Design]
tags: [images, Debian, Ubuntu]
icon: fa-solid fa-compact-disc
---

Barn 使用 Debian 13 和 Ubuntu 26.04 的上游正式镜像重建了 amd64 和 arm64 制品。下列四个镜像于 2026 年 12 月 9 日在候选目录 `2026120901` 中通过本地验收。验收时，公开的 stable 目录版本为 `2026120302`。

## 构建输入 {#inputs}

- **Debian 13** 使用 `20261208-2686` 批次的 `generic` qcow2，两份源盘均通过 Debian 的 SHA-512 校验。`d13` 配方离线安装锁定的 `xfsprogs 6.13.0-2+deb13u1` 及其依赖，并生成 `en_US.UTF-8`。[Debian 校验清单](https://cloud.debian.org/images/cloud/trixie/20261208-2686/SHA512SUMS)
- **Ubuntu 26.04** 使用 `20261129` 批次的正式服务器云镜像，两份源盘均通过 Canonical 签名清单的 SHA-256 校验。`base` 配方保留上游的 `xfsprogs 6.18.0-3` 和区域设置。[Ubuntu 校验清单](https://cloud-images.ubuntu.com/releases/resolute/release-20261129/SHA256SUMS)

每个目标均从原始源盘独立构建两次。两次的源盘、工具版本、配方、软件包输入和客机内的归一化标记一致，最终 qcow2 的摘要不同。下表列出实际用于原生启动验收的第一份制品。

| 候选镜像 | 架构 | 客机内核 | qcow2 字节数 | SHA-256 |
|---|---|---|---:|---|
| `d13@20261208.2686.1` | amd64 | `6.12.121+deb13-amd64` | 606208000 | `fac45a0613f0fde288880373ba3b3464249f44e276b0170fb9add9796dca9814` |
| `d13@20261208.2686.1` | arm64 | `6.12.121+deb13-arm64` | 532938752 | `4aedce5f4298e73bc3dfc98e5a7e3b6aebf43c919cbbef16c39ec5c1d64c199a` |
| `u26@20261129.0.1` | amd64 | `7.0.0-44-generic` | 850132992 | `be0bcae415ccb3e79415afee9e4589a789d65dccfd14a31f92fe634531bbaf00` |
| `u26@20261129.0.1` | arm64 | `7.0.0-44-generic` | 932970496 | `480d00757d92edfe777264ce4d016850f2b549b555c6b9e9d82ccccea0bcd92a` |
{.wide .expand}

## 原生启动与仓库验收 {#acceptance}

两个 amd64 客机使用 Linux KVM，两个 arm64 客机使用 Apple Silicon HVF，均通过 UEFI 和 Barn 生成的 NoCloud 配置启动。每次启动后，cloud-init 均顺利完成，Barn 就绪状态中的警告数为零。管理网卡和私网网卡均支持以 `dba:admin`（UID/GID 88）通过密钥登录，SSH 有效配置通过检查。根文件系统已在 8 GiB 根盘上完成扩容。`C.UTF-8` 与 `en_US.UTF-8` 均返回 UTF-8 字符集，默认值为 `C.UTF-8`。

每个客机把新建的 XFS 数据盘挂载到 `/data`，在根盘和数据盘分别写入标记后关机。再次启动时，两份标记均可读回，启动 ID 已改变，机器 ID、SSH 主机密钥和 XFS UUID 均保持一致。本地仓库通过了 `barn repo build` 和 `barn repo verify`。客户端使用全新的 `BARN_HOME` 拉取四个候选镜像，逐一校验摘要、大小和 qcow2 元数据。[镜像流水线](../../../docs/reference/image-pipeline/)

## 本地仓库与 m0 {#staging}

12 月 9 日，本地仓库和 m0 已启用签名目录 `2026120902`。目录保留原有 35 个制品，并加入本次验收的 4 个镜像。这两个仓库的 `d13:stable` 指向 `20261208.2686.1`，`u26:stable` 指向 `20261129.0.1`。

通过 HTTP 从 m0 读回的目录与本地逐字节一致，SHA-256 为 `187d67d9512c1088fe23c656ed693105be5b18d8c40645047ed577f0eda42627`。ML-DSA-87 签名和兼容 Barn 1.4 的 Minisign 签名均已验过。全新 Barn 客户端成功激活该目录。17 个 stable 制品的 HTTP 长度均与目录匹配，完整下载的四个新镜像也通过了 SHA-256 校验。两个公开镜像源当时仍提供 `2026120302`。
