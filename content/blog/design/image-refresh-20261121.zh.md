---
title: "2026 年 11 月镜像更新"
linkTitle: "2026-11-21 镜像更新"
description: "十二个 Barn 镜像的上游核对、离线归一化、真机验收与签名目录发布记录。"
date: 2026-11-21T22:00:00+08:00
weight: 61
categories: [设计]
tags: [镜像, 供应链, 发布]
icon: fa-solid fa-compact-disc
---

本文记录 Barn Linux 镜像仓库在 2026-11-21 的更新。已发布目录 `2026112101` 更新六个系列的 `amd64` 与 `arm64` 镜像，十二个产物均已通过真机验收。`main` 的内置目录已同步；Barn 1.2.0 仍内置 `2026110502`，执行 `barn update` 即可激活新目录。

## 上游核对 {#upstream-comparison}

本轮比较与现有目录相同类型、相同架构的云镜像。上游目录与校验文件核对日期为 2026-11-21；所有源镜像下载后先验证摘要，再进行加工。

| 系列 | 原 `stable` | 新 `stable` | 上游核对结果 |
|---|---|---|---|
| `d12` | `20261026.2643.1` | `20261117.2665.1` | Debian 12 generic 云镜像构建 `20261117-2665` |
| `d13` | `20261103.2651.1` | `20261116.2664.1` | Debian 13 generic 云镜像构建 `20261116-2664` |
| `el9` | `9.8.20260525.2` | `9.9.20261112.1` | Rocky Linux 9.9 GenericCloud Base `20261112.0` |
| `el10` | `10.2.20260525.0` | `10.3.20261112.1` | Rocky Linux 10.3 GenericCloud Base `20261112.0` |
| `u22` | `20261020.0.1` | `20261109.0.1` | Ubuntu 22.04 正式云镜像构建 `20261109` |
| `u26` | `20261016.0.1` | `20261108.0.1` | Ubuntu 26.04 正式云镜像构建 `20261108` |
| `u24` | `20261017.0.1` | 不变 | 当前正式构建及两种架构的上游 SHA-256 均未变化 |
| `el8` | `8.10.20240528.3` | 不变 | 当前 GenericCloud Base 构建及两种架构的上游 SHA-256 均未变化 |
| `el7` | `7.9.20221112.0` | 不变 | CentOS 7 最新的具名 GenericCloud 归档仍为 `2211` |
{.wide .expand}

上游依据：[Debian 12](https://cloud.debian.org/images/cloud/bookworm/20261117-2665/)、[Debian 13](https://cloud.debian.org/images/cloud/trixie/20261116-2664/)、[Rocky 9](https://dl.rockylinux.org/pub/rocky/9/images/)、[Rocky 10](https://dl.rockylinux.org/pub/rocky/10/images/)、[Ubuntu 22.04](https://cloud-images.ubuntu.com/releases/jammy/release-20261109/)、[Ubuntu 24.04](https://cloud-images.ubuntu.com/releases/noble/release/)、[Ubuntu 26.04](https://cloud-images.ubuntu.com/releases/resolute/release-20261108/)、[Rocky 8](https://dl.rockylinux.org/pub/rocky/8/images/) 与 [CentOS 7](https://cloud.centos.org/centos/7/images/)。

## 归一化与 EL10 修复 {#normalization}

所有更新镜像沿用现有[离线镜像流水线](/zh/docs/reference/image-pipeline/)：将 `dba:admin` 统一为 UID/GID 88，关闭 SSH 密码与 root 登录，清除源凭据和实例身份，检查生成的 qcow2 结构，并计算最终产物摘要。Debian 保留锁定的 XFS 软件包依赖集合与两项区域设置检查。Ubuntu 使用基础方案，保留上游 XFS 工具，并在真机验收时检查两项区域设置。

Rocky 10.3 在两种架构上安装与镜像内 `kernel-core` 匹配的签名 `kernel-modules` 和 `kernel-modules-extra`，版本均为 `6.12.0-264.16.1.el10_3`，并锁定摘要。配方核对 RPM 版本和架构，以及 `xt_addrtype`、`nft_compat`、`iptable_nat`、`iptable_filter`、`br_netfilter`、`overlay` 模块。Docker 验收使用默认防火墙配置，覆盖网桥、DNS、出站连接、容器名称解析与端口映射。

[官方输入矩阵](https://github.com/pgsty/barn/blob/main/packaging/image-pipeline/official-v1.json) 同步推进 Debian 12/13、Rocky 9/10 与新的内核软件包锁定清单，也修复了[镜像更新证据](/zh/blog/design/image-update-evidence/#recipe-drift)中记录的 Debian 12 配方滞后。

## 验收与发布 {#acceptance}

十二个产物均已通过独立重复构建的输入与归一化标记比对，并分别完成 `amd64` 的 Linux KVM 真机验收与 `arm64` 的 Apple HVF 真机验收。客机检查覆盖首次启动、保留磁盘的重启、SSH、账号 UID/GID、双网卡、根盘扩容、cloud-init 完成状态与 XFS 数据读写。Debian 和 Ubuntu 额外检查 `C.UTF-8`、`en_US.UTF-8`；Rocky 10 额外检查 Docker。重复构建可能产生不同的文件系统字节，每个发布产物均记录自己的最终 SHA-256。

发布保留原目录中的 17 个产物，新增 12 个具有不可变文件名的产物，总计 29 个，其中九个 `stable` 通道选择 17 个。默认镜像仍为 `u24:stable`；签名目录将 `el8`、`u22` 标记为 `deprecated`，与现有 `main` 策略对齐；`el7` 继续保持该支持等级，原有精确版本选择器仍可用。

仓库已通过 `barn repo build` 与 `barn repo verify`，生产密钥在仓库宿主上完成签名。十二个新镜像先上传到 R2 和 COS，并通过上传摘要校验，随后发布目录与签名。`make catalog-check` 已在两个官方端点验签并激活同一目录，核对全部 17 个稳定产物的可达性与大小；两个端点与内置目录逐字节一致。使用全新的 `BARN_HOME` 执行 `barn update`，也已分别从两个端点成功升级目录。源码 `make check` 与 `make release-snapshot` 均已通过，覆盖四平台归档、Linux RPM/DEB 包、SPDX 文档与校验和；伴生站点通过 `make check`。

证据记录在[镜像目录](https://github.com/pgsty/barn/blob/main/internal/image/default-catalog.json)、[仓库源文件](https://github.com/pgsty/barn/blob/main/packaging/image-repository/repo.yaml)、[精确产物测试](https://github.com/pgsty/barn/blob/main/internal/image/manifest_test.go)和[流水线边界测试](https://github.com/pgsty/barn/blob/main/tests/image-pipeline-test.sh)中。原始构建与客机日志留在 Git 仓库外。

发布目录 SHA-256 为 `3179d231cd78bb071f051e0535d293e88326e0b4ef7d9fd15c0271dc3213a16d`，签名密钥 ID 为 `4686B39A40F9B562`。
