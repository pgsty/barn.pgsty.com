---
title: 仓库命令
description: 根据 repo.yaml 与 qcow2 文件扫描、构建和校验自建的静态镜像仓库。
weight: 50
date: 2026-11-11
lastmod: 2026-11-27
---

只有自建 Linux 镜像仓库时才需要这些命令，例如内部镜像站，或通过 `--repo` 供其他宿主使用的自定义镜像目录。仓库包含手工维护的 `repo.yaml`、存放 `qcow2` 文件的平铺 `images/` 目录，以及供 Barn 客户端读取的 `catalog.json`。完整流程见[构建静态仓库](../../../start/images/#build-a-static-repository)，文件格式见[静态仓库格式](../../images/#static-repository-format)。

```bash
barn repo scan /srv/barn     # check which qcow2 files repo.yaml references
barn repo build /srv/barn    # write catalog.json
barn repo verify /srv/barn   # confirm catalog.json matches repo.yaml and the images
```

这三个命令自 1.1.0 起提供，都只接受一个仓库根路径，除[全局选项](/zh/docs/reference/commands/#global-options)外没有专属选项。

## `barn repo scan` {#barn-repo-scan}

```text
barn repo scan <root> [flags]
```

报告每个 `qcow2` 文件的状态，不做任何修改，也不需要 `qemu-img`：

| 状态 | 含义 |
|---|---|
| `tracked` | `repo.yaml` 引用且文件存在 |
| `missing` | `repo.yaml` 引用但 `images/` 中没有 |
| `untracked` | `images/` 中存在但 `repo.yaml` 未引用 |
| `unsafe` | 不是安全的普通 `qcow2` 文件 |

`--json` 返回 `root` 和这四个数组。只要扫描本身完成就退出 `0`，即使有发现也是如此，因此脚本必须自行检查 `missing` 和 `unsafe`：

```bash
barn --json repo scan /srv/barn | jq -e '(.missing + .unsafe) | length == 0'
```

## `barn repo build` {#barn-repo-build}

```text
barn repo build <root> [flags]
```

校验 `repo.yaml`，用 `qemu-img` 检查每个声明的制品，并原子写入带最终摘要与大小的 `catalog.json`。`repo.yaml` 和镜像只读不改。存在 `missing` 或 `unsafe` 制品时构建失败；`untracked` 文件不收录。

目录内容有变化时必须递增 `revision`，否则构建以 `bump revision first` 报错停止。制品文件名保持不变，先上传新镜像，再发布引用它们的目录。`build` 不负责签名：本地目录或 HTTPS 仓库可以提供未签名的目录（见[信任与校验](../../images/#trust-and-verification)），官方仓库则由贡献者签名工具另行签名。

```bash
barn repo build /srv/barn
barn --json repo build /srv/barn
```

## `barn repo verify` {#barn-repo-verify}

```text
barn repo verify <root> [flags]
```

根据 `repo.yaml` 和实际镜像字节在内存中重建目录，要求与现有 `catalog.json` 逐字节一致，需要 `qemu-img`。发布前或复制仓库之后运行它。它只检查一致性，签名由客户端在激活目录时校验。

```bash
barn repo verify /srv/barn
barn --json repo verify /srv/barn
```

## 实现依据 {#implementation}

[command_repo.go](https://github.com/pgsty/barn/blob/v1.3.0/cmd/barn/command_repo.go) · [repo.go](https://github.com/pgsty/barn/blob/v1.3.0/internal/image/repo.go)
