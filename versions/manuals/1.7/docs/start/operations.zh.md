---
title: 日常管理
description: 唯一部署的正常生命周期：检查、访问、扩容、变更、停止与销毁。
weight: 30
lastmod: 2026-12-13
icon: fa-solid fa-sliders
aliases: [/docs/start/lifecycle/, /docs/start/provisioning/]
---

实验环境跑起来以后，日常工作就是几条命令：查看状态、登录节点、下班前停机、应用清单修改，以及最后销毁。本页介绍 Linux 实验环境的这些操作；macOS 虚拟机另有自己的[生命周期管理](../macos/#everyday-lifecycle)。

## 检查与访问 {#inspect-and-access}

```bash
barn status
barn ssh meta
barn exec node-1 -- hostname
barn logs meta --source serial
```

这些命令读取 `BARN_HOME`（默认 `~/.barn`）中记录的部署，因此在任意目录下都能执行；自行设置 `BARN_HOME` 时请使用绝对路径。`barn status` 列出每个节点的镜像与资源，并标注软件模拟（`tcg`）；`barn status --verbose` 还会显示客机架构、加速器、回环 SSH 端口和 QEMU PID。

每次 `barn up`（包括只针对部分节点的 `up`）都会按整套部署刷新 `~/.ssh/barn_config` 中的别名，`ssh meta` 因此始终可用。其他时候可以运行 `barn ssh-config --install` 手动刷新。

读取清单的命令（`plan`、`up`、`reload`、`resize`、`recreate`）优先使用 `-f`，否则取当前目录中 `barn.yml`、`barn.yaml`、`pigsty.yml`、`pigsty.yaml` 里第一个存在的文件，再否则使用已应用规格（见[清单发现](../../reference/configuration/#discovery)）。同一目录下同时存在 `barn.yml` 和 `pigsty.yml` 时，用 `-f pigsty.yml` 指定后者。

在健康的实验环境上重复执行 `barn up` 是安全的：它会重试未完成的客机初始化，并原位更新客机辅助脚本，不会重启运行中的虚拟机。在 1.7.0 中，修改 `vm_alias` 属于虚拟机定义变更，需要执行 `barn recreate`，`barn up` 不会原地应用这项修改。未能完成的项目列在 `nodes[].warnings` 中，已修复的项目（例如[被重置的数据盘](../storage/#when-barn-resets-a-data-disk)）列在 `nodes[].repairs` 中。

## 停止与启动 {#stop-and-start}

```bash
barn stop
barn start
barn restart node-1
barn reload -f barn.yml
```

| 命令 | 是否读取清单 | 作用 |
|---|---|---|
| `stop` | 否 | 停止运行中的节点 |
| `start` | 否 | 启动已停止的节点，复查运行中的节点；回环端口被迫更换时同步更新 SSH 别名 |
| `restart` | 否 | 按已应用定义停止并重新启动节点 |
| `reload` | 是 | 校验清单，停止选中节点，然后执行 `up`；可以新增节点 |
{.wide .expand}

已有节点的定义（CPU、内存、镜像、磁盘、共享目录、地址或 `vm_alias`）发生变化时，`reload` 会在停止任何节点之前拒绝执行；这类变更请用 `resize` 或 `recreate` 应用。

`--no-wait` 在 QEMU 启动后返回，跳过就绪检查、客机恢复、`/etc/hosts` 和控制节点 SSH 更新。自动校时开启时，后台检查仍会触发。

1.7 默认在启动、唤醒和运行期间检查时钟。查看[自动校时策略](../../reference/commands/time/#auto)，或用 `barn time sync` 等待一次校时完成。要保留实验前的磁盘状态，可以[在线保存快照](../../reference/commands/snapshot/#roll-back)。

## 变更部署 {#change-the-deployment}

修改清单本身不会改动任何虚拟机。`barn plan` 告诉你这次修改意味着什么，再用计划给出的命令去应用：

```bash
barn plan
barn up                         # 创建或启动节点并刷新 SSH 别名
barn resize node-1              # 原地应用 vm_cpu/vm_mem 变更
barn recreate node-1            # 重建定义发生变化的节点
```

| 计划结果 | 含义 | 应用方式 |
|---|---|---|
| `create` | 清单中有该节点，但尚未创建 | `barn up` |
| `resize` | 节点 CPU 或内存发生变化 | `barn resize <node>` |
| `recreate` | 节点镜像、`vm_alias`、磁盘、共享目录或其他虚拟机定义发生变化 | `barn recreate <node>` |
| `missing` | 已创建的节点不在清单中了 | 恢复 YAML 条目，或执行 `barn destroy <node>` |
{.wide .expand}

使用 `--json` 时，`start`、`create`、`resize`、`recreate` 与 `missing` 是节点列表，`action` 概括整个计划，取值为 `create`、`start`、`converge`、`resize`、`recreate`、`blocked-removal`、`repair` 或 `none`。存在 `blocked` 字段时，它是说明计划受阻原因的字符串；`whole_deployment: true` 表示所有节点必须一起重建，请执行计划建议的命令，让新节点一并纳入。修改 Barn 不读取的 Pigsty 服务变量只会得到 `action: none`。完整结构见[计划输出](../../reference/cli/#planning)。

### 调整 CPU、内存或根盘 {#resize}

修改 `vm_cpu` 或 `vm_mem` 后执行 `barn resize`。后端支持时，增加资源走热插拔；减少资源或后端不支持时，Barn 停机再启动，保留虚拟机身份与磁盘。`barn resize -D` 可以原地扩容根盘（见[根盘扩容](../../reference/cli/#root-disk-growth)）。

在线 resize 在热插拔之后中断时，`barn status` 会报告 `reason: resize_incomplete`。再次运行 `barn resize NODE` 完成调整，或运行 `barn restart NODE` 恢复已提交的资源配置。

### 重建节点 {#recreate}

`recreate` 是替换虚拟机的显式途径。Barn 先校验新的镜像、网络、共享目录和持久数据盘布局，再销毁选中的虚拟机，并按清单启动全新的虚拟机。根盘和非持久数据盘会被替换，兼容的持久数据盘会重新挂载（见[各操作的保留规则](../storage/#what-survives-each-operation)）；新虚拟机获得新的身份，SSH 主机密钥状态也随之刷新。

在终端中，`recreate` 和 `destroy` 会列出受影响的节点，并要求输入命令名确认；脚本中请传入 `--yes`（或 `--force`）。

不带节点名时，`recreate` 会替换全部节点。如果清单里少了某个已有节点，它会在动任何虚拟机之前停止（退出码 `4`，`reason: nodes_removed`）：执行 `barn destroy <node>`，或把该节点加回清单。

### 分批应用节点变更 {#selected-nodes}

可以一次编辑多个节点，再逐个应用：

```bash
barn plan node-1 -f barn.yml
barn recreate node-1 -f barn.yml
barn plan node-2 -f barn.yml
```

显式指定节点名时，`plan`、`up`、`reload`、`recreate` 和 `resize` 会保留所有未选中节点的已应用定义，即使它们的 YAML 条目已被修改或删除；尚未创建且未选中的节点也不会解析镜像。整份清单仍须能够解析，所选变更也不能与已应用的地址、别名、控制节点角色或部署级设置冲突。

不指定节点名时，Barn 评估整份清单：CPU 与内存变更需要 `resize`，已有虚拟机的其他变更（包括 `vm_alias`）需要 `recreate`，缺失的节点需要恢复条目或显式 `destroy`。

## 并发命令 {#concurrent-commands}

单条命令内部，`--parallel/-p` 决定同时处理多少个节点（默认 `max(1, 逻辑 CPU 数 - 2)`，见[生命周期并发](../../reference/cli/#lifecycle-concurrency)）。

修改部署的命令（`up`、`start`、`stop`、`restart`、`reload`、`resize`、`recreate`、`destroy`、`purge`、`provision`）会获取 `BARN_HOME` 中的锁，同一时间只有一条在执行。后来的命令最多等待 10 分钟（`provision --timeout` 更短时以其为准），期间显示持锁命令、PID 和启动时间，超时后以退出码 `4` 和 `reason: deployment_busy` 退出。持锁进程退出时锁自动释放，切勿手动删除锁文件。

只读和访问类命令（`status`、`ssh`、`exec`、`ssh-config`、`hosts`）不等待锁。`barn status` 显示最后提交的状态，并用 `note` 标出正在进行的操作。命令中途被杀掉的情况见[故障排查](../troubleshooting/#a-command-was-killed)。

## 销毁 {#destroy}

`barn purge` 和 `barn destroy --yes --purge` 会立即切断运行中 Linux 虚拟机的电源，再删除磁盘。需要让数据库等服务正常退出时，先执行 `barn stop`。

按要清理的范围选择命令：

```bash {tab="销毁单个节点" group="destroy-scope" value="node"}
barn destroy node-3
```

```bash {tab="销毁环境（保留持久盘）" group="destroy-scope" value="lab"}
barn destroy
```

```bash {tab="连同持久盘一并删除" group="destroy-scope" value="persistent"}
barn destroy --delete-persistent
```

```bash {tab="清空实验环境与密钥" group="destroy-scope" value="purge"}
barn purge
```

- `barn destroy <node>` 删除一个节点，并为其余节点刷新 SSH 别名。删除的是控制节点时，剩下的第一个节点接任，`ssh-config`、`hosts`、`exec` 和 `provision` 照常可用。请把清单中的 `admin_ip` 改为新控制节点的地址（除非希望 `up` 重建旧节点，否则同时删掉它的条目），再运行 `barn up` 安装其控制 SSH 访问。
- `barn destroy` 删除全部虚拟机及其根盘和非持久数据盘，以及部署状态和 Barn 安装的 SSH 别名；保留持久数据盘、部署密钥、镜像缓存和宿主网络，之后 `barn up` 即可按清单重建实验环境。
- `barn destroy --delete-persistent` 还会删除持久数据盘；`--purge` 还会删除密钥和部署状态。两者只作用于整套部署。
- `barn purge` 立即删除整套实验环境、持久数据盘、密钥和部署状态，保留镜像缓存和宿主网络。`barn purge --ask` 先显示节点与清理范围，输入 `y`/`yes` 确认；`n`/`no`、空行或 EOF 取消。`purge` 不接受 `--yes`、`-y` 或 `--force`。

各命令对数据盘的影响汇总在[各操作的保留规则](../storage/#what-survives-each-operation)中。所有 Linux 虚拟机都删除后，可以卸载宿主网络：

```bash
barn network uninstall --yes
```

清理镜像缓存见[镜像仓库](../images/)；完全卸载 Barn 见[卸载与清理](../uninstall/)。
