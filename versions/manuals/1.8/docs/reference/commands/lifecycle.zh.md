---
title: Linux 生命周期
description: 规划、创建、启停、调整、查看和显式删除 Linux 虚拟机。
weight: 20
date: 2026-11-11
lastmod: 2026-12-26
---

这组命令负责把 Linux 实验环境从主机清单变成运行中的虚拟机，之后修改它，最后拆除它。各选项表的 **可用版本** 列标出引入该选项的版本（见[版本基线](/zh/docs/reference/commands/#versions)）。

## 选择命令 {#choosing-a-command}

需要回到变更前的状态时，用 [`barn snapshot save`](../snapshot/#roll-back) 保存节点，恢复前只停止快照里的节点。用 [`barn df`](../snapshot/#barn-df) 检查磁盘用量。受保护节点允许调整 CPU 和内存。扩大根盘、重建或销毁节点前要显式删除相关快照。

| 你要做的事 | 运行 | 磁盘会怎样 |
|---|---|---|
| 查看一项变更会带来什么 | `plan` | 不变；只读 |
| 创建实验环境，或在停机、重启后让它恢复运行 | `up` | 保留 |
| 按现状启动、关闭或重启已有节点 | `start`、`stop`、`restart` | 保留 |
| 重启节点并重新应用清单（先停止，再执行 `up`） | `reload` | 保留；清单中新增的节点会被创建 |
| 修改 CPU 或内存，或扩大根盘 | `resize` | 保留 |
| 修改镜像、架构、数据盘、网络或共享目录 | `recreate` | 替换根盘与非持久数据盘 |
| 删除部分节点，或删除整个实验环境但保留持久数据 | `destroy` | 删除，持久数据盘除外 |
| 从零开始 | `purge` | 全部删除，包括持久数据盘 |
{.wide .expand}

完整的保留规则见[各操作保留哪些数据](../../../start/storage/#what-survives-each-operation)。

## 选择节点 {#selecting-nodes}

节点参数是 `meta`、`node-1` 这样的解析后节点名；省略时选择该命令所覆盖的全部节点。IP 地址、组名和 `vm_alias` 都不能作为选择器。

`plan`、`up`、`reload`、`resize`、`recreate` 依次从 `-f`、当前目录的清单、已应用状态读取期望清单。其他生命周期命令只使用已应用状态，因此在使用同一 `BARN_HOME` 的任意目录下都能运行。

所有命令都接受[全局选项](/zh/docs/reference/commands/#global-options)。规格覆盖（`-I`、`-A`、`-C`、`-M`、`-S`、`-D`）及其环境变量定义在[配置参考](../../configuration/#specification-overrides)。`--parallel` 只出现在列出它的选项表中，`plan`、`resize`、`status` 不接受该选项。结构化结果与退出码见 [CLI 契约](../../cli/#lifecycle-results)。

## `barn plan` {#barn-plan}

在运行 `up`、`resize` 或 `recreate` 之前先运行 `plan`，看看它们会改动什么。它不改动任何虚拟机，也不下载任何东西。

```text
barn plan [node...] [flags]
```

`plan` 将有效的期望清单与已应用状态比较，报告精确的镜像、资源、逐盘动作，以及需要创建、调整资源、重建、启动或显式移除的节点。目录镜像只需本地元数据；检查具名本地镜像还需要 `qemu-img`。

退出码 `0` 表示已生成计划，其中也包括因清单遗漏节点而被阻塞的计划，因此自动化脚本必须检查 `action`、`blocked` 和各变更数组（见[计划输出](../../cli/#planning)）。显式选择节点时，未选中的节点沿用已应用定义。

别名：`pl`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-A, --arch string` | 覆盖部署的 `vm_arch`：`native`、`amd64` 或 `arm64`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-C, --cpu string` | 缩放前的基础 vCPU 数，整数 1–256；最终 CPU 数同样不超过 256；覆盖 `BARN_CPU` | 1.2.0 |
| `-D, --disk string` | 根盘绝对容量，不小于基础镜像虚拟容量；裸整数单位为 GiB；覆盖 `BARN_DISK` | 1.2.0 |
| `-f, --file string` | 期望清单；默认使用发现的清单，其次为已应用状态 | 1.1.0 |
| `-I, --image string` | 覆盖所选节点的 `vm_image/vm_version`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-M, --mem string` | 缩放前的基础内存，最少 512 MiB；裸整数单位为 MiB；覆盖 `BARN_MEM` | 1.2.0 |
| `-r, --repo string` | 镜像仓库 URL 或目录；覆盖 `$BARN_REPO` | 1.1.0 |
| `-S, --scale string` | 整数 1–256，只放大基础 CPU 与内存，磁盘不缩放；覆盖 `BARN_SCALE` | 1.2.0 |
{.wide .expand}

```bash
barn plan
barn plan -f pigsty.yml meta
barn --json plan -I d13 -A amd64
```

## `barn up` {#barn-up}

`up` 是日常最常用的命令：创建缺失的节点，启动已停止的节点，补完尚未完成的客机配置，健康运行的虚拟机则保持运行。

```text
barn up [node...] [flags]
```

默认情况下，`up` 通过管理 SSH 校验就绪标记，重查网络与共享挂载，刷新宿主 SSH 别名、客机主机名和控制节点 SSH 配置。非致命的客机配置问题记录在 `warnings` 中。传入 `--no-wait` 可跳过等待。启用[自动同步](../time/#startup)时，两种方式都会在后台检查时钟。

第一次在交互终端运行时，`up` 会准备缺失的宿主依赖；既没有清单也没有已应用部署时，还会生成 `meta`。脚本应先运行 [`setup --yes`](../setup/#barn-setup)。

`up` 从不应用已变更的节点定义：CPU、内存或根盘扩容用 `resize`，其他变更用 `recreate`。从清单中删掉的节点会一直保留，直到你用 `destroy` 删除。`--rollback` 只清理本次运行中准备失败留下的、尚未提交且可安全回收的制品。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-A, --arch string` | 覆盖部署的 `vm_arch`：`native`、`amd64` 或 `arm64`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-C, --cpu string` | 缩放前的基础 vCPU 数，整数 1–256；最终 CPU 数同样不超过 256；覆盖 `BARN_CPU` | 1.2.0 |
| `-D, --disk string` | 根盘绝对容量，不小于基础镜像虚拟容量；裸整数单位为 GiB；覆盖 `BARN_DISK` | 1.2.0 |
| `-f, --file string` | 期望清单；默认使用发现的清单，其次为已应用状态 | 1.1.0 |
| `-I, --image string` | 覆盖所选节点的 `vm_image/vm_version`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-M, --mem string` | 缩放前的基础内存，最少 512 MiB；裸整数单位为 MiB；覆盖 `BARN_MEM` | 1.2.0 |
| `--mirror` | 使用中国官方源 repo.pigsty.cc；`--repo` 优先 | 1.1.0 |
| `-n, --no-wait` | QEMU 运行后即返回，不等待客机启动 | 1.1.0 |
| `-p, --parallel int` | 节点并发：省略时为 max(1, 逻辑 CPU 数 - 2)；0 表示所选节点全部并发；正整数为上限 | 1.2.0 |
| `-r, --repo string` | 镜像仓库 URL 或目录；覆盖 `--mirror` 与 `$BARN_REPO` | 1.1.0 |
| `--rollback` | 清理准备失败的节点留下的可安全回收的制品 | 1.1.0 |
| `-S, --scale string` | 整数 1–256，只放大基础 CPU 与内存，磁盘不缩放；覆盖 `BARN_SCALE` | 1.2.0 |
{.wide .expand}

```bash
barn up
barn up -f pigsty.yml meta
barn up --mirror --rollback
barn up meta --no-wait
```

## `barn start` {#barn-start}

在任意目录下用 `start` 启动已经存在的节点：它读取已应用状态而不是清单，也从不创建节点。

```text
barn start [node...] [flags]
```

默认情况下，`start` 等待 SSH 就绪。`--no-wait` 可跳过等待，两种方式都会按策略触发后台校时。要补做未完成的客机配置，请用 `up`。某个共享目录不可用时只影响对应节点，其他独立节点继续启动。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-n, --no-wait` | QEMU 运行后即返回，不等待客机启动 | 1.1.0 |
| `-p, --parallel int` | 节点并发：省略时为 max(1, 逻辑 CPU 数 - 2)；0 表示所选节点全部并发；正整数为上限 | 1.2.0 |
{.wide .expand}

```bash
barn start
barn start meta --no-wait
```

## `barn stop` {#barn-stop}

用 `stop` 关闭节点、释放宿主 CPU 和内存；根盘、数据盘、密钥和部署状态全部保留。

```text
barn stop [node...] [flags]
```

`stop` 依据已记录的进程身份识别每台虚拟机。不传名称时停止整套 Linux 部署；macOS 虚拟机和宿主网络继续运行。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-p, --parallel int` | 节点并发：省略时为 max(1, 逻辑 CPU 数 - 2)；0 表示所选节点全部并发；正整数为上限 | 1.2.0 |
{.wide .expand}

```bash
barn stop meta
barn stop
```

## `barn restart` {#barn-restart}

用 `restart` 按节点创建时的配置原样重启。它忽略清单的修改；要让修改生效，请用 `reload`。

```text
barn restart [node...] [flags]
```

`restart` 会在停机前校验记录的启动文件，再按已应用状态停止并重新启动节点。预检会检查普通文件身份、qcow2 文件头、backing 路径、虚拟容量，以及根镜像 backing 路径仍位于当前 home。检查失败会在停机前报告，运行中的 VM 会继续运行。`--no-wait` 跳过 SSH 等待，自动校时仍由[同步策略](../time/#auto)控制。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-n, --no-wait` | QEMU 运行后即返回，不等待客机启动 | 1.1.0 |
| `-p, --parallel int` | 节点并发：省略时为 max(1, 逻辑 CPU 数 - 2)；0 表示所选节点全部并发；正整数为上限 | 1.2.0 |
{.wide .expand}

```bash
barn restart
barn restart meta --no-wait
```

## `barn reload` {#barn-reload}

编辑清单后用 `reload` 重启节点：Barn 重新读取清单，停止所选节点，再运行 `up`，新增的节点也在这一步创建。

```text
barn reload [node...] [flags]
```

`reload` 在停止任何节点之前先校验期望规格和同一套启动文件预检。需要 `resize` 或 `recreate` 的变更，以及清单中缺失的已应用节点，都会在这一步被拦下，所有虚拟机保持运行。只想按已记录的配置重启时，请用 `restart`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-A, --arch string` | 覆盖部署的 `vm_arch`：`native`、`amd64` 或 `arm64`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-C, --cpu string` | 缩放前的基础 vCPU 数，整数 1–256；最终 CPU 数同样不超过 256；覆盖 `BARN_CPU` | 1.2.0 |
| `-D, --disk string` | 根盘绝对容量，不小于基础镜像虚拟容量；裸整数单位为 GiB；覆盖 `BARN_DISK` | 1.2.0 |
| `-f, --file string` | 期望清单；默认使用发现的清单，其次为已应用状态 | 1.1.0 |
| `-I, --image string` | 覆盖所选节点的 `vm_image/vm_version`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-M, --mem string` | 缩放前的基础内存，最少 512 MiB；裸整数单位为 MiB；覆盖 `BARN_MEM` | 1.2.0 |
| `--mirror` | 使用中国官方源 repo.pigsty.cc；`--repo` 优先 | 1.1.0 |
| `-n, --no-wait` | QEMU 运行后即返回，不等待客机启动 | 1.1.0 |
| `-p, --parallel int` | 节点并发：省略时为 max(1, 逻辑 CPU 数 - 2)；0 表示所选节点全部并发；正整数为上限 | 1.2.0 |
| `-r, --repo string` | 镜像仓库 URL 或目录；覆盖 `--mirror` 与 `$BARN_REPO` | 1.1.0 |
| `--rollback` | 清理准备失败的节点留下的可安全回收的制品 | 1.1.0 |
| `-S, --scale string` | 整数 1–256，只放大基础 CPU 与内存，磁盘不缩放；覆盖 `BARN_SCALE` | 1.2.0 |
{.wide .expand}

```bash
barn reload -f pigsty.yml
barn reload meta --mirror
```

## `barn resize` {#barn-resize}

用 `resize` 修改 CPU 或内存、扩大根盘，虚拟机上的东西一样不丢：身份、磁盘和 SSH 密钥都保留。

```text
barn resize [node...] [flags]
```

目标资源来自清单、环境变量或命令行覆盖；命令行覆盖不会改写清单。支持的 CPU 与内存增加通过热插拔完成；减少资源或虚拟机无法在线接受的变更，会退回到先停机再启动。镜像、架构、数据盘、网络和共享目录的变更需要 `recreate`；新增节点用 `up`，移除节点用 `destroy`。

`-D 128GiB` 把现有根盘扩大到 128 GiB。Barn 会先运行启动文件预检，再停止 QEMU、扩展镜像、启动客机以扩展并核验最后一个普通 ext4/XFS 根分区；原本处于停止状态的虚拟机最后恢复为停止。预检失败时，运行中的 VM 会继续运行。目标只能扩大磁盘，且须按 512 字节对齐。中断后用同一目标重试。不支持缩小、LVM、加密根盘，以及根分区不是最后一个分区的情况；见[根盘扩容与恢复](../../cli/#root-disk-growth)。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-A, --arch string` | 覆盖部署的 `vm_arch`：`native`、`amd64` 或 `arm64`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-C, --cpu string` | 缩放前的基础 vCPU 数，整数 1–256；最终 CPU 数同样不超过 256；覆盖 `BARN_CPU` | 1.2.0 |
| `-D, --disk string` | 根盘绝对容量，不小于基础镜像虚拟容量；裸整数单位为 GiB；覆盖 `BARN_DISK` | 1.2.0 |
| `-f, --file string` | 期望清单；默认使用发现的清单，其次为已应用状态 | 1.1.0 |
| `-I, --image string` | 覆盖所选节点的 `vm_image/vm_version`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-M, --mem string` | 缩放前的基础内存，最少 512 MiB；裸整数单位为 MiB；覆盖 `BARN_MEM` | 1.2.0 |
| `-S, --scale string` | 整数 1–256，只放大基础 CPU 与内存，磁盘不缩放；覆盖 `BARN_SCALE` | 1.2.0 |
{.wide .expand}

```bash
barn plan -f pigsty.yml meta
barn resize -f pigsty.yml meta
barn --json status meta
```

## `barn recreate` {#barn-recreate}

`resize` 做不到的变更，例如更换镜像、架构、数据盘布局、网络或共享目录，用 `recreate`：Barn 按期望清单重建所选虚拟机。

> [!WARNING]
> `recreate` 会删除所选节点的根盘和非持久数据盘，以及其中保存的全部内容，只有兼容的持久数据盘会重新挂接。请先运行 `barn plan` 查看它会替换哪些节点；完整规则见[各操作保留哪些数据](../../../start/storage/#what-survives-each-operation)。

```text
barn recreate [node...] [flags]
```

在终端中需要输入 `recreate` 确认；脚本传入 `--yes` 或 `--force`（没有 `-y`）。

不指定节点时，`recreate` 应用整份清单；如果清单遗漏了某个已应用节点，命令会在停止任何虚拟机之前失败，此时请显式销毁该节点，或把它加回清单。只重建所选节点时，其他节点保持原样。重建成功后还会刷新 SSH 访问配置。

别名：`rc`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-A, --arch string` | 覆盖部署的 `vm_arch`：`native`、`amd64` 或 `arm64`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-C, --cpu string` | 缩放前的基础 vCPU 数，整数 1–256；最终 CPU 数同样不超过 256；覆盖 `BARN_CPU` | 1.2.0 |
| `-D, --disk string` | 根盘绝对容量，不小于基础镜像虚拟容量；裸整数单位为 GiB；覆盖 `BARN_DISK` | 1.2.0 |
| `-f, --file string` | 期望清单；默认使用发现的清单，其次为已应用状态 | 1.1.0 |
| `--force` | 跳过交互确认直接重建（无终端时必需） | 1.1.0 |
| `-I, --image string` | 覆盖所选节点的 `vm_image/vm_version`；环境变量覆盖需要 1.2.0 | 1.1.0 |
| `-M, --mem string` | 缩放前的基础内存，最少 512 MiB；裸整数单位为 MiB；覆盖 `BARN_MEM` | 1.2.0 |
| `--mirror` | 使用中国官方源 repo.pigsty.cc；`--repo` 优先 | 1.1.0 |
| `-n, --no-wait` | QEMU 运行后即返回，不等待客机启动 | 1.1.0 |
| `-p, --parallel int` | 节点并发：省略时为 max(1, 逻辑 CPU 数 - 2)；0 表示所选节点全部并发；正整数为上限 | 1.2.0 |
| `-r, --repo string` | 镜像仓库 URL 或目录；覆盖 `--mirror` 与 `$BARN_REPO` | 1.1.0 |
| `-S, --scale string` | 整数 1–256，只放大基础 CPU 与内存，磁盘不缩放；覆盖 `BARN_SCALE` | 1.2.0 |
| `--yes` | 等同于 `--force` | 1.1.0 |
{.wide .expand}

```bash
barn plan meta
barn recreate meta
barn recreate -f pigsty.yml meta --yes
```

## `barn status` {#barn-status}

在任意目录下用 `status` 查看哪些节点在运行、各节点如何配置。

```text
barn status [node...] [flags]
```

`status` 显示已记录的节点配置和实时的 QEMU 进程身份。`running` 表示已核验 VM 进程存在，并不代表 SSH 探测成功。`--verbose` 增加运行时细节；`--json` 给出节点记录、进行中操作的说明和失败信息。存在退化节点时命令以 `5` 退出，健康节点仍会列出。文本输出使用 `2c4g` 这样的紧凑 `SPEC` 值。

别名：`st`。

除 `--help` 外没有局部选项，仍可使用全局输出选项。

```bash
barn status
barn status meta --verbose
barn --json status
```

## `barn destroy` {#barn-destroy}

用 `destroy` 删除不再需要的节点，或删除整个 Linux 实验环境但保留持久数据盘，留待日后重建。

> [!WARNING]
> `destroy` 会删除所选节点的根盘和非持久数据盘；不传名称时删除所有节点的这些磁盘。持久数据盘默认保留，加 `--delete-persistent` 才会删除；`--purge` 还会连同 SSH 密钥和部署状态一起删除。见[各操作保留哪些数据](../../../start/storage/#what-survives-each-operation)。

```text
barn destroy [node...] [flags]
```

在终端中需要输入 `destroy` 确认；脚本传入 `--yes` 或 `--force`（没有 `-y`）。`--delete-persistent` 与 `--purge` 只能用于整套部署。镜像缓存、宿主网络和原生 Mac 虚拟机都会保留。

删除控制节点后，剩余的第一个节点成为控制节点；更新 `admin_ip` 并运行 `up`，为它配置控制 SSH 访问。

别名：`de`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `--delete-persistent` | 同时删除本部署拥有的持久数据盘 | 1.1.0 |
| `--force` | 跳过交互确认直接销毁（无终端时必需） | 1.1.0 |
| `-p, --parallel int` | 节点并发：省略时为 max(1, 逻辑 CPU 数 - 2)；0 表示所选节点全部并发；正整数为上限 | 1.2.0 |
| `--purge` | 彻底处置：同时删除持久盘、密钥与部署状态 | 1.1.0 |
| `--yes` | 等同于 `--force` | 1.1.0 |
{.wide .expand}

```bash
barn destroy meta
barn destroy --yes
barn destroy --yes --purge
```

## `barn purge` {#barn-purge}

**同时删除清理范围内由 Barn 管理的快照。** 已隔离的文件保留。要回滚节点，请改用 [`barn snapshot restore`](../snapshot/#roll-back)。

`barn purge` 和 `barn destroy --yes --purge` 会立即切断运行中 Linux 虚拟机的电源，再删除磁盘。需要让数据库等服务正常退出时，先执行 `barn stop`。

用 `purge` 从零开始：它一步删除整套 Linux 部署，不读取清单。部署状态已经不存在时，也用它删除遗留的持久数据盘。

> [!CAUTION]
> `purge` 默认立即删除，只有传入 `--ask` 才会确认：所有节点的根盘、全部持久数据盘、SSH 密钥、部署状态以及默认 SSH 配置片段。见[各操作保留哪些数据](../../../start/storage/#what-survives-each-operation)。

```text
barn purge [flags]
```

`purge` 不接受节点名，也没有 `--yes`、`-y` 或 `--force`。`--ask` 先显示删除范围，只有输入 `y` 或 `yes` 才继续，直接回车则取消。镜像缓存、宿主网络和 Mac 虚拟机都会保留。没有已应用部署时，`purge` 仍会删除 `BARN_HOME` 下遗留的部署数据，例如保留下来的持久数据盘和密钥；没有可删内容时直接成功。Barn 无法核验归属的制品会阻止删除。`--parallel` 控制清理过程中的节点并发。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `--ask` | 先显示删除范围，输入 y/yes 后才执行清除 | 1.1.0 |
| `-p, --parallel int` | 节点并发：省略时为 max(1, 逻辑 CPU 数 - 2)；0 表示所选节点全部并发；正整数为上限 | 1.2.0 |
{.wide .expand}

```bash
barn purge --ask
barn --json purge
```

## 实现依据 {#implementation}

生命周期命令见 `cmd/barn/command_lifecycle.go`，升级时沿用默认镜像的测试见 `cmd/barn/lifecycle_overrides_test.go` 中的 `TestPlanKeepsAnExistingLabsImageDefault`。

## `barn ps` {#barn-ps}

运行 `barn ps` 或 `barn status -a` 可盘点当前用户在多个 `BARN_HOME` 中的 Linux 虚拟机、残留持久盘、孤儿 QEMU 进程及 Linux SSH 配置和校时定时器的归属。`barn ps -a` 还会列出只剩镜像缓存的已登记目录。脚本可使用 `barn --json ps`。

## `barn nuke` {#barn-nuke}

**同时删除清理范围内由 Barn 管理的快照。** 已隔离的文件保留。要回滚节点，请改用 [`barn snapshot restore`](../snapshot/#roll-back)。

**直接运行 `barn nuke` 会立即给盘点出的 Linux 客机断电，并删除它们的根盘、持久数据盘和部署密钥。** 使用 `barn nuke --ask` 逐目录核对范围，输入 `y` 或 `yes` 才会执行，取消退出码为 130。清理单个目录可使用 [`barn purge`](#barn-purge)。

命令同时回收已核实身份的孤儿 QEMU，清理 Linux SSH 配置片段与校时定时器。`-p, --parallel` 控制节点并发数。镜像缓存、原生 Mac 虚拟机及宿主网络会保留。预览后目录或磁盘发生变化时，重新盘点后才能继续。[跨目录设计与验收](/zh/blog/design/global-ps-and-nuke/)
