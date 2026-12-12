---
title: Barn 文档
linkTitle: 文档
description: 预览 main 上的 Barn 1.7，保存 Linux 磁盘快照，管理客机时钟。
weight: 10
lastmod: 2026-12-13
icon: fa-solid fa-book
cascade:
  type: docs
  sidebar_expanded: true
---

用一份主机清单创建 Linux 实验环境，试验变更，再把原虚拟机恢复到快照里的状态。新环境默认使用 Debian 13。**本手册预览 `main` 上的 Barn 1.7。** [已发布的 1.6.0](../release/1.6.0/) 还没有快照、`barn df` 和新的自动校时策略。

## 从这里开始 {#start-here}

- [安装 Barn](start/installation/) — 使用 Homebrew 或安装脚本，或下载发行包并验证签名与摘要。
- [Linux 快速上手](start/tutorial/) — 启动一台 Debian 13 虚拟机，登录后扩成四节点实验环境。
- [原生 macOS 虚拟机](start/macos/) — 在 Apple Silicon 上创建 macOS 27 虚拟机，打开桌面或通过 SSH 登录。
{.cards}

逐命令用法、全部选项与示例见[命令参考](reference/commands/)；1.1.0–1.7.0 的版本演变见[版本基线](reference/commands/#versions)。部署 Pigsty 集群可参阅[与 Pigsty 配合使用](start/automation/#pair-the-lab-with-pigsty)。

## 常见任务 {#common-tasks}

- [快照与磁盘用量](reference/commands/snapshot/) — 在线保存磁盘、检查完整性，并在原节点上回滚。
- [日常操作](start/operations/) — 查看状态、启停节点、通过 `plan` 预览配置变更、同步客机时钟，以及重建或销毁虚拟机。
- [存储与服务访问](start/storage/) — 挂载持久化测试数据盘、配置 Virtio-9p 宿主共享目录与访问客机端口。
- [镜像与仓库](start/images/) — 从 9 个 Linux 发行版系列中选择镜像、更新镜像目录或导入自定义 `qcow2` 镜像。
- [脚本与自动化](start/automation/) — 使用 `--yes`、`--json` 与结构化退出码在脚本或 CI 中驱动 Barn。
- [故障排查](start/troubleshooting/) — 使用 `barn doctor` 诊断宿主就绪状态、网络、SSH 与中断的生命周期操作。
- [1.6.0 版本更新](../release/1.6.0/) — 查看如何跨目录盘点 Linux 虚拟机、预览并执行清理。
{.cards}

## 为什么需要 Barn {#why}

Barn（**Bootstrap And Run Nodes**）用于在本机运行开发和测试用的虚拟机。一个 CLI 做两件事：

- **在 macOS 或 Linux 上搭建 Linux 实验环境。** 在一份 Ansible 主机清单里写下每台机器的名称、固定 IP、系统镜像、CPU、内存和磁盘，`barn up` 用 QEMU 启动虚拟机，再通过 SSH 核对各客机的就绪标记。
- **在 Apple Silicon 上运行 macOS 虚拟机。** `barn mac up` 创建一台用完即弃的 macOS 机器，自带管理员账号、SSH、桌面窗口、共享目录和剪贴板同步。

Barn 以 Apache-2.0 协议开源，由 [Pigsty](https://github.com/pgsty/pigsty) 团队开发，但不依赖 Pigsty。

跑在多台机器上的软件，就得在多台机器上测试。带 Patroni 的 PostgreSQL 集群、etcd 仲裁组、使用浮动 VIP 的负载均衡，或者一套 Ansible 剧本，都假设每个节点有自己的内核和磁盘，以及一个重启后不变、同伴节点能直接访问的 IP 地址。容器共享宿主内核。转发端口能让宿主访问一项客机服务。有了私有网段，各客机还可以通过固定地址直接访问彼此。

Barn 为每个节点启动一台真正的虚拟机，放在一个私有 `/24` 网段里，地址就是清单里写的那个。清单是普通的 Ansible YAML，所以搭建实验环境的文件，也就是剧本要执行的那份文件——Pigsty 可以原样使用。用完后 `barn destroy` 删除虚拟机并保留持久数据盘。下次运行 `barn up` 时，Barn 按同一份文件重建虚拟机。

实际用起来：

- **硬件加速。** 同架构 Linux 客机在 macOS 上通常使用 HVF，在 Linux 上通常使用 KVM。跨架构客机，以及 Apple Silicon 上的 Rocky Linux 8 arm64，使用 QEMU 软件模拟。[运行策略](reference/images/#runtime-policy)
- **镜像可校验。** Ubuntu、Debian、Rocky Linux 镜像来自签名的镜像目录。虚拟机启动前，Barn 会校验目录签名和每个文件的摘要。
- **不会意外删除。** `barn plan` 先告诉你 `barn up` 要做什么。从清单里删掉一个节点不会删除它的虚拟机，改了镜像也不会悄悄重建磁盘；要删除或替换虚拟机，需要显式执行 `destroy`、`purge` 或 `recreate`。
- **便于脚本调用。** 生命周期与查询命令支持 `--json`，进度输出到 stderr，并返回有明确定义的退出码，CI 任务和 AI 代理都可以直接驱动，无需解析文本。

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
- **每个节点两块网卡。** 管理网卡使用 QEMU 内置 NAT 访问外网，并提供一个本机回环 SSH 端口，不用改防火墙规则。实验网卡在宿主网桥上承载固定地址（macOS 上是 `socket_vmnet`，Linux 上是 `barn0`），节点之间、节点与宿主之间可以直接互通。虚拟机以普通用户身份运行。安装宿主依赖、配置网络以及向宿主 `/etc/hosts` 写入节点名称时可能需要 `sudo`。
- **磁盘是廉价副本。** 每个根盘都是共享只读基础镜像之上的精简写时复制层，默认清单还提供一块挂载在 `/data` 的独立数据盘。新节点在写入数据之前几乎不占空间。
- **状态保存在 `~/.barn`。** 每个用户一套实验环境，保存在 `BARN_HOME`（默认 `~/.barn`）下，所以在任何目录都能执行 `barn status` 和 `barn ssh`。

macOS 虚拟机单独管理：它们使用 Apple Virtualization 框架，每台虚拟机有自己的 NAT 网段，状态保存在 `$BARN_HOME/mac`，默认是 `~/.barn/mac`。这些取舍背后的原因见[设计](about/design/)。

## 按章节浏览 {#browse-by-section}
