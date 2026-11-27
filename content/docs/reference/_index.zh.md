---
title: 参考
linkTitle: 参考
description: Barn 各部分的确切语法、选项、默认值、输出格式与文件布局。
weight: 20
lastmod: 2026-11-27
icon: fa-solid fa-book-open
no_list: true
cascade:
  type: docs
---

知道要做什么之后，来这里查细节；怎么做见[使用指南](../start/)。

- [命令参考](commands/) — 每个 Linux 与 macOS 命令的选项、默认值、示例及引入版本。
- [Linux 配置](configuration/) — 主机清单格式、全部 `vm_*` 变量与默认值、数据盘、目录共享与漂移规则。
- [CLI 契约](cli/) — 所有命令共用的输出模式、JSON 结构、生命周期结果与退出码。
- [Mac 运行时参考](mac/) — `barn mac` 的机器模型、网络、JSON 结构、失败原因与磁盘文件。
- [Linux 镜像](images/) — 镜像目录、别名、签名校验、本地导入与缓存清理。
- [镜像流水线](image-pipeline/) — 面向贡献者的新 `qcow2` 镜像校验与归一化工具。
{.cards}

Barn 的对外接口是 `barn` 命令；`internal/` 下的 Go 包在版本之间可能变化。`barn COMMAND --help` 显示你所安装版本的选项。
