---
title: "自建镜像仓库：一条命令建库，免签即用"
linkTitle: "自建镜像仓库"
description: "让用户像使用 yum/apt 仓库一样托管自己的 Barn 镜像：按文件名推断目录、在清单中声明仓库、叠加在官方目录之上，签名可选。"
date: 2026-11-27
lastmod: 2026-12-03
weight: 52
categories: [设计]
tags: [镜像, 镜像仓库, 供应链]
icon: fa-solid fa-warehouse
---

自建镜像仓库是 Barn 的核心用法之一：用户把自己定制的 `qcow2` 放进一个静态目录，团队成员或其他宿主直接引用。本设计把建库收敛为一条命令，把用库收敛为清单里的一个字段，并让用户显式指定的仓库像 yum 的 `gpgcheck=0`、apt 的 `[trusted=yes]` 一样无需签名即可使用。

**状态（2026-11-27）**：已在分支 `claude/user-repo-design-review-1ae7c1` 的提交 `57a46ed` 中实现，通过 `make check` 与下文的端到端验收；尚未合入 `main`，也未发布。[实现前的现状](#current-state)依据 Barn `1.3.0` 与当时的 `main`（`39befbe`）整理，[后续工作](#future-work)列出暂不实现的部分。

**Barn 1.5.0，2026 年 12 月 3 日。** 本版支持按文件名建库、直接读取本地目录，并用 `barn update --repo` 单独刷新所选仓库。自建 HTTPS 仓库可以免签，明文 HTTP 需要官方 ML-DSA-87 签名。清单字段 `vm_repo`、目录叠加和 `repo init` 属于下文记录的实验分支。[1.5 自建仓库指南](/zh/docs/reference/repository-signing/#user-repository)

## 目标 {#goals}

- **建库一条命令**：把 `qcow2` 放进 `images/`，执行 `barn repo build`；不必手写 `repo.yaml`，也不必手动递增 `revision`。
- **用库一处配置**：在 `barn.yml` 中写一次仓库地址，在该目录运行的生命周期命令与 `barn image`、`barn update` 都自动使用它，第一次使用时自动拉取目录。
- **默认免签**：用户显式指定的仓库默认信任，本地目录、HTTPS 与纯 HTTP 都能直接使用；需要防篡改时用 HTTPS。
- **与官方镜像共存**：同一部署里既能用自建的 `lab-pg`，也能用官方的 `d13`。
- **官方链路不变**：两个官方仓库继续强制 Minisign 签名、防回滚与[发布门禁](/zh/blog/design/image-update-evidence/)。

## 实现前的现状 {#current-state}

实现前的版本已经支持自建仓库，本地目录与 HTTPS 仓库也可以不签名，流程见[镜像指南](/zh/docs/start/images/#build-a-static-repository)。用户需要手写包含 `schema`、`revision`、`defaults` 与逐级 `variants` 的 `repo.yaml`，按规范文件名放入镜像，执行 `barn repo build`，再用 `barn update --repo <root>` 激活目录，此后每条命令都要带 `--repo` 或设置 `BARN_REPO`；`barn.yml` 中没有对应字段。

我们用 `39befbe` 构建的 `barn`、临时 `BARN_HOME` 与 64 MiB 的空 `qcow2` 复现了以下行为：

| 场景 | 实现前的行为 | 影响 |
|---|---|---|
| 新增版本但没改 `revision` | `repo build` 报错 `bump revision first` | 每次改动都要手动编辑 `repo.yaml` |
| 换服务器后从 `revision: 1` 重建 | 客户端报错 `below accepted high-water mark 2` | 只能用 `barn image sync <catalog.json> --allow-downgrade` 逐台恢复 |
| 用户用自己的 Minisign 密钥签名 | 退出码 `7`，`unknown key ID` | 签名只认二进制内置的官方公钥，加签名反而无法使用 |
| 纯 HTTP 仓库，不签名 | 被拒绝，报错为 `manifest download failed status/size policy: 404` | 实际缺少的是 `catalog.json.minisig`，报错没有说明 |
| 首次 `--repo` 前没有执行 `barn update` | 显示内置官方目录；`pull mypg` 报 `unknown image`，`pull u24` 去自建仓库找官方文件名，结果找不到文件 | 用户看到的目录与所选仓库不符 |
| 激活自建仓库之后 | 官方镜像全部不可见 | 自建目录整体替换官方目录，同一部署无法混用 |
| 每条命令 | 必须带 `--repo` 或设置 `BARN_REPO` | 漏带一次就会回到官方目录 |
{.wide .expand}

签名与防回滚规则本来是为官方仓库设计的。对于用户自己托管的目录，`revision` 水位线挡不住任何攻击：没有可信签名时，攻击者可以随意伪造更大的 `revision`。这条规则只剩下“换台服务器就无法使用”的副作用。

## 信任由选择来源的人决定 {#trust-model}

Barn 按目录能否用内置官方公钥验签区分两类仓库：

| 仓库 | 目录签名 | `revision` 防回滚 | 镜像来源 |
|---|---|---|---|
| 官方两源，或用户地址上能用官方公钥验签的目录（内网镜像站） | 必须 | 开启 | 作为官方源，与原来相同 |
| 其他用户仓库 | 不要求 | 关闭；同一 `revision` 换了字节、`revision` 变小都照常接受 | 叠加在官方目录之上 |
{.wide .expand}

两类仓库保留同样的完整性校验：下载后核对字节数、SHA-256 与 `qemu-img` 结构，通过后设为只读。这能发现损坏和不完整的下载；没有签名时它防不住篡改，这一点由选择该仓库的用户承担，与 yum/apt 关闭 GPG 校验的语义一致。

“用户显式指定”指通过 `--repo`、`BARN_REPO` 或下文的 `vm_repo` 选中的仓库。官方默认路径没有放宽任何校验；官方主机名 `repo.pigsty.io/barn`、`repo.pigsty.cc/barn` 无论写成 HTTP 还是 HTTPS，都留在签名信任域内。

签名不再是用户仓库的负担：

- **没有签名**：`catalog.json.minisig` 返回 404 或 410，或者本地目录中没有该文件时，按免签目录处理。签名文件存在但内容为空，或下载时出现其他错误，仍然报错。
- **签名来自未知密钥**：目录里只有自建镜像时，`barn update` 打印一条警告后按免签目录使用。目录里有官方镜像名时，它在冒充官方目录，例如密钥轮换后尚未同步的内网镜像站，Barn 直接报告 `unknown key ID`。
- **能用官方公钥验签**：该地址按内网镜像站处理，签名历史继续受防回滚保护；镜像站改为提供免签目录时，Barn 拒绝激活，除非用 `barn image sync --allow-downgrade` 显式接受。

## 建库：`barn repo build` 按文件名推断 {#build}

没有 `repo.yaml` 时，`images/` 目录本身就是唯一的事实来源，类似 `createrepo` 扫描 RPM：

```filetree {title="/srv/barn"}
barn/
├── catalog.json              # barn repo build 生成
└── images/
    ├── lab-pg-1-amd64.qcow2
    ├── lab-pg-1-arm64.qcow2
    └── lab-pg-2-arm64.qcow2
```

```bash
barn repo build /srv/barn
```

`qcow2` 本身不记录镜像名、版本和架构，因此由文件名承载这些信息，其余字段取默认值：

| 字段 | 推断规则 |
|---|---|
| 镜像名、版本、架构 | 按 `<name>-<version>-<arch>.qcow2` 从末尾切分：最后一段是架构（`amd64` 或 `arm64`），倒数第二段是版本（不含 `-`），其余部分是镜像名。例如 `my-pg-17.2-arm64.qcow2` 对应 `my-pg`、`17.2`、`arm64` |
| `stable` 通道 | 指向该镜像的最高版本，按点分整数比较（`17.10` 高于 `17.2`），无法按数值比较时按字符串比较 |
| 引导方式 | `uefi` |
| 支持状态 | `supported`。仓库所有者就是发布者；如果取 `unknown`，每次 `up` 都会打印风险警告 |
| 默认镜像 | 按名称排序的第一个镜像；叠加到官方目录时不生效 |
| `revision` | 内容不变时沿用原值，`catalog.json` 字节保持不变；内容变化时取 `max(原值 + 1, 当前 UTC 时间 YYYYMMDDHHMMSS)` |
| 别名、`source_user`、上游 URL | 不推断，保持为空 |
{.wide .expand}

不符合命名规则的文件不会收录，`build` 与 `scan` 把它们列为 `untracked`，并说明期望的文件名格式。镜像名属于官方目录（例如 `d13-1-arm64.qcow2`）时，`build` 直接拒绝，并建议改名为 `my-d13-1-arm64.qcow2`，因为客户端不会叠加这样的目录。`build` 仍对每个收录的镜像运行 `qemu-img check`，因此建库的宿主需要安装 `qemu-img`。

仓库可以用任意静态服务托管：本机目录、NFS、nginx、对象存储，或者临时执行 `python3 -m http.server`。

### 显式模式保持不变 {#explicit-mode}

存在 `repo.yaml` 时，它就是唯一的事实来源，行为与原来相同：未声明的文件不会收录。官方流水线依赖这一点，候选镜像可以先上传到 `images/`，等验收后再写进目录。唯一的变化是 `revision` 可以省略，省略时按上表自动生成；显式填写的 `revision` 仍要求内容变化时手动递增，官方 `repo.yaml` 继续显式填写。

需要别名、BIOS 引导、额外通道或 `deprecated` 状态时，执行 `barn repo init /srv/barn`。它把当前的推断结果写成 `repo.yaml`，已存在时拒绝覆盖；生成的文件省略 `revision`，开头附有一段说明。从这份 `repo.yaml` 构建出的目录与推断结果逐字节相同。仅支持 BIOS 引导的镜像必须使用显式模式。

## 用库：`vm_repo` 与首次自动激活 {#use}

```yaml {title="barn.yml"}
all:
  vars:
    vm_repo: http://10.0.0.5/barn
    vm_image: d13
  children:
    nodes:
      hosts:
        10.10.10.10: { nodename: meta }
        10.10.10.11: { nodename: node-1, vm_image: lab-pg }
```

- **作用范围**：`vm_repo` 是部署级字段，与 `vm_hosts` 一样只能写在 `all.vars` 中。它接受 HTTP(S) URL 或本地目录，相对路径以清单所在目录为基准。它只决定镜像从哪里来，不属于部署的解析结果；修改它不会让任何节点被判定为需要重建。
- **优先级**：用户仓库按 `--repo` > `BARN_REPO` > `vm_repo` 取第一个，`--mirror` 只选择官方源（全球或中国）。两者可以同时生效：`--mirror` 加 `vm_repo` 表示官方镜像取自中国源，自建镜像取自 `vm_repo`。如果用户仓库就是官方地址，它表示对官方源的选择，此时 `--mirror` 仍优先于来自 `BARN_REPO` 或 `vm_repo` 的官方地址，保留原来 `--repo` > `--mirror` > `BARN_REPO` 的顺序。
- **哪些命令读取**：生命周期命令从所用清单读取 `vm_repo`。`barn update`、`barn image` 系列与补全只读取当前目录中清单的 `all.vars`，不校验主机定义，因此清单里的主机错误不会影响这些命令。
- **首次自动激活**：本地还没有该仓库的目录时，第一条需要镜像目录的命令会拉取并激活一次，相当于自动执行了 `barn update`。此后不会自动刷新：只有 `barn update` 才拉取新目录，日常命令照旧可以离线运行。拉取失败时命令直接报错，与 yum 遇到不可达仓库时一样。`barn validate` 与命令补全从不联网；`validate` 遇到尚未拉取的用户仓库时，只给出“镜像未检查”的警告。

## 叠加在官方目录之上 {#overlay}

自建目录叠加在官方目录之上，合并成一份目录供整条命令使用：

- **来源**：每个叠加的镜像记住提供它的用户仓库，`barn image pull` 与 `up` 从该仓库下载；官方镜像仍从官方源下载，并保留全球源与中国源之间的自动回退。
- **禁止重名**：用户仓库的镜像名与别名不得使用官方名称，否则整个叠加失败并列出冲突项。官方名称包括当前或内置官方目录能解析的名称与别名、清单解析时会改写的内置简称（例如 `centos79`、`ubuntu`），以及缓存保留目录 `manifests`。缓存路径 `images/<alias>/<alias>-<release>-<arch>.qcow2` 不含仓库信息，允许同名就会让两个来源争用同一个缓存文件；禁止重名也保证免签仓库无法改写 `d13` 的含义。想要定制版 Debian 13，可以命名为 `my-d13`。
- **默认镜像**：自建目录的 `defaults` 不生效，`vm_image` 省略时仍使用官方默认镜像。
- **列表与清理**：有用户仓库时，`barn image list` 多出一行 `user:`，显示用户目录的修订号与地址，并增加 `REPO` 列（`official`、`user`、`local`）；JSON 输出中，叠加的条目带 `repository` 字段。`barn image prune` 保护两个目录中的全部镜像。

首版只支持一个用户仓库。内网镜像站与自建镜像能否同时使用，见[后续工作](#future-work)。

## 刷新与离线 {#refresh}

有用户仓库时，`barn update` 先刷新用户仓库，再刷新官方目录，结果分两行显示：

```text
ITEM     STATE   MESSAGE
catalog  failed  manifest signature uses unknown key ID 4686B39A40F9B562: unknown catalog signing key
user     active  updated image catalog from revision 20261127041419 to 20261127041445
```

- **用户仓库**：它的刷新失败时，命令以运行时错误结束。
- **官方源**：官方源不可达或验签失败时，已激活的官方目录仍然可用，命令以 `partial`（退出码 `5`）结束，用户仓库的刷新照常保留。JSON 结果中，官方部分带 `error` 字段，用户部分在 `user` 字段中。
- **`barn image update`**：遇到这种部分刷新时，继续按两份目录更新镜像，最后同样以 `partial` 结束；`--dry-run` 不写入任何本地状态。
- **用户目录首次拉取**：`update` 显示 `fetched image catalog revision N`。

`barn image reset` 只适用于有内置目录可回退的仓库。对免签的用户仓库，它以用法错误拒绝执行，并提示用 `barn update --repo <repo>` 重新拉取当前目录；由于免签仓库不再有防回滚记录，重新拉取总能恢复。

## 安全取舍 {#trade-offs}

- **免签的 HTTP 仓库**：网络路径上的任何人都能同时替换目录和镜像。恶意基础镜像可以读写 `vm_shares` 挂入客机的宿主目录，也可以在实验网络中冒充任意节点。只在本机或可信内网使用免签仓库，跨公网请使用 HTTPS。
- **首次自动激活**：这偏离了“打开镜像目录不访问网络”的原有原则。联网只限于本地没有该仓库目录的那一次，换来“写一次 `vm_repo` 就能用”；官方目录仍然从不隐式刷新。
- **关闭免签仓库的防回滚**：不会降低安全性，因为没有签名时 `revision` 本来就可以伪造。
- **禁止重名**：免签仓库只能新增镜像，不能改写官方镜像的含义；代价是镜像名需要避开官方名称。

## 实现与验证 {#verification}

| 部分 | 实现位置 |
|---|---|
| 仓库选择与免签判断 | `internal/image/repository.go`（`SelectRepositories`、`RepositoryAllowsUnsigned`） |
| 缺签名识别、未知密钥、免签仓库无防回滚、拒绝重置 | `internal/image/manifest_store.go` |
| 叠加、重名规则 | `internal/image/overlay.go`、`internal/image/catalog_session.go` |
| 双目录刷新与 `partial` | `internal/image/service.go`、`internal/image/update.go` |
| 按条目选择下载源 | `internal/image/store.go` |
| 文件名推断、自动 `revision`、`repo init` | `internal/image/repo.go`、`cmd/barn/command_repo.go` |
| `vm_repo` 解析与发现 | `internal/config/inventory.go`、`internal/config/discover.go` |
| 命令接线与输出 | `cmd/barn/main.go`、`cmd/barn/images.go`、`internal/private/manager.go` |
{.wide .expand}

新增的测试覆盖：仓库选择优先级、纯 HTTP 免签、缺签名报错、未知密钥签名被忽略或拒绝、官方签名的用户仓库按镜像站处理、叠加与四类重名、首次拉取只发生一次、官方源不可达时的 `partial`、按条目下载、文件名推断与自动 `revision`、`repo init` 与推断结果逐字节一致，以及 `vm_repo` 的作用域、相对路径与发现。原先依赖“替换”语义的测试改用测试密钥签名的镜像站目录，继续覆盖官方路径。包级 `TestMain` 会清除开发者 shell 中的 `BARN_REPO`，避免测试联网。

2026-11-27 在 macOS arm64 上，用该提交构建的 `barn`、临时 `BARN_HOME` 与 64 MiB 的空 `qcow2` 做了端到端验收：

| 场景 | 结果 |
|---|---|
| 无 `repo.yaml` 执行 `repo build`，再 `verify`、重复 `build` | 推断出 `lab-pg`，`revision` 为生成的时间戳；`verify` 通过；重复构建保持原修订号与字节 |
| `python3 -m http.server` 提供纯 HTTP 免签仓库，`image list --repo` | 首次使用时拉取目录，`lab-pg` 与官方 `u24` 同时列出，`REPO` 列分别为 `user`、`official` |
| `image pull lab-pg` 与 `image info u24` | `lab-pg` 从用户仓库下载并通过校验；`u24` 照常从官方目录解析 |
| `barn.yml` 写入 `vm_repo`，不带 `--repo` 执行 `image list`、`validate`、`plan` | 三者都使用该仓库；`plan` 显示 `u24@20261017.0.1/arm64, lab-pg@1/arm64` |
| 新增版本后 `repo build`，在实验目录执行 `barn update` | 用户行显示 `updated`；线上官方目录当时仍由已轮换的密钥签名，官方行显示 `failed`，命令以 `partial` 结束 |
| 删除 `catalog.json`，用 `revision: 1` 的 `repo.yaml` 重建 | 客户端接受从更大修订号回到 `1` |
| `barn image reset` | 用法错误，提示 `barn update --repo <repo>` |
| 推断模式放入 `u24-1-arm64.qcow2` | `build` 拒绝，并建议 `my-u24-1-arm64.qcow2` |
| `BARN_REPO=http://m0/barn`（内网镜像站，旧密钥签名） | 报告 `unknown key ID 4686B39A40F9B562`，与原来一致 |
{.wide .expand}

## 兼容性 {#compatibility}

- 带 `repo.yaml` 且显式填写 `revision` 的仓库（包括官方仓库）构建结果不变。
- 带官方签名的内网镜像站按镜像站处理，行为不变；`--mirror` 不会覆盖已激活为镜像站的用户仓库。
- 现有的免签用户仓库只会放宽：不再触发水位线错误。
- **破坏性变化**：从替换改为叠加后，免签用户仓库里与官方同名的镜像（例如把官方目录复制过来、删掉签名后托管）会被拒绝，需要改名，或同时发布官方签名。发布说明必须写明这一点。
- `barn image reset` 不再接受免签的用户仓库。
- `barn update --repo <user>` 现在同时刷新官方目录；官方源不可达时以 `partial` 结束，而不是成功。
- 旧版 Barn 严格校验 `vm_*` 字段，遇到 `vm_repo` 会报未知字段。
- `barn setup --repo` 下载 `socket_vmnet` 的用法不变。

## 后续工作 {#future-work}

以下内容不在本次实现中：

- **用户公钥**：`vm_repo_key`、`--repo-key`、`BARN_REPO_KEY`。配置后要求用户仓库带可用该公钥验证的签名，并恢复防回滚。目前需要防篡改的团队使用 HTTPS。
- **`barn repo add <root> <file> --name <name>`**：复制并规范命名后执行 `build`。目前 `cp` 加 `barn repo build` 已经是一步。
- **多个用户仓库**：`vm_repo` 接受列表后，可以同时使用内网官方镜像站和自建仓库；沿用“禁止重名”规则就不需要定义优先级。
- **`barn repo mirror`**：一键同步官方内网镜像站。
- **导出基础镜像**：把现有虚拟机根盘导出为基础镜像，补全“改好一台机器，发布成基础镜像”的链路。
- **推断模式的 BIOS 引导**：是否允许用文件名后缀（例如 `-bios`）声明，以免为此切换到显式模式。
- **目录过期刷新**：类似 yum 的 `metadata_expire`。本设计倾向不做，保持离线确定性。

仓库格式见 [repo.yaml 与 catalog.json](/zh/blog/design/repo-yaml-catalog-json/) 和 [1.5 镜像参考](/zh/docs/reference/images/#static-repository-format)。
