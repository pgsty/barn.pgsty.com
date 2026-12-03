---
title: 从源码构建
description: 从源码构建 Barn CLI 与原生应用包 Barn.app，试用 main 上尚未发布的改动，或复现某个发行版本。
weight: 80
lastmod: 2026-12-03
icon: fa-solid fa-hammer
---

想在发布前试用 `main` 上的改动，或从标签重新构建某个发行版本时，可以自己从源码构建 Barn。如果只是使用 Barn，请直接[安装发行版](../installation/)：它不需要 Go 和 Xcode，Apple Silicon 发行包已经附带签名的 `Barn.app`（macOS 宿主上的原生应用包）。

## 检出源码 {#check-out-the-source}

```bash
git clone --branch v1.5.0 https://github.com/pgsty/barn.git
cd barn
```

此命令检出 Barn 1.5.0 的发布源码。省略 `--branch v1.5.0` 可跟踪 `main` 上的开发改动。

## 构建 CLI {#build-the-cli}

需要 Go 1.27.4（在 `go.mod` 中锁定）、Git、Make 与 Bash。编译不需要 QEMU，也不需要配置宿主网络。

```bash
make build
export PATH="$PWD/bin:$PATH"
barn version
```

未标记版本的构建报告版本 `dev`，工作树有改动时提交字段显示 `uncommitted`。在发布标签上执行 `BARN_VERSION=1.5.0 make build` 可标记正式版本。

`make build` 把 CLI 和配套的 `barn-hosts-helper` 写入 `bin/.barn-releases/`，并以 `bin/barn` 与 `bin/barn-hosts-helper` 两个链接指向它们。请用它代替 `go build ./cmd/barn`：CLI 内嵌了 helper 的 SHA-256，只会调用摘要匹配的 helper。移动构建产物时，让 `bin/.barn-releases/` 与这两个链接保持在一起。

要把四个目标平台（`darwin_amd64`、`darwin_arm64`、`linux_amd64` 与 `linux_arm64`）分别构建到 `bin/<os>_<arch>/`，运行 `make cross`。

## 构建 Mac 原生组件 {#mac-component}

在运行 macOS 27 或更高版本的 Apple Silicon Mac 上，确认 `xcrun` 指向 Xcode 27 或更高版本，先停止所有使用旧本地构建的 Mac 虚拟机，然后执行：

```bash
make mac-build
export PATH="$PWD/bin/mac:$PATH"
barn mac doctor
```

`make mac-build` 在 `bin/mac/` 下生成一套配套文件：`barn`、`barn-hosts-helper`、独立的 `barn-mac-runner` 与 `Barn.app`，同时生成 `bin/barn-mac-darwin-arm64.tar.gz`。`BARN_VERSION` 的用法与 `make build` 相同。请从 `bin/mac` 运行 CLI，确保它使用同批构建的 `Barn.app`。

这样构建的组件使用 ad-hoc 签名，足以在你自己的 Mac 上运行虚拟机。Developer ID 签名与公证属于[发布流程](../../about/mac-release/)。接下来按 [macOS 虚拟机指南](../macos/)创建虚拟机。
{#code-signing-and-notarization}

## 运行测试 {#run-contributor-checks}

```bash
make test
```

提交 PR 前，请安装锁定版本的静态检查工具并跑通完整的 `make check` 门禁。所需工具与各目标的覆盖范围见[参与贡献](../../about/engineering/#build-and-test)。
