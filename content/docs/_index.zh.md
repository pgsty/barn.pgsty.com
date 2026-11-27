---
title: Barn 文档
linkTitle: 文档
description: Barn 是什么、解决什么问题、如何工作，以及从哪里开始。
weight: 10
lastmod: 2026-11-27
icon: fa-solid fa-book
cascade:
  type: docs
---

Barn（**Bootstrap And Run Nodes**）用于在本机运行开发和测试用的虚拟机。一个 CLI 做两件事：

- **在 macOS 或 Linux 上搭建 Linux 实验环境。** 在一份 Ansible 主机清单里写下每台机器的名称、固定 IP、系统镜像、CPU、内存和磁盘，`barn up` 就会把它们作为 QEMU 虚拟机启动，并一直等到每台都能 SSH 登录。
- **在 Apple Silicon 上运行 macOS 虚拟机。** `barn mac up` 创建一台用完即弃的 macOS 机器，自带管理员账号、SSH、桌面窗口、共享目录和剪贴板同步。

当前版本为 **1.3.0**（[更新内容](../blog/release/1.3.0/)）。Barn 以 Apache-2.0 协议开源，由 [Pigsty](https://github.com/pgsty/pigsty) 团队开发，但不依赖 Pigsty。

## 为什么需要 Barn {#why}

跑在多台机器上的软件，就得在多台机器上测试。带 Patroni 的 PostgreSQL 集群、etcd 仲裁组、使用浮动 VIP 的负载均衡，或者一套 Ansible 剧本，都假设每个节点有自己的内核和磁盘，以及一个重启后不变、同伴节点能直接访问的 IP 地址。容器共享宿主内核；端口转发能让你的笔记本连进虚拟机，却不能让虚拟机彼此互通。

Barn 为每个节点启动一台真正的虚拟机，放在一个私有 `/24` 网段里，地址就是清单里写的那个。清单是普通的 Ansible YAML，所以搭建实验环境的文件，也就是剧本要执行的那份文件——Pigsty 可以原样使用。用完后 `barn destroy` 清掉整个环境，下次 `barn up` 再按同一份文件重建。

实际用起来：

- **原生速度。** macOS 上用 HVF，Linux 上用 KVM 硬件加速。也能运行另一种 CPU 架构的客机（例如在 Apple Silicon 上跑 amd64），走软件模拟，适合做兼容性测试。
- **镜像可校验。** Ubuntu、Debian、Rocky Linux 镜像来自签名的镜像目录。虚拟机启动前，Barn 会校验目录签名和每个文件的摘要。
- **不会意外删除。** `barn plan` 先告诉你 `barn up` 要做什么。从清单里删掉一个节点不会删除它的虚拟机，改了镜像也不会悄悄重建磁盘；只有执行 `destroy` 或 `recreate` 才会删除数据。
- **便于脚本调用。** 每个命令都支持 `--json`，进度输出到 stderr，并返回有明确定义的退出码，CI 任务和 AI 代理都可以直接驱动，无需解析文本。

## Linux 实验环境如何工作 {#how-it-works}

```mermaid
flowchart LR
  inv["barn.yml<br/>Ansible 主机清单"] -->|barn plan / barn up| barn["barn"]
  barn --> meta["meta<br/>10.10.10.10"]
  barn --> n1["node-1<br/>10.10.10.11"]
  barn --> n2["node-2<br/>10.10.10.12"]
  meta --- lan(("实验网段<br/>10.10.10.0/24"))
  n1 --- lan
  n2 --- lan
  host["宿主机"] --- lan
```

- **清单即期望状态。** `barn plan` 对比 `barn.yml` 与实际运行状态，`barn up` 创建缺少的节点、启动已停止的节点。需要替换磁盘的变更，要等你显式执行 `barn recreate`。
- **每个节点两块网卡。** 管理网卡使用 QEMU 内置 NAT 访问外网，并提供一个本机回环 SSH 端口，不用改防火墙规则。实验网卡在宿主网桥上承载固定地址（macOS 上是 `socket_vmnet`，Linux 上是 `barn0`），节点之间、节点与宿主之间可以直接互通。只有安装宿主依赖和创建这个网桥需要 `sudo`，虚拟机本身以你的普通用户身份运行。
- **磁盘是廉价副本。** 每个根盘都是共享只读基础镜像之上的精简写时复制层，另有一块独立的数据盘挂载在 `/data`。新节点在写入数据之前几乎不占空间。
- **状态保存在 `~/.barn`。** 每个用户一套实验环境，保存在 `BARN_HOME`（默认 `~/.barn`）下，所以在任何目录都能执行 `barn status` 和 `barn ssh`。

macOS 虚拟机单独管理：它们使用 Apple Virtualization 框架，每台虚拟机有自己的 NAT 网段，状态保存在 `~/.barn/mac`。这些取舍背后的原因见[设计](about/design/)。

## 从这里开始 {#start-here}

- [安装 Barn](start/installation/) — macOS 用 Homebrew，Linux 用安装脚本或 DEB/RPM 软件包。
- [Linux 快速上手](start/tutorial/) — 启动一台 Ubuntu 虚拟机，登录进去，再扩成四节点实验环境。
- [macOS 虚拟机](start/macos/) — 在 Apple Silicon 上创建一台 macOS 机器并打开桌面。
- [配合 Pigsty 使用](start/automation/#pair-the-lab-with-pigsty) — 按 Pigsty 主机清单启动虚拟机，再在上面部署 PostgreSQL。
- [命令参考](reference/commands/) — 每个命令的选项、默认值和示例。
- [故障排查](start/troubleshooting/) — 解决宿主准备、网络、SSH 和镜像问题。
{.cards}

## 按章节浏览 {#browse-by-section}
