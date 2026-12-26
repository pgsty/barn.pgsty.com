---
title: Barn 1.8.0 发布核验
linkTitle: 2026-12-26 发布核验
description: Barn 1.8.0 的生命周期安全、官方镜像、打包和文档核验记录。
date: 2026-12-26
weight: 52
categories: [设计]
tags: [发布, 验收, CLI]
icon: fa-solid fa-clipboard-check
---

这是 Barn 1.8.0 的发布核验记录，覆盖源码提交 `637bec0`，并记录源码、镜像、生命周期、打包和文档证据。

## 源码与打包检查 {#source}

Barn 1.8.0 已通过 `make check`、`make mac-native-test`、`make release-snapshot`、锁定工具链审计、Darwin amd64 与 arm64 以及 Linux amd64 与 arm64 交叉构建、镜像流水线测试、安装器测试、许可证检查和 `govulncheck`。应用启动文件预检修复后，`go test ./internal/linuxvm ./cmd/barn` 也已通过。

预检修复会在运行中的 VM 因 `restart`、`reload` 或离线 `resize` 停机前，校验缓存基础镜像和附加数据盘的 qcow2 文件头、backing 路径和虚拟容量。回归测试覆盖空文件、无效文件、截断文件、外部 backing 和容量错误的基础镜像。任一检查失败时，虚拟机仍保持运行。发布准备提交在这项改动之后通过了完整源码检查。

## 官方目录 {#catalog}

`make catalog-check` 已在两个官方源上通过。两个源提供相同的签名目录修订号 `2026122602`，目录 SHA-256 为 `774845b295c26b5dc5e651eebb00cef7d7475a0d3dbdf7f635298075a30b5dad`，密钥 ID 为 `583F7D5BAA0D16C5`。内置目录与远程目录字节一致。默认镜像是 `d13@20261217.2695.1`，17 个 stable 制品的可达性和大小检查全部通过。全新的 `BARN_HOME` 已能激活远程目录并完成 `barn update`。

详细的镜像构建和启动记录见[Debian 与 Ubuntu 双架构镜像验收](../image-refresh-20261226/)。

## 生命周期验收 {#lifecycle}

隔离的 Apple Silicon HVF 实验环境覆盖了 1.7.0 升级、别名原地修改、`BARN_HOME` 迁移、校时策略迁移、Linux arm64 客机和 Linux 打包。别名变更保留了 VM 进程、启动 ID、SSH 端口、磁盘路径、持久数据和快照。迁移后的 home 通过旧路径链接继续可用。新的预检能够在重启停止健康 VM 之前拒绝损坏的缓存基础镜像。

根据仓库策略，本轮没有执行 Intel Mac 真机测试。Darwin amd64 目标已完成交叉构建，并纳入归档和校验和检查。

## 文档与 CI {#documentation}

站点在 `/v1.8/` 发布 Barn 1.8.0 手册，`/v1.7/` 继续作为历史版保留。Hugo workflow 已固定到 `0.171.0`，与 Cloudflare Pages 和本地成功构建保持一致。完整站点检查构建了五个版本、1,890 个 HTML 页面，并通过内链、资源、版本隔离和十个搜索索引检查。

## 发布制品 {#artifacts}

正式发布包含四个平台归档、Linux DEB/RPM 软件包、SBOM、安装脚本、`release.json`、`checksums.txt` 及其 ML-DSA-87 分离签名。Darwin arm64 归档包含经签名和公证的 `Barn.app`。发布 workflow 和本地发布流程会在公开前校验完整制品清单、CLI/helper 配对、软件包内容、校验和与原生载荷。
