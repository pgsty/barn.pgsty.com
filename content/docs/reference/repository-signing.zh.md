---
title: 自建仓库与官方签名
description: 从本地 qcow2 建库，以及核验 Barn 官方发布文件。
weight: 32
lastmod: 2026-12-03
icon: fa-solid fa-key
---

自建实验仓库可以直接分发镜像和目录。尚未发布的 `main` 支持按文件名建库和 ML-DSA-87 验签。稳定版 1.4.0 建库使用 `repo.yaml`，官方目录签名使用 Minisign。

## 创建和使用实验仓库 {#user-repository}

把镜像放到 `repo/images/`，例如 `lab-pg-1-arm64.qcow2`。在装有 `qemu-img` 的机器上运行：

```bash
barn repo build ./repo
barn up --repo ./repo -I lab-pg
```

第一条命令生成 `catalog.json`。Barn 从文件名识别镜像、版本和架构，默认使用 UEFI。已有的 `repo.yaml` 继续决定仓库内容。建库和本机使用都免签，可以直接复用原镜像。

要分发仓库，把 `catalog.json` 和 `images/` 放到自建 HTTPS 站点。在使用端选一次地址，再激活该目录。以后仓库有更新时运行同一条 `barn update`。

```bash
export BARN_REPO=https://images.example.org/lab
barn update
barn up -I lab-pg
```

`barn update --repo ./repo` 只刷新给定目录。显式选择的本地目录和自建 HTTPS 仓库可以免签，纯 HTTP 仓库沿用 1.x 的验签要求。两种客户端都按 schema 3 目录中的 SHA-256 和字节数检查镜像。

## 官方镜像和软件包 {#bootstrap}

日常使用官方源时照常运行 `barn up` 或 `barn update`。新版自动用内置公钥核验 `catalog.json.sig`。维护者给同一份目录另发 `catalog.json.minisig`，供 1.4.0 继续更新。

首次通过安装脚本安装仍信任 HTTPS。需要独立核验发布者时，从可信渠道取得官方公钥，用 OpenSSL 3.5 或更高版本核验原始发布清单，再按清单核对安装器和本平台的归档。继续使用原有安装渠道升级。

```bash
openssl pkeyutl -verify -rawin -pubin -inkey /trusted/official-key.pem \
  -pkeyopt context-string:barn/release/v1 -in checksums.txt -sigfile checksums.txt.sig
shasum -a 256 -c checksums.txt --ignore-missing
```

截至 2026 年 12 月 3 日，两个官方镜像站都只提供 Minisign 签名。在维护者配置正式公钥、两站发布与内置目录一致的目录和两份签名之前，`main` 构建使用内置官方目录。正式发布时由 `make catalog-check` 检查。实现与测试见 `internal/image/keys.go`、`internal/image/manifest_baseline_test.go` 和 `tools/catalogcheck/`。
