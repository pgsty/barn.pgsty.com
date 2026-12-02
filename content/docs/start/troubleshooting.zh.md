---
title: 故障排查
description: 面向 setup、网络、镜像、漂移、中断状态与 SSH 的简短安全手册。
weight: 70
icon: fa-solid fa-life-ring
lastmod: 2026-12-02
---

本页按遇到的先后顺序列出 Linux 实验环境的常见问题。每个条目都包含 **现象**、用于确认的 **检查** 和 **处理**。macOS 虚拟机请参阅 [macOS 故障排查](../macos/#troubleshooting)。

## 先运行 `barn doctor` {#run-barn-doctor-first}

```bash
barn doctor
barn network status
barn status
```

`barn doctor` 只检查、不修改宿主：平台、QEMU 与 `qemu-img`、所需的 QEMU 设备、一次 HVF 或 KVM 短启动、UEFI 固件、Linux 上的 `/dev/kvm`、OpenSSH 客户端、部署状态与 `BARN_HOME` 的可用空间，以及宿主网络。每个问题都会打印一行 `detail:`，Barn 知道处理办法时还会打印一行 `fix:`。

计算能力检查失败时以 `3` 退出。网络问题显示为 `blocked`，不影响退出码，所以还要看 `barn network status`。没有其他命令持有锁时，`barn status` 还会收敛中断的虚拟机状态。写脚本或提交问题时，给这三条命令都加上 `--json`。

## 安装失败或找不到 `barn` {#download-and-path-problems}

**现象**：安装脚本连不上 GitHub；或安装后 Shell 提示 `barn: command not found`，`barn version` 显示旧版本。

**检查**：

```bash
command -v barn
barn version
echo "$PATH"
```

**处理**：

- **下载失败**：安装脚本从 GitHub Releases 下载（`--mirror` 只切换客机镜像仓库）。需要代理时，在 Shell 中导出 `HTTPS_PROXY` 或 `ALL_PROXY`；命令行工具不会读取 macOS 系统设置中的代理。
- **找不到或版本旧**：用户态安装脚本把程序放在 `~/.local/bin`。把它加入 `PATH`，再重新检查：

  ```bash
  export PATH="$HOME/.local/bin:$PATH"
  ```

  装了两份（例如 `~/.local/bin` 和 Homebrew）时，更新 `PATH` 选中的那一份，见[升级 Barn](../installation/#upgrade-barn)。
- `barn` 与 `barn-hosts-helper` 必须来自同一版本，并保持发行包中的目录结构。

## `barn up` 找不到主机清单 {#no-inventory-found}

**现象**：`plan`、`up` 或 `validate` 报 `no inventory found in this directory`（退出码 `2`，`reason: no_inventory`）；或 `barn status` 报 `no deployment state found`。

**检查**：

```bash
ls barn.yml barn.yaml pigsty.yml pigsty.yaml
barn status
```

**处理**：在清单所在目录运行命令、传 `-f /path/to/file`，或用 `barn init` 新建清单。在终端中，`barn up` 会自行写出一份起步用的 `barn.yml`；没有终端时，先运行 `barn setup --yes`，再运行 `barn up`。

不带 `-f` 时，`plan`、`up`、`reload`、`resize` 和 `recreate` 依次查找 `barn.yml`、`barn.yaml`、`pigsty.yml` 和 `pigsty.yaml`，一个都没有时才回退到 `BARN_HOME` 中已应用的清单。第一个匹配的文件有语法错误时命令直接报错；旁边还留着旧的 `barn.yml` 时，传 `-f pigsty.yml`。`no deployment state found` 表示当前 `BARN_HOME` 是全新的或已被清除。详见[清单发现](../../reference/configuration/#discovery)。

## 首次 `barn up` 或 `barn setup` 卡在 sudo {#setup-needs-sudo}

**现象**：首次 `barn up` 或 `barn setup` 要求输入密码，或报 `sudo needs a password, but stdin is not a terminal`（退出码 `3`，`reason: sudo_unavailable`）。

**检查**：预览宿主变更而不执行：

```bash
barn setup --dry-run
```

**处理**：在终端中运行。Barn 先打印将要执行的宿主变更，再把终端交给 `sudo`，整条命令只需输入一次密码。`--yes` 只确认 Barn 的计划，无法替 `sudo` 认证，所以自动化环境需要已缓存的 `sudo` 凭据或 `NOPASSWD` sudoers 规则。在 macOS 上，`barn setup` 会先下载并校验固定版本的 `socket_vmnet` 软件包，再请求 `sudo`，因此下载失败不会弹出密码提示。全部选项见 [`barn setup`](../../reference/commands/setup/#barn-setup)。

## `barn init` 拒绝写入符号链接 {#linked-directory}

**现象**：`barn init --force` 报 `will not overwrite …: it is a symlink`。

**检查**：

```bash
readlink -f barn.yml
```

**处理**：Barn 不会透过输出文件的符号链接写入，改为传入链接目标：

```bash
barn init -o "$(readlink -f barn.yml)" --force
```

目录符号链接没有问题，`barn init -o ./lab/config/barn.yml` 也会自动创建缺失的父目录。

## HVF、KVM 或模拟器不可用 {#native-acceleration-or-compatibility-runtime-is-unavailable}

**现象**：`barn doctor` 对 `hvf-real-smoke` 或 `kvm-real-smoke`、`accelerator`、`kvm`、`qemu` 或 `firmware` 报错；或跨架构客机报 `QEMU is not installed (… not found in PATH)`（退出码 `3`，`reason: qemu_missing`）。

**检查**：

```bash
barn doctor
ls -l /dev/kvm      # Linux 宿主
```

**处理**：

- **Linux 上的 KVM**：启用 KVM，并授予当前用户对 `/dev/kvm` 的读写权限。
- **缺少 QEMU 或固件**：运行 `barn setup` 安装宿主软件包。
- **Linux 上的跨架构客机**：`barn setup` 只安装宿主原生架构的模拟器。运行 `vm_arch` 不同的客机前，手动安装对应的 `qemu-system-*` 和 UEFI 固件。macOS 上 Homebrew 的 `qemu` 同时包含 `arm64` 和 `amd64` 模拟器。

Barn 只用 HVF（macOS）或 KVM（Linux）运行原生客机，二者失败时不会退回 TCG 软件模拟。只有异架构 `vm_arch` 或内置兼容规则（如 Apple Silicon 上的 `el8` `arm64`）才使用 TCG，见[运行时策略](../../reference/images/#runtime-policy)。

## 宿主网络已停止、不完整或无效 {#network-is-partial-or-invalid}

**现象**：`barn doctor` 把 `network-*` 检查显示为 `blocked`，并提示 `the Barn network is not ready; run barn setup to prepare it`；或 `barn network status` 报 `partial` 或 `invalid`。

**检查**：

```bash
barn network status --json --verbose
```

**处理**：

- **已停止但完好**：在终端中，`barn up` 会把重启网络加入宿主计划并询问一次。没有终端时，运行 `barn setup --yes`。
- **`partial` 或 `invalid`**：让 Barn 删除它自己创建的内容，不要手动删除系统网络文件。先停止部署，任一节点在运行时卸载都会被拒绝。之后重新准备网络：

  ```bash
  barn network uninstall --json     # 查看删除计划
  barn network uninstall --yes
  barn setup --yes
  ```

- **setup 期间 Linux 网桥测试失败**：Barn 会自动回滚网络变更。只有报 `automatic rollback failed` 时才需要手动清理。
- **macOS 的 `/var/log/barn-vmnet`**：`barn setup` 会修复缺失或权限过严的目录（`root:wheel 0755`），但不会碰符号链接、属主不对或组/其他用户可写的目录。按 `barn network status` 打印的命令处理。

## Linux 网桥 helper 不可用 {#linux-bridge-helper-fails}

**现象**：`barn doctor` 标记 `bridge-helper`，例如 `… is not yet usable by this user` 或 `… the invoking user is not in group …`。

**检查**：

```bash
id
stat -c '%U:%G %a %n' /usr/lib/qemu/qemu-bridge-helper
dpkg-statoverride --list /usr/lib/qemu/qemu-bridge-helper
```

**处理**：

- **Debian 与 Ubuntu**：helper 应为 `root:<group> 4750`，且当前用户属于该组。`barn setup` 通过 `dpkg-statoverride` 设置，`barn network uninstall` 会恢复原状。如果 Barn 网络是其他用户安装的，先以该用户身份卸载，再以你自己的身份运行 `barn setup`。
- **RPM 系宿主**：软件包自带的权限是 `4755`，Barn 不会修改。权限不符时，重新安装发行版的 QEMU 软件包。

## 节点未能就绪 {#a-node-did-not-become-ready}

**现象**：`barn up` 以 `5` 退出并报 `N of M node(s) failed: <node> (<stage>: <error>)`；或以 `0` 退出，但在 `nodes[].warnings` 中列出警告。

**检查**：

```bash
barn status
barn logs <node>                  # 客机串口控制台
barn logs <node> --source qemu    # QEMU 标准错误与诊断信息
barn logs --source events         # 宿主准备与部署事件
```

**处理**：Barn 经管理 SSH 读取 `/var/lib/barn/ready.json`。节点名、代次（`generation`）和配置摘要（`spec_hash`）都与宿主预期一致，节点才算就绪。按日志指出的原因修复后，再次运行 `barn up`。它只重试未完成的阶段，不会重启正常的虚拟机。加 `--rollback` 可在同一次运行中清除首次准备失败留下的产物。

客机的可选配置阶段会记录警告。只要所选节点全部通过就绪检查，`barn up` 即使带有下列警告，也可能返回 `0`。

| 警告 | 处理 |
|---|---|
| 数据盘不可用 | 解决设备缺失、文件系统工具缺失、挂载点被占用或宿主 I/O 错误，再运行 `barn up`。带分区表、有签名但无 UUID 或使用不支持的文件系统特性的磁盘会保留数据且不挂载，见[各操作保留什么](../storage/#what-survives-each-operation)。 |
| 共享目录只读 | 检查宿主和客机两侧的写权限，再运行 `barn up`。 |
| 客机 hosts 或控制节点 SSH 未完成 | 运行 `barn up`，重写客机内由 Barn 管理的文件。 |
| 私网接口不可用 | 检查 `barn network status`，修复宿主网桥或 vmnet，再运行 `barn up`。 |
{.wide .expand}

无论宿主是 macOS 还是 Linux，Linux 共享目录都要求 QEMU 和客机内核同时支持 9p。客机内核不支持 9p 时，改用 SSH、`scp` 或 `rsync` 复制文件。

## SSH 连接节点失败 {#ssh-fails}

**现象**：`ssh meta` 或 `barn ssh meta` 失败，或 `barn up` 报 `control-ssh` 警告。

**检查**：

```bash
barn status
barn ssh-config
barn logs <node>
```

**处理**：

| 看到的情况 | 处理 |
|---|---|
| `barn ssh meta` 可用但 `ssh meta` 不行 | `~/.ssh/config` 是符号链接或硬链接，Barn 改写 `~/.ssh/barn_config` 并打印了一行 `Include`。把这行加入你的配置。 |
| 部署的 SSH 私钥丢失 | 从备份恢复。Barn 不会为已有虚拟机生成替代密钥。`.pub` 文件丢失时，Barn 会自动从私钥重建。 |
| `control-ssh` 警告 | 控制节点上的私钥副本丢失，宿主到客机的 SSH 不受影响。运行 `barn up` 恢复。 |
| 远端命令被当成 Barn 参数解析 | 在节点名和命令之间加 `--`：`barn exec meta -- hostname`。见 [远程命令](../../reference/commands/access/#remote-commands)。 |
{.wide .expand}

有两种情况无需处理：已停止虚拟机的本地回环 SSH 端口被其他进程占用时，下次 `barn start` 或 `barn up` 会换一个空闲端口并更新 `~/.ssh/barn_config`；主机密钥按虚拟机实例 UUID 固定，重建节点不会产生过期的 `known_hosts` 错误。

## `barn plan` 显示 recreate 或 missing {#plan-reports-recreate-or-missing}

**现象**：`barn plan` 或 `barn up` 把节点标为 `recreate` 或 `missing`，或 `barn recreate` 以 `4` 退出并报 `reason: nodes_removed`。

**检查**：

```bash
barn plan
barn --json plan
```

**处理**：

- **`recreate`**：节点定义发生了需要新根盘的变化。执行 `barn update` 后，镜像通道或版本前缀解析到新构建的节点也会出现这种情况。先备份根盘和非持久数据盘上的数据（见[各操作保留什么](../storage/#what-survives-each-operation)），再运行 `barn recreate <node>`（脚本中加 `--yes`）。
- **`missing`**：清单中删掉了一个已有虚拟机的节点。恢复它的条目，或用 `barn destroy <node>` 删除虚拟机。只要还有节点处于 missing 状态，不带节点名的 `barn recreate` 就会在动任何虚拟机之前停止。

只想重建一个节点时，指定节点名即可：`barn plan node-1` 和 `barn recreate node-1` 会保留未选中节点已应用的定义，它们无关的修改可以以后再处理。地址、别名、控制节点角色或部署级设置上的冲突仍须解决。见[对选定节点应用变更](../operations/#selected-nodes)。

## 镜像目录或镜像校验失败 {#catalog-or-image-verification-fails}

**现象**：`barn update`、`barn image pull` 或 `barn up` 以 `7` 退出（`error: integrity`），并报 `reason: catalog_signature` 或 `catalog_equivocation`；或镜像未通过大小、SHA-256 或 `qcow2` 检查。

**检查**：

```bash
barn --json update
barn image info <image>      # 同时用 qemu-img 校验已缓存的副本
```

**处理**：Barn 会拒绝未知签名者、镜像目录 revision 回退、大小或 SHA-256 不符以及格式错误的 `qcow2` 文件。从签名有效的仓库拉取，例如默认仓库或 `--mirror`。自己的镜像用 `barn image import --sha256 ...` 注册，不要直接复制到 `~/.barn/images`。读取已缓存签名时发生权限或 I/O 错误，退出码是 `1`（运行时错误）而不是 `7`；修正文件权限后重试。信任规则见[信任与校验](../../reference/images/#trust-and-verification)。

## 命令被中断 {#a-command-was-killed}

**现象**：`Ctrl-C` 或 `SIGTERM` 中止了命令，命令以 `130`（`cancelled`）退出；或宿主在操作中途重启。

**检查**：

```bash
barn status
```

如果另一个 Barn 进程持有部署锁，`status` 会显示一条 `note`，等那条命令结束即可。否则 `status` 会按 PID 和启动时间逐一核对记录的 QEMU 进程，并修正状态。

**处理**：

| 中断时的状态 | `barn status` 的动作 / 接下来运行 |
|---|---|
| 宿主重启过，或 QEMU 的 PID 被无关进程复用 | 把虚拟机标为 `stopped`；运行 `barn start` |
| `barn stop` 被中断而 QEMU 仍在运行 | 恢复为 `running`；如仍要停机，再运行 `barn stop` |
| 在线 `barn resize` 已改动运行中的客机后被中断 | 报告 `resize_incomplete`；再次运行 `barn resize <node>` 或运行 `barn restart <node>` |
| 首次 `barn up` 在准备阶段失败 | 修正清单后运行 `barn up -f barn.yml`；Barn 会回滚日志中记录的未完成产物 |
| `barn destroy` 中途被中断 | 再次运行相同的 `barn destroy` 或 `barn purge` 完成清理 |
{.wide .expand}

取消时，Barn 向自己启动的进程发送 `SIGTERM`（`sudo` 会转发给特权命令），最多等待 10 秒。忽略 `SIGTERM` 的子进程会继续运行，直到你手动停止。

如果 Barn 无法确认记录的进程属于该节点，或 QEMU 仍在运行而 QMP 套接字已消失，它会拒绝后续变更，以免误杀无关进程。请保留状态目录和日志（`barn logs <node> --source qemu --verbose`），不要手动删除 PID 或锁文件。

## 提交问题 {#report-a-bug}

请附上完整命令及其退出码、`barn version`、宿主操作系统与架构、QEMU 版本，以及 `barn doctor`、`barn network status` 和 `barn status` 的 JSON 输出。
