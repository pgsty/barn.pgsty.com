---
title: "跨 BARN_HOME 的全局 Linux 实例发现与清场"
linkTitle: "全局 ps 与 nuke"
description: "为什么切换 BARN_HOME 会让共享私网 IP 和 SSH 别名互相打架，以及 barn ps 与 barn nuke 如何在不引入脆弱项目索引的前提下回收所有 Linux 虚拟机。"
date: 2026-12-09
lastmod: 2026-12-09
weight: 78
categories: [设计]
tags: [架构, 生命周期, CLI]
icon: fa-solid fa-layer-group
---

设置 `BARN_HOME` 可以隔离单套 Linux 实验环境的持久状态与短路径 QMP 套接字，自动化测试和多分支验证经常借此把 `BARN_HOME` 指向临时目录。但由于宿主固定 IP 私网与当前用户的 SSH 配置片段仍由所有 `BARN_HOME` 共用，遗忘在旧目录中的运行实例会占住私网地址，导致新环境执行 `barn up` 失败，而 `barn status` 又只能看到当前生效的那一个 `BARN_HOME`。

这项功能随 Barn 1.6.0 发布。下文记录了 2026 年 12 月 9 日的跨目录清理验收。

## 状态目录隔离后的共享宿主资源 {#shared-resources}

每个 `BARN_HOME` 独立拥有自己的 `state.json`、`nodes/`、`disks/`、`keys/`、`images/` 以及按路径哈希隔离的短路径运行时目录（`$XDG_RUNTIME_DIR/b<11位hex>/barn/<node>` 或 `/private/tmp/b<11位hex>/barn/<node>`），但以下四项 Linux 宿主与用户态集成在单账号或全机范围内只有一份：

| 共享资源 | 作用域 | 1.6.0 之前的跨 `BARN_HOME` 冲突现象 |
|---|---|---|
| 固定 IP 私网（`socket_vmnet` 或 `barn0` 上的 `10.10.10.0/24`） | 全机唯一 | `FilterRecordedAddresses` 只豁免当前 `BARN_HOME`，另一环境占用 `10.10.10.10` 时 `barn up` 只报 `10.10.10.10 already answers on port 22`，指不出占用方 `BARN_HOME`；`barn network uninstall` 也只检查当前 `BARN_HOME` |
| `~/.ssh/barn_config` | 当前 Unix 用户 | `barn up` 与 `barn purge` 直接覆盖或删除唯一的 Linux SSH 片段，不记录写入该片段的 `BARN_HOME` |
| `barn time auto`（`com.pgsty.barn.time` / `barn-time-sync.timer`） | 当前 Unix 用户 | 单个定时任务只绑定一份 `BARN_HOME_BASE64` 路径 |
| `/etc/hosts`（`# barn:begin` … `# barn:end`） | 全机唯一 | 由 `barn hosts install/uninstall` 显式管理 |
{.wide .expand}

`barn mac` 管理的原生 macOS 虚拟机不共用 Linux 私网和 `~/.ssh/barn_config`：每台 Mac 虚拟机的网络运行在各自独立的 `barn-mac-runner` 会话内，SSH 别名单独写入 `~/.ssh/barn-mac_config`。因此 `barn ps` 与 `barn nuke` 严格限定为纯 Linux QEMU 虚拟机命令，绝不停止 `barn-mac-runner`，也不会触碰 `$BARN_HOME/mac` 或 `~/.ssh/barn-mac_config`。

## 不腐烂的双源发现机制 {#dual-source-discovery}

Barn 从当前用户的进程表识别正在运行的客机，从独立账本取得已停机部署的目录。

1. **内核进程表作为活跃事实来源**：`internal/process.ListUserProcesses` 通过 Darwin `sysctl`（`kern.proc.uid` 与 `kern.procargs2`）或 Linux `/proc/<pid>/{cmdline,stat}` 直接枚举当前有效 UID 的进程，在两次完全一致的进程启动时间戳读取之间采集 NUL 分隔的 `argv`，不调用外部 `ps`。一个进程必须同时满足四项结构证据才会被识别为 Barn Linux 虚拟机：可执行文件名为 `qemu-system-*` 或使用 RHEL 系统路径 `/usr/libexec/qemu-kvm`、含有合法的 `-name <node>` 与 `-uuid <uuid>`、`-qmp` 和 `-pidfile` 位于通过 `runtimepath.Validate` 校验的受管目录、且 `-serial file:<root>/nodes/<node>/serial.log` 反推出的 `<root>` 与该运行时目录的 `b<11位hex>` 命名空间哈希完全吻合。用户手敲的原生 QEMU、Lima、UTM、Podman Machine 以及 `barn-mac-runner` 均不会命中。
2. **孤儿进程识别与回收**：当某个满足全部四项 Barn 指纹的 QEMU 进程仍在运行，但其对应的 `BARN_HOME` 或 `nodes/<node>/state.json` 已被外部手工删除时，Barn 将其标记为 `orphaned`（孤儿实例），直接从确定性的 `02:4d/02:50` 网卡 MAC 编码（`identity.AddressFromMAC`）还原出该节点占用的固定私网 IPv4，并保留其 QMP 套接字路径、PID、UUID、CPU/内存规格与原 `BARN_HOME` 路径，供 `barn ps` 展示、预检冲突归因，再由 `barn nuke` 经 QMP 身份核验 `quit` 或[进程四元组信号屏障](/zh/blog/design/identity-before-pid/)安全终止。
3. **停机部署的目录身份**。生命周期命令将目录路径和随机生成的 `.barn-home-id` 记入用户的 `homes.json`。发现阶段先核对目录身份，才会将登记路径下散落的密钥或磁盘纳入清理范围。已经消失或被替换的目录会被跳过，账本不可读会报错。查询过程只读取部署状态和账本。

## CLI 契约 {#cli-contracts}

### `barn ps` 与 `barn status --all` {#barn-ps}

```bash
barn ps
barn status -a
barn ps --all
barn --json ps
```

`barn ps`（也可通过 `barn status -a` / `barn status --all` 调用）完全只读：在全新账号下不会创建 `~/.barn` 或 `~/.ssh`。默认列出所有包含已应用部署（`running`、`stopped`、`degraded`、`broken`）、遗留持久数据盘或密钥（`residual`）以及无状态孤儿 QEMU 进程（`orphaned`）的 `BARN_HOME`，用 `*` 标出当前 Shell 生效的 `$BARN_HOME`，并在表格下方列出 `~/.ssh/barn_config` 与 `barn time auto` 当前指向的 `BARN_HOME`。传入 `barn ps --all`（`-a`）时还会一并显示仅含镜像缓存的已登记目录。

### 跨环境冲突归因与 `network uninstall` 保护 {#conflict-attribution}

在 `barn up`、`barn reload`、`barn recreate` 与 `barn network install` 的网络预检阶段，Barn 会扫描所有其他 `BARN_HOME` 中存活的 Linux 节点（包括刚拉起 QEMU、客机 `22` 端口尚未就绪的启动窗口期），在 `address.in_use` 中直接指名占用方的 `BARN_HOME`、节点名、PID 与处置命令：

```text
error: 10.10.10.10 is in use by running Barn node el10 (pid 62476) in BARN_HOME=/Users/vonng/.barn; fix: stop it with BARN_HOME=/Users/vonng/.barn barn stop el10, or discard all Linux VMs with barn nuke
```

`barn network uninstall` 改用 `GlobalDeploymentInUse`，同时核查当前 `BARN_HOME`、当前用户的全部 Barn Linux QEMU 进程、`~/.barn` 以及软账本中的所有已登记目录；只要任一环境中仍有运行中或状态无法读出的 Linux 节点，便在特权卸载前失败关闭并报出对应 `BARN_HOME`。

### `barn nuke` {#barn-nuke}

> [!CAUTION]
> `barn nuke` 默认不经询问，立即强制断电并删除当前 Unix 用户所有 `BARN_HOME` 下的全部 Linux 虚拟机、根盘、持久数据盘、部署 SSH 密钥、孤儿 Barn Linux QEMU 进程、`~/.ssh/barn_config` 以及 `barn time auto` 定时任务。需要先核对全局影响范围时请传 `--ask`，输入 `y`/`yes` 后才会执行。

```bash
barn nuke --ask
barn nuke
barn --json nuke
```

`barn nuke` 延续 `barn purge` 的确认契约：无论在终端还是管道中默认立即执行，拒绝 `--yes`、`-y` 与 `--force`（退出码 `2`）；`--ask` 下输入除 `y`/`yes` 以外的任何内容均以退出码 `130` 取消。运行中的虚拟机经 QMP 身份核验后直接发送 `quit` 断电，不等待客机 ACPI 关机。所有 `$BARN_HOME/images` 镜像缓存、Mac 虚拟机（`$BARN_HOME/mac` 与 `~/.ssh/barn-mac_config`）、`/etc/hosts`、宿主私网以及各 `BARN_HOME` 顶层目录本身均原样保留，清场全程无需 `sudo`，结束后立刻就能重新执行 `barn up`。节点目录内出现未知文件时按保守原则保留现场并返回退出码 `5`（`partial`）或 `7`（`integrity`）。

清理时，Barn 取得部署锁，逐项核对预览中的目录、节点记录、进程及磁盘身份。范围发生变化时需要重新预览。顶层 `state.json` 缺失时，Barn 从已提交的节点记录统计挂载的持久盘，清理时再据此恢复节点。同一块盘同时出现在节点记录和保留盘记录中时只计一次。盘点不完整会在确认前报错，归属不明的文件保留供检查。

## 验证依据 {#verification}

| 检查项 | 依据 |
|---|---|
| 跨平台用户进程枚举与 QEMU 四项指纹过滤 | [`internal/process/identity.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/process/identity.go)、[`internal/linuxvm/global_test.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global_test.go)（`TestListUserProcessesFindsSpawnedChildWithVerifiedIdentity`、`TestParseBarnQEMUProcessDistinguishesBarnFromForeignVMs`） |
| 软账本去腐、macOS `/tmp` 符号链接拼写对齐与 Mac/镜像隔离保护 | [`internal/state/homes.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/state/homes.go)、[`internal/linuxvm/global.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global.go)、[`cmd/barn/global_test.go`](https://github.com/pgsty/barn/blob/v1.6.0/cmd/barn/global_test.go)（`TestDiscoverAndNukeGlobalPreservesMacAndImagesWhileReapingLinuxAndOrphans`、`TestPSAndNukeAcrossMultipleBarnHomesPreserveMacAndImages`） |
| 未知文件失败关闭与部分成功汇报 | [`internal/linuxvm/global_test.go`](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global_test.go)（`TestNukeGlobalPreservesUnexpectedNodeArtifactAndReportsPartial`） |
| Apple Silicon 宿主机实测（2026-12-09） | `~/.barn` 在 `bridge100`（`10.10.10.0/24`）上运行 7 台 Linux arm64 客机（`el9`、`el10`、`d12`、`d13`、`u22`、`u24`、`u26`）时，从另一个临时 `BARN_HOME` 依次执行 `barn ps`、`barn up`（返回退出码 `6` 并准确指出 `BARN_HOME=/Users/vonng/.barn` 中的 `el10` PID `62476`）以及输入 `n` 取消的 `barn nuke --ask`（退出码 `130`），完整验证实时反查、冲突归因与范围预览，且未扰动运行中的 7 节点环境 |
| 清理范围与发现回归 | [全局生命周期回归测试](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global_regression_test.go) 覆盖目录和磁盘被替换、节点或部署状态缺失、旧路径被复用、账本损坏、跨 shell 孤儿发现及只读盘点。 |
| Linux arm64 实际清理，2026-12-09 | 在独立的嵌套 KVM 宿主上，`barn up` 从三个目录各启动一台 Debian 13 客机。保留第一套完整部署，移走第二套的部署记录和第三套的整个目录。`nuke --ask` 为前两套各列出一块持久盘，第三套只列出孤儿进程。输入 `n` 后返回 130，随后执行 `nuke` 返回 `nuked`，删除两块持久盘、回收孤儿进程并移除 Linux SSH 片段及活动的校时定时器。三个 PID 和运行时目录全部消失；两套可访问的顶层目录和镜像缓存均保留。Mac 测试文件和 `/etc/hosts` 的摘要一致，`barn0` 保留原地址，再次清理返回 `unchanged`。 |
{.wide .expand .evidence-table}
