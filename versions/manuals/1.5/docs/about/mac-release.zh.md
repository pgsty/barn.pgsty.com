---
title: 发布 Mac 原生组件
linkTitle: Mac 发布
description: 维护者手册：构建、签名、公证并验证 Barn 的原生 macOS 发布载荷。
weight: 35
lastmod: 2026-12-03
icon: fa-brands fa-apple
---

只有负责发布 Barn 版本的维护者需要阅读本页：它构建、签名、公证并验证 `barn_VERSION_darwin_arm64.tar.gz` 中的原生 macOS 载荷，即 CLI、`barn-hosts-helper` 与 macOS 宿主上的原生应用包 `Barn.app`。只想自己构建 `Barn.app` 使用，请看[从源码构建](../../start/source-build/#mac-component)；完整的发布顺序见[发布门禁](../engineering/#release-outputs-and-gates)。

## 载荷与签名顺序 {#release-identity}

`packaging/mac-release.py build` 生成的载荷包含 `MACOS.md`、`MACOS.json`、`bin/barn`、`bin/barn-hosts-helper` 与 `bin/Barn.app`。`MACOS.json` 记录版本号、源码提交、文件权限、摘要和签名状态，其中版本号与提交必须和载荷所合入的 GoReleaser 归档一致。

App 的 Bundle ID 为 `com.pgsty.barn`，可执行文件为 `barn-mac-runner`。CLI 会检查 runner 带版本号的协议，并且仍能识别 `v0.9.0` 的应用包 `Barn Mac.app`（`io.pgsty.barn.mac-runner`）。替换 App 不影响 `$BARN_HOME/mac` 下的虚拟机状态。

CLI 内嵌了 helper 的 SHA-256，因此载荷构建器按以下顺序签名，归档检查器会拒绝任何其他结果：

1. 构建并签名 `barn-hosts-helper`。
2. 构建 `barn` 时嵌入已签名 helper 的 SHA-256，再签名 CLI。
3. 为 `Barn.app` 签名，启用 hardened runtime 与安全时间戳。
4. 把 CLI、helper 与 App 一起提交 Apple 公证；通过后为 App 装订票据（staple），验证票据并检查 Gatekeeper。
5. 导出载荷，重新解包，再次核验签名和已装订的票据。
6. 组装发行包时，用这批已签名的字节替换 Darwin arm64 归档中的 CLI 与 helper，并重新生成该归档的 SPDX 文档和校验和。
{.steps}

构建 CLI 之后再次签名 helper 会改变它的摘要，导致配对失效。

## 在本地构建正式版本 {#local-release}

标签工作流没有配置签名密钥时，或需要在维护者的 Mac 上产出发布资产时，使用这条路径。

1. **准备 Mac。** 需要运行 macOS 27+ 的 Apple Silicon 与 Xcode 27+、`packaging/toolchain.env` 锁定的工具链，并确保 `goreleaser`、`syft`、`rpm`、`ruby`、`bsdtar`、`jq` 与 `python3` 位于 `PATH` 中。用 `security find-identity -v -p codesigning` 找到 Developer ID Application 身份，用 `xcrun notarytool store-credentials` 保存公证配置。证书私钥和密码保存在仓库之外。
2. **检出发布标签。** `release-local` 要求 `HEAD` 正好位于 `v<version>` 标签，工作树与暂存区干净、没有未跟踪文件，并且存在 `origin` 远程。
3. **目录有变化时先同步。** 正式载荷构建与 `release-local` 都会先运行 `make catalog-check`，不一致即停止；同步方法见[维护镜像目录](../engineering/#maintain-the-image-catalog)。
4. **构建签名载荷并组装发行包**，输出到源码树之外的新目录：

   ```bash
   export BARN_CODESIGN_IDENTITY='Developer ID Application: your organization (TEAMID)'
   export BARN_NOTARY_PROFILE=barn-release
   export BARN_MAC_REQUIRE_NOTARIZATION=1
   VERSION="${RELEASE_VERSION:?Set RELEASE_VERSION to the checked-out release tag version}"
   COMMIT="$(git rev-parse HEAD)"
   export SOURCE_DATE_EPOCH="$(git show -s --format=%ct HEAD)"
   export BARN_BUILD_DATE="$(date -u -r "$SOURCE_DATE_EPOCH" +%Y-%m-%dT%H:%M:%SZ)"
   RELEASE_DIR="$(mktemp -d "${TMPDIR:-/tmp}/barn-release.XXXXXX")"

   python3 packaging/mac-release.py build \
     "$VERSION" "$COMMIT" "$SOURCE_DATE_EPOCH" "$RELEASE_DIR/native.tar.gz"
   BARN_MAC_PAYLOAD="$RELEASE_DIR/native.tar.gz" \
     make release-local VERSION="$VERSION" OUTPUT="$RELEASE_DIR/assets"
   ```

   | 变量 | 作用 |
   |---|---|
   | `BARN_CODESIGN_IDENTITY` | 为 helper、CLI 与 App 签名的 Developer ID 身份；未设置时使用 ad-hoc 签名 |
   | `BARN_NOTARY_PROFILE` | 已保存的 `notarytool` 配置；载荷会提交 Apple 公证 |
   | `BARN_MAC_REQUIRE_NOTARIZATION=1` | 构建结果未经 Developer ID 签名和公证时直接失败；`mac-release.py build` 还会先运行目录门禁 |
   {.wide .expand}

5. **检查输出。** `release-local` 只接受由同一提交构建、经过 Developer ID 签名和公证的载荷，因此快照载荷或 `uncommitted` 载荷会在这一步失败。它会核验归档、软件包、SBOM、校验和与 CLI/helper 配对，并把资产写入 `$RELEASE_DIR/assets`。接着进行[验收](#acceptance)。
{.steps}

### 用快照测试打包 {#snapshot-payload}

在已有正式版本标签的检出目录中，使用 CI 的版本计算函数为快照生成下一个补丁版本号（例如 `v1.4.0` 对应 `1.4.1-next`）。打包检查会核对原生载荷的版本与提交。工作树有改动时，`make release-snapshot` 要求提交标记为 `uncommitted`。

```bash
set -e
source packaging/semver.sh
snapshot_tag=$(git describe --tags --abbrev=0 --match 'v[0-9]*')
snapshot_version=$(barn_next_snapshot_version "${snapshot_tag#v}")
snapshot_commit=$(git rev-parse HEAD)
if [ -n "$(git status --porcelain --untracked-files=normal)" ]; then
  snapshot_commit=uncommitted
fi
snapshot_epoch=$(git show -s --format=%ct HEAD)
snapshot_dir=$(mktemp -d "${TMPDIR:-/tmp}/barn-snapshot.XXXXXX")

python3 packaging/mac-release.py build \
  "$snapshot_version" "$snapshot_commit" "$snapshot_epoch" "$snapshot_dir/native.tar.gz"
BARN_MAC_PAYLOAD="$snapshot_dir/native.tar.gz" SOURCE_DATE_EPOCH="$snapshot_epoch" make release-snapshot
```

快照接受 ad-hoc 签名；只有正式发行检查要求载荷经过 Developer ID 签名与公证。

## 配置自动签名 {#ci-signing}

标签工作流使用以下 6 项仓库密钥：

| 密钥 | 内容 |
|---|---|
| `MAC_CERTIFICATE_BASE64` | 包含私钥的 Developer ID Application `.p12` 文件，经 Base64 编码 |
| `MAC_CERTIFICATE_PASSWORD` | `.p12` 的保护密码 |
| `MAC_CODESIGN_IDENTITY` | 导入后的身份名称或证书指纹 |
| `MAC_NOTARY_KEY_BASE64` | App Store Connect API `.p8` 密钥，经 Base64 编码 |
| `MAC_NOTARY_KEY_ID` | API 密钥标识符 |
| `MAC_NOTARY_ISSUER` | API 签发者标识符 |
{.wide .expand}

| 已配置的密钥 | 标签工作流的行为 |
|---|---|
| 无 | 跳过自动创建发布；改用[本地流程](#local-release) |
| 部分 | 立即失败 |
| 全部 6 项 | 构建、签名并公证载荷；任何一步失败都会阻止组装发行包 |
{.wide .expand}

[Mac 工作流](https://github.com/pgsty/barn/blob/main/.github/workflows/mac.yml)把签名材料导入临时的 runner 钥匙串，任务结束时删除；PR 与快照使用 ad-hoc 构建。[发布工作流](https://github.com/pgsty/barn/blob/main/.github/workflows/release.yml)在核验完整载荷之后才创建发布草稿。

## 验证安装并发布 {#acceptance}

1. **跑通门禁**：`make check`、`make mac-native-test`，以及包含原生载荷的完整快照。
2. **测试安装**：在隔离目录中验证首次安装、重复安装与升级。
3. **在受支持的物理 Mac 上用打包后的 App 做真机验收。** 检查启动、SSH、桌面窗口与正常关机；替换 App 后，实例 ID、机器 ID、SSH 密钥和已固定的主机密钥都必须保持不变。验收脚本会自动完成这些检查：

   ```bash
   ARGS=(--barn /absolute/path/to/barn --home /absolute/disposable-home --output /absolute/new-evidence-dir)
   python3 tests/mac-live-acceptance.py "${ARGS[@]}" --plan
   python3 tests/mac-live-acceptance.py "${ARGS[@]}" --allow-test-root --gui
   ```

   | 选项 | 含义 |
   |---|---|
   | `--barn` | 打包后 `barn` 的绝对路径 |
   | `--home` | 专用、可丢弃的 `BARN_HOME`；`mac1` 会被重建并销毁 |
   | `--output` | 新建或空的证据目录，与 `--home` 相互分离 |
   | `--allow-test-root` | 首次运行时必需；把 `--home` 标记为可破坏的测试目录 |
   | `--plan` | 只打印各阶段，不运行 Barn，也不改动任何文件 |
   | `--gui` | 增加桌面与剪贴板检查 |
   | `--allow-download` | 未准备基础镜像时，允许 `up` 从 Apple 下载 macOS（约 26 GB） |
   {.wide .expand}

   运行失败时，脚本会保留虚拟机状态和证据。测试 SSH 集成时，除了 `BARN_HOME`，还要隔离进程的用户主目录，因为受管的 `~/.ssh/config` 条目位于虚拟机状态目录之外。
4. **签名并公开草稿。** 将已验证制品放入标签工作流或本地创建的发布草稿。签名后将 `release.json`、`checksums.txt` 与 `checksums.txt.sig` 一起上传，用 `make release-publish RELEASE_TAG=v<版本号>` 校验草稿制品清单和摘要后公开。[签名步骤](../../reference/repository-signing/#maintainer-sign)
5. **更新 Homebrew。** 组装发行包时会从 `packaging/homebrew/barn.rb.tmpl` 生成 `barn.rb`，它把 `barn` 安装到 `bin`，把 helper 与 App 安装到 `libexec`；其安装与测试逻辑要和 Tap 保持一致。资产公开后，更新全部四个平台的 URL 与校验和。带后缀的版本保留显式 `version` 行，否则 Homebrew 可能从架构后缀误推出 `64`；普通版本省略这一行。
6. **验证公开发布。** 用已发布的字节验证公开归档、安装脚本与 Homebrew 升级，并把签名、公证、虚拟机验收与公开安装的结果分别记入[验证历史](../history/)。
{.steps}
