---
name: barn
description: "Barn 虚拟机：用 Barn（github.com/pgsty/barn，文档 barn.pgsty.com）在 macOS 或 Linux 上拉起本地虚拟机，包括由一份 Ansible/Pigsty 兼容清单描述的固定 IP 多节点 Linux 实验环境（QEMU），以及 Apple Silicon 上的原生 macOS 虚拟机。适用场景：为开发、测试、CI 或复现问题准备 Linux 或 macOS 虚拟机；为 Pigsty 拉起沙箱节点；用 Barn 替换 Vagrant；多发行版、多架构测试；在客机里执行命令、传文件、访问服务；排查、变更和清理虚拟机。不用于开发 Barn 本身（遵循其仓库的 AGENTS.md）。"
---

# Barn 虚拟机

> Barn 技能的公开版。地址：<https://barn.pgsty.com/v1.8/skill.zh.md> · English：<https://barn.pgsty.com/v1.8/skill.md>。保存为技能目录 `barn/` 下的 `SKILL.md`，或直接把地址交给任何 agent。2026 年 12 月 26 日更新，适用于 Barn 1.8.0（内置目录 `2026122602`）。本版示例显式选择 Debian 13。

Barn（Bootstrap And Run Nodes）是在本机创建虚拟机的 CLI，有两套互相独立的工作流：

- **Linux 实验环境**：在 macOS（HVF）或 Linux（KVM）宿主上，用 QEMU 按一份 Ansible YAML 主机清单拉起固定 IP 的节点，带 SSH、免密 sudo 和测试数据盘。同一份清单可以直接交给 Pigsty 或 `ansible-playbook -i`。
- **macOS 虚拟机**：`barn mac` 在 Apple Silicon 上通过 Apple Virtualization 运行具名的 macOS 27 客机，带桌面窗口、SSH、共享目录和剪贴板同步。

Barn 只负责把机器准备好。机器上装什么，比如 Pigsty、数据库或用户的应用，交给上层工具。

## 怎么用这份文件

命令、参数和行为以 Barn 文档和本机的 `barn <command> --help` 为准。本文提供心智模型、文档索引、场景参考和少数几条硬边界；具体怎么做，读对应的文档，再结合用户的项目自己判断。

需求往往只有一两句话：“拉一台 Ubuntu 试一下”“给 Pigsty 起个四节点沙箱”“把这个项目的 Vagrant 换成 Barn”“开一台干净的 macOS 跑构建”。没说的部分取合理默认值并说明你的选择：新建 Linux 环境用 Debian 13，架构跟随宿主，规格用 Barn 的默认值。只有答案会改变结果时才去问，比如会不会动到用户已有的实验环境、要不要删东西、要不要改宿主或下载几十 GiB。

## 心智模型

- **每个 `BARN_HOME` 只有一套 Linux 部署。** 状态保存在 `$BARN_HOME`（默认 `~/.barn`）。同一用户可以登记多个 home。换目录不会多出一套实验环境，在任何目录里运行 `barn up`，面对的都是选中的 home。
- **清单就是期望状态。** 清单是静态的 Ansible YAML：IP 作为主机键，`vm_*` 描述硬件，Barn 不读的变量（例如 Pigsty 的 `pg_*`）原样留给上层。`-f` 优先，否则在当前目录依次查找 `barn.yml`、`barn.yaml`、`pigsty.yml`、`pigsty.yaml`。`plan` 看差异，`up` 收敛；用 `resize` 调整 CPU、内存或扩大受支持的根分区。更换基础镜像、调整数据盘布局或修改共享目录时，使用 `recreate`。
- **删除永远是显式的。** 从 YAML 里删掉主机不会删除虚拟机，`plan` 只会把它标成 `missing`；只有 `destroy` 和 `purge` 会删除。
- **一个 /24 私网。** `.1` 是宿主，`.2`–`.8` 保留，节点从 `.9` 起。节点名只能用小写字母、数字和连字符。
- **默认值。** 1.8.0 新建的环境默认使用 Debian 13（`d13`）。已有环境沿用保存的默认镜像。每个节点 1 vCPU、2 GiB 内存、64 GiB 根盘，另有 128 GiB 测试盘挂在 `/data`，登录用户 `dba`。磁盘都是精简置备。
- **macOS 是另一套世界。** `barn mac` 管理具名的 macOS 虚拟机，状态在 `$BARN_HOME/mac`（默认 `~/.barn/mac`），不读清单；Linux 的 `status`、`destroy`、`purge` 不会碰它，反之亦然。

## 权威来源

- 文档：<https://barn.pgsty.com/v1.8/docs/>（中文在 `/v1.8/zh/docs/` 下）。在任意页面 URL 后加 `index.md` 可以读取 Markdown；<https://barn.pgsty.com/v1.8/llms.txt>（中文 `/v1.8/zh/llms.txt`）列出了全部页面。
- 本机版本：`barn version` 和 `barn <command> --help`。文档描述 1.8.0，本机可能更旧；参数以本机帮助为准，缺功能时建议用户升级。
- 实际状态：`barn status`、`barn plan`、`barn mac ls`。加 `--json` 得到结构化结果，退出码的含义见 CLI 契约。
- 源码与发布：<https://github.com/pgsty/barn>，发布说明见 <https://barn.pgsty.com/v1.8/zh/release/>。
- 目标项目自己的 `AGENTS.md`、`CLAUDE.md`、`README` 和 `Makefile` 对该项目有约束力。

文档目录（路径相对于 `https://barn.pgsty.com/v1.8/zh/docs/`）：

| 页面 | 内容 |
|---|---|
| `start/installation/` | 安装、宿主要求、升级 |
| `start/tutorial/` | Linux 快速上手：从单节点扩展到多节点 |
| `start/macos/` | macOS 虚拟机：创建、桌面、SSH、共享目录、清理 |
| `start/operations/` | 日常操作：查看、启停、变更、并发、销毁 |
| `start/storage/` | 数据盘与保留规则、传文件、访问客机服务、共享目录 |
| `start/images/` | 选择镜像、国内镜像源、自建仓库、导入 qcow2 |
| `start/automation/` | 无人值守、`--json` 与退出码、`provision` 脚本、配合 Pigsty |
| `start/troubleshooting/` | 宿主、网络、镜像、漂移、中断和 SSH 的排查手册 |
| `start/uninstall/` | 分层清理与卸载 |
| `reference/configuration/` | 清单字段、默认值、资源缩放、数据盘、共享、命名与地址、漂移 |
| `reference/commands/` | 每条命令的参数、默认值和示例 |
| `reference/cli/` | 结构化输出、退出码、中断恢复、环境变量 |
| `reference/images/` | 镜像别名、目录签名、缓存与修剪 |
| `reference/mac/` | `barn mac` 的规则、JSON 结果、失败原因和文件布局 |
| `about/status/` | 平台与限制 |
| `about/security/` | 权限、凭据与信任边界 |

设计取舍和验收记录在 <https://barn.pgsty.com/v1.8/zh/blog/design/>。想知道某个行为为什么这样设计、某项能力是否存在时去那里查，并分清已发布、未发布和提案。

## 动手之前

- **先看现场。** 运行 `barn version`、`barn status`，macOS 场景再看 `barn mac ls`。如果已经有一套 Linux 实验环境，它很可能正在被用户使用；用另一份清单 `up` 会改动这一套。先说明影响，再决定沿用、调整，还是在用户同意后销毁。
- **Agent 的 shell 通常没有终端。** 首次 `up` 不会弹出确认，只报告缺什么；准备宿主要用 `barn setup --yes`，它会安装软件包、创建私网并调用 sudo。`destroy` 和 `recreate` 没有 `--yes` 会拒绝执行，`purge` 则完全不询问。改宿主、删虚拟机、几十 GiB 的下载都先征得用户同意；sudo 需要密码时，把命令交给用户在自己的终端里运行。
- **慢操作要说明。** 首次下载 Linux 镜像，以及首次准备 macOS 母盘（约 24 GiB 下载加 20 分钟安装）都需要时间。告诉用户在等什么，放到后台运行，不要反复重试。在中国大陆，首次 `barn up` 可以加 `--mirror` 使用国内镜像源。
- **文件各归其位。** 清单和脚本放在用户指定的目录或项目里；虚拟机磁盘和镜像缓存留在 `~/.barn`，不要复制进仓库。

## 场景参考

先找最接近的场景，读它指向的文档，再按用户的实际需求调整。下面的命令是起点，不是剧本。

### 一台 Debian 13 机器

最常见的需求：一台干净的 Linux，用来试命令、跑测试或复现问题。

```bash
barn init -I d13           # 在当前目录生成单节点 Debian 13 清单 barn.yml
barn setup --dry-run       # 首次使用时查看宿主要改什么
barn up                    # 创建虚拟机并等待 SSH 就绪
barn exec meta -- uname -a
```

`barn ssh` 以 `dba` 登录，`up` 还会写好 SSH 别名，`ssh meta` 直接可用。参考 `start/tutorial/`。

### 多节点固定 IP 实验环境

etcd、Patroni、Kafka、Kubernetes 这类集群软件需要几台互通的机器。`barn init dual|trio|full` 生成 2、3、4 节点模板，`-I` 指定镜像，`-c` 换网段；节点在同一个 /24 里互通，控制节点（`admin_ip`）已经配好到其它节点的 SSH。起大拓扑之前，按节点数乘以规格估算一下宿主资源。参考 `start/tutorial/#scale` 和 `reference/configuration/`。

### Pigsty 沙箱

Pigsty 的 `./configure -c <模板>` 生成的 `pigsty.yml` 就是 Barn 能读的清单，模板见 Pigsty 仓库的 `conf/`（`meta`、`dual`、`trio`、`full`、`simu` 等）。在 Pigsty 目录里：

```bash
./configure -c full
barn plan -f pigsty.yml -I d13
barn up -f pigsty.yml -I d13
```

机器就绪后，登录控制节点，按 Pigsty 文档安装：[安装](https://pigsty.io/docs/deploy/install/)、[沙箱](https://pigsty.io/docs/deploy/sandbox/)。截至本快照，Pigsty `Makefile` 里的 `make full` 等目标仍调用 Vagrant，先看仓库里有没有现成的 Barn 入口。

几个容易踩的地方：显式传 `-f`，免得同目录的 `barn.yml` 抢先；Barn 的默认规格比旧 Vagrant 模板小，跑重负载时提高 `vm_cpu`、`vm_mem` 或 `vm_scale`；落在 `.2`–`.8` 的 L2 VIP 与 Barn 的保留段冲突；带点的 `nodename` 不合法，改用短名，把域名放进 `vm_alias`。参考 `start/automation/#pair-the-lab-with-pigsty` 和设计文[《Pigsty 用 Barn 替换 Vagrant》](https://barn.pgsty.com/v1.8/zh/blog/design/pigsty-barn-migration/)。

### 替换 Vagrant

先读懂项目里的 `Vagrantfile` 和外围脚本实际依赖什么，再做映射，不要逐行翻译：

| Vagrant | Barn |
|---|---|
| 多机定义、`private_network` IP、CPU 和内存 | 清单里的主机 IP、`vm_cpu`、`vm_mem`、`vm_scale` |
| box | `vm_image`（别名、`:channel` 或 `@版本`），自有镜像用 `barn image import` |
| `up`、`halt`、`reload`、`destroy` | `up`、`stop`、`reload`、`destroy` |
| `ssh`、`ssh-config` | `ssh`、`exec`、`ssh-config` |
| shell 或 Ansible provisioner | `barn provision --script`，或在控制节点、宿主上用同一份清单跑 `ansible-playbook -i` |
| synced folder | `vm_shares`（9p），或 `scp`、`rsync` |
| forwarded port | 直连固定 IP，或 `ssh -L` |
| 具名磁盘快照 | `barn snapshot save baseline meta`，再用 `barn snapshot verify baseline` 校验。先停止快照内的节点，再执行 `barn snapshot restore baseline`。 |

用 `barn snapshot restore baseline --dry-run` 查看恢复范围。恢复会原地替换原节点的磁盘，持久盘须额外确认。恢复前不要运行 `purge` 或 `nuke`。需要偏移客机时间做测试时，先运行 `barn time auto disable meta` 并检查客机 NTP。测试结束后运行 `barn time auto enable meta`。

没有对应物的：suspend/resume、Windows 宿主、强制断电，以及完全隔离地同时运行多套 Linux 环境。不同的 `BARN_HOME` 仍共享宿主网络和 SSH 别名空间。遇到这些要如实告诉用户，给出替代方案或保留旧路径，而不是假装等价。设计文[《Barn 可以向 Vagrant 学什么》](https://barn.pgsty.com/v1.8/zh/blog/design/vagrant-workflow-boundary/)列出了已有能力和缺口。

### 多发行版与多架构

可选系列：Ubuntu 22.04/24.04/26.04（`u22`/`u24`/`u26`）、Debian 12/13（`d12`/`d13`）、Rocky Linux 8/9/10（`el8`/`el9`/`el10`），以及只能在 amd64 Linux 宿主上运行的 CentOS 7（`el7`）。`barn image list` 显示本机目录里的实际版本。

一套部署里的节点可以各用不同的发行版，每台主机写自己的 `vm_image` 即可；客机架构则由整套部署共享，amd64 与 arm64 的矩阵要分几轮先后运行。跨架构客机走 QEMU TCG 软件模拟，能跑但慢，适合兼容性测试。`-I` 和 `-A` 可以临时覆盖镜像与架构而不改清单。需要可复现时，把镜像钉到精确版本（`d13@<版本>`）。`d` 和 `debian` 均指向 `d13`。选择 Ubuntu 24.04 用 `u24`，选择 Ubuntu 26.04 用 `u26`、`u` 或 `ubuntu`。参考 `start/images/` 和 `reference/images/`。

### 脚本与 CI

无人值守时，先用 `validate`、`plan`、`setup --dry-run` 看清计划，再运行 `setup --yes` 和 `up --json`。默认情况下，`up` 会通过管理 SSH 核对客机就绪标记。即使数据盘、私网或共享目录报告限制，命令也可能返回 0，应检查 JSON 中每个节点的 `warnings` 和 `repairs`。要在多台客机里批量跑脚本，用 `barn provision --script`，脚本应当可以重复执行。参考 `start/automation/` 和 `reference/cli/#exit-codes`。

### macOS 虚拟机

需要 Apple Silicon、macOS 27 或更高版本、已登录的桌面会话，以及随 Homebrew 或 Apple Silicon 发行包安装的 `Barn.app`；不需要 sudo。

```bash
barn mac doctor
barn mac up dev --cpu 8 --memory 16G --share ~/src
barn mac exec dev -- sw_vers
barn mac open dev          # 用户需要看桌面时
```

首次运行会从 Apple 下载约 24 GiB 的恢复镜像并安装母盘，总共要预留约 65 GiB 磁盘；非交互环境要加 `--yes` 才会下载，所以先问用户。之后的机器从母盘克隆，几秒就能创建。Apple 限制每台 Mac 同时最多运行两台 macOS 虚拟机，其它工具创建的也算在内。参考 `start/macos/` 和 `reference/mac/`。

### 传文件与访问服务

`up` 写好 SSH 别名后，`ssh`、`scp`、`rsync` 和 IDE 远程开发都能用节点名直连。监听固定 IP 的服务，宿主可以直接访问；只监听 `127.0.0.1` 的服务用 `ssh -L` 转发。想让浏览器、`psql` 也认识节点名，用 `barn hosts install`，它会修改 `/etc/hosts`，需要 sudo。参考 `start/storage/`。

## 变更、排错与清理

- 改完清单先运行 `plan`：`create` 用 `up`，`resize` 用 `resize <节点>`（保留磁盘和身份），`recreate` 用 `recreate <节点>`（换掉根盘和非持久数据盘），`missing` 要么恢复条目，要么显式 `destroy <节点>`。
- `barn up` 可以重复执行：健康的节点保持运行，没完成的步骤会重试。出错时先看 `barn doctor` 和 `barn logs <节点>`，再按 `start/troubleshooting/` 处理。
- 数据盘是一次性测试存储：`recreate` 和 `destroy` 会删除非持久数据盘；检查出文件系统损坏时，`up` 会重置它，持久盘也不例外。重要数据留在宿主或版本库里。
- `stop` 和 `start` 保留磁盘；`destroy` 删除虚拟机，保留持久数据盘、镜像缓存和私网；`purge` 不经确认删除整套 Linux 部署，包括持久数据盘；`barn mac destroy` 删除指定的 macOS 虚拟机。这些都是用户的数据，删除前先问。

## 汇报

说清楚：建了哪些节点（名字、IP、镜像版本、规格），怎么连上去，`up` 报告了哪些警告，宿主上改了什么（软件包、私网、`~/.ssh/config`、`/etc/hosts`），现在还有什么在运行，以及怎么停、怎么删。没做或没验证的，直接说明。
