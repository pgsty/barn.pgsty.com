---
title: 下载与安装 Barn
linkTitle: 安装
description: 在 macOS 或 Linux 上安装 Barn，检查宿主要求，并升级已有安装。
weight: 5
lastmod: 2026-12-13
icon: fa-solid fa-download
aliases: [/docs/start/upgrade/]
---

Barn 就是一个命令行工具 `barn`，外加一个负责修改 `/etc/hosts` 的小型配套程序。在 Apple Silicon 上还附带 `Barn.app`，这是运行 macOS 客机的原生组件。请以普通用户身份安装：宿主准备步骤需要 `sudo` 时，Barn 会自己申请。

使用 Homebrew 或安装脚本安装 **Barn 1.7.0**，也可以选择下方的归档或软件包。安装后执行 `barn version` 确认版本。[从源码构建](../source-build/)

## 安装 {#install-the-release}

{{< tabs group="barn-install" default="macos" label="宿主操作系统" >}}
{{< tab label="macOS" value="macos" >}}

用 [Homebrew](https://brew.sh/) 安装，Linux 客机所需的 QEMU 会一并装好：

```bash
brew install pgsty/infra/barn
barn version
```

在 Apple Silicon 上，这个 [formula](https://github.com/pgsty/homebrew-infra/blob/main/Formula/barn.rb) 还会安装经 Developer ID 签名、Apple 公证的 `Barn.app`，CLI 会自动找到它。要运行 macOS 客机，接着按 [macOS 指南](../macos/#install)执行 `barn mac doctor`。Intel Mac 只能运行 Linux 客机。

{{< /tab >}}
{{< tab label="Linux" value="linux" >}}

安装脚本会选择 `amd64` 或 `arm64` 归档，对照发布页的 `checksums.txt` 校验 SHA-256，然后安装到 `~/.local/bin`，不需要 `sudo`：

```bash {wrap=true}
curl -fLO https://github.com/pgsty/barn/releases/latest/download/install.sh
bash install.sh
export PATH="$HOME/.local/bin:$PATH"
barn version
```

把 `export PATH=…` 这一行加入 `~/.bashrc` 或 `~/.zshrc`。不想用 Homebrew 的话，这个脚本在 macOS 上同样可用。脚本会把各版本保存在 `~/.local/bin/.barn-releases/` 下，请保持这个目录结构不变。

{{< /tab >}}
{{< /tabs >}}

装完就可以用了。首次交互式执行 `barn up` 时，Barn 会检查 QEMU、固件和宿主网络，列出要安装的内容并只询问一次。在脚本或 CI 中，先用 `barn setup --yes` 准备宿主，或用 `barn setup --dry-run` 预览改动（[详情](../../reference/commands/setup/#barn-setup)）。

## 系统要求 {#system-requirements}

| 客机 | 宿主 | 依赖 |
|---|---|---|
| Linux | Apple Silicon 或 Intel 的 macOS | QEMU 8.2.1 及以上（HVF 加速） |
| Linux | `amd64` 或 `arm64` 的 Linux | QEMU 6.2 及以上、可用的 `/dev/kvm`，以及 NetworkManager 或 systemd-networkd |
| macOS 27 | 运行 macOS 27 及以上的 Apple Silicon，且已登录桌面会话 | `Barn.app`，无需 QEMU |
{.platform-table .wide .expand}

Linux 虚拟机默认 1 vCPU、2 GiB 内存、64 GiB 根盘和 128 GiB 数据盘。磁盘为精简置备，客机写入数据时才增长。

新建 macOS 虚拟机默认使用 4 个 vCPU、8 GiB 内存，磁盘容量沿用已准备的基础镜像。首次创建基础镜像时，默认容量为 100 GiB。首次下载 macOS 27.2.1 恢复镜像并安装基础镜像，约需 **65 GiB** 可用空间。之后创建的虚拟机通过 APFS 克隆与基础镜像共享磁盘块。详见 [macOS 要求](../macos/#requirements)。

## 下载 Barn 1.7.0 {#release-downloads}

发布于 2026-12-03。按宿主操作系统和 CPU 架构选择：

| 宿主系统 | 架构 | 归档 | Debian / Ubuntu | RHEL / Fedora |
|---|---|---|---|---|
| macOS | Apple Silicon（`arm64`） | [tar.gz](https://github.com/pgsty/barn/releases/download/v1.7.0/barn_1.7.0_darwin_arm64.tar.gz) | — | — |
| macOS | Intel（`amd64`） | [tar.gz](https://github.com/pgsty/barn/releases/download/v1.7.0/barn_1.7.0_darwin_amd64.tar.gz) | — | — |
| Linux | x86-64（`amd64`） | [tar.gz](https://github.com/pgsty/barn/releases/download/v1.7.0/barn_1.7.0_linux_amd64.tar.gz) | [DEB](https://github.com/pgsty/barn/releases/download/v1.7.0/barn_1.7.0_linux_amd64.deb) | [RPM](https://github.com/pgsty/barn/releases/download/v1.7.0/barn_1.7.0_linux_amd64.rpm) |
| Linux | ARM64（`arm64`） | [tar.gz](https://github.com/pgsty/barn/releases/download/v1.7.0/barn_1.7.0_linux_arm64.tar.gz) | [DEB](https://github.com/pgsty/barn/releases/download/v1.7.0/barn_1.7.0_linux_arm64.deb) | [RPM](https://github.com/pgsty/barn/releases/download/v1.7.0/barn_1.7.0_linux_arm64.rpm) |
{.wide .expand}

[SHA-256 校验和](https://github.com/pgsty/barn/releases/download/v1.7.0/checksums.txt) · [校验和签名](https://github.com/pgsty/barn/releases/download/v1.7.0/checksums.txt.sig) · [发布元数据](https://github.com/pgsty/barn/releases/download/v1.7.0/release.json) · [安装脚本](https://github.com/pgsty/barn/releases/download/v1.7.0/install.sh)

每个归档和软件包在 [GitHub 发布页](https://github.com/pgsty/barn/releases/tag/v1.7.0)上都有对应的 `.spdx.json` 软件物料清单。

| 文件 | 用途 | 包含于 |
|---|---|---|
| `barn` | 管理 Linux 实验环境和 macOS 虚拟机的 CLI | 所有归档和软件包 |
| `barn-hosts-helper` | 为 `barn hosts install` 修改 `/etc/hosts` 的配套程序 | 所有归档和软件包，与同版本 CLI 配对 |
| `Barn.app` | macOS 客机的原生运行器和桌面窗口 | macOS `arm64` 归档，以及 Apple Silicon 上的 Homebrew 安装 |
{.wide .expand}

## 其他安装方式 {#other-installation-methods}

### Linux 软件包 {#linux-packages}

DEB 和 RPM 软件包会自动安装 QEMU、UEFI 固件和 OpenSSH 依赖。ARM64 宿主请把文件名中的 `amd64` 换成 `arm64`：

```bash {tab="Debian / Ubuntu" group="linux-package" value="deb"}
barn_release=https://github.com/pgsty/barn/releases/download/v1.7.0
curl -fLO "$barn_release/barn_1.7.0_linux_amd64.deb"
curl -fLO "$barn_release/checksums.txt"
sha256sum --check --ignore-missing checksums.txt
sudo apt install ./barn_1.7.0_linux_amd64.deb
barn version
```

```bash {tab="RHEL / Fedora" group="linux-package" value="rpm"}
barn_release=https://github.com/pgsty/barn/releases/download/v1.7.0
curl -fLO "$barn_release/barn_1.7.0_linux_amd64.rpm"
curl -fLO "$barn_release/checksums.txt"
sha256sum --check --ignore-missing checksums.txt
sudo dnf install ./barn_1.7.0_linux_amd64.rpm
barn version
```

### 手动安装归档 {#manual-archives}

下载 `barn_1.7.0_<os>_<arch>.tar.gz` 和 `checksums.txt`，解压前先校验摘要：

```bash
barn_release=https://github.com/pgsty/barn/releases/download/v1.7.0
curl -fLO "$barn_release/barn_1.7.0_darwin_arm64.tar.gz"
curl -fLO "$barn_release/checksums.txt"
shasum -a 256 -c checksums.txt --ignore-missing
```

解压后把其中的 `bin/` 目录加入 `PATH`。这些文件要放在一起：CLI 运行配套程序前会核对其内嵌的 SHA-256，并在自身旁边查找 `bin/Barn.app`。

### 从源码构建 {#build-from-source}

想试用未发布的改动或自行构建 `Barn.app`，见[从源码构建](../source-build/)。

## 升级 Barn {#upgrade-barn}

1.7.0 的发布者对 `checksums.txt` 签名。从可信渠道取得公钥，先核验 `checksums.txt.sig`，再检查下载文件的摘要。[验签命令](../../reference/repository-signing/#bootstrap)

**从 Barn 1.4 或更早版本升级时，请先安装新版 CLI。** 运行 `barn version` 核对版本，再执行 `barn update`。官方源已停用 Minisign，现使用 ML-DSA-87 签名文件 `catalog.json.sig`。[目录验签说明](../../reference/repository-signing/#bootstrap)

通过原来的安装渠道升级。使用 Homebrew 时：

```bash
brew update
brew upgrade pgsty/infra/barn
command -v barn
barn version
```

在 Linux 上，重新执行 `install.sh` 或安装更新的 DEB/RPM 软件包，然后用 `command -v barn` 和 `barn version` 确认。如果 `~/.local/bin` 和系统软件包各有一份，实际运行哪个由 `PATH` 决定；升级那一份，或删掉另一份。

升级会保留 `~/.barn` 下的一切：虚拟机磁盘、SSH 密钥、状态和配置。在 Mac 上升级前，先停止正在运行的 macOS 虚拟机（`barn mac stop NAME`），因为 CLI、配套程序和 `Barn.app` 会一起替换。

有些版本修改了默认值。在已有实验环境上执行 `barn up` 前先核对下表，并用 `barn plan` 查看影响：

| 从哪个版本升级 | 变化 | 保持旧行为 |
|---|---|---|
| 1.4.0 升级到 1.5.0 | 新环境默认使用 Debian 13，已有环境新增节点时沿用保存的默认镜像。 | 新建 Ubuntu 24.04 环境时运行 `barn init -I u24`。 |
| 1.5.0 升级到 1.6.0 | `barn ps` 可以跨目录盘点，`barn nuke` 会清理整个用户的 Linux 部署。 | 使用 `barn nuke --ask` 核对范围。 |
| 1.6.0 升级到 1.7.0 | 默认在后台检查 Linux 客机时钟。 | 测试改时前运行 `barn time auto disable` 或 `barn time auto disable meta`，另行检查客机 NTP。 |
| 1.2.x | `vm_image: rocky` 改指 Rocky Linux 10（`el10`），`vm_image: ubuntu` 改指 Ubuntu 26.04（`u26`） | 设置 `vm_image: el9` 或 `vm_image: u24` |
| 1.1.x | 新节点默认规格从 2 vCPU / 4 GiB 改为 1 vCPU / 2 GiB；已有虚拟机保持原规格，直到你显式修改 | 设置 `vm_cpu: 2` 和 `vm_mem: 4GiB` |
{.wide .expand}

升级 Barn 不会改变已有虚拟机里的操作系统。客机镜像单独更新：

| 要更新 | 执行 | 对已有虚拟机的影响 |
|---|---|---|
| Barn 本身 | `brew upgrade`、`install.sh` 或更新的软件包 | 无，磁盘和状态全部保留 |
| Linux 镜像目录 | `barn update`（或 `barn update --mirror`） | 无，新建和重建的节点使用新镜像 |
| 本地缓存的 Linux 基础镜像 | `barn image update --dry-run` 预览，`barn image update` 下载 | 已有节点继续使用原基础镜像 |
| macOS 基础镜像 | `barn mac image update` | 无，用 `barn mac recreate NAME --update` 应用到某台虚拟机 |
{.wide .expand}

跨目录盘点和清理的用法见 [1.7.0 发布说明](/zh/release/1.7.0/)。代理和 `PATH` 问题见[故障排查](../troubleshooting/#download-and-path-problems)，卸载见[卸载](../uninstall/)。
