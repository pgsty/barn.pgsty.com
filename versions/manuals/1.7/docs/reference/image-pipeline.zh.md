---
title: 镜像流水线
description: 面向贡献者的工具，用于校验或离线归一化 Barn 官方 Linux 镜像的 qcow2 候选镜像。
weight: 40
icon: fa-solid fa-diagram-project
lastmod: 2026-12-13
---

本页面向构建 Barn 官方 Linux 镜像的贡献者；只使用镜像的读者可以跳过。要分享自己制作的镜像，请改为[构建静态仓库](../../start/images/#build-a-static-repository)。

这些工具位于 Barn 源码仓库的 `packaging/image-pipeline/`。`build.sh` 接收一个已下载、SHA-256 已知的 `qcow2`，原样校验或离线归一化后生成状态为 `testing` 的候选产物包；`build-official.py` 对整个官方矩阵调用它，并组装出候选仓库。构建器不需要联网，不读取签名密钥，也不改动 Barn 的运行时状态。产物随后进入真机冒烟测试和发布审核。

- **工具**：需要 Python 3 和 `qemu-img`；`offline` 模式还需要可用的 `libguestfs` 工具（`virt-customize`、`virt-cat`）。可以用 `--qemu-img`、`--virt-customize`、`--virt-cat` 参数，或 `QEMU_IMG`、`VIRT_CUSTOMIZE`、`VIRT_CAT` 环境变量指定路径。
- **存储**：源镜像、RPM/DEB 软件包缓存和输出目录放在 Git 工作树之外，工作树只跟踪构建配方和锁定清单。
- **架构**：`--arch` 把目标架构写入元数据；执行 `offline` 定制时，`libguestfs` 必须能运行该架构。

## 模式与处理方案 {#modes-and-profiles}

- **`validate`** 复制源镜像并重算哈希，用 `qemu-img check` 确认它是单文件 `qcow2`，然后写出证据产物包，不改动客机文件和凭据。
- **`offline`** 在暂存副本上用 `virt-customize --no-network` 和 `virt-cat` 归一化客机访问配置：确认 UID/GID `88` 未被无关账号占用，配置固定的 `dba`/`admin` 身份，禁用 SSH 密码登录和 root 登录，清除 SSH 主机密钥、命令历史、machine-id 和 `cloud-init` 缓存，恢复 SELinux 标签，最后读回客机内的确定性标记。

处理方案（profile）追加针对发行版的步骤，`build.sh` 默认使用 `--profile base`：

| 处理方案 | 归一化操作 | 软件包输入 |
|---|---|---|
| `base` | 仅执行账号、sudo、SSH 与 cloud-init 身份归一化 | 无（拒绝传入软件包参数） |
| `el8` | 基础归一化 + 安装 Python 3、加载 SSH 配置片段、清理旧网络配置、配置 `chronyd` 与恢复 SELinux 标签 | 锁定的 RPM 依赖包集合 |
| `el9` | 基础归一化 + 清理旧网络配置与恢复 SELinux 标签 | 无（拒绝传入软件包参数） |
| `el10` | 基础归一化 + 安装与 `kernel-core` 匹配的签名 `kernel-modules` 和 `kernel-modules-extra`、校验 Docker 所需的 bridge/iptables/overlay 模块并恢复 SELinux 标签 | 锁定的 RPM 依赖包集合 |
| `d12`、`d13` | 基础归一化 + 离线安装 XFS 用户态工具并生成 `en_US.UTF-8` / `C.UTF-8` 区域设置 | 锁定的 DEB 依赖包集合 |
{.wide .expand}

`validate` 只接受 `--profile base`。`offline` 模式下使用 `el8`、`el10`、`d12` 或 `d13` 时，必须提供与处理方案和架构匹配的 `--package-lock` 和 `--package-cache`；构建官方目标时由 `build-official.py` 自动提供。

## 官方候选镜像矩阵 {#official-candidate-matrix}

`build-official.py` 构建十个官方目标：Debian 12、13（`d12`、`d13`）和 Rocky Linux 8、9、10（`el8`、`el9`、`el10`），各有 `amd64` 与 `arm64` 两种架构，所用的上游 URL、软件包锁定清单、发布版本、SHA-256 摘要和 `SOURCE_DATE_EPOCH` 都锁定在 `official-v1.json` 中。`--list` 列出当前源码锁定的内容。Ubuntu 制品由 `pipeline.py` 直接按同一配方构建。Ubuntu 云镜像自带 `xfsprogs`，因此不需要离线软件包锁定。 [Debian 原盘检查与候选镜像验收](/zh/blog/design/image-refresh-20261203/) · [Rocky Linux 镜像验收](/zh/blog/design/image-refresh-20261121/)

```bash
./packaging/image-pipeline/build-official.py --list

./packaging/image-pipeline/build-official.py \
  --source-cache /absolute/source-cache \
  --package-cache /absolute/package-cache \
  --output /absolute/existing-output-root \
  --target d13/arm64 --fetch
```

预先创建 `--source-cache`、`--package-cache` 和 `--output` 目录，并传入规范化的绝对路径。`--fetch` 从锁定的 HTTPS 地址下载缺失的输入，并在 `virt-customize --no-network` 运行前校验 SHA-256；不加时，所有锁定输入都必须已在缓存中。省略 `--target` 构建全部十个目标，重复指定可构建其中一部分。

十个产物包全部生成后，从存放它们的 **父目录** 组装静态候选仓库；产物包分散在多个父目录时重复使用 `--assemble-from`：

```bash
./packaging/image-pipeline/build-official.py \
  --assemble-from /absolute/existing-output-root \
  --output /absolute/new-candidate-repository
```

组装要求每个目标恰好有一个产物包，并写入尚不存在的新 `--output` 路径。它用 `PATH` 中的 `barn` 或 `--barn /absolute/path/to/barn` 执行 `barn repo build` 和 `barn repo verify`。组装结果把通道映射为 `candidate`（例如 `d13:candidate`），状态为 `testing`，可以先做真机验收，再提升为 `stable` 和 `supported`。

## 校验单个已下载镜像 {#validate-a-single-downloaded-image}

```bash
SOURCE_DATE_EPOCH=1797120000

./packaging/image-pipeline/build.sh \
  --mode validate \
  --source /absolute/debian-13-generic-amd64-20261209-2687.qcow2 \
  --expected-sha256 3db3aaee83a82db1f4988b7f486d3768318dd75af1a20af13a507196364b499e \
  --output /absolute/new/evidence-directory \
  --name d13 --release 20261209.2687.1 --arch amd64 \
  --source-user debian --boot uefi \
  --source-uri https://cloud.debian.org/images/cloud/trixie/20261209-2687/debian-13-generic-amd64-20261209-2687.qcow2 \
  --artifact-url 'https://images.example/d13/{sha256}.qcow2' \
  --license NOASSERTION \
  --source-date-epoch "$SOURCE_DATE_EPOCH" \
  --manifest-version 2026121301
```

`--source` 必须是规范化绝对路径下的普通文件（不能是符号链接），不超过 16 GiB；这个上限属于构建配方，运行时 Barn 按镜像目录声明的大小校验镜像（见[本地镜像导入](../images/#local-image-import)）。`--output` 必须是已存在目录下的新路径。构建器在输出路径旁获取锁文件，在权限为 `0700` 的临时目录中暂存，完成后把产物包重命名到位；失败时只清理自己的暂存目录。

每个完成的产物包包含：

| 文件 | 用途 |
|---|---|
| `<name>-<release>-<arch>-<digest-prefix>.qcow2` | 通过校验的只读候选 `qcow2` 镜像文件 |
| `build-recipe.json` | 构建调用参数、工具版本与输入摘要记录 |
| `manifest-candidate.json` | 未签名的候选镜像元数据（`status: "testing"`） |
| `provenance.intoto.json` | SLSA 构建来源声明 |
| `sbom.spdx.json` | 覆盖流水线声明输入与注入软件包的 SPDX 物料清单 |
| `validation.json` | 处理前后的 `qcow2` 检查结果、客机标记校验与待完成的发布门禁项 |
| `checksums.txt` | 同一产物包中其余文件的 SHA-256 校验和 |
| `package-lock.json` | 使用锁定 RPM/DEB 软件包输入时附带的锁定清单 |
{.wide .expand}

## 提升候选镜像 {#promote-a-candidate}

输入文件和工具版本固定时，`validate` 模式可以逐字节复现；`offline` 模式请将同一候选镜像构建两次并比对产物包，作为发布证据。将候选镜像提升为公开的 `supported` 版本：

1. 在目标宿主与客机组合上完成真机冒烟测试。
2. 在 `repo.yaml` 中写入新的目录 `revision`，并将状态更新为 `supported`。
3. 运行 `barn repo build` 和 `barn repo verify`。
4. 用 `packaging/official-sign.sh` 为 `catalog.json` 签名，并同步发布 `catalog.json.sig`。[官方仓库发布流程](../repository-signing/#maintainer-sign)
5. 验证公开仓库端点。
{.steps}
