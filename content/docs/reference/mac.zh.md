---
title: Mac 运行时参考
description: barn mac 虚拟机由哪些部分组成、网络如何分配，以及脚本依赖的 JSON 结果、失败原因与文件布局。
weight: 25
icon: fa-brands fa-apple
lastmod: 2026-11-27
---

`barn mac` 在 Apple 芯片 Mac 上运行具名 macOS 虚拟机，与 Linux 实验环境并存但互不相干。本页定义脚本与 AI 代理所依赖的契约：每台虚拟机拥有什么、网络如何分配、命令返回什么、如何报错，以及状态存放在哪里。
{#commands}

各子命令的语法与选项见 [macOS 命令参考](../commands/mac/)，上手流程见 [macOS 虚拟机](../../start/macos/)。
{#flags-by-command}

```text
barn [--json|--yaml] [-v|--verbose] mac <command> [flags] [name...]
```

## 宿主与 runner {#runner}

Barn 通过 `Barn.app`（macOS 宿主上运行虚拟机的原生应用包）调用 Apple Virtualization 框架。Apple 芯片发行包和 Homebrew 安装都附带该 App（[安装](../../start/macos/#install)）。CLI 与 App 必须来自同一次构建：执行任何虚拟机操作前，CLI 会检查 App 中的 runner 是否使用协议版本 `2`；`barn mac doctor` 还会校验 runner 的本地代码签名。

- 以当前登录桌面的用户身份运行 `barn mac`。需要与 runner 通信的命令会以 `mac_root` 拒绝 `root`，并以 `mac_host_unsupported` 拒绝非 Apple 芯片或低于 macOS 27 的宿主。磁盘空间与两台虚拟机的上限见[运行要求](../../start/macos/#requirements)。
- 在 Linux 与 Intel Mac 上，`barn --help` 不显示 `mac`。`barn mac image ls` 这类只读取本地状态的命令无需 runner 也能运行。
- 不带子命令运行 `barn mac` 等同于 `barn mac ls`。
- CLI 根据自身解析后的可执行文件路径查找 runner，覆盖应用包（`Barn.app/Contents/MacOS/barn-mac-runner`）、pkg 安装器和 Homebrew `libexec` 三种布局。设置 `BARN_MAC_RUNNER` 可改为指定的绝对路径、相对路径或 `~/` 路径。

## 虚拟机 {#machines}

每台虚拟机都有名称，拥有从共享基础镜像克隆出的写时复制磁盘、独立的私有网络与固定地址、一个免密 sudo 的管理员账号，以及专属的 SSH 密钥。Mac 虚拟机不加入 Linux 实验环境，也不读取其主机清单；Linux 的 `destroy` 与 `purge` 不会触及它们。

名称长 1–32 个字符，只含小写字母、数字和中间连字符，并以字母开头（如 `mac1`、`dev`、`build-2`）。默认名称为 `mac1`。

| 设置 | 新建时的默认值 | 修改方式 |
|---|---|---|
| CPU | `4` | 停机后 `configure --cpu` |
| 内存 | `8 GiB` | 停机后 `configure --memory` |
| 共享目录 | 无 | 停机后 `configure --share` / `--unshare` |
| 网段 | 第一个空闲 `/24` | 停机后 `configure --subnet` |
| 剪贴板同步 | `on` | 随时 `configure --clipboard`，下次启动生效 |
| 磁盘容量 | 已准备基础镜像的容量；首个基础镜像为 `100 GiB` | 固定 |
| 管理员账号 | 宿主 macOS 用户名；不是合法账号名时为 `barn` | 固定 |
| macOS 版本 | 默认基础镜像 | `recreate --update`（会擦除磁盘） |
{.wide .expand}

磁盘容量和管理员账号在虚拟机整个生命周期内固定，`recreate` 后依然保留；需要不同的值时请新建一台虚拟机。各参数的取值范围与语法见 [`barn mac up`](../commands/mac/#barn-mac-up) 和 [`barn mac configure`](../commands/mac/#barn-mac-configure)。
{#flag-values}

- **管理员账号**：配置免密 sudo、Ed25519 SSH 密钥登录、桌面自动登录，并开启“远程登录”；SSH 密码认证处于关闭状态。锁屏和图形界面管理员授权需要的随机本地密码保存在该虚拟机的 `password` 文件中（权限 `0600`），可用 `barn mac password` 查看。
- **主机名**：客机电脑名称（ComputerName）为 `<name>`，本地主机名（LocalHostName）为 `barn-<name>`（可通过 `barn-<name>.local` 访问）。
- **共享目录**：一个 VirtioFS 设备把所有共享挂载到客机的 `/Volumes/My Shared Files/<name>`。每个宿主源路径必须解析为已存在的目录，支持符号链接。共享名可以包含空格与 Unicode，须为 1–255 字节的合法 UTF-8，不能是 `.` 或 `..`，也不能含 `/` 或 ASCII 控制字符。`configure --share` 使用已有名称时，会替换该共享的路径与读写模式。
- **剪贴板同步**：虚拟机桌面窗口获得或失去焦点时，Barn 通过该虚拟机的 SSH 连接同步不超过 1 MiB 的纯文本，跳过标记为敏感（concealed）的剪贴板条目。
- **宿主上限**：每台 Mac 同一时间最多运行两台 macOS 虚拟机，所有应用合计，正在安装的基础镜像也计入（见[运行要求](../../start/macos/#requirements)）。启动第三台会以 `mac_vm_limit` 失败，并指出应停止哪一台。

## 网络 {#networks}

每台虚拟机独占一个私有 `/24`，因此地址在重启后保持不变，也不会与其他虚拟机或 Linux 实验环境冲突。虚拟机启动时，它的 runner 通过 Apple [共享模式 `vmnet` API](https://developer.apple.com/documentation/vmnet/vmnet_network_configuration_create(_:_:)) 创建这个网络，停机时销毁，全程不需要 root，也不需要后台守护进程。

| 项目 | 取值 |
|---|---|
| 网段 | 在 `10.10.20.0/24` 至 `10.10.59.0/24` 中选第一个既不与宿主路由重叠、也未被其他虚拟机占用的 `/24`；或用 `--subnet` 显式指定 |
| 网关 | `.1`，位于宿主 Mac |
| 客机地址 | `.10`，按虚拟机 MAC 地址做 `vmnet` DHCP 保留 |
| 连通范围 | 宿主与客机互通，出站走 NAT；不桥接局域网，不做入站端口转发 |
{.wide .expand}

如果之后新增的路由（例如 VPN）与虚拟机已保存的网段重叠，`start` 会以 `mac_subnet_in_use` 拒绝启动。运行 `barn mac configure NAME --subnet auto` 即可迁到空闲网段。Barn 把客机主机密钥固定在 `barn-mac-<instance_id>` 而不是 IP 地址上，因此换网段后 SSH 信任不受影响。

macOS 的“本地网络”隐私权限可能阻止第三方终端或 IDE 访问客机网段，通常表现为 `No route to host`。请在 **系统设置 → 隐私与安全性 → 本地网络** 中允许该应用。`barn mac ssh` 与 `exec` 不受影响：它们调用 `/usr/bin/ssh`，Barn 自身的 SSH 传输则经过 `/usr/bin/nc`，两者都是 Apple 系统程序。

## SSH 与 exec {#ssh-and-exec}

`barn mac ssh` 和 `barn mac exec` 都使用虚拟机专属私钥和固定的主机密钥连接，并返回远端命令的退出码。两者的区别在于如何把命令交给客机：

- `ssh` 把 `--` 之后的参数拼成一条命令字符串交给客机 shell，行为与普通 `ssh` 相同；不带命令时打开交互式 shell。
- `exec` 把程序名和各个参数分别传入，空格、引号和空字符串参数都原样保留；它必须带命令。管道、重定向和复合命令请包在 `sh -c '...'` 中。为保持兼容，`exec` 也接受单个命令字符串作为 shell 简写；新脚本请分开传参，或显式使用 `sh -c`。

```bash
barn mac ssh dev
barn mac ssh dev -- 'sw_vers; id'
barn mac exec dev -- sw_vers
barn mac exec dev -- printf '<%s>\n' 'a b' ''
barn mac exec dev -- sh -c 'sw_vers; id'
barn --json mac exec dev -- sh -c 'echo out; exit 3'
```

两条命令共用的参数规则：

- 远端命令始终放在 `--` 之后，且第一个参数不能为空。交互式的 `barn mac ssh dev` 不需要分隔符。
- `--` 之前只能放 Barn 参数（`--json`、`-v`、`--help`）和至多一个已存在的虚拟机名；省略名称时选择默认虚拟机。`--` 之后的内容全部属于客机命令。
- 虚拟机名不存在或参数有误时，命令在建立连接前以退出码 `2`（`usage`）结束，并提示运行 `barn mac ls`。
- `--json` 必须搭配远端命令使用；交互式 shell 没有 JSON 形式。

## JSON 输出 {#json-output}

除交互式 `ssh` 外，所有 `barn mac` 命令都支持 `--json` 与 `--yaml`：结果写到 stdout，进度写到 stderr。

### `ls` {#ls}

在这个示例中，`barn mac image update` 已把 27.2.1 设为默认基础镜像（`base`），而 `mac1` 仍运行它克隆时所用的 27.0 基础镜像（`machines[0].image`）。

```json
{
  "schema_version": 2,
  "root": "/Users/alice/.barn/mac",
  "prepared": true,
  "base": {"version": "27.2.1", "build": "26B131", "base_id": "26B131-c8269f7cdc99451b71db4104"},
  "machines": [
    {
      "name": "mac1",
      "kind": "macos",
      "state": "running",
      "ready": true,
      "ssh": "ready",
      "address": "10.10.20.10",
      "address_stable": true,
      "ssh_host": "10.10.20.10",
      "ssh_port": 22,
      "user": "alice",
      "image": {"version": "27.0", "build": "26A428", "base_id": "26A428-e16af589f4b705ca397f5b21"},
      "cpus": 4,
      "memory_bytes": 8589934592,
      "disk": {"capacity_bytes": 107374182400, "allocated_bytes": 1202647040},
      "network": {"subnet": "10.10.20.0/24", "gateway": "10.10.20.1", "address": "10.10.20.10"},
      "shares": [{"name": "src", "host": "/Users/alice/src", "guest": "/Volumes/My Shared Files/src", "readonly": false}],
      "clipboard": true,
      "pid": 2545,
      "instance_id": "b1482ffc-2da7-45d9-ace5-c5f3193a9172",
      "warnings": []
    }
  ],
  "running": 1,
  "limit": 2
}
```

| 字段 | 取值 |
|---|---|
| `base` | 新建虚拟机使用的默认基础镜像 |
| `machines[].image` | 该虚拟机克隆时使用的基础镜像 |
| `state` | `prepared`（已创建、尚未完成首次启动）、`starting`、`running`、`stopping`、`stopped`、`unknown` |
| `ready` | 本次检查确认客机 SSH 与免密 sudo 可用时为 `true` |
| `ssh` | `ready`、`pending`（首次启动进行中）、`unavailable`、`offline`、`unchecked` |
| `observed` | 运行中的客机报告的 macOS 版本与基础镜像不同时出现 |
| `window_visible` | 桌面窗口打开时出现 |
| `error`、`warnings` | 该虚拟机最近记录的失败，以及本次检查发现的 SSH 问题 |
| `running`、`limit` | 当前 `BARN_HOME` 中正在运行的虚拟机数，以及 Apple 的单机上限；上限本身在整台 Mac 范围内生效 |
{.wide .expand}

### 生命周期结果 {#lifecycle-results}

单机命令（`up`、`restart`、`open`、`recreate`、`configure`）返回一个结果对象；批量命令（`start`、`stop`、`destroy`）即使只给一个名称，也返回 `{"machines": [...]}`。批量操作部分失败时，结果同时列出成功的虚拟机和失败项，命令以 `5` 退出。

```json
{"name": "mac1", "action": "created", "state": "running", "ready": true,
 "address": "10.10.20.10", "user": "alice", "version": "27.2.1", "build": "26B131"}
```

| 字段 | 取值 |
|---|---|
| `action` | `created`、`started`、`running`（已在运行）、`restarted`、`recreated`、`opened`、`configured`、`stopped`、`powered_off`、`already_stopped`、`destroyed`、`absent` |
| `forced` | 虚拟机被断电而非正常关机时为 `true`：`stop` 或 `restart` 中的两分钟正常关机超时，或使用了 `stop --force`（`action: powered_off`） |
| `window` | 本次操作打开了桌面窗口时为 `true` |
| `warnings` | 非致命提示，例如剪贴板变更将在下次启动时生效 |
{.wide .expand}

其他命令：

- **`exec --json`**：与 Linux `barn exec --json` 结构相同（`node`、`exit_code`、`stdout`、`stderr`）。
- **`password --json`**：返回 `name` 与 `password`；配合 `--copy` 时返回 `{"name": "mac1", "copied": true}`。
- **`ssh-config --json`**：打印时返回 `fragment`；配合 `--install` 或 `--remove` 时返回安装状态。
- **`logs --json`**：返回 `name` 与 `logs`。
- **`doctor --json`**：返回 `ok` 与 `checks[]`（`name`、`ok`、`detail`，可选 `next`）；任一检查失败时退出码为 `3`。

## 失败原因 {#failures}

命令失败时会给出稳定的 `reason`，能给出下一步时还会附带要运行的 `next` 命令。退出码遵循 [CLI 退出码表](../cli/#exit-codes)；`ssh` 与 `exec` 原样透传远端命令的退出码。

| 原因标识 | 退出码 | 含义与下一步 |
|---|---:|---|
| `mac_host_unsupported` | `3` | 宿主不是 Apple 芯片，或 macOS 版本低于 27 |
| `mac_runner_missing` | `3` | `barn` CLI 旁没有安装 `Barn.app` / 原生 runner |
| `mac_runner_protocol` | `3` | 已安装的 `Barn.app` 使用不同的 runner 协议版本；请重新安装相互匹配的 CLI 与 App |
| `mac_root` | `2` | 以 `root` 身份调用；请以当前登录桌面的用户运行，不要加 `sudo` |
| `mac_download_consent` | `2` | 非交互环境下载 macOS 需要 `--yes`（或用 `--ipsw` 提供本地文件） |
| `mac_machine_absent` | `4` | 指定的虚拟机不存在；用 `barn mac up NAME` 创建 |
| `mac_not_initialized` | `4` | 虚拟机尚未完成首次启动；用 `barn mac up NAME` 完成初始化 |
| `mac_not_running` | `4` | 对已停止的虚拟机调用了 `ssh` 或 `exec`；先运行 `barn mac start NAME` |
| `mac_running` | `4` | 所请求的配置变更需要先停机；先运行 `barn mac stop NAME` |
| `mac_configuration_conflict` | `4` | `up` 参数与已有虚拟机不一致；按提示运行 `configure` 或 `recreate` |
| `ssh_config_linked` | `4` | `~/.ssh/config` 是符号链接或硬链接；请手动加入打印出的 `Include` 行 |
| `mac_vm_limit` | `6` | 本机已有两台 macOS 虚拟机在运行；先停止提示中的那一台 |
| `mac_subnet_in_use` | `6` | 宿主路由与虚拟机网段重叠；运行 `barn mac configure NAME --subnet auto` |
| `disk_full` | `6` | 剩余磁盘空间不足以下载或安装 macOS 基础镜像 |
| `mac_machine_damaged` | `7` | 已初始化的虚拟机槽位缺少磁盘或身份文件（槽位目录原样保留，供排查） |
| `mac_readiness_interrupted` | `130` | `barn mac stop` 中断了首次启动期间的 SSH 就绪等待 |
{.wide .expand}

## 文件 {#files}

```filetree {title="$BARN_HOME/mac"}
config.json # 安装身份标识、默认基础镜像与 ssh_config_off 标记
images/
  ipsw/
    <build>.ipsw # 缓存的 Apple 恢复镜像（下载中为 .partial）
    <build>.ipsw.json # 恢复镜像元数据与校验摘要
  base/
    <id>/ # 只读、从未启动过的 macOS 基础镜像目录
slots/
  <name>/
    state.json # 虚拟机记录（schema 2）
    disk.asif # 从基础镜像克隆的写时复制 APFS 磁盘层
    machine-id.bin # Apple Virtualization 机器标识
    auxiliary-storage.bin # NVRAM / 引导辅助存储
    id_ed25519 # 虚拟机专用 SSH 私钥
    id_ed25519.pub # 虚拟机专用 SSH 公钥
    known_hosts # 以 barn-mac-<instance> 固定的客机主机密钥
    password # 随机生成的客机登录密码（权限 0600）
    runner.log # 虚拟机运行日志，由 barn mac logs 读取
runtime/ # 全局状态锁与单机操作锁
```

`$BARN_HOME/mac` 之外的路径：

- **控制套接字**：`/tmp/barn-mac-<uid>-<hash>/`。
- **OpenSSH 配置片段**：`barn mac ssh-config` 维护 `~/.ssh/barn-mac_config`，以及 `~/.ssh/config` 中的 `# barn-mac:include` 区块，与 Linux 的 `# barn:include` 区块互不影响。`barn mac ssh-config --remove` 会在 `config.json` 中设置 `ssh_config_off`，此后生命周期命令不再重新写入 `Include` 区块，直到你运行 `barn mac ssh-config --install`。
- **桌面偏好设置**：窗口位置保存在 `~/Library/Preferences/com.pgsty.barn.plist`（`0.9.0` 使用 `~/Library/Preferences/io.pgsty.barn.mac-runner.plist`）。
- **客机内部**：Barn 写入 `~/.ssh/authorized_keys`、`/private/etc/sudoers.d/80-barn` 与 `/etc/ssh/sshd_config.d/000-barn.conf`，设置 `ComputerName` 与 `LocalHostName`，并用 `pmset` 关闭空闲睡眠。

### 恢复状态 {#recovery-state}

`recreate` 中断后会留下恢复日志，`barn mac image prune` 会保留该日志仍引用的基础镜像，直到恢复清理完成。恢复日志损坏时，`barn mac image ls`、`barn mac doctor` 的空间估算和镜像清理都会失败，直到日志修复为止，期间所有镜像原样保留。某台虚拟机的状态无法读取时，`barn mac ls` 整体失败，但按名称操作其他虚拟机的命令仍可使用。
