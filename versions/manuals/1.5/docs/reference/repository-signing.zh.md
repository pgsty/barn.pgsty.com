---
title: 自建仓库与官方签名
description: 从本地 qcow2 建库，以及核验 Barn 官方发布文件。
weight: 32
lastmod: 2026-12-03
icon: fa-solid fa-key
---

自建实验仓库可以直接分发镜像和目录。Barn 1.5.0 支持按文件名建库和 ML-DSA-87 验签。1.4.0 建库使用 `repo.yaml`，官方目录签名使用 Minisign。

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

`barn update --repo ./repo` 只刷新给定目录。显式选择的本地目录和自建 HTTPS 仓库可以免签，纯 HTTP 仓库须提供有效的 ML-DSA-87 签名。1.4 和 1.5 客户端都按 schema 3 目录中的 SHA-256 和字节数检查镜像。

## 官方镜像和软件包 {#bootstrap}

日常使用官方源时照常运行 `barn up` 或 `barn update`。新版自动用内置公钥核验 `catalog.json.sig`。维护者给同一份目录另发 `catalog.json.minisig`，供 1.4.0 继续更新。

内网镜像同步官方目录时，一并复制这两个签名文件。原来用 Barn 1.4.0 缓存过该镜像站目录的用户，升级后运行一次 `barn update --repo <镜像地址>`。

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

已有的 `catalog.json.minisig` 验过即可复用。发布内容有变化时，先增加 revision 并运行 `barn repo build "$repo"`，再用原 1.4.0 密钥执行 `make catalog-sign CATALOG_KEY="$keydir/barn-catalog-active-20261126.key" CATALOG_FILE="$repo/catalog.json"`。该工具从 `CATALOGSIGN_PASSWORD` 读取旧密钥的口令。随后对同一份目录签出新版签名。

```bash
make catalog-verify CATALOG_PUBLIC_KEY="$keydir/barn-catalog-active-20261126.pub" CATALOG_FILE="$repo/catalog.json"
./packaging/official-sign.sh sign "$repo/catalog.json" "$keydir/official.pem"
./packaging/official-sign.sh verify "$repo/catalog.json"
```

先把新镜像上传到两个源，按目录中的大小和 SHA-256 核对，再把同一组 `catalog.json.sig`、`catalog.json.minisig`、`catalog.json` 放到各站的仓库根目录。同步内置目录、revision、时间和 `packaging/image-repository/repo.yaml` 后运行 `make catalog-check`。它在两个站分别验过新旧签名，比较内置和远程目录的原始字节，并检查所有 stable 镜像的长度。需要完整复算两站所有 stable 镜像的 SHA-256 时，运行 `go run ./tools/catalogcheck -verify-bytes`。

正式 CLI 草稿准备好后，运行 `./packaging/sign-release.sh /absolute/draft "$HOME/.config/barn/signing/official.pem" /absolute/signed`。把生成的 `release.json`、`checksums.txt` 和 `checksums.txt.sig` 一起放入同一份草稿，然后用 `make release-publish RELEASE_TAG="$tag"` 验签并公开。[正式发布流程](../../about/engineering/#release-outputs-and-gates)
