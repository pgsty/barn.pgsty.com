---
title: 参与贡献
description: Barn 的源码分布、改动必须通过的检查、如何修改本站文档，以及发布与镜像目录的维护流程。
weight: 30
lastmod: 2026-11-27
icon: fa-solid fa-screwdriver-wrench
---

要修改 Barn，从这里开始：找到源码，跑通 PR 必须通过的检查，修改本站文档。最后两节面向负责发布版本和更新镜像目录的维护者。Barn 采用 Apache-2.0 许可证；较大的改动请先开 Issue 对齐方案。

## 选择仓库 {#choose-a-repository}

| 修改内容 | 所在仓库 |
|---|---|
| 命令行行为、虚拟机生命周期、macOS 原生组件（`Barn.app`）、安装脚本与软件包 | [`pgsty/barn`](https://github.com/pgsty/barn) |
| 文档站、上手指南、命令参考与双语内容 | [`pgsty/barn.pgsty.com`](https://github.com/pgsty/barn.pgsty.com) |
| 官方 Linux 镜像定义与离线归一化规则 | [`pgsty/barn`](https://github.com/pgsty/barn) 中的 `packaging/image-repository/` 与 `packaging/image-pipeline/` |
{.wide .expand}

有用的缺陷报告应包含 `barn version` 输出、宿主操作系统与架构、执行的完整命令，以及删去私钥和密码后的报错输出。安全问题请[私下报告](../security/#report-a-vulnerability)。代码风格、错误信息规范与提交约定见 [`CONTRIBUTING.md`](https://github.com/pgsty/barn/blob/main/CONTRIBUTING.md)。

## 保持产品模型 {#product-model}

Barn 刻意保持精简的产品模型，改动应当维持以下约束：

- **每个 `BARN_HOME` 只有一套 Linux 部署**：没有项目、租约或工作区的概念（[范围](../../reference/configuration/#discovery)、[设计理由](../design/)）。
- **只有一种清单格式**：兼容 Pigsty 的 Ansible 主机清单；出现未知的 `vm_*` 键即报错。
- **缺失不等于销毁**：从清单中删掉主机不会删除对应虚拟机，销毁必须由显式命令完成。
- **只有一条特权路径**：需要 root 的工作只经由 `barn-hosts-helper` 或经过审阅的网络计划完成。
- **`barn mac` 保持独立**：它从不读取 Linux 主机清单，完全以调用者身份运行。

## 定位源码实现 {#find-the-implementation}

| 子系统 | 源码路径 |
|---|---|
| 命令定义、参数、JSON/YAML 输出与错误渲染 | `cmd/barn/`、`internal/failure/` |
| 主机清单解析、默认值与解析后的节点规格 | `internal/config/`、`internal/spec/` |
| Linux 生命周期：收敛、事务日志、磁盘与 SSH 就绪检查 | `internal/linuxvm/`（v1.3.0 及更早为 `internal/private/`）、`internal/vm/`、`internal/cloudinit/`、`internal/state/` |
| 宿主平台与 QEMU 启动参数 | `internal/platform/`、`internal/qemu/` |
| 宿主准备、网络、进程身份与 `/etc/hosts` | `internal/setup/`、`internal/network/`、`internal/process/`、`internal/hostconfig/`、`cmd/barn-hosts-helper/` |
| 部署 SSH 密钥与 `~/.ssh/config` 集成 | `internal/sshkeys/`、`internal/sshconfig/` |
| 客机时钟检查与定时校时 | `internal/timesync/`、`internal/timejob/` |
| 镜像目录验签、`qcow2` 校验与目录工具 | `internal/image/`、`tools/catalogcheck/`、`tools/catalogexport/`、`tools/catalogsign/` |
| 原生 macOS 虚拟机与桌面应用 | `internal/macvm/`、`native/mac-runner/` |
| 打包、镜像流水线、CI 工作流与集成测试 | `packaging/`、`.github/workflows/`、`tests/` |
{.wide .expand}

阅读实现时请同时看同目录的测试：哪些故障 Barn 会自动恢复、哪些必须安全中止，都由测试界定。

## 构建与测试 {#build-and-test}

安装 Go 1.27.4，以及 `packaging/toolchain.env` 中锁定版本的静态检查工具；CI 会核对这些确切版本：

```bash
go install honnef.co/go/tools/cmd/staticcheck@v0.8.2
go install golang.org/x/tools/cmd/deadcode@v0.53.0
go install github.com/golangci/golangci-lint/v2/cmd/golangci-lint@v2.15.0
go install golang.org/x/vuln/cmd/govulncheck@v1.10.0
```

把 `GOBIN`（或 `$(go env GOPATH)/bin`）加入 `PATH`。`make check` 还需要 Python 3、`jq`，以及供竞态检测使用的 C 编译器。

| 目标 | 作用 | 何时运行 |
|---|---|---|
| `make build` | 为当前宿主构建 `bin/barn` 及配套的 `bin/barn-hosts-helper` | 日常迭代（[详情](../../start/source-build/#build-the-cli)） |
| `make test` | `go test ./...` | 日常迭代 |
| `make race` | `go test -race ./...` | 涉及并发的改动 |
| `make check` | CI 执行的全部检查（见下文） | 每次提交 PR 前；必须通过 |
| `make mac-native-test` | 原生 runner 的 C 与 Swift 测试；需要 Apple Silicon、macOS 27+ 与 Xcode 27+ | 原生 Mac 改动 |
| `make release-snapshot` | 构建并校验完整的快照发行包，不上传任何内容 | 改动 `tools/`、`packaging/`、`.goreleaser.yaml` 或 `Makefile` 时 |
{.wide .expand}

`make check` 依次执行模块校验（`go mod verify`、`go mod tidy -diff`）、Shell 语法检查、维护归属检查、单元与竞态测试、`go vet`、Staticcheck、四平台 `deadcode` 交集检查、经由 `golangci-lint` 的 errcheck、`govulncheck`、`darwin/arm64`、`darwin/amd64`、`linux/amd64` 与 `linux/arm64` 四平台交叉编译、镜像流水线与安装器测试（含 `tests/mac-release-test.py`），以及依赖许可证检查。`tools/` 或 `packaging/` 下新增的文件如果没有被任何 Make 目标、工作流或 `CONTRIBUTING.md` 引用，维护归属检查就会失败。

涉及虚拟化、网络或磁盘行为的改动，还需要在目标宿主上实际运行（Linux KVM、macOS HVF，或 `barn mac` 使用的 Virtualization.framework），并在 PR 中注明宿主环境。

打包改动还会触发 `packaging` 工作流。要在本地复现，先按 `packaging/toolchain.env` 安装对应版本的 GoReleaser、nFPM 与 Syft，然后运行：

```bash
make release-snapshot SNAPSHOT_DIST=.goreleaser-review
```

`release-snapshot` 先执行 `make release-check`（核对工具链版本并运行 `goreleaser check`），再构建并校验归档、`.deb`/`.rpm` 软件包、SBOM 与校验和。`SNAPSHOT_DIST`（默认 `.goreleaser-snapshot`）必须是仓库根目录下一个尚不存在的直接子目录。要包含原生 Mac 载荷，见 [Mac 发布](../mac-release/#snapshot-payload)。

## 编写与校验文档 {#edit-the-documentation}

本站基于 Hugo 与 OINK 主题，仓库为 [`pgsty/barn.pgsty.com`](https://github.com/pgsty/barn.pgsty.com)；源码仓库不再保留 `docs/` 目录。

| 内容 | 位置 |
|---|---|
| 任务指南 | `content/docs/start/` |
| 命令与配置参考 | `content/docs/reference/` |
| 项目说明（本栏目） | `content/docs/about/` |
| 设计决策与研究结论，注明日期和实现状态 | `content/blog/design/` |
| 发布说明 | `content/blog/release/` |
{.wide .expand}

每篇文档都由英文 `page.md` 与中文 `page.zh.md` 成对组成，两者的前置元数据路由字段相同，每个标题的显式 `{#id}` 也相同，OINK 的双语对照视图（Duo View）靠它对齐两种语言。写作规范见 [`STYLE_GUIDE.md`](https://github.com/pgsty/barn.pgsty.com/blob/main/STYLE_GUIDE.md)。CLI 示例请对照 `barn <command> --help` 核验，主机清单示例请在临时 `BARN_HOME` 下用 `barn validate` 与 `barn plan` 跑通。

提交前校验站点：

```bash
make check
```

它会校验 Go 模块依赖，在清除本地主题替换并关闭 Go workspace 的环境下用锁定的 OINK 模块构建生产站点，再运行 `bin/check_internal_links.py public` 检查所有内部链接、锚点与资源。需要联调相邻的 `../oink` 检出时，使用 `make dev`、`make build-local` 或 `make check-local`。

## 发布产物与门禁 {#release-outputs-and-gates}

每次发布包含：

- `darwin` 与 `linux` 在 `amd64`、`arm64` 上的 `.tar.gz` 归档，每个都含 `bin/barn`、`bin/barn-hosts-helper` 与 `licenses/`。从 0.9.2 起，Darwin arm64 归档还包含 `bin/Barn.app`，其中 CLI、helper 与 App 均经过 Developer ID 签名和 Apple 公证。
- Linux `.deb` 与 `.rpm` 软件包，安装 `/usr/bin/barn` 与 `/opt/barn/libexec/barn-hosts-helper`。
- `checksums.txt`、`release.json`、SPDX 物料清单、Homebrew Formula 与安装脚本。

自 1.0.0 起的稳定版会成为 GitHub 上的 latest 版本。低于 1.0.0 或带预发布后缀的版本标记为 GitHub pre-release，安装脚本需要显式指定 `BARN_VERSION` 才会安装它们。

按以下顺序发布：

1. 把 `CHANGELOG.md` 中 `Unreleased` 下的条目移到带日期的版本小节，更新 README 中的安装链接，并在 `.github/releases/<version>.md` 添加不含一级标题的英文发布说明。
2. 运行 `make catalog-check` 通过目录门禁；目录有变化时先同步内置目录（见[下文](#maintain-the-image-catalog)）。
3. 确认源码 CI 在发布提交上通过，打包快照在最新的打包改动上通过。
4. 从标签构建发布资产：推送 `v<version>` 触发标签工作流（需要配齐全部 6 项 [Apple 签名密钥](../mac-release/#ci-signing)），或走[本地发布流程](../mac-release/#local-release)。两条路径都会先校验归档、软件包、SBOM、校验和与 CLI/helper 配对，再创建发布草稿。
5. 完成 Linux 虚拟机真机验收；分发 `Barn.app` 时同时完成 [Mac 验收](../mac-release/#acceptance)。
6. 检查并公开发布草稿，更新 Homebrew Tap（`pgsty/infra/barn`），再发布对应的双语文档。
7. 用已发布的字节验证匿名下载、安装脚本与 Homebrew 升级。
{.steps}

## 维护镜像目录 {#maintain-the-image-catalog}

`barn` 内置的镜像目录与镜像源上发布的目录在每个修订号上都必须逐字节一致；同一修订号出现两份不同目录时，Barn 会将其视为签名歧义（signed equivocation）并拒绝。不要以不同的字节重新发布同一修订号。

使用[镜像流水线](../../reference/image-pipeline/)构建并归一化候选 `qcow2` 镜像（`packaging/image-pipeline/build-official.py --list` 列出十个镜像的矩阵）。流水线产出未签名的候选仓库，供 `barn repo build` 与 `barn repo verify` 使用；它不会修改 `repo.yaml`，也不会签名或发布，晋升始终是单独的一步。每个有改动的架构都通过原生启动与 SSH 检查后，镜像才能晋升。

使用离线保存的 Minisign 密钥签名和验签：

```bash
make catalog-export CATALOG_OUTPUT=./out/catalog.json
make catalog-keygen CATALOG_KEY_DIR=/absolute/private CATALOG_KEY_NAME=barn-catalog-next
make catalog-sign CATALOG_KEY=/absolute/private/barn-catalog-next.key CATALOG_FILE=/absolute/catalog.json
make catalog-verify CATALOG_PUBLIC_KEY=/absolute/private/barn-catalog-next.pub CATALOG_FILE=/absolute/catalog.json
```

`catalog-export` 把当前源码内置的目录写入一个尚不存在的路径。`tools/catalogsign` 只从 `CATALOGSIGN_PASSWORD` 读取密钥口令（允许为空）。两把生产 Minisign 私钥都必须放在 Git、CI 与已发布的镜像仓库之外。

已发布的目录发生变化后，在下一次发布前同步源码：

1. 先验证新的签名目录，再复制到 `internal/image/default-catalog.json`。
2. 更新 `internal/image/catalog.go` 中的 `EmbeddedManifestVersion` 与 `internal/image/manifest.go` 中的内置目录日期；仓库源有变化时同步更新 `packaging/image-repository/repo.yaml`。
3. 运行镜像目录测试（`go test ./internal/image/...`），并用全新的临时 `BARN_HOME` 执行 `barn update`，确认远程目录能够验签并激活。
4. 运行在线门禁：

   ```bash
   make catalog-check
   go run ./tools/catalogcheck -verify-bytes
   ```

   `make catalog-check` 在全新的临时数据目录中激活每个官方镜像源的签名目录，要求它与内置目录逐字节一致，并检查每个 stable 产物的可达性与大小。`-verify-bytes` 还会下载并计算每个 stable 镜像的摘要（数 GB，不保留文件）。正式原生构建和两条发布路径都会自动运行 `catalog-check`；不要绕过它发布引用已下线镜像的版本。
{.steps}

客户端验签规则与仓库格式见 [Linux 镜像](../../reference/images/)。
