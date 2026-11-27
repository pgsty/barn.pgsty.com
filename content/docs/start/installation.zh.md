---
title: 下载与安装 Barn
linkTitle: 安装
description: 在 macOS 或 Linux 上安装 Barn 1.4.0，检查系统要求，并了解升级方式。
weight: 5
icon: fa-solid fa-download
aliases: [/docs/start/upgrade/]
---

Barn 1.4.0 提供 macOS 与 Linux 的 **arm64 和 amd64** 归档包，以及 Linux DEB 和 RPM 软件包。请始终以普通 Unix 用户身份运行 `barn`；安装完成后，可继续阅读 [Linux 快速上手](../tutorial/)或 [macOS 虚拟机教程](../macos/)。

> [!NOTE]
> [Barn 1.4.0](https://github.com/pgsty/barn/releases/tag/v1.4.0) 是当前稳定版，通过 GitHub 正式发布频道发布：`releases/latest`、不带 `BARN_VERSION` 的安装脚本与 Homebrew 配方都会选择此版本；需要固定版本时设置 `BARN_VERSION=1.4.0`。Apple Silicon 归档包含配套的 `barn`、`barn-hosts-helper` 与 macOS 原生应用包 `Barn.app`，均经过 Developer ID 签名与 Apple 公证。只有[从源码构建](../source-build/)时才需要 Go 和 Xcode。

| 组件 | 用途 | 1.4.0 发行包是否包含 |
|---|---|---|
| `barn` | 管理 Linux 实验环境与 macOS 虚拟机生命周期的 Go CLI | 四种平台归档及 Linux 软件包均包含 |
| `barn-hosts-helper` | 负责 `/etc/hosts` 主机名集成的受限辅助程序 | 与同版本 CLI 配套打包 |
| `Barn.app` | 基于 `Virtualization.framework` 的原生运行器与 macOS 客机桌面 | Darwin arm64 归档与 Apple Silicon Homebrew 安装包含；仅 macOS 客机需要 |
{.wide .expand}

## 安装发行版本 {#install-the-release}

运行 Barn 的电脑称为 **宿主**。请按宿主操作系统选择安装方式：macOS 推荐使用 Homebrew，Linux 推荐使用安装脚本。

{{< tabs group="barn-install" default="macos" label="宿主操作系统" >}}
{{< tab label="macOS" value="macos" >}}

在普通用户终端中使用 [Homebrew](https://brew.sh/) 安装 Barn 及 QEMU 依赖：

```bash
brew install pgsty/infra/barn
barn version
```

在 Apple Silicon 上，[Homebrew Formula](https://github.com/pgsty/homebrew-infra/blob/main/Formula/barn.rb) 还会将 `Barn.app` 安装至 `libexec`，CLI 会自动找到它。macOS 27+ 用户可运行 `barn mac doctor`，随后按 [Mac 指南](../macos/#install)创建客机。Intel Mac 使用 CLI 与 helper 运行 Linux 客机。

{{< /tab >}}
{{< tab label="Linux" value="linux" >}}

下载并运行 `install.sh`。未设置 `BARN_VERSION` 时，脚本安装最新稳定版；设置 `BARN_VERSION=1.4.0` 可固定为本版本。脚本会自动识别 `amd64` 或 `arm64` 架构，校验归档 SHA-256，并将 CLI 与配套的 `barn-hosts-helper` 安装到 `~/.local/bin`（无需 `sudo`）：

```bash {wrap=true}
curl -fLO https://github.com/pgsty/barn/releases/latest/download/install.sh
bash install.sh
export PATH="$HOME/.local/bin:$PATH"
barn version
```

请将 `export PATH="$HOME/.local/bin:$PATH"` 加入 `~/.bashrc` 或 `~/.zshrc` 等 Shell 启动文件，并保留 `.barn-releases/` 下的版本化目录结构。如果你在 macOS 上不想使用 Homebrew，也可以直接运行这段安装命令，后续再通过 `barn setup` 配置 QEMU 与宿主网络依赖。

{{< /tab >}}
{{< /tabs >}}

首次交互式执行 `barn up` 时，Barn 会检查 Linux 客机所需的宿主依赖与私有网络，展示宿主准备计划，并在安装任何内容前询问一次；只有具体步骤需要时才请求管理员权限（`sudo`）。没有终端时，`barn up` 只报告缺少的条件，无人值守准备请执行 `barn setup --yes`。你也可以先运行 `barn setup --dry-run` 预览宿主准备计划。

## 系统要求 {#system-requirements}

| 客机 | 宿主 | 运行时依赖 |
|---|---|---|
| Linux | macOS（Apple Silicon 或 Intel） | QEMU 8.2.1+、HVF |
| Linux | Linux（arm64 或 amd64） | QEMU 6.2+、可用的 KVM、NetworkManager 或 systemd-networkd |
| macOS 27 | Apple Silicon、macOS 27+、已登录图形桌面会话 | 原生应用包 `Barn.app`（无需 QEMU） |
{.platform-table .wide .expand}

一台默认规格的 Linux 虚拟机分配 **1 vCPU 与 2 GiB 内存**，搭配按需增长的 `qcow2` 稀疏磁盘（64 GiB 根盘与 128 GiB 测试数据盘）。

首次创建 macOS 虚拟机建议预留 **65 GiB 可用磁盘空间**，用于下载 Apple 恢复镜像并安装基础镜像。Mac 虚拟机默认分配 4 vCPU、8 GiB 内存和 100 GiB APFS 克隆磁盘。后续新建虚拟机默认沿用基础镜像的磁盘容量，也可用 `--disk` 指定。下载大小和恢复安装的空间要求见 [macOS 虚拟机前提条件](../macos/#requirements)。

## 下载 Barn 1.4.0 {#release-downloads}

请按宿主操作系统与处理器架构选择安装文件。

| 宿主系统 | 架构 | 归档 | Debian / Ubuntu | RHEL / Fedora |
|---|---|---|---|---|
| macOS | Apple Silicon (`arm64`) | [tar.gz](https://github.com/pgsty/barn/releases/download/v1.4.0/barn_1.4.0_darwin_arm64.tar.gz) | — | — |
| macOS | Intel (`amd64`) | [tar.gz](https://github.com/pgsty/barn/releases/download/v1.4.0/barn_1.4.0_darwin_amd64.tar.gz) | — | — |
| Linux | x86-64 (`amd64`) | [tar.gz](https://github.com/pgsty/barn/releases/download/v1.4.0/barn_1.4.0_linux_amd64.tar.gz) | [DEB](https://github.com/pgsty/barn/releases/download/v1.4.0/barn_1.4.0_linux_amd64.deb) | [RPM](https://github.com/pgsty/barn/releases/download/v1.4.0/barn_1.4.0_linux_amd64.rpm) |
| Linux | ARM64 (`arm64`) | [tar.gz](https://github.com/pgsty/barn/releases/download/v1.4.0/barn_1.4.0_linux_arm64.tar.gz) | [DEB](https://github.com/pgsty/barn/releases/download/v1.4.0/barn_1.4.0_linux_arm64.deb) | [RPM](https://github.com/pgsty/barn/releases/download/v1.4.0/barn_1.4.0_linux_arm64.rpm) |
{.wide .expand}

[SHA-256 校验表](https://github.com/pgsty/barn/releases/download/v1.4.0/checksums.txt) · [发行元数据](https://github.com/pgsty/barn/releases/download/v1.4.0/release.json) · [安装脚本](https://github.com/pgsty/barn/releases/download/v1.4.0/install.sh)

每个归档和软件包均提供同名的 `.spdx.json` 依赖清单，见 [GitHub Release](https://github.com/pgsty/barn/releases/tag/v1.4.0)。Darwin arm64 归档包含签名并公证的 `Barn.app`。

## 其他安装方式 {#other-installation-methods}

### Linux 软件包 {#linux-packages}

DEB 与 RPM 软件包已声明 QEMU、UEFI 固件和 OpenSSH 依赖。ARM64 宿主请将文件名中的 `amd64` 替换为 `arm64`：

```bash {tab="Debian / Ubuntu" group="linux-package" value="deb"}
barn_release=https://github.com/pgsty/barn/releases/download/v1.4.0
curl -fLO "$barn_release/barn_1.4.0_linux_amd64.deb"
curl -fLO "$barn_release/checksums.txt"
sha256sum --check --ignore-missing checksums.txt
sudo apt install ./barn_1.4.0_linux_amd64.deb
barn version
```

```bash {tab="RHEL / Fedora" group="linux-package" value="rpm"}
barn_release=https://github.com/pgsty/barn/releases/download/v1.4.0
curl -fLO "$barn_release/barn_1.4.0_linux_amd64.rpm"
curl -fLO "$barn_release/checksums.txt"
sha256sum --check --ignore-missing checksums.txt
sudo dnf install ./barn_1.4.0_linux_amd64.rpm
barn version
```

### 手动安装归档 {#manual-archives}

从 [GitHub Barn 1.4.0 发布页](https://github.com/pgsty/barn/releases/tag/v1.4.0)下载对应宿主系统的 `barn_1.4.0_<os>_<arch>.tar.gz`（`darwin` 或 `linux`，`arm64` 或 `amd64`）与 `checksums.txt`，解压前先校验 SHA-256：

```bash
barn_release=https://github.com/pgsty/barn/releases/download/v1.4.0
curl -fLO "$barn_release/barn_1.4.0_darwin_arm64.tar.gz"
curl -fLO "$barn_release/checksums.txt"
shasum -a 256 -c checksums.txt --ignore-missing
```

校验通过后解压归档，将其中的 `bin/` 目录加入 `PATH`。请保持发行包目录结构完整：`barn` 与 `barn-hosts-helper` 必须配套，Darwin arm64 归档还包含 `bin/Barn.app`。CLI 调用 helper 前会核对其内嵌的 SHA-256 摘要，并自动发现旁边的 App。

### 从源码构建 {#build-from-source}

如需参与开发或自行编译 macOS 原生应用包 `Barn.app`，请参阅[从源码构建](../source-build/)。

## 升级 Barn {#upgrade-barn}

从 1.3.0 升级时，先通过原安装渠道更新 CLI，再执行 `barn update`。新版本信任目录 `2026112601` 的签名密钥，旧 CLI 会拒绝新签名。升级保留已有虚拟机及数据。更换 CLI、helper 和原生应用包 `Barn.app` 前，先停止正在运行的 Mac 虚拟机。[1.4.0 发布说明](/zh/blog/release/1.4.0/#upgrade)

从 1.2.0 或更早版本直接升级时，请检查清单里的 `vm_image: rocky` 与 `vm_image: ubuntu`。这两个别名现分别指向 `el10` 和 `u26`。要沿用 1.2.0 的目标，请显式指定 `el9` 或 `u24`，再运行 `barn plan`。省略镜像时仍默认选择 `u24`。如需保留 1.1.0 的资源规格，请显式设置 `vm_cpu: 2` 和 `vm_mem: 4GiB`。[1.3.0 升级说明](/zh/blog/release/1.3.0/)

请沿用最初的安装方式执行升级。macOS Homebrew 用户可直接运行：

```bash
brew update
brew upgrade pgsty/infra/barn
command -v barn
barn version
```

Linux 用户可重新运行 `install.sh`（未设置 `BARN_VERSION` 时选择最新稳定版），或安装新版 `.deb` / `.rpm` 软件包，随后通过 `command -v barn` 和 `barn version` 确认当前生效的二进制路径。 若用户目录和系统包/Homebrew 中都安装了 Barn，请更新当前 `PATH` 选中的安装，或调整 `PATH` 后再次核验版本。

Barn 将程序升级与客机镜像更新解耦，避免升级工具时意外改动现有虚拟机的系统版本：

| 更新对象 | 命令 | 对现有虚拟机的影响 |
|---|---|---|
| Barn CLI、helper 与随包 App | 重新安装或 `brew upgrade` | 保留所有现有虚拟机磁盘与状态 |
| Linux 镜像目录 | `barn update`（或 `barn update --mirror`） | 仅对新建或显式 `recreate` 的节点生效 |
| macOS 基础镜像 | `barn mac image update` | 准备新基础镜像；已有虚拟机需执行 `barn mac recreate NAME --update` 才会切换 |
{.wide .expand}

如遇下载代理或 `PATH` 问题，请参阅[故障排查](../troubleshooting/#download-and-path-problems)；如需移除程序与宿主状态，请参阅[卸载与清理](../uninstall/)。
