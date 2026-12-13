---
title: CLI 契约
description: 所有 Barn 命令共享的输出模式、JSON/YAML 结构、退出码、确认提示、生命周期结果与恢复规则。
weight: 20
icon: fa-solid fa-terminal
aliases: [/docs/reference/json-api/]
lastmod: 2026-12-13
---

所有 `barn` 命令遵循同一套输出、确认提示与退出码规则，脚本可以用同一种方式处理它们。本页定义这些规则；各命令的语法与参数见[命令参考](../commands/)，原生 Mac 虚拟机的契约见 [Mac 参考](../mac/)。
{#commands}

```text
barn [--json|--yaml] [-v|--verbose] <command> [flags] [node...]
```

各命令页面列出了自己的短别名（`barn st` 即 `barn status`）；`network` 命令组另有别名 `n` 与 `net`。

## 输出模式 {#output-modes}

结果写入 stdout，其余一切写入 stderr，所以重定向 stdout 只会拿到结果。

| 模式 | stdout | stderr |
|---|---|---|
| 文本（默认） | 结果与后续提示（`connect:`、`retry:`、`next:`） | 实时进度、确认提示、`error:` 行 |
| `--json` 或 `--yaml` | 一份 JSON 或 YAML 文档：命令自己的报告，或一个[失败对象](#structured-failures) | 进度与诊断信息 |
| `-v`、`--verbose` | 不变 | 追加有限长度的诊断日志 |
{.wide .expand}

文本模式下，在终端上持续一秒及以上的操作会在 stderr 上反复重绘一张实时表格（`NAME ADDRESS STATE MESSAGE`、`ITEM STATE MESSAGE` 或 `IMAGE STATE MESSAGE`），表格下方是以 `[DONE]`、`[FAILED]` 或 `[CANCELLED]` 结尾的完成行。stdout 与 stderr 都是终端且未开启 `--verbose` 时，完成后的表格原地保留，stdout 只追加后续提示。

有两种情况例外：`logs --follow` 在 `--json` 下输出 NDJSON 流，在 `--yaml` 下输出 YAML 文档流；结构化模式下的交互式 `ssh` 把会话输出写到 stderr，stdout 只有最终报告。

`--json` 与 `--yaml` 只有长格式，且互斥；`BARN_OUTPUT` 可设置默认值。展示类参数可以放在命令前后，但必须位于远端命令的 `--` 之前。不带命令执行 `barn --json` 会在 `actions[]` 中返回建议的后续命令。

## 退出码 {#exit-codes}

先检查退出码，再解析输出。

| 代码 | `error` | 含义 |
|---:|---|---|
| `0` | | 成功（包含客机已就绪但带有非致命 `warnings[]` 或 `repairs[]` 的情形） |
| `1` | `runtime` | 命令已执行但运行失败（外部工具、网络下载或客机操作失败） |
| `2` | `usage` | 命令行语法有误、缺少配置文件，或清单/镜像选择器无效 |
| `3` | `capability` | 宿主缺少必需工具、未配置好 Barn 网络或缺少执行权限 |
| `4` | `conflict` | 当前部署状态不允许该操作，或另一个 `barn` 进程正持有部署锁 |
| `5` | `partial` | 节点级批处理部分或全部失败；请检查 `failures[]`，已成功的节点保持不变 |
| `6` | `resource` | 宿主 IP、端口、网段或磁盘路径已被占用 |
| `7` | `integrity` | 摘要、镜像目录签名或签名 revision、实例身份或文件属主校验未通过 |
| `130` | `cancelled` | 操作被 `SIGINT`/`SIGTERM` 中断，或在交互提示中拒绝确认 |
{.wide .expand}

- **`ssh` 与 `exec`** 原样返回远端命令的退出码，文本输出、JSON `exit_code` 与进程退出码三者一致。`255` 既可能是 OpenSSH 连接失败，也可能是远端命令自己返回了 `255`。
- **部署锁**：另一个 `barn` 进程持有部署锁时，修改类命令最多等待 10 分钟并指出持锁者，超时后以退出码 `4` 和 `reason: "deployment_busy"` 退出。只读与访问类命令（`status`、`ssh`、`exec`、`ssh-config`、`hosts`）不等待锁；`status` 展示最近一次提交的状态，并在 `note` 中注明正在进行的操作。
- **镜像目录信任**：镜像目录签名缺失或无效时返回 `reason: "catalog_signature"`；镜像目录复用已接受或内置的 revision 号但字节不同时返回 `reason: "catalog_equivocation"`。读取缓存签名时遇到权限或 I/O 错误属于运行时错误（退出码 `1`）。

## 结构化失败 {#structured-failures}

在 `--json` 或 `--yaml` 模式下，有专属报告结构的命令（`doctor`、`network`、`provision`、生命周期命令以及 `ssh`/`exec`）即使失败也输出自己的报告，例如 `exec` 返回 `success`、`exit_code`、`stdout` 与 `stderr`。在生成报告之前就失败的命令改为输出一个失败对象：

| 字段 | 出现条件 | 含义 |
|---|---|---|
| `error` | 总是 | [退出码表](#exit-codes)中的错误类别 |
| `message` | 总是 | 可读的错误说明 |
| `reason` | 已知时 | 供自动化使用的稳定 snake_case 原因 |
| `next` | 已知时 | 建议执行的下一条命令 |
| `operation_id` | 已分配时 | 用于关联 `barn logs --source events` |
| `command` | 外部程序失败时 | `name`、`argv`、`exit_status`、`signal`、`timed_out`、`stderr` |
| `failures`、`rolled_back` | 生命周期批处理以 `5` 退出时 | 失败节点与已回滚的准备产物，含义同[生命周期结果](#lifecycle-results) |
{.wide .expand}

Linux 命令常见的 `reason`：

| `reason` | `error` | 原因与通常的下一步 |
|---|---|---|
| `no_inventory` | `usage` | 当前目录没有清单：执行 `barn init`，或传入 `-f` |
| `unknown_node` | `usage` | 选择器不是清单或部署中的节点名 |
| `unknown_image` | `usage` | 当前镜像目录中没有该镜像选择器 |
| `qemu_missing` | `capability` | QEMU 缺失或不可用，`next` 给出修复方法 |
| `network_absent` | `capability` | 尚未安装 Barn 网络：执行 `barn setup` |
| `sudo_unavailable` | `capability` | `sudo` 失败，或在 stdin 不是终端时需要密码 |
| `no_deployment` | `conflict` | `BARN_HOME` 中没有已应用的部署：执行 `barn up` |
| `node_not_running` | `conflict` | 节点已停止：执行 `barn start <node>` |
| `resize_required` | `conflict` | 漂移需要用 `barn resize` 应用 |
| `recreate_required` | `conflict` | 漂移需要先 `barn plan`，再 `barn recreate <node>` |
| `nodes_removed` | `conflict` | 清单遗漏了已有节点，见[生命周期结果](#lifecycle-results) |
| `deployment_changed` | `conflict` | `recreate` 预检期间已应用状态发生变化，请检查后重试 |
| `deployment_busy` | `conflict` | 另一条命令持锁已达 10 分钟 |
| `interrupted_transition` | `conflict` | 命令中断后节点仍处于过渡状态，请执行 `next` 给出的命令 |
| `hosts_name_taken` | `conflict` | `/etc/hosts` 在 Barn 管理块之外已映射了该名称 |
| `disk_full` | `resource` | 宿主磁盘空间耗尽 |
| `image_integrity` | `integrity` | 缓存或下载的镜像未通过校验 |
{.wide .expand}

命令行本身的错误，例如未知参数或只输入命令组而不带子命令（`barn image`），以退出码 `2` 和 `error: "usage"` 返回。

文本模式下，失败时 stderr 先打印 `error: <message>`，再附上失败外部程序最后几行 stderr，已知时还会给出 `next:` 命令。`ssh` 或 `exec` 中的远端命令失败时，只显示远端命令自己的输出，不加 `error:` 行。设计理由见 [CLI 契约](/zh/blog/design/cli-contracts/)。

## 确认提示与脚本 {#prompts-and-scripts}

修改宿主或删除数据的命令在 stdin 为终端时请求确认，在脚本中则从不等待输入：

| 命令 | stdin 是终端 | stdin 不是终端 |
|---|---|---|
| `recreate`、`destroy` | 列出将被替换或删除的节点，要求输入命令名确认；输入其他内容则以 `130` 取消。`--yes` 或 `--force` 跳过确认 | 未传 `--yes` 或 `--force` 时以退出码 `2` 拒绝（没有 `-y`） |
| `snapshot restore`、`snapshot delete`、`snapshot quarantine` | 查看计划，按提示输入确认词。覆盖持久盘需要单独确认。 | 传 `--yes`，恢复涉及持久盘时另加 `--restore-persistent`。预览请单独使用 `--dry-run`。 |
| `setup` | 展示计划并询问一次 | 必须传 `--yes`，否则退出码 `2`；`--dry-run` 只预览，且不能与 `--yes` 同用 |
| `network`、`hosts` 的 `install`/`uninstall` | 展示特权操作计划并询问（`install` 默认是，`uninstall` 默认否）；使用 `--json`/`--yaml` 时只预览 | 打印计划并以 `0` 退出，不做任何更改；请传 `--yes`，或检查报告中的 `applied` |
| 缺少宿主依赖或网络时的 `up`、`start`、`restart`、`reload` | 像 `setup` 一样展示宿主准备计划并询问一次；既无清单也无部署时，交互式 `up` 还会先生成 `meta` | 只报告缺少什么；请先执行 [`barn setup --yes`](../commands/setup/#barn-setup) |
{.wide .expand}

特权步骤通过 `sudo` 执行，确认之后 `sudo` 仍可能要求输入密码；需要密码而 stdin 不是终端时，命令以 `sudo_unavailable` 失败。在 Linux 上，若宿主还有其他链路，或无法确认 networkd 只由 Barn 使用，`network uninstall` 会保留全局 networkd 单元状态：计划中报告 `preserve_networkd`，执行后的报告在 `checks.networkd` 中说明原因。

`barn purge` 默认从不询问；只有传入 `--ask` 时才展示节点列表与删除范围，并接受 `y`/`yes`，输入 `n`/`no`、空行或 EOF 则以 `130` 取消。它不接受 `--yes`、`-y` 或 `--force`。没有部署时，`purge` 与整套部署的 `destroy` 都会正常成功，且 `purge` 仍会删除 Barn 归属元数据完好的遗留持久盘；无法核验身份的遗留目录会阻止删除。部署状态缺失时，`destroy --force --delete-persistent` 与 `destroy --force --purge` 会提示改用 `barn purge`。

## 参数约定 {#flag-conventions}

- 在 Linux 命令中，`-f` 表示 `--file`（`barn logs -f` 例外，表示 `--follow`），`-n` 表示 `--no-wait`（`barn mac logs -n` 设置行数），`-d` 表示 `--dry-run`。
- 安全与仓库相关参数只有长格式：`--ask`、`--mirror`、`--force`、`--rollback`、`--remove`、`--allow-downgrade`、`--sudo`、`--delete-persistent`、`--purge`。
- 只有命令选项表列出 `-y` 时才能使用它；在 `destroy` 与 `recreate` 中，`--yes` 等同于 `--force`。
- `-f`、`--script`、本地 `--repo`、`image import` 的源文件以及 `repo` 根目录等路径参数接受相对路径、`~/` 与符号链接。
- 规格参数（`-I`、`-A`、`-C`、`-M`、`-S`、`-D`）及其环境变量遵循[规格覆盖](../configuration/#specification-overrides)。
{#important-flags}

## 生命周期结果 {#lifecycle-results}

不带节点参数时，生命周期命令作用于全部托管节点；`ssh`、`exec` 与单节点 `logs` 默认选择已准备好的控制节点，控制节点未就绪时选择第一个已准备好的节点。选择器必须是解析后的节点名（如 `meta`），不接受 IP 地址、分组名或 `vm_alias`。命令读取哪份清单见[发现顺序](../configuration/#discovery)。

生命周期命令（`up`、`start`、`stop`、`restart`、`reload`、`resize`、`recreate`、`status`、`destroy`、`purge`）返回一份报告：

| 字段 | 内容 |
|---|---|
| `nodes[]` | 每个节点的 `name`、`address`、`state`（如 `running` 或 `stopped`）、`ready`、`image`、`cpus`、`memory_bytes`、`root_disk_bytes`、`runtime`、`guest_arch`、`accelerator`、`ssh_host`、`ssh_port`、`pid`、`error` |
| `nodes[].warnings[]` | 非致命的客机问题，每项包含 `stage` 与 `detail` |
| `nodes[].repairs[]` | Barn 已完成的恢复动作，例如重置损坏的数据盘 |
| `warnings[]` | 部署级警告，包含 `code`（`ssh_config`、`time_sync`、`guest_metadata`、`event_log`）、`message`、`detail`、`next` |
| `failures[]` | 失败节点，包含 `node`、`stage`、`error` 及可选的 `reason` |
| `rolled_back[]` | `--rollback` 清理了未提交准备文件的节点 |
| `resources[]` | 每个节点的 `base_cpu`、`base_memory_bytes`、`scale`、`root_disk_bytes`、有效 `cpus` 与 `memory_bytes`，以及各值的来源 `sources` |
| `operation_id`、`spec_hash`、`note`、`ssh_config` | 事件日志关联 ID、已应用规格哈希、并发操作说明、SSH 配置片段的处理结果 |
{.wide .expand}

各命令具体改变什么见 [Linux 生命周期](../commands/lifecycle/)，哪类变更需要哪条命令见[漂移](../configuration/#drift)。漂移需要破坏性变更时，`up` 与 `reload` 以退出码 `4`（`conflict`）退出，并提示先执行 `barn plan`，再执行 `barn recreate <node>` 或 `barn destroy <node>`。清单遗漏已有节点时，不带节点参数的 `recreate` 会在任何虚拟机停机之前拒绝执行（`reason: "nodes_removed"`，退出码 `4`）：请用 `barn destroy <node>` 删除该节点，或把它加回清单。Barn 会在销毁锁内再次核对范围；若这期间已应用状态发生变化，`recreate` 以 `reason: "deployment_changed"` 退出。

删除控制节点后，剩余的第一个节点接任控制节点。请把 `admin_ip` 改为该节点，再执行 `barn up` 安装它的控制 SSH 访问（`--no-wait` 会推迟这一步）；在此之前，仍把已删除节点设为控制节点的清单属于角色漂移，`up` 会拒绝执行。要恢复原节点，请把它作为普通节点重新加入。接任节点存在无法完成的准备记录时，Barn 会在删除任何内容之前拒绝删除控制节点，并在错误中指出接任节点。

### 计划 {#planning}

`barn plan` 是只读命令，即使 `action` 为 `resize`、`recreate` 或 `blocked-removal` 也以 `0` 退出。脚本应读取 `action`，`create`、`resize`、`recreate`、`start`、`missing` 数组，以及可选的 `blocked` 说明。计划从不下载镜像；镜像目录中的镜像只需本地元数据，`local-*` 镜像还会用 `qemu-img` 检查。

### 就绪 {#readiness}

Barn 通过管理 SSH 读取 `/var/lib/barn/ready.json`。节点名、代次和规格哈希与已应用的状态相符后，客机就绪。非致命的配置问题记入 `nodes[].warnings`，已完成的修复记入 `nodes[].repairs`。再次运行 `barn up` 即可更新客机助手并重试未完成的配置，虚拟机保持运行。

`--no-wait` 会在 QEMU 启动后返回。稍后执行 `barn up` 可等待 SSH 就绪、检查[数据盘](../../start/storage/#when-barn-resets-a-data-disk)并刷新客机的 `/etc/hosts`。在 Barn 1.7.0 中，开启[自动校时](../commands/time/#auto)后，即使指定 `--no-wait`，Barn 也会在后台检查时钟。启动成功时，校时可能仍未完成。如果下一步依赖准确时间，请等 SSH 就绪后执行 `barn time sync`。

### 节点失败 {#node-failures}

批处理中部分节点失败时，Barn 保留已成功的节点，以退出码 `5` 退出，并按 `N of M node(s) failed: <node> (<stage>: <error>); ...` 汇总每个失败。阶段包括 `prepare`、`start`、`readiness`、`bootstrap`、`guest-setup`、`stop` 与 `status`。遇到 `readiness` 或 `bootstrap` 失败时，请查看 `barn logs <node>`，并参考[节点未就绪](../../start/troubleshooting/#a-node-did-not-become-ready)。

### 状态 {#status}

`barn status` 读取记录的状态与 QEMU 进程的实时身份：`running` 表示进程存活，并不代表客机 SSH 可用。它会标注 TCG 软件模拟；在 Apple Silicon 上存在 Mac 虚拟机时，还会附加 `mac: <names>; barn mac ls`。`--verbose` 额外显示 SSH 转发端口、架构、加速器与 QEMU PID。节点异常时（包括在线 `resize` 在热插拔后中断，即 `stage: "resize"`、`reason: "resize_incomplete"`），`status` 仍列出健康的节点，同时填写 `failures[]` 并以 `5` 退出。

### SSH 配置 {#starting-and-ssh-configuration}

`up` 与 `recreate` 会重写 Barn 的宿主 SSH 配置片段（`~/.ssh/barn_config`）、客机 `/etc/hosts` 与控制节点 SSH 条目；`start` 和 `restart` 刷新 SSH 别名；单节点 `destroy` 删除该节点的条目；整套部署的 `destroy` 删除整个片段。`~/.ssh/config` 无法更新，或者它是符号链接或硬链接（Barn 从不修改这类文件）时，Barn 仍会写好 `~/.ssh/barn_config`，打印需要你手动添加的 `Include` 行，记录一条 `ssh_config` 警告，并以 `0` 退出；`barn ssh` 照常可用。控制节点上由 Barn 管理的 SSH 条目接受更换后的主机密钥，不写入 `known_hosts`，因此重建后的节点依然可达，你自己添加的 SSH 条目也会保留。

### 生命周期并发 {#lifecycle-concurrency}

`up`、`start`、`stop`、`restart`、`reload`、`recreate`、`destroy` 与 `purge` 最多同时处理 `max(1, 逻辑 CPU 数 - 2)` 个节点（1.2.0 起；1.1.0 最多使用四个工作线程）。`--parallel/-p` 可针对单次执行调整：

```bash
barn up -p 0                      # 所选节点全部同时处理
barn up --parallel 8
barn start -p 1                   # 串行
barn restart meta node-1 -p 2
```

并发上限作用于磁盘准备、启动与停机；状态提交与产物删除保持原有顺序，磁盘准备全部完成后才进入启动阶段。一个启动工作线程会一直占用到客机通过 SSH 就绪检查；使用 `--no-wait` 时，则占用到 QEMU 启动且进程身份核验通过。大于 16 的值同样有效，超过节点数的值不会创建多余的工作线程，负数会被拒绝，Barn 给出的重试命令会保留该值（包括 `0`）。`provision --parallel` 有自己的默认值 `1`。

### 根盘扩容 {#root-disk-growth}

```bash
barn resize -D 128GiB meta
BARN_DISK=128GiB barn resize meta
```

`-D` 是绝对目标容量。扩容需要停机：运行中的节点完成后恢复运行，已停止的节点会临时启动以完成检查与扩展，之后再次停止。重复已完成的目标不会改动磁盘，也不会重启虚拟机；更小的目标直接失败。根盘必须使用 512 字节逻辑扇区，且末尾是 GPT 或 MBR 主分区布局中的普通 ext4/XFS 分区；LVM、加密设备、后面还有分区或客机缺少工具时，会在修改镜像之前失败。根盘数据、虚拟机 UUID 与 SSH 密钥保持不变，数据盘不会被扩容。

Barn 会记录恢复阶段，并在完成前核对镜像、客机磁盘、分区与文件系统的容量。失败后 `status` 会显示 `root-resize` 警告：修复报告的问题后重复同一个 `resize -D` 目标即可。已扩大的镜像不会为撤销未完成的扩展而缩小。请把 `vm_disk` 更新为新容量，否则下次执行会报告漂移。实现与实测见[根盘扩容验收](/zh/blog/design/root-disk-growth/)。

### SPEC 显示 {#vm-specification-flags}

节点表格在 `SPEC` 列显示有效 CPU 与内存，如 `1c2g`、`2c4g`、`8c16g`：`c` 表示 vCPU，`g` 表示 GiB，因此 1536 MiB 显示为 `1.5g`，512 MiB 显示为 `0.5g`。不是整 MiB 的内存以 `b` 显示精确字节数，未知规格显示 `-`。计划以 `2c4g → 4c8g` 显示变更，根盘容量单独放在 `ROOT` 列。

`status` 与完成结果显示已应用的资源，`plan`、`validate` 与 `setup` 显示期望的资源。倍数不为 1 时，输出会说明基础值、倍数、结果与来源；加上 `--verbose` 时，倍数为 1 也会说明。JSON 在 `resources[]` 中保留数值形式的 CPU 数与字节容量，脚本无需解析 `SPEC`。设置这些值的参数见[规格覆盖](../configuration/#specification-overrides)。

## 中断与恢复 {#recovery-and-interrupted-operations}

- **取消**：命令被取消时，Barn 向正在运行的外部程序发送 SIGTERM（`sudo` 会转发给特权命令），并最多等待 10 秒，让该进程及其继承的输出管道结束。忽略 SIGTERM 的后代进程需要外部监管。
- **故障隔离**：执行 `up` 或 `start` 时，宿主共享目录缺失或新节点准备失败只影响该节点，其他独立的已停止节点照常启动；命令以 `5` 退出，并给出保留 `-f`、`--repo` 及其他参数的重试命令。
- **中断的状态转换**：记录的 QEMU PID 被无关进程复用时，节点标记为 `stopped`；`stop` 中断但虚拟机仍在运行时，节点标记为 `running`。在线 `resize` 在修改过程中中断后，`status` 报告 `resize_incomplete`：请重试 `barn resize <node>` 或执行 `barn restart <node>`。其他中断的转换会打印恢复命令（`destroy` 可直接处理），首次 `up` 失败后，下一次执行会自动回滚未提交的事务日志产物。
- **事件日志**：`setup` 与随后的生命周期执行共用一个 `operation_id`。即使 `setup` 在部署创建之前就失败，也可以用 `barn logs --source events --json` 查看有限长度的阶段日志，其中不含敏感参数与凭据；`setup --dry-run` 不写日志。
- **遗留的持久盘**：先前删除的节点留下的持久盘不会阻止销毁其余节点；要删除它们，请执行 `destroy --delete-persistent` 或 `purge`。
- **macOS 上的 setup**：`setup` 先完成 Homebrew 查找或安装以及固定版本 `socket_vmnet` 的下载，最后才请求管理员权限，因此下载耗时不会让先前的 `sudo` 凭据过期，下载失败也不会白白弹出密码提示。

## 日志与环境变量 {#logs-and-environment}

`barn logs` 默认读取客机串口控制台；`--source qemu` 读取 QEMU 诊断输出，`--source events` 读取部署级事件日志。`--follow` 在文本模式下流式输出原始字节，在 `--json` 下输出 NDJSON，在 `--yaml` 下输出 YAML 文档。只有加上 `--verbose` 才会显示 QEMU 启动参数。

| 环境变量 | 用途 |
|---|---|
| `BARN_HOME` | 私有状态目录（默认 `~/.barn`），每个目录对应一套 [Linux 部署](../configuration/#discovery)；接受相对路径、`~/` 与目录符号链接，但不能是 `/` 或用户主目录。跨工作目录使用时建议设为绝对路径 |
| `BARN_IMAGE/BARN_ARCH/BARN_CPU/BARN_MEM/BARN_SCALE/BARN_DISK` | VM 规格覆盖，命令行参数优先；只有接受对应字段的命令才读取，详见[规格覆盖](../configuration/#specification-overrides) |
| `BARN_REPO` | 默认镜像仓库 URL 或路径；可被 `--mirror` 与 `--repo` 覆盖 |
| `BARN_OUTPUT` | 默认输出格式（`text`、`json` 或 `yaml`）；可被 `--json`/`--yaml` 覆盖 |
| `BARN_VERBOSE` | 诊断输出的布尔默认值；可被 `-v`/`--verbose` 覆盖 |
| `BARN_VMNET_ARCHIVE` | macOS `setup` 使用的本地固定版本 `socket_vmnet` 归档路径；接受相对路径、`~/` 与符号链接（仍校验 SHA-256） |
| `NO_COLOR` | 设为任意非空值即禁用 ANSI 颜色 |
{.wide .expand}

`BARN_OUTPUT` 或 `BARN_VERBOSE` 取值无效、又没有被对应参数覆盖时，所有命令都以退出码 `2`（`usage`）退出；`--help` 始终可用。

## SSH 透传与命令补全 {#ssh-passthrough-and-completion}

`barn ssh` 和 `barn exec` 的参数顺序是：Barn 选项和可选的节点名，然后是 `--`，最后是远程命令；`barn` 以远程命令的退出码退出。`ssh` 把整条命令作为一个字符串交给客机 shell，`exec` 原样传递程序名和各个参数。完整规则和示例见[远程命令与 `--`](../commands/access/#remote-commands)。

`barn completion bash|zsh|fish|powershell` 输出对应 shell 的补全脚本（Bash 用户升级后可执行 `source <(barn completion bash)` 重新加载）。补全覆盖命令、别名、模板、镜像别名、参数的枚举值、`-f` 的 YAML 文件，以及当前清单或已应用状态中的节点名，并在 `--` 之后不再提示 Barn 参数。
