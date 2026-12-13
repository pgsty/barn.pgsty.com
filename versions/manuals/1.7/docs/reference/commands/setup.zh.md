---
title: 准备与工具
description: 用 barn setup 准备宿主，生成并校验清单，诊断宿主，查看版本或生成补全脚本。
weight: 10
date: 2026-11-11
lastmod: 2026-12-13
---

`barn setup` 让宿主具备运行 Linux 虚拟机的条件：安装 QEMU 与 UEFI 固件，创建各节点共用的固定 IP 网络，没有清单时顺带生成一份。本页还介绍 `init`、`validate`、`doctor`、`version` 和 `completion`。所有命令都接受[全局选项](/zh/docs/reference/commands/#global-options)；**可用版本** 列从 1.1.0 起标注各选项的可用版本（见[版本基线](/zh/docs/reference/commands/#versions)）。

## `barn setup` {#barn-setup}

```text
barn setup [meta|dual|trio|full] [flags]
```

在终端里第一次执行 `barn up` 时，它会自行完成这些准备，并询问一次。需要预览改动、在脚本或 CI 中准备宿主，或想在第一次 `up` 之前把宿主准备好时，直接运行 `barn setup`。setup 不创建虚拟机，也不下载基础镜像，这些由 [`barn up`](../lifecycle/#barn-up) 完成。

```bash
barn setup --dry-run              # print the plan, change nothing
barn setup                        # print the plan, ask, then apply
barn setup full -I el9 --yes      # generate a four-node EL9 lab without asking
barn setup -f pigsty.yml --yes    # prepare the host for an existing inventory
barn up
```

别名：`s`。

### setup 改动哪些内容 {#setup-steps}

setup 跳过已经满足的步骤，并在第一次改动前打印完整计划：

| 步骤 | 作用 | root |
|---|---|---|
| `dependencies` | 补齐缺失的 QEMU、`qemu-img`、UEFI 固件和 OpenSSH：macOS 执行 `brew install qemu`（需已安装 Homebrew），Linux 使用 `apt-get` 或 `dnf` | 仅 Linux |
| `capabilities` | 执行 [`barn doctor`](#barn-doctor) 的宿主检查 | 否 |
| `network` | 安装或修复[固定 IP 网络](../network/)：macOS 上把 `socket_vmnet` 作为 root 服务装在 `/opt/barn` 下，Linux 上通过 NetworkManager 或 systemd-networkd 创建 `barn0` 网桥 | 是 |
| `verify` | 重新检查已安装的网络 | 否 |
| `config` | 写入生成的清单，或沿用已有清单 | 否 |
{.wide .expand}

网络步骤需要 root，因为它要改动宿主网络；换来的好处是 QEMU 本身以当前用户身份运行。`/etc/hosts` 不在 setup 的范围内：第一次执行 [`barn hosts install`](../access/#barn-hosts-install) 时才安装它所需的 root 所有的 helper，所以 setup 将 `hosts-helper` 步骤报告为 `on-demand`。

在 macOS 上，`socket_vmnet` 依次取自 `BARN_VMNET_ARCHIVE`、Barn 缓存、Homebrew，或从所选仓库或 `github.com/lima-vm` 下载锁定 SHA-256 的版本，用第一个可用的来源；`--mirror` 和 `--repo` 可以更换下载来源。需要走代理时，setup 会经 `sudo` 把 `HTTP_PROXY`、`HTTPS_PROXY`、`ALL_PROXY` 和 `NO_PROXY`（大小写均可）传给 `apt-get` 和 `dnf`。Linux 上的 setup 只安装宿主本机架构的模拟器；要运行异架构客机，需自行安装另一种 `qemu-system-*` 软件包及其 UEFI 固件。

### sudo 与确认 {#setup-privileges}

请以普通用户身份运行 setup。它最多询问一次密码，时机是第一个需要 root 的步骤，询问前会先打印原因；Homebrew 始终以当前用户身份运行。在终端中，setup 先展示计划并询问 `Continue with this setup? [Y/n]`，没有需要改动的内容时不询问。

- `--yes` 跳过这一问题；没有终端时必须提供，否则 setup 以退出码 `2` 失败。它无法代替回答 `sudo`：没有终端时，`sudo` 必须能免密执行，否则 setup 以退出码 `3` 失败，原因为 `sudo_unavailable`（见[故障排查](../../../start/troubleshooting/#setup-needs-sudo)）。
- `--dry-run` 只打印计划，不做任何改动，输出中的 `next:` 一行就是执行该计划的命令。它不能与 `--yes` 同时使用。
- `barn --json setup` 返回 `ready`、`blocked`、`steps[]`、`dependencies`（含缺失能力 `missing[]` 和精确的包管理器命令 `commands[]`）、`network` 以及 `next`/`next_argv`。

### 准备哪份清单 {#setup-inventory}

既不指定模板也不加 `-f` 时，setup 沿用[发现](../../configuration/#discovery)的第一份清单，没有就把 `meta` 模板写入 `./barn.yml`。指定模板（`meta`、`dual`、`trio` 或 `full`，包含 1 到 4 个节点）时生成该实验环境；`-f` 准备一份已有文件，不能与模板同时使用。`-c` 和规格选项只作用于生成的模板：对已有清单，setup 拒绝这些选项，沿用清单时也忽略对应的 `BARN_*` 环境变量。

如果默认子网已被占用，而清单是新生成且未经编辑的模板，setup 会另选一个空闲的私有 `/24`，并将原文件保存为 `barn.yml.before-network-change`。你自己编写或编辑过的清单保留原子网，遇到冲突时 setup 直接停止。

### 选项 {#setup-options}

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-A, --arch string` | 客机架构：`native`、`amd64`、`arm64`；也接受 `x86_64`、`x64`、`aarch64`、`a64` | 1.1.0 |
| `-c, --cidr string` | 规范的 RFC1918 IPv4 `/24` 子网；模板与网络安装默认 `10.10.10.0/24` | 1.1.0 |
| `-C, --cpu string` | 缩放前的基础 vCPU 数，整数 1–256；最终 CPU 数也不能超过 256 | 1.2.0 |
| `-D, --disk string` | 根盘绝对容量，裸整数单位为 GiB，例如 `128GiB`；至少达到基础镜像虚拟容量 | 1.2.0 |
| `-d, --dry-run` | 仅预览计划，不修改状态 | 1.1.0 |
| `-f, --file string` | 要准备的清单；不能与模板位置参数同时使用 | 1.1.0 |
| `-I, --image string` | 镜像引用，如 `d13`、`el10a`、`el9:stable` 或 `d13@20261123`；覆盖所选节点的 `vm_image/vm_version` | 1.1.0 |
| `-M, --mem string` | 缩放前的基础内存，裸整数单位为 MiB，例如 `4GiB`；至少 512 MiB | 1.2.0 |
| `--mirror` | 使用中国官方源 `https://repo.pigsty.cc/barn`；显式 `--repo` 优先 | 1.1.0 |
| `-m, --mode string` | macOS 的 `socket_vmnet` 模式：`host`（默认）或 `shared` | 1.1.0 |
| `-r, --repo string` | 镜像仓库 URL 或本地目录，优先于 `BARN_REPO`；支持 `--mirror` 的命令中也优先于该选项 | 1.1.0 |
| `-S, --scale string` | CPU 与内存的整数倍率，1–256；磁盘容量不缩放 | 1.2.0 |
| `-y, --yes` | 确认并执行显示的计划；系统 `sudo` 仍可能要求密码 | 1.1.0 |
{.wide .expand}

## `barn init` {#barn-init}

```text
barn init [meta|dual|trio|full] [flags]
```

生成一份可编辑、兼容 Pigsty 的清单，不触碰宿主。默认在 `./barn.yml` 写入单节点 `meta` 模板，控制节点地址为 `.10`；`dual`、`trio`、`full` 依次增加 `.11`、`.12`、`.13`。目标文件已存在时默认保留，加 `--force` 才覆盖；`-o -` 输出到 stdout。

四套模板在1.7.0 中都默认写入 `vm_image: d13` 和 `vm_arch: native`。在 Barn 1.4.0 上，生成模板时加 `-I d13` 即可选择 Debian 13。

生成的节点为 1 vCPU、2 GiB 内存、64 GiB 根盘和 128 GiB `/data` 盘，六项规格字段（含 `vm_scale`）全部写入文件，详见[规格覆盖](../../configuration/#specification-overrides)。Barn 1.1.0 的模板为 2 vCPU、4 GiB（见[升级说明](../../../start/installation/#upgrade-barn)）。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-A, --arch string` | 客机架构：`native`、`amd64`、`arm64`；也接受 `x86_64`、`x64`、`aarch64`、`a64` | 1.1.0 |
| `-c, --cidr string` | 规范的 RFC1918 IPv4 `/24` 子网；模板与网络安装默认 `10.10.10.0/24` | 1.1.0 |
| `-C, --cpu string` | 缩放前的基础 vCPU 数，整数 1–256；最终 CPU 数也不能超过 256 | 1.2.0 |
| `-D, --disk string` | 根盘绝对容量，裸整数单位为 GiB，例如 `128GiB`；至少达到基础镜像虚拟容量 | 1.2.0 |
| `--force` | 覆盖目标清单文件；默认保留已有文件 | 1.1.0 |
| `-I, --image string` | 镜像引用，如 `d13`、`el10a`、`el9:stable` 或 `d13@20261123`；覆盖所选节点的 `vm_image/vm_version` | 1.1.0 |
| `-M, --mem string` | 缩放前的基础内存，裸整数单位为 MiB，例如 `4GiB`；至少 512 MiB | 1.2.0 |
| `-o, --output string` | 目标文件，默认 `./barn.yml`；`-` 表示输出到 stdout | 1.1.0 |
| `-S, --scale string` | CPU 与内存的整数倍率，1–256；磁盘容量不缩放 | 1.2.0 |
{.wide .expand}

```bash
barn init -I d13
barn init full -I d13 -A amd64 -o lab.yml
barn init dual -I d13 -c 10.20.30.0/24 -o -
```

## `barn validate` {#barn-validate}

```text
barn validate [flags]
```

在执行 `up` 之前检查清单。`validate` 校验 Barn 读取的每个字段并输出解析后的节点，加 `--json` 则输出完整的解析后规格。用 `-f` 指定清单，或按顺序读取当前目录中的 `barn.yml`、`barn.yaml`、`pigsty.yml`、`pigsty.yaml`，缺少清单即报错。在 1.7.0 中，若已有可读取的部署，校验与 `plan` 使用同一个已保存的镜像默认值。它不接受节点名，覆盖参数只对本次校验生效。要比较清单与正在运行的部署，请用 [`barn plan`](../lifecycle/#barn-plan)。

别名：`v`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-A, --arch string` | 客机架构：`native`、`amd64`、`arm64`；也接受 `x86_64`、`x64`、`aarch64`、`a64` | 1.1.0 |
| `-C, --cpu string` | 缩放前的基础 vCPU 数，整数 1–256；最终 CPU 数也不能超过 256 | 1.2.0 |
| `-D, --disk string` | 根盘绝对容量，裸整数单位为 GiB，例如 `128GiB`；至少达到基础镜像虚拟容量 | 1.2.0 |
| `-f, --file string` | 要校验的清单；省略时在当前目录发现，不回退到已应用状态 | 1.1.0 |
| `-I, --image string` | 镜像引用，如 `d13`、`el10a`、`el9:stable` 或 `d13@20261123`；覆盖所选节点的 `vm_image/vm_version` | 1.1.0 |
| `-M, --mem string` | 缩放前的基础内存，裸整数单位为 MiB，例如 `4GiB`；至少 512 MiB | 1.2.0 |
| `-r, --repo string` | 镜像仓库 URL 或本地目录，优先于 `BARN_REPO`；支持 `--mirror` 的命令中也优先于该选项 | 1.1.0 |
| `-S, --scale string` | CPU 与内存的整数倍率，1–256；磁盘容量不缩放 | 1.2.0 |
{.wide .expand}

```bash
barn validate -f lab.yml
barn --json validate -f lab.yml -I d13 -A arm64
```

## `barn doctor` {#barn-doctor}

1.7 还会检查磁盘、网卡、种子光驱和 VirtIO 校时端口所需的设备型号。`online-snapshot` 连接临时 QEMU 实例，通过 QMP 核对在线备份能力。缺少在线备份支持时可[停机保存](../snapshot/#scope)。缺少 9p 共享或用户定时器只会产生警告。`time-scheduler` 可区分策略关闭与调度器不可用，详见[时间同步](../time/#auto)。

```text
barn doctor [flags]
```

检查这台宿主能否运行 Linux 虚拟机：QEMU、原生加速、固件、OpenSSH、一次短暂的加速启动，以及宿主网络。缺少计算能力时以退出码 `3` 失败，并为每个问题打印一行 `fix:`。网络尚未准备只作为警告，因为 `setup` 会安装它。网络细节请用 [`barn network status`](../network/#barn-network-status) 查看，macOS 客机请用 `barn mac doctor`。

别名：`dt`。没有专属选项。

```bash
barn doctor
barn --json doctor
barn doctor --verbose
```

## `barn version` {#barn-version}

```text
barn version [flags]
```

输出版本、源码提交、构建时间、操作系统与架构，报告问题时请附上；`barn --version` 输出相同的一行。`--json` 返回 `name`、`version`、`commit`、`built`、`os` 和 `arch`。没有发布标记的源码构建显示 `dev`。

别名：`ver`。没有专属选项。

```bash
barn version
barn --json version
```

## `barn completion` {#barn-completion}

```text
barn completion [bash|zsh|fish|powershell] [flags]
```

将指定 shell 的补全脚本输出到 stdout，再按下面的方式安装。补全涵盖命令、选项、模板、镜像别名，并尽力补全节点名。升级 Barn 后请重新生成。请在文本模式下运行：使用 `--json` 或 `BARN_OUTPUT=json` 时，脚本会被包在 `{shell, script}` 对象里。

没有专属选项。

```bash
source <(barn completion bash)
barn completion zsh > "${fpath[1]}/_barn"
barn completion fish > ~/.config/fish/completions/barn.fish
barn completion powershell
```

## 实现依据 {#implementation}

命令入口见 `cmd/barn/command_setup.go`，宿主准备逻辑见 `internal/setup/`。诊断命令和根命令分别见 `cmd/barn/command_misc.go` 和 `cmd/barn/command_root.go`。
