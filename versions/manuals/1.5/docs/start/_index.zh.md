---
title: 使用指南
linkTitle: 使用指南
description: 安装 Barn，启动第一台 Linux 或 macOS 虚拟机，然后运行、修改并用脚本驱动你的实验环境。
weight: 10
lastmod: 2026-12-03
icon: fa-solid fa-rocket
no_list: true
cascade:
  type: docs
---

按任务组织的指南，大致按你用到它们的先后排列。Linux 实验环境和 macOS 虚拟机可以在同一台 Apple Silicon Mac 上并存，各自独立管理。

## 快速上手 {#get-started}

- [安装 Barn](installation/) — Homebrew、安装脚本或 DEB/RPM；宿主要求与升级。
- [Linux 快速上手](tutorial/) — 启动一台 Debian 13 虚拟机并登录，再扩成四节点固定 IP 实验环境。
- [macOS 虚拟机](macos/) — 在 Apple Silicon 上创建带桌面、SSH、共享目录和剪贴板的 macOS 机器。
{.cards}

## 运行 Linux 实验环境 {#day-to-day-linux-operations}

- [日常运维](operations/) — 查看状态、启停节点、安全地应用清单变更。
- [存储与访问](storage/) — 添加重建后仍保留的数据盘、复制文件、访问客机服务。
- [镜像](images/) — 选择 Ubuntu、Debian 或 Rocky Linux，使用中国镜像站，或导入自己的 `qcow2`。
- [自动化](automation/) — 从脚本、CI 或 AI 代理驱动 Barn，并配合 Pigsty 使用。
- [用 AI Agent 管理虚拟机](agent/) — 把 Barn 技能交给编程代理，指定实验环境和资源。
{.cards}

## 排障、构建与卸载 {#diagnostics-source-builds-and-cleanup}

- [故障排查](troubleshooting/) — 宿主准备、网络、SSH 和镜像问题的现象、检查与修复。
- [从源码构建](source-build/) — 自己构建 CLI 和 `Barn.app`，试用尚未发布的改动。
- [卸载](uninstall/) — 删除虚拟机、镜像缓存、宿主网络和 Barn 本身。
{.cards}
