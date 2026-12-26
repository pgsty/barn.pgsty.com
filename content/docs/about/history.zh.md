---
title: 验证历史
description: Barn 历次发布、原生虚拟机测试、镜像校验与设计演进的原始记录。
weight: 40
icon: fa-solid fa-clock-rotate-left
---

> [!NOTE]
> 本页汇集截至 2026-12-26 的文档、源码、打包、虚拟机与公开安装验证记录，每条注明实测的源码或发行版本。当前宿主支持与版本行为请查阅[平台与限制](../status/)及[发布说明](/zh/release/)。

## Barn 1.8.0 发布核验 {#release-1-8-0 .update date="2026-12-26"}

Barn 1.8.0 已通过源码、打包、官方目录和文档构建检查。启动文件预检修复会在运行中 VM 停机前拒绝损坏的基础镜像。[1.8.0 发布核验记录](/zh/blog/design/release-check-20261226/)列出了源码、镜像、生命周期和文档证据。

## Barn 1.7.0 {#release-1-7-0 .update date="2026-12-13"}

[1.7.0 正式版](https://github.com/pgsty/barn/releases/tag/v1.7.0)通过源码与打包检查。我们核验了 ML-DSA-87 校验清单签名、Developer ID 签名和 Apple 公证，在实体机上用两台 macOS 客机验收原生 App。公开的 21 个文件与签名发行包一致。默认安装脚本选中了 1.7.0，Homebrew 从 1.6.0 升级成功。[Linux 虚拟机与正式发行包验收](/zh/blog/design/release-check-20261213/) · [Debian 镜像重制与镜像源核验](/zh/blog/design/image-refresh-20261213/)

## 中英文文档与发布归档核对 {#docs-audit-2026-12-02 .update date="2026-12-02"}

从 `v1.1.0` 至 `v1.4.0` 四个标签构建 CLI，逐项对照 `--help` 与中英文命令参考。1.4.0 的两套参考均覆盖 63 个操作命令、181 项可见的命令专属选项，同名选项按所属命令分别计数。在隔离的数据目录中，用 `validate` 和 `plan` 验证清单示例，核对镜像架构选择，并按文档示例构建、验证镜像仓库。[1.4.0 源码](https://github.com/pgsty/barn/tree/v1.4.0) · [命令参考](../../reference/commands/)

逐一核对了 17 个版本标签中的内置目录。归档日期统一按北京时间列出，Farrow 0.1.0 至 0.8.0 采用原始标签日期，Barn 0.9.0 起采用 GitHub 公开发布时间。0.9.0 至 1.4.0 的九个 GitHub Release 中，`release.json` 记录的提交与标签一致，发布渠道也与 GitHub 一致。每版 `checksums.txt` 中的 19 项摘要，加上清单文件自身的 SHA-256，逐项匹配 GitHub 公布的附件摘要。[版本归档](/zh/release/) · [公开发行记录](https://github.com/pgsty/barn/releases)

下载了四个正式发布的 macOS arm64 压缩包，逐个重新计算 SHA-256，与发布摘要一致。0.9.0 和 0.9.1 的包内有 CLI 和辅助程序。0.9.2、1.4.0 还包含 `Barn.app`。这两个版本的 CLI、辅助程序和 App 均通过 `codesign --verify --strict` 校验，`xcrun stapler validate` 也验证了 App 随附的公证票据。[0.9.2 发行记录](https://github.com/pgsty/barn/releases/tag/v0.9.2) · [1.4.0 发行记录](https://github.com/pgsty/barn/releases/tag/v1.4.0)

`make catalog-check` 分别对两个官方镜像源的目录 `2026112601` 验签，在全新数据目录中激活，并与 1.4.0 内置目录逐字节比较。两个源的 17 个稳定镜像均可访问，大小与目录记录一致。[正式标签中的目录校验工具](https://github.com/pgsty/barn/tree/v1.4.0/tools/catalogcheck)

## Barn 1.4.0 正式发布 {#release-1-4-0 .update date="2026-11-27"}

注解标签 `v1.4.0` 指向 `9382a996cf56b9c486bdb210a1b8dd00ecda2b6d`。该提交通过了 macOS 和 Linux 源码检查及完整打包快照。Apple 接受了公证请求 `57772859-4d6a-4059-9d95-f8cd33a2f7ba`。从 Apple Silicon 正式归档解出的 CLI、hosts helper 和应用均通过签名检查，应用随附的公证票据通过验证，Gatekeeper 返回 `Notarized Developer ID`。[源码 CI](https://github.com/pgsty/barn/actions/runs/45977498057) · [打包 CI](https://github.com/pgsty/barn/actions/runs/45977498065) · [标签工作流](https://github.com/pgsty/barn/actions/runs/45978202427)

两座官方镜像仓库均已提供由密钥 `B848292042883667` 签名的目录 `2026112601`。在全新的数据目录中，两个源都成功验签并激活，目录与内置版本逐字节一致。发布检查在两座仓库上分别核对了 17 个稳定制品的大小。局域网镜像仓库的 31 个镜像和两份网络 helper 归档也全部通过 SHA-256 校验。[镜像目录与客机验收](/zh/blog/design/image-refresh-20261126/) · [发布前修复和验证](/zh/blog/design/release-1-4-0-readiness/)

北京时间 2026 年 11 月 27 日 18:08:20，GitHub 将发布 `460427007` 设为最新稳定版。20 个草稿附件和 20 个匿名公开下载的大小、SHA-256 均与本地正式制品一致。`checksums.txt` 的 19 项全部通过校验，公开的 latest 地址已指向 `v1.4.0`。[发布与下载](https://github.com/pgsty/barn/releases/tag/v1.4.0)

Apple Silicon 与 Linux amd64 均使用公网 latest 安装器完成了全新安装、从 1.3.0 升级和重复安装。两端升级后都保留了测试数据标记和可运行的 1.3.0，新的 CLI 返回正式标签对应的提交。Apple Silicon 正式归档中的应用启动了 macOS 27.2.1，打开原生窗口后，运行器报告桌面可见、客机就绪，SSH 返回构建号 `26B131`。验收结束后已销毁独立测试机并保留其基底。[安装与升级指南](../../start/installation/#upgrade-barn)

在 Linux amd64 上，从正式 DEB 解出的 CLI 成功预览并下载了 Debian 13.8（`d13@20261123.2671.1`）。对缓存文件独立计算的 SHA-256 与签名目录一致。再次使用 `--prune` 预览时，CLI 确认该镜像已是最新。Intel Mac 和 Linux arm64 的正式归档通过了构建和制品检查。[镜像更新命令](../../reference/commands/image/#barn-image-update)

在独立的 Apple Silicon Homebrew 安装目录中，`brew upgrade pgsty/infra/barn` 将 1.3.0 升至 1.4.0。安装后的 CLI 返回正式提交，`brew test` 通过了 CLI、helper 与应用的签名检查。已发布 Formula 的四个归档摘要均与对应的公开制品一致。[Homebrew 更新提交](https://github.com/pgsty/homebrew-infra/commit/e27ebf5bfd71c3d2025670e55a00a5288303b2c3)

Barn Formula 通过了 `brew style` 和 `brew audit --strict --online`。首轮 tap CI 在共享更新脚本中查出了两个仅调用一次的方法。修复后，每个平台的下载地址与摘要只需解析一次。更新脚本通过 168 项断言，对 32 个 Formula 的 128 个平台条目进行前后对比，生成结果完全一致。Linux、Intel macOS 和 Apple Silicon 的 tap CI 全部通过。[更新脚本修复](https://github.com/pgsty/homebrew-infra/commit/729682d44ba523b3c2890d8df38b3a7135b7fe99) · [三平台 Homebrew CI](https://github.com/pgsty/homebrew-infra/actions/runs/45981430981)

## Barn 1.3.0 正式发布 {#release-1-3-0 .update date="2026-11-23"}

注解标签 `v1.3.0` 指向 `ef58e770e43e7d80e060c077bb80cf1943c6bf6b`。打标签前，该提交通过了[源码与 Mac 原生组件 CI](https://github.com/pgsty/barn/actions/runs/45087053943) 和[打包 CI](https://github.com/pgsty/barn/actions/runs/45087053964)，包括完整的 GoReleaser 快照。Apple 签名凭据保存在发布用的 Mac 上，因此[标签工作流](https://github.com/pgsty/barn/actions/runs/45087833196)按配置跳过了远端构建。本地构建的 Apple 公证结果见[正式制品本地核验](#release-1-3-0-build)。

北京时间 2026 年 11 月 23 日 08:21:05，GitHub 将发布 `454853556` 设为最新稳定版。从草稿回下载全部 20 个附件，再从公开地址匿名下载一遍，两次下载的文件大小和 SHA-256 都与本地一致，`checksums.txt` 中的 19 项校验全部通过。公开的 `releases/latest` 已指向 `v1.3.0`。[Barn 1.3.0 发布与下载](https://github.com/pgsty/barn/releases/tag/v1.3.0)

通过公开的 `latest` 安装脚本在 Apple Silicon 和 Linux amd64 上分别完成全新安装。两端首次从 1.2.0 升级时，都因连接 GitHub 超时或中断而停止。重新下载后，两端均升级到 `1.3.0`（`ef58e77`），旧版 CLI 仍可运行，测试数据也完整保留。两端都从局域网镜像源激活了签名目录 `2026112101`。升级后的 Mac 应用通过 `stapler validate`，Gatekeeper 返回 `Notarized Developer ID`。[安装指南与各平台下载](../../start/installation/#release-downloads)

在 Apple Silicon 上，Homebrew 将已有的 1.2.0 原地升级到 1.3.0。安装后的 CLI 报告了标签对应的提交，`brew test` 通过了 CLI、hosts helper 和 `Barn.app` 的签名检查。配方通过了 `brew style` 和 `brew audit --strict --online`，四个平台的归档地址、文件大小和摘要均与发行包一致。[Homebrew 配方更新](https://github.com/pgsty/homebrew-infra/commit/b107c83618ec533963cdaab34d0c5b7058011cec)

Tap 首次运行 CI 时，共用更新脚本及其测试中的 Ruby 表达式触发了风格检查。修正后，更新脚本通过 168 项断言，32 个配方在四个平台生成的 128 个制品名称均与修正前一致。Linux、Intel Mac 和 Apple Silicon 三项 CI 全部通过。[Tap CI](https://github.com/pgsty/homebrew-infra/actions/runs/45088842809)

## Barn 1.3.0 正式制品本地核验 {#release-1-3-0-build .update date="2026-11-23"}

发布提交 `ef58e770e43e7d80e060c077bb80cf1943c6bf6b` 通过了 `make check` 和 `make mac-native-test`。`make release-local` 生成了四个平台归档、四个 Linux 软件包、八份 SPDX 清单、安装脚本、Homebrew 配方、发布元数据和 `checksums.txt`。校验清单中的 19 项全部通过。Apple 接受了公证提交 `8ced9387-3265-41ec-ac15-d515c3a7912f`。从最终 Darwin arm64 归档解出的应用通过 `stapler validate`，Gatekeeper 返回 `Notarized Developer ID`。[发布源码](https://github.com/pgsty/barn/commit/ef58e770e43e7d80e060c077bb80cf1943c6bf6b)

在 Apple Silicon 上，安装脚本使用本地制品完成了全新安装、重复安装，以及从已发布的 1.2.0 归档原地升级。升级后仍可运行旧版，测试数据也完好。生成的 Homebrew 配方在隔离目录安装同一归档后通过全部 11 项断言。两个官方源与局域网源分别在全新数据目录中激活了签名镜像目录 `2026112101`，内容与内置目录逐字节相同。局域网源的 29 个镜像文件均通过 SHA-256 校验。

在 Linux amd64 KVM 宿主上，正式 CLI 用 `el10x` 启动了 Rocky Linux 10.3。客机加载了镜像配方要求的六个内核模块，成功创建网桥、veth 和 nftables NAT 链，并通过 `barn time status` 与 `barn time sync` 检查。关机再启动后，磁盘上的测试数据仍在，随后销毁了测试部署。[Rocky 镜像核验](https://github.com/pgsty/barn/blob/v1.3.0/packaging/image-pipeline/normalize-guest.sh)

在 Apple Silicon 上，两台 macOS 27.2.1 客机分首轮和续跑覆盖了全部 15 项无界面生命周期验收，使用同一批客机磁盘。第二台客机首次启动负载较高时，SSH 握手超时。正常重启、暂时将配置从 2 核 4 GiB 调至 4 核 8 GiB 并等待客机负载回落后，复核了两台客机原有的实例 ID、SSH 身份及磁盘标记。后续检查覆盖共享目录、网络隔离、正常关机再启动，以及重建后更换身份。最后将配置恢复到 2 核 4 GiB，读回了原始磁盘标记，打开原生桌面，并在窗口可见时通过 SSH 确认构建号为 `26B131`。这次启动初期一次 SSH 命令返回 255，随后连续两次成功读回原始标记。[原生 Mac 验收脚本](https://github.com/pgsty/barn/blob/v1.3.0/tests/mac-live-acceptance.py)

## Barn 1.3.0 打标签前的检查 {#release-1-3-0-preparation .update date="2026-11-22"}
1.3.0 候选提交在 Apple Silicon 上通过了 `make check`、`make mac-native-test` 和 `make release-snapshot`。两个官方源提供的签名目录 `2026112101` 与候选版本内置的目录逐字节一致，17 个稳定镜像的大小均与签名目录相符。macOS 回归测试使用系统 `plutil` 区分了缺失的子网地址和已配置的掩码。预览测试确认，空闲子网可以将受保护配置的读取延至批准安装后，真实网段冲突仍会阻止安装。[候选提交](https://github.com/pgsty/barn/commit/4822bcb1850cae5b4cc419eda16102bf9dee7656)

快照使用候选提交构建，版本号按前一个标签 `v1.2.0` 推导为 `1.2.1-next`。检查覆盖四个平台归档、四个 Linux 安装包、八份 SPDX 清单和最终的 19 项校验和。Darwin arm64 归档包含使用 ad-hoc 签名的 `Barn.app`。安装器从本地快照读取产物，通过了全新安装、重复安装，以及从已发布的 1.2.0 安装副本升级的检查。正式签名、公证和公网下载验收在打标签发版时进行。[macOS 发布流程](../mac-release/)

随后的发布前复核进一步将受保护共享配置的延迟检查扩展到了 macOS 网络修复路径（重启 `socket_vmnet` 前以 root 核验两个键，并在未修改宿主时准确区分状态），统一了 `image info/pull` 与生命周期命令对显式 `--arch native` 冲突的处理，并将 `golang.org/x/crypto` 升至 0.59.0、`golang.org/x/net` 升至 0.63.0、`actions/setup-go` 升至 v7.1.0。更新后的候选提交通过了 `make check`（含零漏洞 `govulncheck` 与 11 模块许可证校验）、`make mac-native-test`、`make catalog-check` 及双官方源的全新 `BARN_HOME` `barn update` 验证；更新后的打包快照与远端 CI 将在推送 `main` 后运行。[更新后的候选提交](https://github.com/pgsty/barn/commit/f379f88a30f8fe68443b61a3e596c9499bb26a24)

在打 `v1.3.0` 标签前，[`8a58fdf`](https://github.com/pgsty/barn/commit/8a58fdfc05254e2636ab1270fa0e758fb18bbc61) 升级了压缩依赖（`github.com/klauspost/compress` 1.20.5 与 `github.com/pierrec/lz4/v4` 4.1.34）及锁定发布工具（GoReleaser 2.20.3 / 内嵌 nFPM 2.49.0、Syft 1.57.2、`deadcode` 0.53.0、`govulncheck` 1.10.0），随后完成发版前的 `README.md`、`CHANGELOG.md`、`.github/releases/1.3.0.md` 与双语文档站全量核对（62 个操作命令与 176 项局部选项）。复核重新通过了 `make check`、`make mac-native-test`、`make release-check`、`make catalog-check` 以及两个官方源的全新 `BARN_HOME` `barn update` 检查；后续打标签、CI、签名、公证、公开下载和 Homebrew 核验见[正式发布记录](#release-1-3-0)。

## macOS 27.2.1 客机镜像 {#macos-27-2-1 .update date="2026-11-22"}
在运行 macOS 27.2.1 的 Apple Silicon 宿主上，Apple 恢复服务返回构建号 `26B131`。IPSW 共 25,595,954,706 字节，完整文件与 Apple 公布的 SHA-256 `233e85a09887579d47d0b195e7db72be7f204261059c6946f719acf6b300814f` 一致。恢复安装到 100 GiB 基础镜像耗时 438 秒。源码版首次使用时默认选择该镜像。Barn 1.2.0 运行 `barn mac image update` 也成功复用了新基底，原有虚拟机仍处于停止状态，实例 ID 和 `26A428` 基底均与更新前一致。参见 [Mac 镜像版本管理](../../start/macos/#macos-versions-and-disk-space)。

在独立的 `BARN_HOME` 中，从新基底克隆客机后运行 `barn mac exec mac1 -- sw_vers`，客机返回 macOS `27.2.1` 和构建号 `26B131`。首轮验收发现脚本只识别小写 SSH 配置字段，而 OpenSSH 10.5p1 输出的是 `PasswordAuthentication no`、`KbdInteractiveAuthentication no` 和 `PermitRootLogin no`。修正大小写解析后，重新创建的两台客机在 390 秒内通过全部 15 项无界面生命周期验收，覆盖 SSH、免密 sudo、共享目录、关机再启动和重建时更换机器身份。清理两台测试机后，原数据目录的 `barn mac doctor` 全部 10 项检查通过。参见[原生 Mac 验收脚本](https://github.com/pgsty/barn/blob/main/tests/mac-live-acceptance.py)。

## Barn 1.2.0 最终验收 {#release-1-2-0 .update date="2026-11-12"}
| 项目 | 记录的身份 |
|---|---|
| 标签与提交 | `v1.2.0` → `90f615804b823b4eb491101e642073dcd37a9700` |
| 构建时间 | `2026-11-11T23:38:07Z`；`SOURCE_DATE_EPOCH=1794440287` |
| GitHub Release | ID `442314866`；于 `2026-11-12T00:05:32Z` 作为 stable/latest 发布 |
| Apple 公证 | 提交 `165b486b-5055-4eca-a595-54bed6bdd6c1` 获得 Accepted |
| 签名目录 | Revision `2026110502`；SHA-256 `d41e46d20bc57cb1b071e3919a27a8f7f703df2addca879970a528e7ab004065` |
{.wide .expand}

- **CI 与打包**：[源码/Mac CI](https://github.com/pgsty/barn/actions/runs/43121333312)与[完整打包 CI](https://github.com/pgsty/barn/actions/runs/43121333418)均通过发布提交。[标签工作流](https://github.com/pgsty/barn/actions/runs/43122351097)通过签名配置检查并跳过远端组装；正式发行包按文档中的本机签名流程构建。`make release-local`、签名、公证、staple 与 Gatekeeper 均通过。
- **最终制品与目录**：全部 20 个 draft 附件及 20 个匿名公开下载的大小与 SHA-256 均匹配已核验本地字节。两个官方目录均通过验签、全新数据根激活和内置字节比对，每个镜像源的 17 个 stable 制品通过可达性/大小检查；运行时选用镜像的下载也核验了制品摘要。
- **最终运行时**：回下载 Linux 归档通过 18 步 KVM 验收，覆盖 ext4/XFS 根盘扩容、幂等性、拒绝缩盘、客机工具失败、CLI 中断、身份/数据保留、并发与销毁。原生 Mac 回下载载荷完成全部 15 阶段，补充通过桌面、双向剪贴板、关窗后后台运行、SSH 与正常关机检查。一次 Apple HTTPS 超时保留日志，重新核验身份与基底后续跑成功，产品字节未改动。
- **公开交付**：`darwin/arm64`、`linux/amd64` 均通过公网 latest 与指定版本安装；隔离的 1.1.0 安装器升级及重复安装通过。[Homebrew 更新](https://github.com/pgsty/homebrew-infra/commit/f1b83ae)通过真实 1.1.0 → 1.2.0 升级、`brew test`、style 与严格在线 audit。双语参考按 1.2.0 记录 57 个命令，每种语言含 174 项本地选项。

物理宿主运行覆盖为 `darwin/arm64` 与 `linux/amd64`；`darwin/amd64` 和原生 `linux/arm64` 完成交叉构建及制品检查。首页历史 1.1.0 录像已明确标注版本。候选升级证据、重试记录及范围限制见[完整发布核对](/zh/blog/design/release-1-2-0-readiness/)。

## Barn 1.2.0 发布准备 {#release-1-2-0-preparation .update date="2026-11-12"}
[1.2.0 发布准备核对](/zh/blog/design/release-1-2-0-readiness/)记录了未提交候选版本的源码、镜像目录、完整 snapshot、Linux/KVM 与原生 Mac 检查，以及随后完成的提交、CI、签名和公开发布门禁。

## Barn 1.1.0 最终验收 {#release-1-1-0 .update date="2026-11-09"}
| 项目 | 记录的身份 |
|---|---|
| 标签与提交 | `v1.1.0` → `b2cc8da8983e710255d504bf26bf5d7b3f182790` |
| 构建时间 | `2026-11-09T01:28:55Z`；`SOURCE_DATE_EPOCH=1794187735` |
| GitHub Release | ID `438656123`；于 `2026-11-09T01:46:13Z` 作为 stable/latest 发布 |
| 签名目录 | Revision `2026110502`；SHA-256 `d41e46d20bc57cb1b071e3919a27a8f7f703df2addca879970a528e7ab004065` |
{.wide .expand}

- **源码与打包**：发布提交在打标签前通过[源码/Mac CI](https://github.com/pgsty/barn/actions/runs/42545792285)与[完整打包 CI](https://github.com/pgsty/barn/actions/runs/42545806168)。本地 `make check`、`make mac-native-test` 和 `make release-snapshot` 也全部通过。[Tag 工作流](https://github.com/pgsty/barn/actions/runs/42546253184)通过签名配置检查；仓库未配置自动签名密钥，因此完整发行包按发布手册在本机签名构建。
- **回下载制品**：重新下载 draft 的全部 20 个附件，大小与 SHA-256 均与本地原件一致。19 项校验清单、归档/软件包一致性、四平台二进制架构、文件权限、helper 配对与 SPDX 物料清单全部通过检查。Apple 接受公证提交 `cabe1b9c-fc54-4f07-b8bf-d834f0226013`；下载后的 App 通过签名、票据装订与 Gatekeeper 检查。移入 Homebrew 的 `bin`/`libexec` 布局后，CLI 仍能找到匹配的原生组件。
- **镜像目录**：两个官方源均通过签名验证、临时数据目录激活及内置字节比对，两个镜像源各自的 17 个 stable 制品均通过 HTTP 可达性与大小检查。最终下载的二进制也在全新的 `BARN_HOME` 中激活了官方目录。
- **Linux 运行时**：下载的 `linux/amd64` 二进制通过 `-I d13 -A x86_64` 创建 Debian 13 客机，清单文件保持原样。CPU/内存 `2/2 GiB → 3/3 GiB → 2/2 GiB` 调整、停止/启动、远程参数与退出码 `17` 均通过检查；VM UUID、SSH 公钥、machine ID 与持久盘数据哨兵在资源调整和重启后保持不变。随后通过 `-A aarch64` 启动 ARM64 Debian 13 客机，QEMU 使用 TCG 与 `cortex-a72`，SSH 返回 `aarch64`。两台测试客机均在验收后删除。
- **Mac 运行时**：新建的隔离 macOS 27 客机通过创建、SSH、远程退出码 `17`、停止/启动、身份与数据保留、销毁检查。用户现有 SSH 文件保持不变，原先运行的 Mac 虚拟机继续运行。公开签名安装器在独立目录中的安装与重复安装也通过验证。
- **公开交付**：全部 20 个公开附件均可匿名下载，字节与已核验 draft 一致。默认安装器与显式 `BARN_VERSION=1.1.0` 均安装了公开版本。[Homebrew 更新](https://github.com/pgsty/homebrew-infra/commit/f36b991)同步了四个平台的归档 URL 与摘要。首轮公开安装录像在 Ubuntu 26.04 上验证了公网安装与首次 Linux VM 启动；当前首页录像展示 Apple Silicon macOS（macOS 27.0.1、QEMU 11.1.3）上的真实 `brew install pgsty/infra/barn`、`./configure -c full`、四节点 `barn up` 与 `barn status` 过程。随后的 Apple Silicon 16 阶段原地升级与多发行版完整验收记录见 [Barn 1.1.0 本机完整验收](../local-acceptance-1.1.0/)。

物理宿主覆盖 `darwin/arm64` 与 `linux/amd64`，另验证了 TCG 下的 `linux/arm64` 客机；`darwin/amd64` 与原生 `linux/arm64` 的证据范围是交叉构建与制品检查。GUI 和剪贴板保留此前记录的验证日期与范围。早期验收脚本重试修正了不存在的超时参数、需要客机 sudo 的测试写入，以及未接受 `thread=multi` 选项的 TCG 断言；失败日志与成功结果一并保留。

## Barn 1.0.0 最终验收 {#release-1-0-0 .update date="2026-11-05"}
最终验收记录将下载制品与公开安装检查绑定到以下发布身份：

| 项目 | 记录的身份 |
|---|---|
| 标签与提交 | `v1.0.0` → `69ef7f1d6ffc7c6fbffffe178b2fa48e799dc02d` |
| 构建时间 | `2026-11-04T17:54:45Z`；`SOURCE_DATE_EPOCH=1793814885` |
| GitHub Release | ID `434268111`；于 `2026-11-04T23:18:10Z` 发布为 stable/latest |
| 签名目录 | Revision `2026110502`；SHA-256 `d41e46d20bc57cb1b071e3919a27a8f7f703df2addca879970a528e7ab004065` |
{.wide .expand}

- **源码与下载制品**：最终提交通过[源码/Mac CI](https://github.com/pgsty/barn/actions/runs/41881906207)与[打包 CI](https://github.com/pgsty/barn/actions/runs/41881906313)。自动签名密钥未配置，本轮使用本地 Developer ID 签名流程。20 个上传附件全部重新下载，大小与 SHA-256 和原始制品一致；19 项校验和，以及归档/软件包、CLI/helper 配对、架构、权限、SBOM 与身份核验全部通过。
- **镜像实际字节**：两个官方目录验签通过，与内置字节一致；从每个源流式下载全部 17 个 stable 制品，共 34 次大小和摘要检查通过。全新 `BARN_HOME` 的 `barn update` 成功激活目录。
- **Mac 下载件验收**：CLI/helper/App 的 Developer ID、公证、staple 与 Gatekeeper 检查通过，安装后及移动到 Homebrew 布局后再次验证通过。隔离安装器完成 `0.9.3 → 1.0.0` 升级，保留旧版本及已有 VM 的身份、SSH 密钥和数据哨兵；新 VM 通过 SSH、写入、stop/start、身份/数据保持及销毁检查。
- **Linux 实机**：下载的 `linux/amd64` 程序在全新状态目录中创建两台 Debian 13 客机，固定 IP、账号、XFS 数据盘、stop/start/restart、参数边界与远端退出码 `17` 均通过。清单缺节点时重建在停机前拒绝；删除控制节点后接任成功；destroy 后重新 up 更换机器身份并保留持久盘哨兵。
- **公开渠道**：正式发布后，默认安装器与显式 `BARN_VERSION=1.0.0` 均完成公开安装。真实 Homebrew 从 `0.9.2 → 1.0.0` 升级，通过 `brew test`、在线 audit 与 Tap 测试。[Tap 更新](https://github.com/pgsty/homebrew-infra/commit/8910347)和[站点更新](https://github.com/pgsty/barn.pgsty.com/commit/34befa8)完成发布，公开双语发布页及安装页通过检查。

物理宿主运行覆盖为 `darwin/arm64` 与 `linux/amd64`，`darwin/amd64` 与 `linux/arm64` 完成交叉构建及制品检查。前一轮候选的 GUI、剪贴板与故障注入实验保留下方原有身份。

### 加固与候选演练 — 2026-11-04–05 {#release-1-0-candidates}

`377061c` 的加固检查点通过源码检查及不含 Mac 原生载荷的 `0.9.4-next` 打包快照。随后真机测试从 `0.9.4-next` 开始，修复后完成定向复测，再构建签名公证的 `1.0.0-rc.1`，使用目录 `2026102802`。候选演练覆盖数据盘保留、取消 sudo 后锁释放、共享 networkd 卸载、Mac 15 阶段生命周期、GUI/剪贴板与中断 recreate 恢复。最终发行包随后改用目录 `2026110502` 和上方正式身份。

记录同时保留失败与成功重跑：短时 SSH 探测需要有界重试，资源不足的构建和共享模块缓存故障需要修正环境，一处验收断言错误地要求成功空输出必须含有 `stdout` 字段。`dm-error` 实验在整盘保护分支就被拒绝，尚未进入文件系统检查器。这些观察明确了实际执行过的产品路径，以及属于测试脚本或环境的失败。

## Barn 0.9.1 本地候选验收 {#release-0-9-1 .update date="2026-10-22"}
0.9.1 记录包含通过的 `make check`、原生组件测试、四平台打包与 ad-hoc 原生载荷。CLI 候选为 `0.9.1-dev.1`，完整快照为 `0.9.1-next`；通过本地下载夹具，从真实 `0.9.0` 归档完成隔离升级，验证重复安装、旧版本保留、helper 配对与 App 发现。Homebrew 检查覆盖 `bin`/`libexec` 布局，原生测试和 `mac doctor` 没有启动 VM。公开 `0.9.1` 制品只有 CLI/helper 归档与 Linux 软件包，不含 `Barn.app`；原记录后半的公开发布清单描述后续流程，不能当作已完成的运行证据。

## 0.9.0 发布前检查点 {#pre-0-9-0 .update date="2026-09-29"}
在 2026-09-29 检查点时，Barn `0.9.0` 是完成项目更名后的首个候选发布版本。现行安装方式请参见[快速上手](../../start/installation/)。

## 文档基线 {#documentation-baseline}

| 对象 | 2026-09-29 检查点状态 | 范围说明 |
|---|---|---|
| 程序与文档 | Barn `0.9.0` 候选版本 | 基于完成更名的源码树构建 |
| CLI 与配置文件 | `barn`、`barn.yml`、`BARN_*` | 全面启用新命令名与环境变量，不保留旧内部名称回退 |
| 状态与宿主资源 | `~/.barn`、Barn 网络与 `barn-hosts-helper` | 使用全新 `~/.barn` 状态目录，不迁移更名前的旧开发状态 |
| 镜像仓库 | 官方端点 `/barn` 路径 | 强制校验 minisign 镜像目录签名 |
{.wide .expand}

## macOS 客机 {#macos-guests}

在 2026-09-29 检查点，`barn mac` 通过 `Barn Mac.app`（签名标识 `io.pgsty.barn.mac-runner`，后于 [Barn 0.9.1](/zh/release/0.9.1/) 统一为 `Barn.app` / `com.pgsty.barn`）在 Apple Silicon 上运行 macOS 27 客机，状态独立保存在 `$BARN_HOME/mac` 下（现行用法见[macOS 客机指南](../../start/macos/)与 [Mac 命令参考](../../reference/mac/)）。

2026-09-29 完成更名后，本地 CLI 与 `barn-hosts-helper` 单元测试、原生 Bridge/镜像/退出提示/菜单测试、runner 编译、ad-hoc 签名校验与 `probe` 探测全部通过，与同日早些时候完成的 16 阶段 Mac 真机生命周期验收相衔接。

更名记录明确将更名后构建的证据限定为上述检查，没有重跑 VM 生命周期。2026-10-03 的归档更正保留原有日期、版本、提交与测试范围，没有把更早的 VM 实验归到更名后构建。

## 0.9.0 发布前待收口项 {#remaining-pre-0-9-0-release-checks}

在 2026-09-29 检查点，正式公开 `0.9.0` 前剩余的门禁项包括：

- 最终发布标签提交上的完整源码测试、四平台归档、DEB/RPM 软件包、安装脚本与跨平台检查。
- 新名称下的全新宿主环境准备、Linux/macOS 虚拟机生命周期与卸载清理复核。
- macOS 原生组件的 Developer ID 签名、公证与发布。
- GitHub 仓库、Homebrew Tap、两地 `/barn` 官方镜像源与 `barn.pgsty.com` 公开可用性核验。

## 早期 Mac 实现记录 {#early-mac-records}

- **2026-09-26–27**：初期实现日志记录完整 IPSW 下载与 CLI 恢复安装、基础镜像不变性、双客机生命周期及安装器拒绝篡改包。最终 12 阶段流程耗时 `140.305 秒`，起点是已经初始化的客机，使用退役的固定槽位/共享网络实现及 ad-hoc 开发签名。
- **2026-09-28**：复杂度复核在简化实现时保留身份、锁与恢复保护，并验证就绪检查不重写 SSH 材料。首轮关机超时与客机高负载同时出现，随后完整重跑通过，没有强制断电或调整超时；记录将高负载保留为观察，没有将其认定为根因。

## Barn Mac 实机记录 {#mac-native-record .update date="2026-09-29"}
2026-09-29，更名前的开发源码在搭载 Apple Silicon、运行 macOS `27.0`（`26A428`）的 Mac 上使用 ad-hoc 签名构建完成全套实机验证；测试复用 2026-09-26 基于 Apple `27.0` 恢复镜像准备好的基础镜像 APFS 克隆：

- **源码与组件包检查**：完整 `make check`、原生 Swift 组件测试，以及应用包构建、解包校验和、代码签名与 `probe` 检查全部通过。
- **16 阶段自动化真机验收（耗时 244.9 秒）**：覆盖从基础镜像创建虚拟机、带 VirtioFS 共享目录的命名虚拟机、独立机器标识与 `sshd` 策略、磁盘隔离、每台虚拟机独立的子网隔离、DNS 与公网 HTTPS、退出码透传、`exec` 参数边界、共享目录双向读写、正常 `stop`/`start`、`configure`、拒绝启动第三台并发虚拟机、`recreate` 重置身份、打开桌面窗口、双向纯文本剪贴板同步、重复 `up` 幂等性以及 `destroy`。
- **人工计时与恢复验证**：从已准备好的基础镜像创建虚拟机到 SSH 就绪耗时 `22 秒`，正常关机耗时 `6.5 秒`，二次启动到 SSH 就绪耗时 `6–12 秒`，强制断电耗时 `0.7 秒`。同时验证了引导进入 macOS 恢复模式（`--recovery`）、更换 `--subnet` 后保持固定 SSH 主机密钥，以及通过已安装的 `~/.ssh/barn-mac_config` 直接执行 `ssh mac1`。

当时留待后续里程碑验证的事项：

- 原生应用包的 Developer ID 签名、Apple 公证与公开发布。
- 通过 CLI 从零下载 IPSW 并准备基础镜像（无基础镜像时首次 `barn mac up` 或 `barn mac image update`）。
- 桌面窗口菜单中的 **Restart…** 与 **Shut Down…** 动作、更多 Apple Silicon 机型以及物理宿主重启验证。

同一份具名机器记录还包含稍后的 `07ebfd4` 候选重跑：首轮五秒 SSH 探测失败、后续观察恢复应答后，全部 16 阶段在 `298.9 秒`内通过。两次都复用了已有 `26A428` 基底，该检查点未覆盖从零下载与恢复安装。

## 更名前的 Linux 验证概览 {#summary}

| 宿主或产物 | 验证路径 | 验证日期 | 结果 |
|---|---|---|---|
| 两台 Linux `amd64` 宿主（`m0`、`m3`） | KVM，每机 7 个发行版 | 2026-09-21（`0.8.0`） | 从零初始化、首次 SSH、候选版本原位升级、重复 `up`、`stop`/`start`、磁盘身份与 Ansible 配置读取全部通过 |
| 两台 macOS `arm64` 宿主（`m1`、`m5`） | HVF，每机 7 个发行版 | 2026-09-21（`0.8.0`） | 完成相同生命周期检查，并通过每机 7 节点 `ansible all -m ping` |
| 镜像目录 `2026092001` | 9 个系列、37 个产物（9 月 Debian/Ubuntu 更新） | 2026-09-21 | 内置、本地、局域网与公网目录字节一致（`23e8dbf6...`）；10 个新镜像在两个公网端点大小匹配并通过四机真机验收 |
| Ubuntu 26.04 `amd64` | KVM、QEMU `10.2.1`、Ubuntu 24.04 客机 | 2026-09-16（`0.7.0` 恢复） | 损坏数据盘重置、探测失败保护、忙碌挂载、保留盘重建、共享目录恢复与幂等 `up` 全部通过 |
| macOS `arm64` | HVF、Ubuntu 24.04.4 客机 | 2026-09-05（`0.6.0` 生命周期） | 创建、扩容、节点间 SSH、`stop`/`start`、`reload`、`recreate`、降级 `status` 与缩容全部通过 |
| macOS 26.6.2 `arm64` | HVF、QEMU `11.1`、`socket_vmnet` | 2026-09-01（`v0.2.0`） | 选定节点创建/SSH/停启、增量创建已缓存镜像、全局 `status` 与全局 `destroy` 通过 |
| macOS 26.6.2 `arm64` | HVF、QEMU `11.1`、`socket_vmnet` | 2026-08-27 | 单节点与增量四节点生命周期通过 |
| Ubuntu 26.04 `amd64`（`mx`） | KVM、QEMU `10.2.1`、NetworkManager | 2026-09-01（`v0.2.0`） | 审计现存四节点运行中部署并连通控制节点 |
| Ubuntu 26.04 `amd64`（`mx`） | KVM、QEMU `10.2.1`、NetworkManager | 2026-08-27 | 宿主 `setup`、单节点、增量四节点与网络卸载通过 |
| macOS `arm64` | HVF 宿主、Rocky Linux 8.10 `arm64` TCG 兼容规则 | 2026-08-28 | 启动、`stop`/`start` 并在 `44.2 秒`内达到 SSH 就绪 |
| 已发布镜像目录 `2026090501` | 9 个系列、27 个 `qcow2` 产物 | 2026-09-05 | 产物校验、内置与公网字节一致，以及两个官方端点的签名 `barn update` 通过 |
| 已发布镜像目录 `2026082903` | 9 个系列、27 个签名 `qcow2` 产物 | 2026-08-29 | 19 GiB 全量 SHA-256 校验与干净客户端拉取 `d13:stable` 通过 |
{.wide .expand}

在 `0.8.0` 四机验收中，每台宿主均实测了 Rocky Linux 9.8/10.2、Debian 12.15/13.7 与 Ubuntu 22.04.5/24.04.5/26.04.1（共 28 个客机实例全部通过，验收后已清理测试虚拟机）。两个公网端点提供的镜像目录 `2026092001` 摘要均为 `23e8dbf6c19bd192d56c6d71eb30901f17945b3487e427a43abe108463780306`，并通过了隔离客户端 `barn update` 验签以及 10 个新增镜像对象的 HTTP `HEAD` 长度核对。

## 当时待补充的测试覆盖 {#open-test-items}

- 启用 NetworkManager + `firewalld` 的 EL9 宿主，以及最新 `systemd-networkd` 宿主重放。
- 物理宿主重启后的部署状态保持。
- `darwin/amd64` 与 `linux/arm64` 宿主的真机虚拟化运行（除交叉编译与打包检查外）。
- `linux/amd64` 原生 `el7` 完整生命周期重放。
- 完整 Pigsty `configure → barn up → install.yml` 部署流程。
- 通过公网安装脚本、Homebrew Formula 或已发布 DEB/RPM 软件包在全新宿主上从零执行 `setup` 与创建虚拟机。

## Barn 历次版本验证记录 {#verification-history}

### Farrow 0.8.0 — 2026-09-21 {#release-0-8-0}

- **发布 CI 与公开制品**：标签 `v0.8.0`（`320a32afa8f6fca02592215aa0d5607ca4e852b2`）通过[源码 CI](https://github.com/pgsty/barn/actions/runs/35568664994)、[打包快照工作流](https://github.com/pgsty/barn/actions/runs/35568664948)与[标签发布工作流](https://github.com/pgsty/barn/actions/runs/35569143101)，产出 20 个发行资产（含 19 项校验和载荷）。全部 20 个附件均可匿名下载，其中 19 个载荷的 SHA-256 与 `checksums.txt` 一致。公网安装脚本在 `darwin/arm64` 与 `linux/amd64` 的隔离用户目录中成功安装并验证 `0.8.0`（`320a32a`）。
- **Homebrew Tap**：提交 [`9c34019`](https://github.com/pgsty/homebrew-infra/commit/9c3401958a435248ebf0e5402e7efff712ee1c4c) 将四平台 Formula 更新至 `0.8.0`，通过本地 `brew fetch`、audit 及 [Tap CI](https://github.com/pgsty/homebrew-infra/actions/runs/35570285428)。
- **四机七系统真机验收**：在基线提交 `6d7870e26cb2f4082a00c188f746783fc027687e` 上清空四台宿主（两台安装 `.deb` 的 Linux `amd64` 宿主 `m0`/`m3`，两台使用校验归档安装的 macOS `arm64` 宿主 `m1`/`m5`），从局域网镜像源从零拉起七系统 `pro` 清单。随后将包含 Homebrew 认证顺序修复的候选提交 `1c054a027420b5410c6f6feb344e27e001ae1af1` 原位更新到四台宿主，验证幂等 `up`（保持 QEMU 进程、VM UUID 与磁盘 inode 不变）、两轮客机 SSH、`stop`/`start`、`/data` 数据盘读写、Debian locale/XFS、控制节点到各节点 SSH 以及 Ansible 配置读取（两台 Mac 额外跑通 7 节点 `ansible all -m ping`）。详细计时样本见 [0.8.0 发布说明](/zh/release/0.8.0/)。

### Farrow 0.7.0 — 2026-09-17 {#release-0-7-0}

- **发布 CI 与公开制品**：提交 `9c6d4896d93733d1cb60a7e5d8591e9a06659c9d`（`v0.7.0`）通过[源码 CI](https://github.com/pgsty/barn/actions/runs/35118137961)、[打包快照工作流](https://github.com/pgsty/barn/actions/runs/35118137990)与[标签发布工作流](https://github.com/pgsty/barn/actions/runs/35119206685)。全部 20 个公开资产通过匿名下载与摘要核验，`darwin/arm64` 与 `linux/amd64` 公网安装脚本验证通过，`pgsty/infra/farrow` Formula 通过本地升级与 `brew test`。
- **Ubuntu `amd64`/KVM 存储与中断恢复矩阵**：实测损坏的 `ext4`/`XFS` 数据盘自动重置（`3.2 秒`恢复并保留运行中 QEMU 进程）、`recreate` 保留持久盘、探测失败与忙碌挂载保护（保留原有数据与磁盘 UUID）、只读 9p 共享降级回退，以及在 `3.3 秒`内接续恢复一台此前因出网探测失败而中断的 `0.6.0` 虚拟机（由于 `0.6.0` 已清理暂存的控制节点私钥，恢复后按预期报告 `control-ssh` 告警，详见 [0.7.0 发布说明](/zh/release/0.7.0/)）。镜像目录保持 `2026090501`。

### Farrow 0.6.0 — 2026-09-05 {#release-0-6-0}

- **发布 CI 与公开制品**：完成生命周期、命令交互、发布元数据与 CI 测试夹具审查后，提交 `057774e3a13477782a2ae07bd71127d03c0f1ae7`（`v0.6.0`）通过 Go `1.27.1` [源码 CI](https://github.com/pgsty/barn/actions/runs/33959205857)、[打包检查](https://github.com/pgsty/barn/actions/runs/33958857302)（`13d9d70`）与[标签工作流](https://github.com/pgsty/barn/actions/runs/33959431603)，生成并校验全部 20 个发布资产。在 `darwin/arm64` 隔离目录中验证了从 `0.5.0` 升级至 `0.6.0`、`farrow init` 与 Ubuntu 24.04 `farrow plan`。
- **macOS `arm64`/HVF 生命周期验收**：验证首次启动、不重启控制节点的在线扩容、控制节点到同伴节点 SSH、`stop`/`start`、`reload`、局部 `recreate`、缩容、客机 `/etc/hosts` 刷新、无效镜像 `reload` 与冲突局部 `recreate` 的停机前拦截、部分节点异常时的 `status` 展示，以及 SSH 退出码 `255` 原样透传。
- **镜像目录 `2026090501`**：将默认镜像切换为 `u24:stable`，合并 `2026090302` 的 Debian/Rocky 更新，全部 27 个产物通过字节校验并在两个官方端点完成隔离客户端 `farrow update` 验签。

### Farrow 0.5.0 — 2026-09-03 {#release-0-5-0}

提交 `fc85b65ff6a24b0933b56ae1179be9ada2ba91b1`（`v0.5.0`）通过 Go `1.27.1` 源码门禁与 GoReleaser 打包检查并发布 20 个预发布资产。`0.5.0` 新增无需确认的整套部署清理命令 `farrow purge`，将全球默认镜像源设为 `https://repo.pigsty.io/farrow` 并提供 `--mirror` 切换 `https://repo.pigsty.cc/farrow`，移除镜像下载时的隐式上游 URL 回退，并新增锁定摘要的八目标 Debian/Rocky 官方候选镜像构建脚本 `build-official.py`。

### Farrow 0.4.0 — 2026-09-02 {#release-0-4-0}

通过 `make check` 及发布工作流的归档、DEB/RPM、SBOM、校验和、安装脚本与 Homebrew Formula 门禁。`farrow up` 支持在未初始化的交互式终端宿主上自动引导执行 `setup`，`vm_disks[].fs` 默认值改为 `auto`，客机就绪失败报错附带最后一行错误详情，并统一了全命令行的输出样式。

### Farrow 0.3.0 — 2026-09-02 {#release-0-3-0}

通过 `make check` 及全部发布打包门禁。将镜像目录刷新改为显式的 `farrow update` 与 `farrow image sync` 操作，并在客机就绪失败时输出各节点所处阶段与对应的 `farrow logs` 排查命令。

### Farrow 0.2.0 — 2026-09-01 {#release-0-2-0}

提交 `59d1b62aebb3d044a317e4006cc8a0bf56f4feaf`（`v0.2.0`）通过源码 CI、打包工作流及本地四平台归档、DEB/RPM 与 SPDX 校验。`darwin/arm64` HVF 真机重放验证了选定节点 `u24-1` 的创建/SSH/停启、已缓存 `el9-1` 的增量创建、包含未创建节点的全局 `status`，以及全局 `destroy` 与 SSH 配置片段清理；Ubuntu 26.04 `amd64`/KVM 验证了存量四节点部署的状态审计与控制客机连通。

### Schema-3 镜像目录收口 — 2026-08-29 {#schema-3-catalog-closure}

镜像目录 `2026082903`（9 个系列、27 个产物，SHA-256 `571b1ff9c7d4d42355df3392ea62a339471c2d01d868669a7625fac8b93f245d`，生产公钥 `4686B39A40F9B562` 签名）通过了内置目录与公网端点逐字节比对、全部 27 个 `qcow2` 文件（共 19 GiB）全量 SHA-256 扫描，以及 `darwin/arm64` 空白客户端拉取 `d13:stable`（`409.3 MiB`）与 `qemu-img` 结构检查。

### 0.1.0 候选验证 — 2026-08-28 与 2026-08-29 {#candidates-0-1-0}

在 `0.2.0` 发布前验证了两项关键修复：

- **QMP 套接字局部恢复**：在 `darwin/arm64` 四节点环境中，当其中两台运行中节点的 QMP 套接字被外部删除后，Barn 仅重启受影响的两台节点（`13.7 秒`恢复就绪），其余两台正常节点的 boot ID 保持不变。
- **无 QEMU 环境下的目录查询**：消除了 `farrow image list` 与源码测试在不校验本地 `qcow2` 缓存时对 `qemu-img` 的依赖，使 `make check` 在未安装 QEMU 的纯净机器上即可跑通。

### EL7/EL8 兼容性恢复 — 2026-08-28 {#el7-el8-compatibility}

提交 `7c666c7` 修复了破坏性操作前的运行时预检顺序与签名镜像目录基线迁移逻辑，补充回归测试并恢复了 `el7`/`el8` 支持。镜像目录 `2026082801`（9 个系列、17 个镜像产物及 2 份 `socket_vmnet` 归档）通过全量 SHA-256 与签名校验；`darwin/arm64` 隔离重放通过内置 TCG 兼容规则启动 Rocky Linux 8.10 `arm64`，`stop`/`start` 后在 `44.2 秒`内达到就绪状态，验证了 NetworkManager、固定 IP、`dba` UID/GID `88` 与客机初始化标记。

### 真机重放基线 — 2026-08-27 {#native-replay-2026-08-27}

在 `darwin/arm64` 与 `linux/amd64`（`mx`）两台宿主上验证了固定 IP、SSH 就绪、默认 CPU/内存/根盘/数据盘、`cloud-init`、`stop`/`start`、跨目录命令执行、扩容期间保持控制节点 boot ID 不变、控制节点到同伴节点 SSH、忽略非 Barn 管理的 Pigsty 字段变更，以及仅在显式 `destroy` 时删除虚拟机。Linux 宿主额外验证了免密 `sudo` 自动化、Debian `qemu-bridge-helper` 用户组授权、普通用户 QEMU 挂桥测试、挂有四个 tap 接口时拒绝卸载网络，以及 `destroy` 后精确还原宿主状态。
