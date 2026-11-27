---
title: 项目
linkTitle: 项目
description: Barn 的适用平台、设计思路、贡献方式与发布工程。
weight: 30
icon: fa-solid fa-circle-info
no_list: true
cascade:
  type: docs
---

Barn（**Bootstrap And Run Nodes**）是面向本地数据库实验、Linux 开发与 macOS 测试的 Apache-2.0 开源虚拟机管理工具。当前稳定版为 **1.4.0**，提供 macOS 与 Linux 的 arm64、amd64 二进制发行包，详见[下载与安装](../start/installation/#release-downloads)。

- [平台与限制](status/) — Barn 1.4.0 的宿主环境要求、客机兼容矩阵与存储规则
- [设计说明](design/) — 单清单 Linux 实验环境与独立 `barn mac` 虚拟机的架构设计
- [安全与信任](security/) — 宿主特权边界、SSH 凭据、共享目录与镜像验签机制
- [参与贡献](engineering/) — 源码目录结构、本地构建与测试门禁、打包快照及镜像目录维护
- [Mac 发布](mac-release/) — 原生载荷配对、Developer ID 签名、公证与安装验收
- [Barn 1.4.0 发布](/zh/blog/release/1.4.0/) — 更新已缓存的 Linux 镜像，在两种架构上使用 Debian 13.8，并升级镜像目录签名密钥。
- [Debian 13.8 与目录 2026112601](/zh/blog/design/image-refresh-20261126/) — amd64 与 arm64 的真机验收和签名摘要
- [目录 2026112101 镜像更新](/zh/blog/design/image-refresh-20261121/) — Debian、Rocky 与 Ubuntu 镜像刷新、Rocky 10 内核模块与双源验收
- [验证历史](history/) — 历次版本发布、真机虚拟化测试与镜像校验的归档记录
{.cards}

版本更新记录请查阅[发布说明](/zh/blog/release/)，架构取舍请阅读[设计文章](/zh/blog/design/)。欢迎在 [GitHub](https://github.com/pgsty/barn) 提交 Issue 与 Pull Request；安全漏洞请按[安全政策](https://github.com/pgsty/barn/blob/main/SECURITY.md)私密上报。
