---
title: "Barn 1.4.0 发布前核查"
linkTitle: "1.4.0 发布前核查"
description: "记录 1.4.0 候选源码、安装包与虚拟机的验收结果，以及切换官方镜像目录后需要完成的检查。"
date: 2026-11-27T16:00:00+08:00
weight: 59
categories: [Design]
tags: [Release, Testing, Images]
icon: fa-solid fa-clipboard-check
---

2026 年 11 月 27 日，Barn 1.4.0 候选版本通过本地源码检查、打包校验和客机生命周期验收。核查基于 `22f6a28` 及下列修复，对应的 Git 源码树为 `5ab76a8a5325dcd899d4909abec56c1890e6f4fb`。当时公开稳定版仍为 1.3.0，官方目录门禁还需等两座镜像仓库同步切换后再跑。[Barn 1.3.0 发布记录](https://github.com/pgsty/barn/releases/tag/v1.3.0)

## 本次核查修复的问题 {#fixes}

- **Linux 安装包。** 在 macOS 上通过符号链接进入源码目录后打包，CLI 可能漏嵌配套 hosts helper 的 SHA-256。`packaging/goreleaser-companion.sh` 现在用相对于 Go 模块的路径指定 overlay 中的虚拟源文件。用原来触发故障的路径重新打包后，四个平台的 CLI 和 helper 均配对成功。
- **并发更新镜像。** 两个更新交错执行时，先启动的命令可能在下载结束后清掉新目录刚引用的镜像。清理现在同时保护本次更新使用的目录和当前活动目录，删除结束前持续持有目录共享锁。回归测试见 `internal/image/update_test.go` 中的 `TestImageUpdatePruneProtectsConcurrentRefresh`。
- **虚拟机基础镜像。** 清理会同时检查已部署节点引用的文件名和摘要。把一份格式有效、内容有误的 qcow2 放在受保护路径后，预演和 `--yes` 都报告完整性错误并保留原文件。回归测试见 `internal/image/prune_test.go`。
- **只读预演。** 缓存文件长度正确但 SHA-256 不符时，预演现在会列出待下载镜像。在权限为 `0750` 的空目录中运行 `image update --dry-run --prune`，目录权限保持原值，也没有生成文件。[镜像更新命令](/zh/docs/reference/commands/image/#barn-image-update)

## 安装包与客机验收 {#acceptance}

`make check`、`make mac-native-test`、`make release-snapshot` 全部通过。快照覆盖 macOS 和 Linux 的 amd64、arm64 两种架构，包括 Linux DEB、RPM 和 Apple Silicon 原生应用包。发布组装完成后，逐项复算了 `checksums.txt` 中 19 个文件的摘要，包括 SPDX 清单和安装程序。GoReleaser 根据上一标签将快照命名为 `1.3.1-next`，Mac 制品使用临时签名（ad-hoc）。[发布组装脚本](https://github.com/pgsty/barn/blob/v1.3.0/packaging/assemble-release.sh)

在 Apple Silicon HVF 上，新建的 Debian 13.8 客机实际运行了从快照 DEB 解包的 arm64 CLI。停止、启动、重载后，XFS 数据盘上的标记仍可读，随后立即销毁了虚拟机。另一次测试先用 1.3.0 创建 Ubuntu 24.04 部署，再由候选版本接管。虚拟机 UUID、已应用的配置摘要和 XFS 数据全部保留。两台客机运行时，清理逻辑保护的路径均与 QEMU 报告的实际基础镜像一致。11 月 26 日的镜像验收另有 Debian amd64 在 Linux KVM 上的真机记录。[Debian 13.8 镜像验收](../image-refresh-20261126/#acceptance)

打包后的原生运行器从隔离的基础镜像无界面启动了 macOS 27.2.1（`26B131`）。CLI 通过 SSH 写入标记后执行 `mac recreate`。新虚拟机的实例 ID 已更换，系统构建号相同，旧磁盘上的标记已经消失。再次写入的标记经过 `mac stop` 和 `mac start` 后仍可读。执行 `mac destroy` 后，隔离环境中的虚拟机列表为空，共享基础镜像仍可用。

## 镜像目录核对 {#catalog}

候选目录 `2026112601` 通过 Minisign 公钥 `B848292042883667` 验签。`catalog.json` 与内置目录逐字节一致，SHA-256 为 `d307542707e1d91a80589570a0accf0c7325b21ffd78563a2925703ec7dbb1f9`，`repo.yaml` 也与源码一致。默认仍为宿主原生架构的 `u24:stable`，采用 UEFI。全新数据目录成功激活候选目录，`barn repo verify` 复算了全部 31 个镜像文件的摘要。

预演时，目录门禁程序对两个官方地址分别读取本地候选目录和签名，再访问对应的线上仓库检查 17 个 stable 制品。两次预演均通过验签、激活、内置目录字节比对和制品大小检查。分别从两座仓库下载本次更新的 Debian 13.8 双架构镜像，四次 SHA-256 校验全部匹配。[目录门禁程序](https://github.com/pgsty/barn/tree/v1.3.0/tools/catalogcheck)

当时两座仓库公开的 **目录版本仍为 `2026112101`**，签名密钥为 `4686B39A40F9B562`。Barn 1.3.0 验签通过，候选 CLI 报 `catalog_signature` 并以状态码 7 退出。反向验证时，1.3.0 拒绝新签名，先前已激活的目录仍可使用。

## 正式发布当天 {#release-day}

1. 将本次修复纳入发布提交，为变更日志填写发布日期，更新 README 中的版本链接。打标签前，在该提交上跑通源码 CI 和打包快照。
2. 将已验签的 `catalog.json` 和 `catalog.json.minisig` 同步到两座官方仓库。用候选源码运行 `make catalog-check`。清除 `BARN_REPO` 覆盖，为 `barn update` 和 `barn update --mirror` 分别使用全新的 `BARN_HOME`。两者都应激活 `2026112601`，摘要与上文一致。
3. 目录门禁通过后，从正式标签构建制品，用 Developer ID 签名，将原生 Mac 应用公证并装订票据，再校验整套制品。核查时已确认本机签名身份和公证配置可用。核实公开下载与安装程序后，发布对应的双语文档。[Mac 正式发布流程](/zh/docs/about/mac-release/#local-release)
{.steps}

正式发布当天，两座官方仓库均通过了目录验签、全新激活和字节比对。带标签的构建获得 Apple 公证，GitHub 的 20 个公开附件与本地制品一致。公网安装器和 Homebrew 升级均通过实测。[正式发布验收记录](/zh/docs/about/history/#release-1-4-0)
