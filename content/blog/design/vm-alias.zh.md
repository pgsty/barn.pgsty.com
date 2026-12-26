---
title: 修改 vm_alias 时保留原有虚拟机
linkTitle: 原地更新 VM 别名
description: barn up 如何更新运行中节点的别名、保留旧快照，以及哪些清单变更仍需 resize 或 recreate。
date: 2026-12-26
weight: 77
categories: [设计]
tags: [CLI, QEMU, 配置]
icon: fa-solid fa-tags
---

Barn 1.8.0 支持 Linux 节点别名的原地更新。[1.8.0 的差异判断](https://github.com/pgsty/barn/blob/637bec036c89300590899e25416ccb90aaae791e/internal/linuxvm/diff.go)会把只修改别名的操作归为非破坏性收敛。

## 改名时会发生什么 {#apply}

假设要把节点 `meta` 的 `vm_alias` 从 `[old.example]` 改为 `[db.example]`。保存清单后执行以下命令。

```bash
barn plan -f pigsty.yml meta
barn up -f pigsty.yml meta
```

单独修改别名时，计划的 `action` 为 `converge`，`destructive` 为 `false`，`aliases` 列出需要更新的节点名。可增删、替换或清空别名。只调整排列顺序不会产生变更。节点选择器仍用 `meta`。如果要把一个别名移交给另一台虚拟机，请同时选中双方，避免与未选中节点的现有别名冲突。

`up` 保持运行中节点的 QEMU 进程，照常启动选中的停机节点。成功后，Barn 会尽力更新宿主的 SSH 配置，刷新所有运行中客机的受管 `/etc/hosts` 条目和控制节点的 SSH 配置。刷新出现警告或超时不会影响固定 IP、QEMU 进程、磁盘和虚拟机身份。停机同伴下次启动时补齐。使用 `--no-wait` 或客机刷新失败后，普通 `barn up` 可以重试刷新，即使计划已无差异。`reload` 仍会按要求停启所选节点。

宿主的 `/etc/hosts` 需显式发布。运行 `barn hosts install` 使用已应用的节点名与别名。若还要发布 `vm_hosts`，使用 `barn hosts install -f pigsty.yml`，该命令读取整份清单，包括尚未应用的名称。

## 如何判断其他配置 {#scope}

| 变更 | 操作与边界 |
|---|---|
| `vm_alias` | `up` 更新名称映射，保留节点身份、磁盘和 SSH 端口。 |
| `vm_hosts` | 仅供宿主发布，不参与虚拟机差异判断。 |
| `vm_cpu`、`vm_mem`、`vm_scale` | 用 `resize` 调整有效 CPU 和内存。在客机与 QEMU 支持时在线增加资源，其他情况可能需要停启。 |
| `vm_disk` | `resize` 支持停机扩容，验证客机分区和文件系统。拒绝原地缩容。 |
| `vm_skip` | 取消跳过后用 `up` 新增节点。跳过已部署的节点会报告缺失，删除需显式 `destroy`。 |
| `vm_image`、`vm_version`、`vm_arch` | 改变有效镜像引用或客机架构需要 `recreate`。部署级变更需覆盖全部已有节点。 |
| `vm_disks`、`vm_shares` | 盘布局、共享路径或权限变化仍需 `recreate`，并受持久盘和快照约束。 |
{.wide}

同时调整资源和别名时，先 `resize`，再 `up`。资源按节点提交，别名按整组提交，两个节点互换名称时不会在部署状态里同时占用一个别名。新增节点与别名变更可用同一次 `up` 应用。

后续可以单独评估停机修改共享目录和扩容数据盘。前者需要同步 QEMU 文件描述符、9p 标签和客机挂载，后者需要核对磁盘身份、快照和文件系统，并能在中断后恢复。节点名、私网地址和控制角色还涉及身份、网络或密钥授权，都不走别名更新流程。

## 状态与快照 {#identity}

[差异判断](https://github.com/pgsty/barn/blob/main/internal/linuxvm/diff.go)只放行别名及已支持的资源变更。[提交逻辑](https://github.com/pgsty/barn/blob/main/internal/linuxvm/commit.go)在部署独占锁内复核预检时的部署哈希，校验现有节点身份，再一次性写入部署状态。每个客机的刷新通过 SSH 独立执行，发生故障时可能有部分客机暂时仍在使用旧名称。

[部署哈希和节点哈希](https://github.com/pgsty/barn/blob/main/internal/spec/spec.go)用途不同。部署哈希覆盖最新别名。第一次修改时，Barn 在节点定义的 `identity_aliases` 中保留创建时的别名及顺序，供节点哈希和快照兼容性检查复用。原来没有别名时保存空数组。后续修改不会累积历史记录。节点状态、启动种子和就绪标记无需改写。

**降级限制**　1.7.0 的严格 JSON 读取器不认识 `identity_aliases`。若要退回该版本，先用新版把别名恢复为创建时的集合并执行 `up`，确认部署状态已不含该字段。不要手工修改状态文件。

## 验收 {#verification}

在 Apple Silicon 宿主上用 QEMU/HVF 运行两台 Debian 13 arm64 客机。在线互换别名后，两台机器的 PID、启动 ID 和节点状态文件都未变化。只选一方会在写入前失败。停机同伴重新启动后拿到了最新别名。恢复修改前保存的快照并启动后，数据标记仍在，两台客机都使用当前名称。宿主 `/etc/hosts` 的摘要始终相同。

随后用一次 `up` 新增第三台客机并修改已有节点的别名。新客机首次启动就能解析更新后的名称。三节点环境中逐项核对了上表 12 个 `vm_*` 键的计划分类。实际同时修改 CPU 和别名后，先后执行 `resize` 与 `up` 得到的部署哈希与最初的计划一致。最后显式重建第三台客机，确认它以当前别名建立新身份，另外两台的进程保持不变。

回归测试覆盖[别名与身份](https://github.com/pgsty/barn/blob/main/internal/linuxvm/aliases_test.go)、[客机受管文件](https://github.com/pgsty/barn/blob/main/internal/linuxvm/guest_metadata_test.go)和[命令输出](https://github.com/pgsty/barn/blob/main/cmd/barn/result_output_test.go)。
