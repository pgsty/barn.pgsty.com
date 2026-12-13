---
title: Barn 1.7.0 发布验收与 Linux 实验环境恢复
linkTitle: Barn 1.7 验收
description: 在三类 QEMU 宿主机上实测升级、快照中断、慢启动和自动校时。
date: 2026-12-13
weight: 59
categories: [Design]
tags: [Linux, QEMU, snapshots, time]
icon: fa-solid fa-clipboard-check
---

做完实验后，能否只回滚一台虚拟机，让旁边的节点继续运行？**2026 年 12 月 13 日**，我们用 Barn 1.7 候选版验证了这条路径，也测试了在线保存失败、磁盘切换中途 CLI 被终止，以及客机启动过慢导致第一次校时连接失败的情况。

## 测试平台 {#systems}

| 宿主机 | QEMU | 验证范围 |
|---|---|---|
| Apple Silicon macOS，HVF | 11.1.4 | 两台 Debian 13 客机，在线保存和 launchd 定时检查 |
| Linux amd64，KVM | 10.2.1 | 两台 Debian 13 客机，在线保存和缺少 systemd 用户总线时的启动行为 |
| Ubuntu 24.04 arm64，嵌套 KVM | 8.2.2 | arm64 deb、新制 Debian 13 镜像、停机快照和真实的 systemd 用户定时器 |
{.wide .expand}

两套双节点环境都用 1.6.0 创建。升级 CLI 后运行 `barn up`，原虚拟机的标识、进程、已选镜像和数据都保持不变。下一次冷启动时新增了 VirtIO 校时端口。两端公开帮助的对照结果显示，原有命令、选项、短选项和参数类型都保留了。预览版的 `time auto enable` 和 `time auto disable` 还可以指定节点。

## 磁盘恢复 {#recovery}

给运行中的虚拟机保存快照，改写根盘和持久数据盘，再原地恢复。旁边节点的进程和快照之后写入的数据都保留了。恢复时沿用当前 CPU 和内存配置。计划变化或缺少持久盘确认时，恢复会被拒绝。我们也在一台开机、一台关机时给两台虚拟机一起做了快照。

强制中断在线保存后，未完成的快照没有进入快照列表。下次写操作清理了未完成的备份任务，随后可以重新保存。恢复期间，我们只结束发起操作的 CLI 进程，分别测了三个中断点。

| 中断时已完成的操作 | 下次启动的结果 |
|---|---|
| 正在准备替换文件 | 保留当前文件 |
| 四个原文件中已移走一个 | 整组恢复原文件，两块磁盘都保留回滚前的数据 |
| 提交标记已经落盘 | 保留完整的快照恢复结果 |
{.wide .expand}

QEMU 10.2.1 偶尔会在 QMP 握手前发送备份事件。客户端现在能先处理这些事件，且不会重放命令。修复后连续通过 60 轮中断保存和立即重试。另一项测试故意截短了一块快照盘，`snapshot verify --all` 报告了这份损坏记录，完整快照仍可用。隔离损坏记录后，文件仍然保留。

测试使用的 QEMU 8.2.2 缺少在线备份所需的错误处理能力。`barn doctor` 给出了警告，在线保存被拒绝时虚拟机仍在运行。用[新制 Debian 镜像](../image-refresh-20261213/)完成了停机保存、校验和恢复。

## 校时 {#clock}

关闭客机 NTP 后，我们分别把时钟往前、往后调了七天。宿主机上的真实定时任务通过 VirtIO 修正了开启校时的客机，单独排除的节点保留了手动设置的日期。全局关闭后客机也保持原有偏差。重新开启时，分别对照宿主机核验系统时间和精确到秒的硬件时钟。

暂停客机校时代理后，`up` 和 `exec` 都在校时任务结束前返回，随后通过 SSH 完成校时。恢复同一个代理进程后，客机重新使用 VirtIO。另一次测试中，宿主机没有可用的用户定时器，两项客机服务都延迟 16 秒启动。`start --no-wait` 在一秒内返回，后台任务在约第 31 秒完成校时核验。在两次重试之间关闭同步，恢复标记一直保留到重新开启校时。

唤醒场景采用隔离测试记录模拟宿主机休眠八小时。此次没有让实体笔记本合盖休眠。

## 构建与依据 {#evidence}

候选代码通过了 `make check`、`make mac-native-test` 和 `make catalog-check`。在隔离的 Ubuntu 24.04 arm64 容器里，所有 45 个含测试的包都通过了 `go test -race ./...`，`go vet ./...` 也通过了。

19 份试打包制品的校验值全部匹配。试包版本号 `1.6.1-next` 由 GoReleaser 根据上一个正式版本生成。在 macOS 和 Linux 的 arm64 环境中，我们用本地归档包和校验清单各运行了两次随包提供的 `install.sh`。每次安装后都只保留一份当前版本，CLI 和 hosts helper 与归档中的文件逐字节相同。Apple Silicon 上的原生运行器能正常启动，应用通过了临时签名验证。Intel Mac 包已检查归档内容和二进制架构，未在 Intel 硬件上运行。

以上是正式签名前的试包结果。正式发行包的验证见下文。

[快照事务测试](https://github.com/pgsty/barn/blob/382e86e/internal/snapshot/transaction_test.go) · [QMP 回归测试](https://github.com/pgsty/barn/blob/447e29a/internal/qmp/qmp_test.go) · [校时重试测试](https://github.com/pgsty/barn/blob/382e86e/internal/linuxvm/time_channel_test.go) · [存储统计测试](https://github.com/pgsty/barn/blob/382e86e/internal/linuxvm/usage_test.go)

## 正式发行包 {#final-release}

[1.7.0 发布标签](https://github.com/pgsty/barn/releases/tag/v1.7.0)指向 [`4b2773b`](https://github.com/pgsty/barn/commit/4b2773bc87bbea5b0f7be5ef3505db29e2e14a6e)。[源码 CI](https://github.com/pgsty/barn/actions/runs/49044468250) 在 Linux、Apple Silicon 和 Intel Mac 上通过，同一提交也通过了[打包检查](https://github.com/pgsty/barn/actions/runs/49044468343)。我们在本地构建正式发行包，用 Developer ID 签署 Apple Silicon 组件，并验证了 Apple 公证票据。同一架构的 Linux tar、DEB 和 RPM 包中，CLI 与 hosts helper 的内容分别逐字节一致。

在 Apple Silicon 实体机上，随包提供的 App 用 macOS 27.2.1 客机通过了全部 15 项自动检查，覆盖双机并发、磁盘与网络隔离、可写共享目录、关机、改配、重建和删除。另一次从 1.6.0 升级的测试中，实例 ID、机器 ID、客户端公钥、已固定的 SSH 主机密钥和客机内写入的文件均保持不变。我们目视确认 Finder 桌面已经显示，关窗后虚拟机进程 ID 不变，SSH 仍可用。桌面验收时关闭了剪贴板共享。

两个公网源提供[相同的签名镜像目录](../image-refresh-20261213/#acceptance)。发行包校验清单有独立的 ML-DSA-87 签名。公开前，我们从 GitHub 草稿回读全部文件，验证了清单签名和文件摘要。

发布后，我们匿名下载了全部 21 个文件，逐一核对名称、大小和 SHA-256，与本地发行包一致。校验清单再次通过验签。在 Apple Silicon 上，公开的 `install.sh` 未指定版本就选中了 1.7.0。安装后的 CLI 在两个官方源上分别用全新的数据目录激活了签名目录。在独立的 Homebrew 目录中，我们从 1.6.0 升级并通过了 `brew test pgsty/infra/barn`。[Tap 中的配方](https://github.com/pgsty/homebrew-infra/commit/cc693348eac3513f58ee54c86dd4060b9a786961)与发布的 `barn.rb` 一致，安装的二进制和 App 与公证载荷逐字节一致。

在隔离的 Linux 容器里，我们解包了 amd64 和 arm64 的公开 DEB、RPM 与 tar 包，检查 CLI 版本号、提交、命令帮助和 `barn time auto status`，并用 `--help` 运行了 hosts helper。这些检查覆盖包内的可执行文件，未在容器内安装系统依赖。
