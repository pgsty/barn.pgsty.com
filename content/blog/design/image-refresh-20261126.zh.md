---
title: "Debian 13.8 双架构镜像验收"
linkTitle: "2026-11-26 Debian 13.8"
description: "记录 d13 两种架构的构建输入、镜像摘要与原生启动验收。"
date: 2026-11-26T22:00:00+08:00
weight: 60
categories: [设计]
tags: [镜像, Debian]
icon: fa-solid fa-compact-disc
---

2026-11-26，Barn 为 1.4.0 构建了 `d13@20261123.2671.1`，两个架构均通过原生启动验收。候选目录 `2026112601` 已通过 `barn repo build` 和 `barn repo verify`，并用新主公钥 `B848292042883667` 验签通过。从两个官方存储读回的镜像 SHA-256 均与下表一致。验收时，两个官方源对外提供的仍是 Barn 1.3.0 使用的目录 `2026112101`。

## 构建与摘要 {#build}

两种架构均使用 Debian 13.8 的 `generic` 云镜像，构建号为 `20261123-2671`。源文件经 Debian 的 SHA-512 清单校验后，按架构锁定 SHA-256。Barn 的 `d13` 配方离线安装 `xfsprogs 6.13.0-2+deb13u1` 与锁定的依赖，创建 UID/GID 均为 88 的 `dba:admin`，关闭 SSH 密码与 root 登录，清除源镜像凭据和实例身份。默认区域设置为 `C.UTF-8`，另生成 `en_US.UTF-8`。[Debian 上游构建](https://cloud.debian.org/images/cloud/trixie/20261123-2671/) · [Barn 镜像流水线](/zh/docs/reference/image-pipeline/)

| 架构 | 最终 qcow2 字节数 | 最终 SHA-256 |
|---|---:|---|
| amd64 | 543883264 | `27f92ad31cb6119fb75c31a794697d06b784055179860043432b4884e6b420e4` |
| arm64 | 587923456 | `fcc690489358b0a59472365488458c9df78a322c46b41d6a65afec85fe999d0c` |
{.wide .expand}

每个架构独立构建两次，源镜像、软件包锁定清单、配方和客机内的归一化标记均一致。两次输出的 qcow2 摘要不同。表中摘要对应实际启动验收的那一份镜像。

## 原生启动验收 {#acceptance}

amd64 在 Linux KVM、arm64 在 Apple Silicon HVF 上通过 UEFI 启动。使用 Barn 生成的 NoCloud 配置，两台客机均报告 Debian `13.8` 和对应架构的 `6.12.118+deb13` 内核。管理网卡与私有网卡分别通过 SSH 登录，cloud-init 完成且无错误或警告。客机实测覆盖账号、SSH 生效配置、两种区域设置，以及根盘从 3 GiB 镜像扩容到 8 GiB 虚拟磁盘。

验收分别在根盘与 XFS 数据盘写入标记。关机后复用同一组磁盘启动，两个标记均可读回，启动 ID 已变化，机器 ID、SSH 主机密钥和 XFS UUID 保持一致。[Barn 客机初始化代码](https://github.com/pgsty/barn/blob/v1.3.0/internal/cloudinit/render.go)

## 用 Barn 1.4.0 更新缓存 {#image-update}

在全新的 `BARN_HOME` 下，使用 `1.4.0-dev.1` 安装包中的 CLI 验签候选目录。无参数运行时只激活目录，随后在 Apple Silicon 宿主执行 `barn image update d13i`，成功首次下载 amd64 镜像。预先缓存上一版 arm64 镜像后，`--dry-run --prune` 列出待更新的 arm64 镜像，本地文件均未改动。实际更新后，目录仍引用的上一版镜像得以保留。两个架构的新文件均与上表摘要一致，再次运行时直接复用。[镜像更新命令](/zh/docs/reference/commands/image/#barn-image-update)
