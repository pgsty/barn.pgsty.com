---
title: 自建仓库与官方签名
description: 从本地 qcow2 建库，以及核验 Barn 官方发布文件。
weight: 32
lastmod: 2026-12-13
icon: fa-solid fa-key
---

你可以自建镜像仓库分发镜像。访问官方源时，Barn 1.7.0 使用内置公钥核验独立的 ML-DSA-87 签名。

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

`barn update --repo ./repo` 只刷新给定目录。显式选择的本地目录和自建 HTTPS 仓库可以免签，纯 HTTP 仓库须提供有效的 ML-DSA-87 签名。Barn 按 schema 3 目录中的 SHA-256 和字节数逐一核验镜像。

## 官方镜像和软件包 {#bootstrap}

在官方源上运行 `barn up` 或 `barn update` 时，Barn 使用 `catalog.json.sig` 核验 `catalog.json` 的原始字节。目录签名使用 `barn/catalog/v1` 上下文，不能拿发行包校验清单的签名替代。

两个官方源于 2026 年 12 月 13 日停用 1.4 的 Minisign 密钥，继续使用 1.5 引入的 ML-DSA-87 公钥。使用 Barn 1.4 或更早版本时，请先升级 CLI，再运行 `barn update`。镜像站须同步复制 `catalog.json` 和 `catalog.json.sig`，清除残留的 `catalog.json.minisig`。升级后运行 `barn update --repo <mirror>` 刷新镜像站缓存。

首次通过安装脚本安装仍信任 HTTPS。需要独立核验发布者时，从可信渠道取得官方公钥，用 OpenSSL 3.5 或更高版本核验原始发布清单，再按清单核对安装器和本平台的归档。继续使用原有安装渠道升级。

```bash
openssl pkeyutl -verify -rawin -pubin -inkey /trusted/official-key.pem \
  -pkeyopt context-string:barn/release/v1 -in checksums.txt -sigfile checksums.txt.sig
shasum -a 256 -c checksums.txt --ignore-missing
```

## 维护者生成和保存正式密钥 {#maintainer-key}

Barn 的官方目录和 CLI 发布清单共用一把 ML-DSA-87 签名密钥。以下 Bash 命令从 Barn 源码根目录运行，使用支持 ML-DSA 的 OpenSSL 3.5 或更高版本。

### 首次生成与公钥指纹 {#generate}

2026 年 12 月 3 日已完成首次生成。换机器时直接恢复同一把密钥。下面记录首次签发时的命令，遇到已有私钥会停止。[备份与恢复](#backup)

私钥是无口令的 PKCS#8 PEM，能读取文件的人就能代表 Barn 签名。把它放在启用磁盘加密的维护者机器上，目录权限为 `0700`，文件权限为 `0600`。源码和构建机只需要导出的公钥。

```bash
(
  set -eu
  umask 077
  keydir="$HOME/.config/barn/signing"
  install -d -m 0700 "$keydir"
  set -C
  openssl genpkey -algorithm ML-DSA-87 > "$keydir/official.pem"
  openssl pkey -in "$keydir/official.pem" -check -noout
  openssl pkey -in "$keydir/official.pem" -pubout -out internal/image/official-key.pem
  chmod 0644 internal/image/official-key.pem
)
```

可从可信发布提交取得公钥。以下命令对公钥的 DER 编码（SubjectPublicKeyInfo）计算 SHA-256。2026 年 12 月 3 日启用的正式公钥指纹是 `5b108c30d99f93a28184fef362367dc63d4f7c1c2e56c2e0d89c7e3e1f17a262`。新版 Barn 会在目录状态中显示短编号 `583F7D5BAA0D16C5`。[v1.5.0 源码中的公钥](https://github.com/pgsty/barn/blob/v1.5.0/internal/image/official-key.pem)

```bash
openssl pkey -pubin -in internal/image/official-key.pem -outform DER | openssl dgst -sha256
```

### 备份与恢复 {#backup}

把第二份私钥保存到独立的加密移动盘。先解锁并挂载该盘，把示例中的 `/Volumes/BarnBackup` 换成实际挂载点。两次 `cmp` 成功时没有输出，表示备份字节与原件相同，且能导出客户端使用的公钥。核验后弹出移动盘，离线保管。

```bash
(
  set -euo pipefail
  umask 077
  volume=/Volumes/BarnBackup
  key="$HOME/.config/barn/signing/official.pem"
  test -d "$volume"
  install -d -m 0700 "$volume/barn-signing"
  backup="$volume/barn-signing/official.pem"
  set -C
  cat "$key" > "$backup"
  cmp "$key" "$backup"
  openssl pkey -in "$backup" -pubout | cmp - internal/image/official-key.pem
)
```

换签名机器时，先从可信发布提交取得 `internal/image/official-key.pem`，再从移动盘恢复。命令会先核对公钥，并保留目标位置已有的私钥。私钥丢失时从备份恢复同一把。若私钥泄露或所有副本都丢失，换钥还需要分发内置新公钥的客户端。

```bash
(
  set -euo pipefail
  umask 077
  backup=/Volumes/BarnBackup/barn-signing/official.pem
  keydir="$HOME/.config/barn/signing"
  openssl pkey -in "$backup" -pubout | cmp - internal/image/official-key.pem
  install -d -m 0700 "$keydir"
  set -C
  cat "$backup" > "$keydir/official.pem"
  cmp "$backup" "$keydir/official.pem"
)
```

## 维护者签名与发布 {#maintainer-sign}

从 Barn 源码根目录指定镜像仓库和密钥目录。先复算镜像摘要并确认 `catalog.json` 与仓库一致。

```bash
repo=../repo/barn
keydir="$HOME/.config/barn/signing"
barn repo verify "$repo"
```

仓库内容有变动时，先增加 revision，运行 `barn repo build "$repo"`，再重新校验。对准备发布的目录原始字节签名。同一 revision 不得签发不同内容。

```bash
./packaging/official-sign.sh sign "$repo/catalog.json" "$keydir/official.pem"
./packaging/official-sign.sh verify "$repo/catalog.json"
```

先上传新增镜像并在两个源分别核验大小与 SHA-256，再发布配套的 `catalog.json.sig` 和 `catalog.json`。两个源分别验签、激活后，将目录原始字节同步到 CLI，更新版本、日期和 `packaging/image-repository/repo.yaml`。执行 `make catalog-check` 验证签名、激活状态、目录字节与稳定制品大小。完整复核镜像摘要可运行 `go run ./tools/catalogcheck -verify-bytes`。

正式 CLI 草稿准备好后，运行 `./packaging/sign-release.sh /absolute/draft "$HOME/.config/barn/signing/official.pem" /absolute/signed`。把生成的 `release.json`、`checksums.txt` 和 `checksums.txt.sig` 一起放入同一份草稿，然后用 `make release-publish RELEASE_TAG="$tag"` 验签并公开。[正式发布流程](../../about/engineering/#release-outputs-and-gates)
