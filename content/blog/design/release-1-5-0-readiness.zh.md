---
title: "Barn 1.5.0 发布验收"
linkTitle: "1.5.0 发布验收"
description: "记录 Linux 真机与升级测试、文档改动、正式包签名和公开安装验证。"
date: 2026-12-03
weight: 59
categories: [设计]
tags: [发布, 测试]
icon: fa-solid fa-clipboard-check
---

2026 年 12 月 3 日，本轮验收以源码提交 `258b7e5` 为基础，包含工作区待提交的镜像目录、构建配方和依赖更新。Linux 生命周期测试使用的 CLI 版本为 `1.5.0-rc.1`。验收时 GitHub 公开的最新版本和标签均为 `v1.4.0`。[候选版变更](../../../release/1.5.0/)

## 源码、目录与客机 {#checks}

| 验收项 | 结果 |
|---|---|
| 源码 | 使用锁定的 Go 1.27.4 工具链通过 `make check`，覆盖竞态检测、四平台构建、安装器和镜像流水线测试。`govulncheck` 未报告漏洞。禁用 Go 测试缓存后，镜像及目录门禁包也通过。 |
| 全球源与中国源 | `make catalog-check` 验证了 ML-DSA-87 和供 1.4.0 使用的 Minisign 签名，逐字节比对内置目录，并核对每个源上 17 个 stable 制品的大小。候选 CLI 和已安装的 1.4.0 分别使用全新的数据目录，从两个源激活了修订号 `2026120302`。 |
| 实验仓库 | 初始目录仅含 `images/lab-1-arm64.qcow2`，扫描、建库、核验均通过。重复构建保留原目录字节。CLI 在显式刷新前就能读取本地仓库，随后单独刷新该仓库并拉取镜像成功。 |
| 新建 Linux 环境 | 在 Apple Silicon HVF 上，`barn init` 默认选择 Debian 13。候选 CLI 启动 Debian 13.8 arm64，以 UID 88 的用户连通 SSH。两种 locale 都返回 UTF-8。关机再启动后，XFS 标记文件、机器 ID 保留，启动 ID 改变；purge 清除了测试节点。客机还实际运行了从 Linux arm64 快照 DEB 提取的 CLI。 |
| 从 1.4.0 升级 | 已发布的 1.4.0 使用省略 `vm_image` 的清单创建 Ubuntu 24.04 客机。候选版接管时沿用同一 QEMU 进程、基础镜像、机器 ID 和 XFS 标记。向清单增加节点后，`validate` 与 `plan` 均为新节点解析出 `u24`。 |
| 打包 | `make release-snapshot` 校验了四平台归档、Linux 双架构 DEB/RPM、配套程序摘要、SPDX 和临时签名的原生 Mac 组件。GoReleaser 按前一标签生成快照名 `1.4.1-next`。另在隔离副本中从干净的演练提交组装草稿，校验清单中的 19 个文件全部通过。 |
| 原生 macOS | `make mac-native-test` 通过桥接、镜像、运行时和菜单组件测试。宿主路由覆盖全部三个 RFC 1918 地址段，真机测试在网络预检阶段停止。发布负责人已将进一步的 macOS 客机启动和 SSH 测试排除在本轮验收范围外。 |

目录 SHA-256 为 `43c01556d2f7939bb1c4e80e864057561aad42ce5430a381395fc08bc2c1f8c4`，默认选择 `d13:stable/native`。同日较早的镜像验收已记录双源 stable 镜像完整 SHA-256 复算，以及 Debian amd64/KVM 和 arm64/HVF 真机启动结果。[镜像验收](../image-refresh-20261203/)

相对源码标签 `v1.4.0`，本版还重构了 Linux 生命周期与宿主准备，统一了进程和 SSH 处理，调整了镜像存储锁、依赖与架构检查。原生 Mac runner 修改了套接字读取和 Homebrew CLI 查找逻辑，Go 的 Mac 管理器也改动了 runner 通信和 SSH 凭据处理。候选版组件测试覆盖这些路径。基于 `258b7e5` 执行 `git diff --binary HEAD -- cmd internal go.mod go.sum packaging tests`，受验构建输入差异的 SHA-256 为 `799888967670938d31c2d0d02ea61be2c49625c7bfed6b589142e497ed715e0e`。

## 文档变更记录 {#documentation}

1.4 的正文、发布历史、首页数据和静态素材从站点提交 `9b230406a930a7d2e33f89021e92653a900ab8bb` 读取，中英文沿用原地址。1.5 手册独立构建，入口为 `/v1.5/docs/` 和 `/v1.5/zh/docs/`。共用手册底稿与此前本地编辑提交 `82cd797` 一致，包含 `c246d3e` 中的双语勘误。`versions/manuals/1.5/docs/` 存放 24 对本版专属中英文页面，其余指南沿用已有源文件。1.5 发布说明与本验收记录随 1.5 手册发布。

| 行为或发布事项 | 对应文档 |
|---|---|
| Debian 13 默认值、已有部署的默认镜像 | 手册与指南索引、快速入门、初始化模板、生命周期命令、配置、平台、设计、自动化与 agent 示例 |
| 目录 2026120302 与 Debian 镜像制作 | 镜像选择、版本表、构建流水线、存储指南及带日期的 Debian 镜像验收记录 |
| 按文件名建库、自动修订号与签名 | 仓库和镜像命令、镜像指南、密钥说明、安全与维护者参考 |
| 安装与发布验证 | 双语发布说明、安装升级、校验和清单与原生包发布手册、版本菜单、首页和 agent 技能 |
| Linux 网络诊断与原生 Mac runner | 网络状态与 doctor 命令参考、发布说明中的桌面停机修复、本记录中的原生组件测试范围 |
| 双版本站点构建 | `bin/build_versions.py`、Hugo 内容挂载和 `versions/menu.yml` 生成双版本站点。Makefile 和 Pages CI 调用 `bin/check_internal_links.py` 校验版本边界。站点 README 和贡献者说明记录了预览与部署命令。 |
| 首页与终端实录 | 中英文站点首页进入 1.5，快速上手展示 Debian 13 的规划结果。1.1.0 的安装录像归入对应发布页，录制脚本在 `bin/first-run-cast/`。 |
| 源码仓库发布材料 | 带日期的变更日志、README 版本状态与升级入口、从发布标签构建的示例、GitHub 英文发布说明 |

此前交付的 0.1–1.4 历史多版本手册单独保存。本次沿用其 `v<主版本>.<次版本>` 路径约定。[命令参考](../../../docs/reference/commands/) · [签名与发布流程](../../../docs/reference/repository-signing/#maintainer-sign)

## 手册与预览验收 {#manual-checks}

- 已发布手册的 74 份源文件逐一匹配 `9b23040` 中的 Git 对象，74 份渲染后的 Markdown 也与该提交的独立构建逐字节一致。1.4 快速入门仍使用 Ubuntu 24.04，1.5 使用 Debian 13。候选版发布说明、签名指南和本验收记录仅出现在 1.5。
- 递归读取 1.4.0 和候选 CLI 的帮助，两者均有 73 个节点。两种语言都覆盖 63 个操作命令、帮助命令和 181 项命令选项及其短写。736 行 shell 示例核对了命令与选项拼写。候选版实际对 14 个完整清单示例、8 个补入示例节点的片段及 4 套具名模板执行了 `validate` 和 `plan`。4 个仓库示例通过扫描、构建和核验。
- 锁定的 OINK 1.8.0 共构建 699 个 HTML 页面。`make check` 通过交互页面内链、资源、锚点、候选版 Markdown 链接及 4 份搜索索引检查。每种语言的稳定版索引有 80 条，候选版有 87 条。1.5 的 76 个手册页面，其编辑和历史链接均指向实际源文件。用缺少稳定版 Git 对象的检出目录构建时，也成功获取并使用了指定的公开提交。在独立副本中故意从候选版正文链接到稳定版手册，校验按预期失败，两版既有预览均保留。
- 在 1440 和 390 像素宽度的 Chromium 中，中英文都完成了两版来回切换、签名指南同页切换语言，以及通过离线搜索打开本版结果。手机版可在页脚切换版本。

## 正式发布 {#publication}

北京时间 2026 年 12 月 3 日 23:24:16，GitHub 将 `v1.5.0` 设为最新稳定版。附注标签指向 `a137e84deafab5c3885907b7c9f1deb00d6c1e0b`。源码 CI 和打包 CI 均在该提交通过，正式包从标签使用锁定工具链在本地构建。Apple 接受了公证提交 `7fc13229-27e3-44b0-99f1-cb6accc98228`。安装后的应用通过公证票据校验，Gatekeeper 返回 `Notarized Developer ID`。[源码 CI](https://github.com/pgsty/barn/actions/runs/47136535637) · [打包 CI](https://github.com/pgsty/barn/actions/runs/47136535778) · [标签工作流](https://github.com/pgsty/barn/actions/runs/47137801500)

GitHub 草稿中的 21 个附件大小和 SHA-256 全部匹配本地制品。公开后匿名重新下载这 21 个文件，逐字节一致。ML-DSA-87 签名与 `checksums.txt` 中 19 项摘要全部通过校验。清单自身的 SHA-256 为 `33ca8b40df8259da8e6ce435e0a93d31d51008d308c693a1b943b9552b34beff`。发行附件包括四个平台归档、四个 DEB/RPM 软件包和各自的 SPDX 软件物料清单。[GitHub Release 467941880](https://github.com/pgsty/barn/releases/tag/v1.5.0) · [签名校验和清单](https://github.com/pgsty/barn/releases/download/v1.5.0/checksums.txt)

在 Apple Silicon 上，公开的 latest 安装脚本通过了全新安装、从已发布的 1.4.0 升级和重复安装。三次运行均报告标签对应的提交，重复安装沿用同一个活动版本目录。安装后的 CLI 在两个独立的空数据目录中分别从官方双源激活了目录 `2026120302`。Homebrew 发布配方中的四组下载地址和摘要均匹配公开归档。在预装 QEMU 11.1.3 的独立 Homebrew 环境中，`brew upgrade pgsty/infra/barn` 将 1.4.0 升至标签对应的 1.5.0。`brew test` 验证了 CLI、配套 helper 和 Developer ID 签名的应用。安装后的应用也通过了 `stapler validate`。[Homebrew 配方提交](https://github.com/pgsty/homebrew-infra/commit/4842723046c6a1dfb7977d1612398a33562573ad)

在 Linux arm64 上，Debian 13 容器通过 APT 安装公开 DEB 及其依赖，Rocky Linux 9 容器通过 DNF 安装公开 RPM 及其依赖。两套 CLI 都报告标签对应的提交。Debian 普通用户也通过公开安装脚本成功安装并运行了同一版本。

从生产域名下载的 74 份历史手册 Markdown 和两份 1.4.0 发布说明，与部署前保存的内容逐字节一致。公开的 76 份 1.5 手册和中英文共六份发布说明与验收文章均匹配本地构建。中英文站点首页跳转至 1.5。用桌面和移动宽度的 Chromium 在两种语言中实测了版本切换、语言切换和离线搜索，均打开预期页面。根目录的 `robots.txt` 列出两版站点地图。[双版本站点源码](https://github.com/pgsty/barn.pgsty.com/commit/d4cf681781fcb6095a9900dd99d1a37ab175b25a) · [文档 CI](https://github.com/pgsty/barn.pgsty.com/actions/runs/47138918634)
