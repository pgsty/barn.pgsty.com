---
title: 仓库命令
description: 扫描、构建和校验 qcow2 镜像仓库，可用 repo.yaml 指定元数据。
weight: 50
date: 2026-11-11
lastmod: 2026-12-03
---

静态仓库包含平铺的 `images/` 目录和生成的 `catalog.json`。1.5.0 的 `barn repo build` 可从文件名读取镜像名、版本和架构。需要别名、通道、自定义文件名或引导方式时，再添加 `repo.yaml`。[建库步骤](../../../start/images/#build-a-static-repository) · [仓库格式](../../images/#static-repository-format)

```bash
barn repo scan /srv/barn     # 检查 images/ 中的文件
barn repo build /srv/barn    # write catalog.json
barn repo verify /srv/barn   # 根据镜像和可选元数据验证目录
```

这三个命令自 1.1.0 起提供，都只接受一个仓库根路径，除[全局选项](/zh/docs/reference/commands/#global-options)外没有专属选项。

## `barn repo scan` {#barn-repo-scan}

```text
barn repo scan <root> [flags]
```

报告每个 `qcow2` 文件的状态，不做任何修改，也不需要 `qemu-img`：

| 状态 | 含义 |
|---|---|
| `tracked` | 按文件名或 `repo.yaml` 选中，且文件存在 |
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

用 `qemu-img` 检查选中的镜像，将最终摘要和大小原子写入 `catalog.json`。提供 `repo.yaml` 时按其中的声明选取镜像，声明的制品缺失或不安全会使构建失败。

显式填写 `revision` 时，内容有变化就要递增。省略修订号时 Barn 自动分配，内容相同的重复构建保留原字节。先上传不可变的镜像，再发布目录。[签名与信任规则](../../repository-signing/)

```bash
barn repo build /srv/barn
barn --json repo build /srv/barn
```

## `barn repo verify` {#barn-repo-verify}

```text
barn repo verify <root> [flags]
```

根据文件名、可选的 `repo.yaml` 和实际镜像字节在内存中重建目录，要求与现有 `catalog.json` 逐字节一致，需要 `qemu-img`。发布前或复制仓库之后运行它。它只检查一致性，签名由客户端在激活目录时校验。

```bash
barn repo verify /srv/barn
barn --json repo verify /srv/barn
```

## 实现依据 {#implementation}

[自建仓库指南](../../repository-signing/#user-repository)给出了用两条命令建库并使用镜像的示例。
