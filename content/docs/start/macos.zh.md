---
title: macOS 虚拟机
linkTitle: macOS 虚拟机
description: 用 barn mac 在 Apple 芯片 Mac 上运行 macOS 27 虚拟机：创建、连接、共享文件与剪贴板，以及清理。
weight: 20
icon: fa-brands fa-apple
lastmod: 2026-12-02
---

需要一台干净的 macOS 机器来构建、测试或复现 macOS 专属问题，用完即弃时，就用 `barn mac`。每台虚拟机自带具备免密 `sudo` 的管理员账号、固定密钥的 SSH、桌面窗口、宿主目录共享和剪贴板共享。虚拟机通过 Apple Virtualization 框架以你自己的用户身份运行，全程不需要 `sudo`。

Mac 虚拟机与 Linux 实验环境相互独立：它不读取 `barn.yml`，状态保存在 `$BARN_HOME/mac`（默认 `~/.barn/mac`），Linux 的 `barn destroy` 和 `barn purge` 也不会碰它。

## 前提条件 {#requirements}

- 一台运行 **macOS 27 或更高版本** 的 Apple Silicon Mac，并已登录图形桌面会话。客机同样运行 macOS 27。
- 首台虚拟机约需 **65 GiB** 可用磁盘空间：IPSW 下载（macOS 27.2.1 为 23.8 GiB），外加 Barn 为恢复安装要求的 40 GiB。每台虚拟机都是基础镜像的 APFS 克隆，按实际写入占用空间。首个基础镜像默认容量为 100 GiB。
- 与 CLI 同一版本的 **`Barn.app`**，即运行虚拟机的原生应用包。Homebrew 安装和 Apple Silicon 发行归档均已包含。

Apple Virtualization 框架规定一台 Mac **最多同时运行两台 macOS 虚拟机**，所有虚拟化工具启动的实例以及正在进行的基础镜像安装都计入。磁盘上可以保留更多已停止的虚拟机，任选两台启动，但须遵守 Apple 软件许可协议。

## 安装 {#install}

```bash
brew install pgsty/infra/barn
barn version
barn mac doctor
```

Homebrew 会一并安装经过签名和公证的 `Barn.app` 及配套 CLI 与 helper，不需要 Go 或 Xcode。Apple Silicon 上的[安装脚本与手动归档](../installation/)同样包含该应用。升级或替换应用前，先停止运行中的 Mac 虚拟机。

如需开发 Barn 本身，请参阅[构建 Mac 原生组件](../source-build/#mac-component)。

## 创建第一台机器 {#create-your-first-machine}

```bash
barn mac up
```

本机还没有基础镜像时，Barn 1.4.0 选择 **macOS 27.2.1（`26B131`）**，并在下载前征求确认：

```text
info: macOS 27.2.1 (26B131) is not prepared on this Mac yet.
download:  23.8 GiB from Apple (updates.cdn-apple.com)
then:      install macOS once into a reusable base (about 20 minutes)
free:      551.2 GiB
Download macOS from Apple now? [Y/n]
```

确认后，Barn 依次：

1. **从 Apple（`updates.cdn-apple.com`）下载恢复镜像**，自动续传未完成的部分，并核对 Apple 公布的 SHA-256。
2. **把 macOS 一次性安装成未启动过的基础镜像。** 安装期间占用两个运行名额中的一个。
3. **用 APFS 写时复制从基础镜像克隆出 `mac1`**，启动客机、创建你的账号，等待 SSH 和免密 `sudo` 可用。
{.steps}

```text
NAME  ADDRESS      STATE    MESSAGE
mac1  10.10.20.10  running  created and ready; macOS 27.2.1 (26B131), user alice
ready: barn mac ssh mac1
desktop: barn mac open mac1
```

之后新建的虚拟机克隆同一个基础镜像，几秒即可完成。如果这台 Mac 由旧版本准备过基础镜像，运行 `barn mac image update` 为新虚拟机准备 27.2.1，已有虚拟机保留原基础镜像。

手头已有 Apple 恢复镜像时，用 `--ipsw` 传入即可跳过下载。文件与 Barn 数据在同一 APFS 卷上时，Barn 直接克隆而不复制：

```bash
barn mac up --ipsw ~/Downloads/UniversalMac_27.2.1_26B131_Restore.ipsw
```

在脚本中，传 `--yes` 允许下载，或提前运行 `barn mac setup` 只准备基础镜像、不创建虚拟机。带 `--no-wait` 创建的新虚拟机在进程启动后立即返回；使用 `ssh` 或 `exec` 前，再运行一次不带 `--no-wait` 的 `barn mac up NAME`，完成 SSH 与 `sudo` 配置。

## 使用机器 {#work-in-the-machine}

### 终端与命令 {#shell-and-commands}

```bash
barn mac ssh                                  # 交互式终端
barn mac exec -- sw_vers                      # 运行单个程序
barn mac ssh -- 'id; sudo -n true && echo sudo works'
```

```text
ProductName:		macOS
ProductVersion:		27.2.1
BuildVersion:		26B131
```

客机管理员账号默认与宿主用户名相同，创建时可用 `--user` 另行指定。远端命令前要加 `--`。`ssh` 把命令字符串交给客机 Shell；`exec` 按参数列表直接运行程序，所以管道和重定向要包在 `sh -c` 里（见 [SSH/exec 契约](../../reference/mac/#ssh-and-exec)）。两者都返回远端退出码，加 `--json` 可捕获 `stdout`、`stderr` 和 `exit_code`：

```bash
barn --json mac exec -- sh -c 'echo out; exit 3'
```

```json
{
  "command": "exec",
  "node": "mac1",
  "host": "10.10.20.10",
  "arguments": ["sh", "-c", "echo out; exit 3"],
  "success": false,
  "exit_code": 3,
  "stdout": "out\n"
}
```

完整字段见 [Mac 参考](../../reference/mac/#json-output)。

### 桌面 {#desktop}

```bash
barn mac open
```

`barn mac open` 在原生窗口中显示客机桌面，客机分辨率随窗口大小变化（**View → Enter Full Screen** 进入全屏）。关闭窗口不会停止虚拟机。再次运行 `barn mac open` 可重新打开窗口；虚拟机已停止时，它会先启动虚拟机再显示桌面。

客机窗口获得焦点时，键盘快捷键会发给客机，宿主操作请走菜单栏：

| 菜单项 | 作用 |
|---|---|
| **Machine → Share Clipboard** | 在本次会话中开关纯文本剪贴板同步 |
| **Machine → Restart…** | 重启客机内的 macOS |
| **Machine → Shut Down…** | 正常关闭客机（与 `barn mac stop` 相同） |
| **Window → Keep Running in Background** | 隐藏窗口，虚拟机继续运行 |
| **Barn → Quit Barn…** | 选择让虚拟机在后台继续运行，或将其关机 |

宿主注销或关机时，Barn 请求客机关机，超时仍未停止则直接断电。

每台虚拟机有一个随机密码，用于锁屏和图形界面的管理员授权。复制到宿主剪贴板而不打印出来：

```bash
barn mac password --copy
```

### 剪贴板 {#clipboard}

剪贴板共享通过虚拟机的 SSH 通道传递纯文本，客机内不需要额外代理。切到客机窗口时，带入宿主上复制的文本；切回宿主应用时，带出客机内复制的文本。密码管理器标记为隐藏的条目、图片和文件不会传递。

要从下次启动起关闭某台虚拟机的剪贴板共享，运行 `barn mac configure mac1 --clipboard off`。

### 共享目录 {#shared-folders}

创建虚拟机时传 `--share`，把宿主目录挂载到客机的 `/Volumes/My Shared Files/<name>`：

```bash
barn mac up dev --cpu 8 --memory 16G --share ~/src --share docs=~/Documents:ro
barn mac exec dev -- ls "/Volumes/My Shared Files"
```

共享名默认取目录名，追加 `:ro` 即为只读。每个路径都必须解析到已存在的目录（可以是符号链接），Barn 不会创建或删除宿主目录。要修改已有虚拟机的共享，先停机再用 `configure`：

```bash
barn mac stop dev
barn mac configure dev --share data=/Volumes/Work/data --unshare docs
barn mac start dev
```

macOS 客机中的 VirtioFS 在宿主修改文件后，可能短暂返回缓存的旧内容。构建需要立即拿到准确字节时，用 `scp` 或 `rsync` 把文件复制到客机磁盘。

### 从其他工具 SSH 连接 {#ssh-from-other-tools}

第一台 Mac 虚拟机就绪时，Barn 会在 `~/.ssh/config` 中加入一行带标记的 `Include`，`ssh mac1`、`scp`、`rsync` 和 IDE Remote-SSH 即可使用每台虚拟机自己的密钥和固定主机密钥：

```bash
ssh mac1 'uptime'
rsync -a ./project/ mac1:project/
barn mac ssh-config              # 打印生成的条目
barn mac ssh-config --remove     # 移除 Barn 的 Include，且不再自动添加
barn mac ssh-config --install    # 重新添加
```

如果 `~/.ssh/config` 是 dotfile 工具管理的符号链接，Barn 不改动它，而是打印 `Include` 行供你自行添加。如果你的配置里已有与虚拟机同名的 `Host` 别名，Barn 保留你的别名，自己的条目只按 IP 地址写入。

## 多台机器 {#multiple-machines}

虚拟机名由小写字母和数字组成，以字母开头，中间可含连字符。创建参数（`--cpu`、`--memory`、`--disk`、`--user`、`--share`）在创建时生效。默认分配 4 个 vCPU 和 8 GiB 内存。省略 `--disk` 时，虚拟机沿用默认基础镜像的容量，首个基础镜像默认使用 100 GiB。

```bash
barn mac up dev --cpu 8 --memory 16G
barn mac ls
```

```text
NAME  ADDRESS      STATE    SSH    USER   OS            CPU  MEMORY  DISK                 SHARED
dev   10.10.21.10  running  ready  alice  macOS 27.2.1  8    16 GiB  504.0 MiB / 100 GiB  src,data
mac1  10.10.20.10  running  ready  alice  macOS 27.2.1  4    8 GiB   4.7 GiB / 100 GiB
limit: 2 of 2 macOS VMs are running; stop one before starting another
```

省略名称时，命令作用于唯一的虚拟机或 `mac1`；有多台时，Barn 会要求你指定名称。`--disk` 与已准备基础镜像的容量不同时，Barn 会先按该容量安装新的基础镜像。

每台虚拟机有独立的私有 `/24` 网段，从 `10.10.20.0/24` 开始，客机地址为 `.10`。Barn 会跳过与局域网、VPN、Linux 实验环境或其他 Mac 虚拟机重叠的网段。

## 日常管理 {#everyday-lifecycle}

```bash
barn mac stop dev               # 正常关机；2 分钟后强制断电
barn mac start dev              # 启动并等待 SSH
barn mac restart dev            # 先停后启，应用待生效的 configure 修改
barn mac stop --all             # 停止所有运行中的 Mac 虚拟机
```

`barn mac stop --force` 立即断电；`barn mac start --recovery` 进入 macOS 恢复模式并打开桌面窗口。

`barn mac up` 从不修改已有虚拟机。传入不同的创建参数时，它会提示改用 `configure`：

```text
error: dev already exists, so --cpu would not apply; its configuration and data were preserved
next: barn mac configure dev --cpu 4
```

修改 CPU、内存、共享目录或网段前先停机（剪贴板共享可在运行时切换）：

```bash
barn mac stop dev
barn mac configure dev --cpu 6 --memory 12G --subnet auto
barn mac start dev
```

`barn mac recreate` 用基础镜像的全新克隆替换磁盘，保留名称、账号、硬件设置、共享目录和 IP。`barn mac destroy` 删除虚拟机。两者在终端中都要求输入确认，脚本中传 `--yes`。

```bash
barn mac recreate dev
barn mac destroy dev
```

| 操作 | 客机磁盘与已装应用 | 硬件设置、IP 与账号 |
|---|---|---|
| `stop` / `start`、`restart`、重复 `up` | 保留 | 保留 |
| `configure` | 保留 | 按请求更新 |
| `recreate` | 替换为全新的 macOS 克隆 | 保留；重新生成登录密码和 SSH 密钥 |
| `destroy` | 删除 | 删除；基础镜像保留 |
{.wide .expand}

## macOS 版本与磁盘空间 {#macos-versions-and-disk-space}

```bash
barn mac image ls
```

```text
KIND           OS            BUILD   STATE  ON DISK   CAPACITY  USED BY
base           macOS 27.0    26A428  ready  26.7 GiB  100 GiB   mac1
base           macOS 27.2.1  26B131  ready  25.6 GiB  100 GiB   default
restore image  macOS 27.0    26A428  ready  24.8 GiB  -
restore image  macOS 27.2.1  26B131  ready  23.8 GiB  -
```

APFS 克隆与基础镜像共享数据块，所以 `ON DISK` 和各虚拟机的磁盘数字互有重叠，不能直接相加。

`barn mac image update` 准备 Barn 支持的最新 macOS 27 构建，并设为新虚拟机的默认版本。已有虚拟机保留原磁盘和基础镜像。要把某台虚拟机迁到新基础镜像，先备份文件，再运行 `barn mac recreate NAME --update`。使用自定义磁盘容量（如 `200G`）的虚拟机，先用 `barn mac setup --disk 200G` 准备同样容量的基础镜像。

`barn mac image prune` 列出没有虚拟机使用、且不是默认版本的基础镜像；`--installers` 把已下载的 `.ipsw` 也纳入，`--yes` 执行删除：

```bash
barn mac image prune --installers         # 预览
barn mac image prune --installers --yes   # 删除
```

## 清理 {#clean-up}

```bash
barn mac ls                                 # 列出 Mac 虚拟机
barn mac destroy mac1 dev                   # 删除指定虚拟机
barn mac image prune --installers --yes     # 删除缓存的 IPSW 和未使用的基础镜像
```

删除最后一台 Mac 虚拟机时，Barn 会移除 `~/.ssh/config` 中的相关条目，默认基础镜像保留。要清除全部 Mac 虚拟机状态：

1. 删除所有 Mac 虚拟机（`barn mac destroy ...`），并运行 `barn mac ssh-config --remove`。
2. 删除 `$BARN_HOME/mac`（默认 `~/.barn/mac`）。
3. 可选：删除保存桌面窗口位置的 `~/Library/Preferences/com.pgsty.barn.plist`（`0.9.0` 中为 `io.pgsty.barn.mac-runner.plist`）。
{.steps}

## 故障排查 {#troubleshooting}

先运行 `barn mac doctor`。它检查宿主、`Barn.app`、基础镜像、可用空间和每台虚拟机，任一检查失败即以 `3` 退出。`barn mac logs [name]` 显示启动、网络和 Virtualization 框架日志。

| 现象 | 处理 |
|---|---|
| `dev and mac1 are running; macOS allows 2 macOS virtual machines at a time` | 执行提示的 `barn mac stop NAME`，或退出其他工具的 macOS 虚拟机。见[前提条件](#requirements)。 |
| `preparing macOS needs … GiB free on this volume` | 腾出空间，或运行 `barn mac image prune --installers --yes`。 |
| `… has a 200 GiB disk, but macOS … is prepared only at 100 GiB` | 执行提示的 `barn mac setup --disk 200G`，再运行 `barn mac recreate NAME --update`。 |
| 启动时报 `network … overlaps route …` | VPN 或新路由覆盖了虚拟机网段。运行 `barn mac configure NAME --subnet auto`。 |
| 其他 SSH 客户端执行 `ssh mac1` 报 `No route to host` | 在 **System Settings → Privacy & Security → Local Network** 中允许你的终端或 IDE，或改用 `/usr/bin/ssh`（`barn mac ssh` 和 `exec` 用的就是它）。 |
| `mac_runner_missing` 或 `mac_runner_protocol` | CLI 与 `Barn.app` 来自不同构建。重新安装 Barn 使两者匹配；源码构建时，使用同一次 `make mac-build` 产出的 `bin/mac/barn`。 |
| 从远程 SSH 会话启动虚拟机失败 | 在这台 Mac 已登录桌面会话的终端中运行 `barn mac`，并保持登录钥匙串已解锁。 |
{.wide .expand}

全部错误原因与退出码见 [Mac 参考](../../reference/mac/#failures)。

在 Apple Virtualization 框架下，macOS 客机登录 Apple 账号并不可靠。USB 直通、快照和挂起/恢复均不支持。
