---
title: 安全与信任
description: Barn 以 root 执行哪些操作、如何处理 SSH 密钥与 ~/.ssh/config、客机能接触宿主的哪些内容，以及如何校验发行包与镜像。
weight: 25
lastmod: 2026-12-02
icon: fa-solid fa-shield-halved
---

在工作站上用 Barn 运行虚拟机之前，先读这一页：Barn 以 root 做什么，怎样对待你的 SSH 配置和文件，以及如何确认下载内容的真实性。

Barn 面向单用户的开发机。它的属主与进程身份检查用来防止误伤无关的文件和进程，并不能抵御同一宿主上另一个恶意用户。Linux 实验环境内部的节点彼此信任：它们共享一个私有子网，控制节点持有登录所有其他节点的密钥。

## Barn 以 root 执行的操作 {#host-privileges}

请以普通用户身份运行 `barn`。QEMU 进程、`Barn.app` 虚拟机、镜像缓存、磁盘、密钥和状态文件都归你的账号所有，存放在 `$BARN_HOME` 下。只有三项宿主全局变更需要 `sudo`，每一项都会先打印计划再请求授权：

| 命令 | 以 root 执行的内容 |
|---|---|
| `barn setup`（Linux） | 调用系统包管理器（`apt-get` 或 `dnf`）安装 QEMU、固件与 OpenSSH。macOS 上的 Homebrew 以当前用户身份运行 |
| `barn network install` / `uninstall` | 创建或删除宿主全局的固定 IP 网络：Linux 上是 `barn0` 网桥，macOS 上是 `socket_vmnet` launchd 服务 |
| `barn hosts install` / `uninstall` | 由 `barn-hosts-helper` 改写 `/etc/hosts` 中由 Barn 标记界定的区块，其余内容不动 |
{.wide .expand}

这三项都是独立命令，你可以逐一审阅、亲自执行。在终端中，如果宿主缺少依赖或 Barn 网络不完整，`up`、`start`、`restart` 与 `reload` 会提议执行同一份 `setup` 计划；没有终端时它们只报告缺什么。无人值守准备宿主的方法见 [`barn setup`](../../reference/commands/setup/#barn-setup)。

`barn-hosts-helper` 是唯一会写 `/etc/hosts` 的组件，因此它和 `barn` 必须来自同一次构建。CLI 只在 `/opt/barn/libexec/barn-hosts-helper` 的 SHA-256 与自身编译时嵌入的摘要一致时才调用它；helper 在写入前后都会核对该文件的属主、权限、硬链接数和内容摘要。这样，被替换的 helper 拿不到 root，按旧版 `/etc/hosts` 审阅过的计划也无法覆盖之后的修改。

`barn mac` 完全不需要 root：每台 macOS 虚拟机的私有网络都由它自己的 runner 进程在用户态创建。

## 你的 SSH 密钥与 `~/.ssh/config` {#ssh-keys-and-config}

Barn 自己生成并使用独立的密钥，不碰你的密钥：

- Linux 实验环境使用 `$BARN_HOME` 下的一对 Ed25519 部署密钥，所有节点共用。
- 每台 macOS 虚拟机在 `$BARN_HOME/mac` 下各自的目录中有一对独立的 Ed25519 密钥。

Barn 自己发起的每个 SSH 会话（`barn ssh`、`barn exec`、`barn mac ssh` 等）都以 `-F /dev/null` 调用 OpenSSH，只使用 Barn 的密钥和 Barn 自己的 `known_hosts`。你的 `~/.ssh/config`、个人密钥和 `~/.ssh/known_hosts` 都不参与。

为了让普通的 `ssh meta` 或 `ssh mac1` 也能直接使用，Barn 会在 `~/.ssh/config` 中加入一个带标记的 `Include` 区块，指向它自己管理的片段文件：Linux 实验环境是 `~/.ssh/barn_config`，Mac 虚拟机是 `~/.ssh/barn-mac_config`。两个区块各自只由所属一方修改。如果 `~/.ssh/config` 是符号链接或硬链接（很多 dotfile 管理工具都这样做），Barn 不改动它，只写出片段文件并打印需要你手动添加的 `Include` 行。如果你已经用某台 Mac 虚拟机的名字定义过 `Host`，Barn 保留你的定义，只以 IP 地址发布这台虚拟机。

删除整个部署的 `destroy` 与 `purge` 会移除 Linux 一侧的集成。也可以手动移除：

```bash
barn ssh-config --remove
barn mac ssh-config --remove
```

## 客机账号与主机密钥 {#guest-access-and-ssh-trust}

所有客机都只接受 SSH 公钥登录：密码认证和 root 登录均已关闭，管理账号拥有免密 `sudo`。

- **Linux**：登录账号默认为 `dba`，可通过 `node_admin_username` 指定，账号密码已锁定。Barn 还会把部署私钥安装到控制节点（`admin_ip`），让 Ansible 和 Pigsty 剧本能登录每个节点。因此，能登录控制节点 shell 的人就能管理整个实验环境。
- **macOS**：每台虚拟机还有一个随机生成的登录密码，用于锁屏和图形界面的管理员授权，保存在虚拟机 SSH 私钥旁边一个权限为 `0600` 的 `password` 文件中，可用 `barn mac password` 查看。它不放进钥匙串，是因为旁边的私钥本来就能获得 `sudo`；改用钥匙串只会多出签名身份和锁定状态引发的故障，并不能多保护什么（见[设计说明](/zh/blog/design/native-mac-lifecycle/#credentials)）。

三条连接路径各有不同的主机密钥策略：

| 连接 | 主机密钥策略 |
|---|---|
| 宿主 → Linux 客机（`barn ssh`、`~/.ssh/barn_config`） | 对照 Barn 私有的 `known_hosts`，以虚拟机 UUID 为键，启用 `StrictHostKeyChecking accept-new`。首次连接时固定密钥，之后密钥不符即拒绝连接。`recreate` 会为虚拟机生成新的 UUID，所以重建的节点不会撞上过期条目 |
| Linux 控制节点 → 实验环境其他节点 | 对 Barn 管理的节点别名设置 `StrictHostKeyChecking no` 与 `UserKnownHostsFile /dev/null`，节点重建后剧本照常可用 |
| 宿主 → macOS 客机（`barn mac`、`~/.ssh/barn-mac_config`） | 对照该虚拟机自己的 `known_hosts`，以 `barn-mac-<instance_id>` 为键，启用 `StrictHostKeyChecking yes`，并关闭 agent forwarding。首个密钥只通过 runner 的私有网络接受，连接前后都会核验 runner 身份，随后即被固定 |
{.wide .expand}

## 客机能接触宿主的哪些内容 {#guest-view-of-host}

客机只能通过你配置的共享目录看到宿主文件，也只有 macOS 客机会共享剪贴板：
{#shared-folders-and-disposable-disks}

| 通道 | Linux 客机 | macOS 客机 |
|---|---|---|
| 宿主目录 | `vm_shares` 条目，经 Virtio-9p 挂载，除非设置 `readonly: false`，否则只读（[共享目录](../../start/storage/#host-directory-sharing)） | `--share` 条目，经 VirtioFS 挂载，除非加 `:ro` 后缀，否则可写（[共享文件夹](../../start/macos/#shared-folders)） |
| 剪贴板 | 无；Linux 客机以无界面方式运行 | 仅纯文本，每个方向最多 1 MiB，在虚拟机窗口获得焦点时同步；默认开启（[剪贴板](../../start/macos/#clipboard)） |
{.wide .expand}

可写共享允许客机进程直接修改宿主目录，这些修改在虚拟机销毁后依然存在。请只共享专用的项目目录，客机只需读取时使用只读共享。剪贴板不会传递密码管理器标记为 concealed 或 transient 的条目，也不传递图片和文件。要为某台虚拟机关闭剪贴板共享，执行 `barn mac configure <name> --clipboard off`（下次启动起生效）；只关闭当前会话，用菜单 **Machine → Share Clipboard**。

每个 Linux 节点的管理 SSH 端口只转发到宿主的 `127.0.0.1`。数据盘存放的是测试数据：恢复过程中 Barn 可能重新格式化已损坏的文件系统，持久数据盘也不例外，重要数据请保存在宿主上（见 [Barn 何时重置数据盘](../../start/storage/#when-barn-resets-a-data-disk)）。

## 校验发行包与镜像 {#downloads-and-image-trust}

Barn 下载的每类对象都有各自的校验：

| 对象 | 校验方式 |
|---|---|
| 发布资产 | 1.4.0 的 `checksums.txt` 列出 19 个文件的 SHA-256，涵盖 CLI 归档、Linux 软件包、SPDX 物料清单、Homebrew Formula、安装脚本与发布元数据。安装脚本据此核对选中的归档 |
| Apple Silicon 二进制 | 正式发布的 CLI、helper 与 `Barn.app` 带有 Developer ID 签名并通过 Apple 公证，App 已装订票据。本地构建原生组件时默认使用 ad-hoc 签名 |
| 镜像目录 | 官方仓库和明文 HTTP 仓库要求目录签名能用 `barn` 内置公钥验证。每个仓库分别记录已接受的最高修订号，需要回退时须显式运行 `barn image sync --allow-downgrade` |
| 镜像文件 | 下载文件的字节数、SHA-256 与虚拟容量必须匹配目录。本地导入时计算文件摘要，若指定 `--sha256` 则与之比对。两种途径都会检查镜像是否为独立的 `qcow2` 文件 |
{.wide .expand}

自行核对下载的发布资产时，在下载目录中执行：

```bash
shasum -a 256 -c checksums.txt --ignore-missing
```

签名目录用摘要固定了每个镜像，因此镜像源无法替换镜像，修订号检查也让它无法回放旧目录。两个官方镜像仓库 `https://repo.pigsty.io/barn` 与 `https://repo.pigsty.cc/barn` 始终要求有效签名，通过 `--repo` 显式指定时也一样。自定义 HTTPS 仓库或本地目录仓库可以提供未签名目录，但只有在你用 `--repo` 或 `BARN_REPO` 选中它时才会生效，所以只添加你信任的镜像源（见 [Linux 镜像](../../reference/images/)）。

1.4.0 的 `release.json` 将发布元数据标记为 `signed:false, attested:false`。该版本的 Git 标签与校验和清单也没有单独的签名或 attestation。发布资产在公开前如何构建和校验，见[发布门禁](../engineering/#release-outputs-and-gates)。

## 报告安全漏洞 {#report-a-vulnerability}

请通过 [GitHub 私密漏洞报告](https://github.com/pgsty/barn/security/advisories/new)或发送邮件至 [repo@pigsty.cc](mailto:repo@pigsty.cc) 私下报告漏洞，不要提交公开 Issue。请附上 `barn --json version`、宿主操作系统与架构，以及尽量精简的复现步骤，并删去私钥和密码。我们会在五个工作日内确认收到。

安全修复随最新的 1.x 补丁版本发布。只有最新的 1.x 版本受支持，0.x 版本不再提供修复。完整政策见 [`SECURITY.md`](https://github.com/pgsty/barn/blob/main/SECURITY.md)；普通缺陷请提交到 [GitHub Issues](https://github.com/pgsty/barn/issues)。
