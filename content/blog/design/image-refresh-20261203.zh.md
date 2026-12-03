---
title: "Debian 12 和 13 云镜像的修补与验收"
linkTitle: "2026-12-03 Debian 镜像"
description: "逐架构实测 Debian 20261130-2678 原盘的 XFS 工具、区域设置和账号，并记录四个 Barn 候选镜像的启动结果。"
date: 2026-12-03
weight: 58
categories: [设计]
tags: [镜像, Debian]
icon: fa-solid fa-compact-disc
---

2026 年 12 月 3 日，Barn 用 Debian 正式构建 `20261130-2678` 重建了 `d12` 和 `d13` 的 amd64、arm64 镜像。验收后，本地仓库和 m0 的签名目录 `2026120302` 将四个制品标为 `supported`。`d12:stable` 和默认的 `d13:stable` 均指向 `20261130.2678.1`。当日晚些时候，两个公网镜像源也发布了同一份目录。[Debian 12 上游目录](https://cdimage.debian.org/cdimage/cloud/bookworm/20261130-2678/) · [Debian 13 上游目录](https://cdimage.debian.org/cdimage/cloud/trixie/20261130-2678/)

## 原盘上还缺什么 {#upstream}

按 Debian 的 `SHA512SUMS` 校验四个 `generic` qcow2 后，分别以只读方式检查客机。Debian 12.15 和 13.8 在两种架构上的结果相同。

| 检查项 | 上游原盘 | Barn 的处理 |
|---|---|---|
| XFS | 已有内核模块，缺少 `xfsprogs` 和 `mkfs.xfs` | 离线安装用户态工具。显式选择 XFS 的新数据盘需要 `mkfs.xfs`，自动选择文件系统时缺少它会回退到 ext4。 |
| 区域设置 | 默认已是 `C.UTF-8`。装有 `locales`，但 `locale -a` 仅列出 `C`、`C.utf8` 和 `POSIX`。 | 生成 `en_US.UTF-8`，保留默认值，用两种 locale 分别检查 UTF-8 字符映射。 |
| 账号与 SSH | 没有 `dba` 用户和 `admin` 组。原盘 SSH 已关闭密码和键盘交互认证。 | 建立 `dba:admin`、UID/GID 88、免密 sudo，明确禁止 root SSH 登录，并在启动后用 `sshd -T` 检查生效配置。 |
| 实例身份 | machine-id 为空，没有 SSH 主机密钥、预置授权密钥和 cloud-init 实例缓存。 | 配方清理这些状态并读回验证，让每台新客机在首次启动时生成自己的身份。 |
{.wide}

Debian 12 离线安装 `xfsprogs 6.1.0-1`、`libinih1` 和 `liburcu8`。Debian 13 离线安装 `xfsprogs 6.13.0-2+deb13u1`、`libicu76` 和 `libinih1`。沿用每个架构的 DEB 摘要锁，安装包自身的配置脚本负责更新 initramfs。[归一化脚本](https://github.com/pgsty/barn/blob/v1.4.0/packaging/image-pipeline/normalize-guest.sh) · [数据盘初始化](https://github.com/pgsty/barn/blob/v1.4.0/internal/cloudinit/scripts/init-disks.sh)

## 候选镜像与启动结果 {#acceptance}

每个目标从原盘独立构建两次，逐项比对源盘摘要、软件包、配方、工具版本和客机内的归一化标记。两次构建的这些记录一致，qcow2 字节摘要有差异。下表标识实际启动并加入本地候选仓库的那一份。

| 镜像 | 架构 | qcow2 字节数 | SHA-256 |
|---|---|---:|---|
| `d12` | amd64 | 763494400 | `e7f6298a3f241aa9f986b316b467c2d68a8c405c5516347dc7790a5e781c06e4` |
| `d12` | arm64 | 739639296 | `7a864eb40369dfa85f51474365a548e7d88a5cf90dfeff05460956f9fdbe1656` |
| `d13` | amd64 | 540934144 | `d6ec89880401a1d38f24be592c16a0e8f6e54256565d648f2e587d45a5411e31` |
| `d13` | arm64 | 551419904 | `41b1ffc987e204ef7238f5dba673972f6db3b4ec96dda1cc744adedc1b675a80` |
{.wide .expand}

amd64 使用 Linux KVM，arm64 使用 Apple Silicon HVF。四台客机均以 UEFI 启动，通过 Barn 生成的 NoCloud 配置完成初始化，管理和私有网卡均可用 SSH 登录。根盘从 3 GiB 扩至 8 GiB，新数据盘格式化为 XFS 并挂载到 `/data`。分别向根盘和数据盘写入标记，关机后使用原盘重启，两处标记均可读回。每台客机的启动 ID 已变化，machine-id、SSH 主机密钥和 XFS UUID 均保持一致。[镜像流水线](../../../docs/reference/image-pipeline/) · [上一轮 Debian 13.8 验收](../image-refresh-20261126/)

本地候选目录通过了 `barn repo build` 和 `barn repo verify`。Barn 1.4.0 在全新的 `BARN_HOME` 下从该目录按 `candidate` 通道拉取四个目标，均通过摘要、大小与 qcow2 检查。

同步到 m0 后，Barn 1.4.0 在全新的 `BARN_HOME` 中验签并激活了目录 `2026120302`。通过 HTTP 逐一核对了全部 17 个 stable 制品的长度，并完整下载四个 Debian 制品，复算的 SHA-256 均与上表一致。

在两个公网源上，`make catalog-check` 均验过 ML-DSA-87 与 Barn 1.4.0 的 Minisign 签名，核对了内置目录的原始字节和全部 17 个 stable 镜像的长度。另从两个公网源分别完整读回全部 17 个 stable 镜像，每站 14,777,778,176 字节，逐一复算的 SHA-256 均与签名目录一致，包含上表的四个新版 Debian 镜像。候选安装包和 Barn 1.4.0 在全新数据目录中激活的目录 SHA-256 均为 `43c01556d2f7939bb1c4e80e864057561aad42ce5430a381395fc08bc2c1f8c4`。[目录发布检查工具](https://github.com/pgsty/barn/tree/main/tools/catalogcheck)

激活目录后，Barn 1.4.0 的 `barn image info` 默认显示 `d13:stable`。该版本的 `barn init` 模板仍默认填写 `u24`，可以用 `barn init -I d13` 生成 Debian 13 清单。1.5.0 候选版的新建清单默认填写 `d13`。
