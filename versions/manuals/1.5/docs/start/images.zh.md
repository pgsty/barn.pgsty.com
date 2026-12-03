---
title: 镜像仓库
description: 选择客机镜像、使用镜像站、导入本地 qcow2，并清理缓存。
weight: 50
icon: fa-solid fa-boxes-stacked
lastmod: 2026-12-03
---

首次使用官方 Linux 镜像时，Barn 按签名目录下载并校验所选基础镜像。1.5.0 新建的环境默认使用宿主架构的 `d13:stable`（Debian 13）。使用 Barn 1.4.0 时，可用 `barn init -I d13` 创建 Debian 13 环境。需要换发行版、从国内镜像站下载、使用自己的 `qcow2`、自建仓库或回收磁盘空间时，参考本页。

## 选择镜像 {#choose-an-image}

```bash
barn image list
barn image info
```

| 家族 | 发行版 | 短别名 | 说明 |
|---|---|---|---|
| `d13` | Debian 13 | `d`、`debian`、`trixie` | 1.5.0 新建环境的默认镜像 |
| `d12` | Debian 12 | `bookworm` | |
| `u24` | Ubuntu 24.04 LTS | `noble` | |
| `u26` | Ubuntu 26.04 LTS | `u`、`ubuntu`、`resolute` | |
| `u22` | Ubuntu 22.04 LTS | `jammy` | `deprecated` |
| `el10` | Rocky Linux 10 | `e`、`el`、`rocky` | |
| `el9` | Rocky Linux 9 | `rocky9` | |
| `el8` | Rocky Linux 8 | `rocky8` | `deprecated`；在 Apple Silicon 上 `arm64` 以 TCG 运行 |
| `el7` | CentOS Linux 7.9 | `c7`、`centos7` | `deprecated`（已停止维护）；仅 `amd64`，仅限原生 `linux/amd64` 宿主 |
{.wide .expand}

在家族名（或 `e`、`el`、`d`、`u`）后加 `a` 表示 `arm64`，加 `x` 或 `i` 表示 `amd64`，例如 `d13x`、`el10a`、`da`。`deprecated` 镜像仍可正常启动，只会打印状态警告。如果你从 Barn 1.2.0 升级而来，注意 `rocky` 和 `ubuntu` 现在分别指向 `el10` 和 `u26`，见[升级 Barn](../installation/#upgrade-barn)。完整别名列表见[镜像参考](../../reference/images/#aliases-and-pull-order)。

在清单中为整个实验环境设置镜像：

```yaml {title="barn.yml"}
all:
  vars:
    vm_image: el9
    vm_version: "9.9"
  hosts:
    10.10.10.10: {nodename: meta}
```

只写家族名（如 `el9`）时跟随其 `stable` 通道；`name:channel` 选择其他通道；`name@完整版本号` 锁定单个构建；较短的数字前缀可以匹配多个版本。`vm_version` 是按点号分段匹配的数字前缀：`"9.9"` 选择当前镜像目录中最新的 `9.9.x` 构建，`"9"` 选择最新的 `9.x`。请加引号，让 YAML 把它当作字符串，且不要与 `:channel` 或 `@version` 后缀同时使用。

要在今后的镜像目录更新后仍得到同一构建，锁定 `barn image info` 报告的完整版本：

```yaml {title="barn.yml"}
all:
  vars:
    vm_image: d13@20261123.2671.1
  hosts:
    10.10.10.10: {nodename: meta}
```

修改 `vm_image` 或 `vm_version` 后，先运行 `barn plan`。已有节点保留原根盘，直到你运行 `barn recreate <node>`。`barn update` 获取、校验并激活最新的镜像目录，只影响新建或重建的节点。

要更新已缓存的镜像，先用 `barn image update --dry-run` 查看将要下载的版本，再运行 `barn image update`。空缓存只刷新目录；首次下载可指定 `barn image update d13i d13a`，分别获取 amd64 和 arm64 的 Debian 13。

### 为单条命令覆盖镜像或架构 {#architecture}

```bash
barn plan -I d13 -A amd64
barn up -I d13 -A amd64
```

`-I`（`--image`）和 `-A`（`--arch`）只对当前命令覆盖清单，不修改文件。客机默认使用宿主架构，除非 `vm_arch` 或 `-A` 另行指定；`-A native` 重新跟随宿主。带架构后缀的别名（如 `-I d13x`）同时指定家族和架构。此时若显式传入 `-A` 或 `BARN_ARCH`，必须指定相同架构，传另一种架构或 `native` 都会校验失败。

要保留覆盖结果，在清单中设置 `vm_image` 和 `all.vars.vm_arch`（并删除不再适用的 `vm_version`），或用 `barn init -I d13 -A amd64`、`barn init -I d13x` 生成新清单。已有节点更换镜像或架构都需要 `recreate`，且更换架构时必须包含所有已有节点。优先级规则与架构写法见[镜像与架构覆盖](../../reference/configuration/#image-and-architecture)。

单独运行 `barn image info` 或 `barn image pull` 时，不带架构后缀的别名默认使用宿主架构。可通过后缀或 `-A` 选择其他架构。这两条命令都不读取清单中的 `vm_arch` 或环境变量 `BARN_ARCH`。镜像没有该架构的构建时，命令直接报错。Barn 只运行 `amd64` 和 `arm64` 客机。客机架构与宿主不同时以 TCG 模拟运行；在 Linux 上需先安装对应模拟器，见 [HVF、KVM 或模拟器不可用](../troubleshooting/#native-acceleration-or-compatibility-runtime-is-unavailable)。

## 从国内镜像站下载 {#use-a-mirror}

发行版默认从 `https://repo.pigsty.io/barn` 下载。加 `--mirror` 改用国内镜像站 `https://repo.pigsty.cc/barn`：

```bash
barn update --mirror
barn up -I d13 --mirror
barn image pull d13 --mirror
```

从任一官方仓库下载时，Barn 会自动重试临时网络错误、续传未完成的部分，并在某个制品不可达时切换到另一个官方仓库。

要使用自己的仓库，用 `--repo` 传入 URL 或本地目录，或在当前 Shell 会话中导出 `BARN_REPO`：

```bash
barn update --repo https://mirror.example/barn
barn image pull d13 --repo https://mirror.example/barn
barn up -I d13 --repo https://mirror.example/barn

export BARN_REPO=https://mirror.example/barn
barn update
barn up -I d13
```

优先级为 `--repo` → `--mirror` → `BARN_REPO` → `https://repo.pigsty.io/barn`。自定义 `--repo` 只从该仓库根目录下载，不会回退。首次选择已构建的本地目录时，Barn 直接读取其中的 `catalog.json`。使用自建 HTTPS 仓库前，先用 `barn update --repo <url>` 激活目录。之后的命令继续传入同一个 `--repo`。

官方仓库和任何明文 `http://` 仓库都必须提供有效的 ML-DSA-87 签名（`catalog.json.sig`）；本地目录或自定义 `https://` 端点可以提供未签名的 `catalog.json`。无论哪种，下载的镜像都必须与镜像目录中的字节大小和 SHA-256 一致，并通过 `qemu-img` 检查，见[信任与校验](../../reference/images/#trust-and-verification)。

## 导入本地 qcow2 {#import-a-local-image}

只想用一个自定义镜像、不想维护仓库时，用 `local-` 别名导入，再在清单中写 `vm_image: local-mybase`：
{#import-a-local-image-and-prune-the-cache}

```bash
barn image import --name local-mybase --boot uefi \
  --source-user debian /path/to/debian-13-generic.qcow2
```

- `--name`（必须以 `local-` 开头）、`--boot`（`uefi` 或 `bios`）和 `--source-user` 必须一起提供。不带它们时，Barn 按内容摘要缓存校验过的 `qcow2`，但不创建别名。
- 镜像必须已内置 cloud-init，Barn 用它完成首次启动配置。
- `local-*` 别名不可变。每次重新构建镜像都要注册一个新名称。
- 记录的架构默认为宿主架构。`-A`（需要同时给出 `--name`）可记录其他架构，例如 `barn image import /path/to/debian-13-generic-arm64.qcow2 --name local-arm64 --boot uefi --source-user debian -A arm64`。Barn 只记录这一声明，不会转换镜像或检测其客机 CPU，所以要把清单的 `vm_arch` 或命令的 `-A` 设成一致的值。

要查看哪些镜像可以回收，请参阅[清理缓存](#prune-the-cache)。

## 构建静态仓库 {#build-a-static-repository}

有了仓库，多台宿主或整个团队可以共享同一批镜像，也可以离线使用。仓库就是一个普通目录，可以通过 HTTP 或 HTTPS 提供，用 `rsync` 复制，或直接作为本地路径读取：

```filetree {title="/srv/barn"}
barn/
├── repo.yaml                # 可选的仓库元数据
├── catalog.json             # 自动生成的镜像目录（含 SHA-256 与文件尺寸）
├── catalog.json.sig         # 官方和明文 HTTP 仓库必需
└── images/
    └── d13-1-arm64.qcow2    # 经校验且支持 cloud-init 的 qcow2 基础镜像
```

放好 `images/d13-1-arm64.qcow2`，运行 `barn repo build /srv/barn` 和 `barn repo verify /srv/barn` 即可建库验证，随后可直接运行 `barn image info d13 --repo /srv/barn`。要指定上游登录用户或将镜像标为测试状态，可在构建前添加以下文件。

```yaml {title="/srv/barn/repo.yaml"}
schema: 1
revision: 1
defaults: { image: d13, channel: stable, arch: native, boot: uefi }
images:
  d13:
    channels: { stable: "1" }
    versions:
      "1":
        status: testing
        variants:
          arm64:
            source_user: debian
```

把支持 cloud-init 的镜像放到 `/srv/barn/images/d13-1-arm64.qcow2`（相对根目录、目录符号链接和共享可写目录都可以）。然后在装有 `qemu-img` 的宿主上生成并检查镜像目录：

```bash
barn repo scan /srv/barn
barn repo build /srv/barn
barn repo verify /srv/barn
```

`barn repo scan` 检查目录结构。`barn repo build` 校验镜像文件，记录 SHA-256、文件大小与虚拟容量。若在 `repo.yaml` 中指定了 `revision`，内容有变化就要递增。先上传镜像文件，再发布目录及其签名。[官方镜像站的签名](../../reference/repository-signing/#bootstrap)

以下命令缓存本地目录并测试镜像下载。

```bash
barn update --repo /srv/barn
barn image info d13 --arch arm64 --repo /srv/barn
barn image pull d13 --arch arm64 --repo /srv/barn
```

对 `plan`、`up` 和 `recreate` 传 `--repo /srv/barn`（或 `export BARN_REPO=/srv/barn`），并在清单中设置 `vm_image: d13@1`。要让 `/srv/barn` 切回二进制内置的镜像目录、同时保留其防回滚高水位，运行 `barn image reset --repo /srv/barn`。文件格式见[静态仓库格式](../../reference/images/#static-repository-format)。

## 清理缓存 {#prune-the-cache}

`barn image prune` 删除没有任何引用的缓存镜像和中断下载留下的临时文件，以回收磁盘空间。先预览，再删除：

```bash
barn image prune --dry-run
barn image prune --yes
```

清理需要 `qemu-img`。它会保留所选仓库当前镜像目录中的全部镜像、`BARN_HOME` 中任何节点正在使用的基础镜像，以及所有已注册的 `local-*` 别名。预览和删除请使用相同的 `--repo`。详见[清理规则](../../reference/images/#pruning)；要从上游云镜像构建新的基础镜像，见[镜像流水线](../../reference/image-pipeline/)。
