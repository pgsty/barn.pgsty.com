---
title: 设计
description: Barn 背后的设计决策：一份主机清单、显式删除、原生加速、双网卡、分层磁盘和进程身份核验。
weight: 20
lastmod: 2026-12-03
icon: fa-solid fa-compass-drafting
aliases: [/docs/concepts/, /docs/concepts/networking/, /docs/concepts/storage/, /docs/concepts/safety/, /docs/architecture/, /docs/architecture/overview/, /docs/architecture/networking/, /docs/architecture/security/]
---

Barn 的行为来自几条有意为之的设计决策，每一条都对应在工作站上运行多节点实验环境时会遇到的具体问题。了解它们，其余文档就很好预测：为什么 `barn up` 从不删除东西，为什么每个节点有两块网卡，为什么没有可以切换的“项目”。

Barn 有两套工作流，只共用一个 CLI：

| | Linux 实验环境（`barn …`） | macOS 虚拟机（`barn mac …`） |
|---|---|---|
| 虚拟化 | QEMU + HVF 或 KVM；异构架构走 TCG 模拟 | Apple `Virtualization.framework` |
| 配置 | 一份 Ansible 主机清单（`barn.yml` 或 `pigsty.yml`） | 用命令行参数配置的具名虚拟机 |
| 状态 | `$BARN_HOME`（默认 `~/.barn`） | `$BARN_HOME/mac`（默认 `~/.barn/mac`） |
| 网络 | NAT 管理网卡 + 共享的固定 IP `/24` | 每台虚拟机一个私有 `/24` NAT 网段，客机地址为 `.10` |
| 典型用途 | 数据库集群、Ansible 剧本、多节点测试 | macOS 构建、桌面应用测试、用干净桌面复现问题 |
{.wide .expand}

下文只讲 Linux 实验环境，macOS 部分见[原生 Mac 生命周期](/zh/blog/design/native-mac-lifecycle/)。

## 一份清单，每个用户一套实验环境 {#one-linux-lab-per-user}

**问题。** Pigsty 或 Ansible 主机清单已经写明了每个节点和它的 IP。如果再叠一层按目录划分的“项目”，就会冒出一堆没有好答案的问题：节点地址以哪份文件为准？移动代码目录会不会生出第二套环境？宿主上唯一的网桥归哪个项目？

**决策。** 主机清单本身就是 Barn 的配置，每个用户只有一套 Linux 实验环境，状态保存在 `BARN_HOME` 下。Barn 只读取主机地址、少数身份字段（`nodename`、`admin_ip`、`pg_cluster`、`pg_seq` 等）和 `vm_*` 变量。`vm_*` 严格校验，其余一概忽略：`vm_mem` 写错会让 `barn validate` 直接报错，而同一文件里的 PostgreSQL 参数可以随意修改。

**体现在使用上。** `barn status`、`barn ssh`、`barn stop` 在任何目录都能用；在没有主机清单的目录执行 `barn up`，会继续管理同一套环境，而不是新建第二套。[为什么 Barn 没有项目](/zh/blog/design/one-deployment-no-projects/)

## 创建是声明式的，删除必须显式 {#node-level-convergence}

**问题。** 主机清单会为了调试临时修改，会随 git 分支切换，也会在合并出错时丢掉一个分组。如果“清单里没有了”就意味着“删除这台虚拟机”，一个笔误就能毁掉一个数据库节点。

**决策。** 主机清单只授权创建，从不授权删除。Barn 为每个节点解析后的规格计算哈希，与已应用的状态比较：

- `barn up` 创建新节点、启动已停止的节点，并补完被中断的客机初始化，不重启正常运行的虚拟机。
- `main` 新建的环境默认使用内置目录中的 Debian 13。Barn 把默认镜像写入部署规格。升级后启动环境或添加节点，都会沿用该部署的默认镜像，也可以通过清单或命令显式选择其他发行版。[升级回归测试](https://github.com/pgsty/barn/blob/main/cmd/barn/lifecycle_overrides_test.go)
- 规格有变化的节点会报告为漂移，但不做改动。CPU 和内存变更用 `barn resize` 应用，其他变更需要 `barn recreate`。
- 从文件中删掉的节点会继续运行，直到你对它执行 `barn destroy`；整体 `recreate` 遇到缺少已有节点的清单会拒绝执行。

**体现在使用上。** `barn plan` 总能告诉你 `up` 会做什么，会删除数据的命令，名字就写在命令上。[声明式不等于破坏性](/zh/blog/design/convergence-without-surprise/)

## 要么原生速度，要么明确报错 {#runtime-selection}

**问题。** 硬件加速不可用时，QEMU 可能悄悄退回软件模拟。虚拟机照样能启动，但慢得多，而且没有任何提示告诉你原因。

**决策。** 客机与宿主架构相同时，Barn 在 macOS 上使用 HVF，在 Linux 上使用 KVM；加速器不可用就直接失败。只有你显式要求另一种架构，或镜像目录标明某个客机与宿主加速器不兼容时（Apple Silicon 上的 Rocky Linux 8，其 64 KiB 页内核无法在 HVF 上运行），才使用 TCG 模拟。

**体现在使用上。**

- 客机架构是整个实验环境的单一设置（`vm_arch`，或单条命令的 `-A`），默认与宿主相同。带架构后缀的镜像别名，如 `el10a`、`u24x`，同样会选定架构。[优先级规则](../../reference/configuration/#image-and-architecture)
- `barn status` 显示每个节点的架构和加速器。
- `recreate` 删除一台正常的虚拟机之前，Barn 会先确认替换所需的 QEMU 程序、网络后端、基础镜像和固件都已就绪。

## 每个节点两块网卡 {#two-nics-one-fixed-subnet}

**问题。** 集群软件靠 IP 识别同伴：流复制、共识协议、负载均衡后端、keepalived VIP、Prometheus 抓取目标，都要求 `10.10.10.11` 在重启前后始终是同一台机器，并且其他节点能直接访问。把端口转发到宿主，能让*你*连进去，但节点之间无法借此组成集群。同时，刚启动的虚拟机需要上网装软件，最好不用你去改宿主的防火墙规则。

**决策。** 每台 Linux 虚拟机有两块分工明确的网卡：

| 网卡 | 实现方式 | 用途 |
|---|---|---|
| 管理网卡 | QEMU 用户态 NAT 与 DHCP | 访问外网、DNS，以及转发到宿主 `127.0.0.1` 的 SSH 端口 |
| 实验网卡 | 宿主网桥，地址取自主机清单 | 宿主与节点、节点之间的流量，Ansible、集群服务、VIP |
{.wide}

有了网桥，QEMU 就能以普通用户身份运行：macOS 宿主使用固定版本的 `socket_vmnet` 守护进程；Linux 宿主使用由 NetworkManager 或 systemd-networkd 管理的 `barn0` 网桥，配合发行版自带的 `qemu-bridge-helper`。创建网桥是 `barn setup` 中一次性的 `sudo` 步骤。

**体现在使用上。** 节点之间、节点与宿主之间按清单地址直接互通，也能直接上网，宿主上不需要任何 NAT 规则。[为什么每个节点有两块网卡](/zh/blog/design/fixed-ip-two-nics/)

## 镜像、磁盘与配置各自独立变化 {#storage-and-configuration-lifetimes}

**问题。** 基础镜像下载量大，根盘可以随时丢弃，数据盘上的测试数据却可能要一个小时才能重新生成。把它们的生命周期绑在一起，要么频繁重新下载，要么一不小心就丢数据。

**决策。** 每一层有自己的生命周期：

- 校验过的基础镜像以只读方式缓存在 `$BARN_HOME/images`，所有节点共享；每个节点的根盘是其上的精简写时复制层。
- `barn update` 刷新镜像目录，不动已有根盘；新建和重建的节点才使用新镜像。
- 标记为 `persistent: true` 的数据盘在 `destroy` 和 `recreate` 后保留。
- `barn image prune` 只删除没有任何引用的镜像。

**体现在使用上。** 新建节点很快，几乎不占磁盘空间；节点何时换用新镜像由你决定。[各操作保留哪些数据](../../start/storage/#what-survives-each-operation)

## 先核验身份，再动手 {#safety-boundary}

**问题。** PID 文件只记录一个数字。崩溃或重启之后，这个数字可能属于一个不相干的进程；损坏的状态文件里的路径也可能指向不该碰的地方。盲目相信它们，就可能杀错进程，或删掉仍在使用的磁盘。

**决策。** QEMU 和镜像下载以普通用户身份运行；只有 `setup`、`network install/uninstall` 和 `hosts install/uninstall` 会用到 root。Barn 向进程发信号或删除节点文件之前，会核对文件属主、路径是否位于部署目录内、通过 QEMU 控制套接字（QMP）返回的虚拟机名称和 UUID，以及进程启动时间和命令行。任何一项无法确认，就停止并报告，绝不猜测。

**体现在使用上。** 被中断的命令可以放心重跑；偶尔出现的“identity mismatch”错误，意味着 Barn 拒绝操作一个无法证明属于自己的对象。[PID 不等于虚拟机](/zh/blog/design/identity-before-pid/) · [安全与信任](../security/)
