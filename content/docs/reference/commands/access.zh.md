---
title: 客机访问与 hosts
description: 登录 Linux 客机，执行命令与脚本，读取日志，并发布 SSH 别名与 /etc/hosts 名称。
weight: 30
date: 2026-11-11
lastmod: 2026-12-02
---

这些命令从宿主访问运行中的 Linux 客机：`ssh` 和 `exec` 打开 shell 或执行单条命令，`provision` 将脚本分发到多个节点执行，`logs` 显示节点的输出。`ssh-config` 和 `hosts` 发布节点名称，让宿主上的其他工具也能访问节点。所有命令都接受[全局选项](/zh/docs/reference/commands/#global-options)；**可用版本** 列从 1.1.0 起标注各选项的可用版本（见[版本基线](/zh/docs/reference/commands/#versions)）。

## 远程命令与 `--` {#remote-commands}

`barn ssh` 和 `barn exec` 遵循同一条参数规则：先写 Barn 选项和最多一个节点名，然后是 `--`，最后是远程命令。两者的区别在于客机收到什么：

```text
barn ssh  [node] [-- command...]   # words joined into one line for the guest shell
barn exec [node] -- command...     # program and arguments passed separately
```

| | `barn ssh meta -- …` | `barn exec meta -- …` |
|---|---|---|
| 客机收到 | 一个字符串，由客机 shell 解析，与普通 `ssh` 相同 | 程序及其参数，中间没有 shell |
| 管道、`;`、`$VAR` | 可以直接用；加引号，避免被本地 shell 先处理 | 包进 `sh -c '…'` |
| 空格、引号、空参数 | 由客机 shell 重新解析 | 原样保留 |
| 不带命令 | 打开交互式登录 shell | 报错：`exec` 必须带 `--` 和命令 |
{.wide}

- **`--` 之前**：Barn 选项（如 `--json`）和一个可选的节点名。节点名必须是解析后的节点名，不能是 IP、别名或组名；未知节点名以退出码 `2` 失败。省略时选择已准备的控制节点，没有则选第一个已准备节点。
- **`--` 之后**：全部交给客机，包括第二个 `--` 以及形似 Barn 或 OpenSSH 选项的参数。第一个词不能为空。出于兼容考虑，`exec` 也接受单个带引号的字符串，并交给客机 shell 执行。
- **退出码**：Barn 以远程命令的退出码退出，客机里 `exit 17` 会让 `barn` 也以 `17` 退出。遇到非零退出码时，先确认它是否来自客机，再按 Barn [错误类别](../../cli/#exit-codes)解读。

```bash
barn ssh meta -- 'df -h /data; id'           # a shell line, quoted like plain ssh
barn exec meta -- printf '<%s>\n' 'a b' ''   # 'a b' stays one argument; '' is kept
barn exec meta -- sh -c 'uptime; id'         # shell features through sh -c
```

## `barn ssh` {#barn-ssh}

```text
barn ssh [flags] [node] [-- command...]
```

打开节点上的交互式 shell，或在节点上执行一行 shell 命令（见[参数规则](#remote-commands)）。使用 `--json` 时，会话输出写入 stderr，最终报告写入 stdout。

没有专属选项。

```bash
barn ssh
barn ssh meta
barn ssh meta -- 'df -h /data; id'
```

## `barn exec` {#barn-exec}

```text
barn exec [flags] [node] -- command...
```

在节点上执行一条命令，中间不经过 shell（见[参数规则](#remote-commands)）；脚本和智能体应使用这种形式。文本模式下客机的输出和退出码原样透传；使用 `--json` 时，报告包含 `success`、`exit_code`、`stdout` 和 `stderr`。

别名：`ex`。没有专属选项。

```bash
barn exec meta -- hostname
barn exec meta -- printf '<%s>\n' 'a b' ''
barn --json exec meta -- sh -c 'echo out; exit 17'
```

## `barn logs` {#barn-logs}

```text
barn logs [node] [flags]
```

读取节点日志；节点未能就绪时先从这里查起（见[故障排查](../../../start/troubleshooting/#a-node-did-not-become-ready)）。`--source serial`（默认）读取客机串口控制台，`qemu` 读取 QEMU 诊断信息，仅在 `--verbose` 下显示 QEMU 启动参数。这两种都针对一个节点，默认为已准备的控制节点，没有则为第一个已准备节点。`events` 读取部署级、有容量上限的 Barn 事件日志，其中包括 `setup`；它不接受节点参数，部署建立前即可读取。

`--follow` 持续输出新增内容：文本模式输出原始字节流，`--json` 输出 NDJSON，`--yaml` 输出 YAML 文档流。这里的 `-f` 表示 `--follow`，不是 `--file`。

别名：`l`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-f, --follow` | 持续读取新增日志；文本输出字节流，JSON 输出 NDJSON，YAML 输出文档流 | 1.1.0 |
| `-s, --source string` | 日志源：`serial`（默认）、`qemu` 或部署级 `events` | 1.1.0 |
{.wide .expand}

```bash
barn logs meta
barn logs meta --source qemu
barn logs --source events --follow
barn --json logs meta --follow
```

## `barn provision` {#barn-provision}

```text
barn provision [node...] [flags]
```

在运行中的节点上执行本地 Bash 脚本，例如一次性初始化或检查多个节点；不指定节点名时在全部节点上执行。Barn 通过部署中已验证的 SSH 连接流式传输脚本，客机上不留副本，并记录脚本的 SHA-256。它不会创建或启动虚拟机。

必须指定 `--script`。默认逐个节点执行，可用 `--parallel` 提高并发，但必须为正数：与生命周期命令不同，`provision` 不接受 `0`。`--timeout` 限定整个操作的时长。`--sudo` 通过 `sudo -n` 执行脚本，因此客机用户需要免密 `sudo`，官方镜像已满足。`--json` 返回 `script.sha256` 和逐节点的 `results[]`，包含 `node`、`success`、`exit_code`、`stdout` 和 `stderr`；只有部分节点失败时，退出码为 `5`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-p, --parallel int` | 正整数并发上限，默认 1；不接受 0 | 1.1.0 |
| `-s, --script string` | 必填：将此本地 Bash 脚本通过 SSH 传给所选客机执行 | 1.1.0 |
| `--sudo` | 在客机通过 `sudo -n` 执行脚本 | 1.1.0 |
| `-t, --timeout duration` | 整个操作的截止时间，正时长；默认 `1h` | 1.1.0 |
{.wide .expand}

```bash
barn provision --script ./check.sh meta
barn provision --script ./bootstrap.sh --sudo --parallel 2 --timeout 30m
```

## `barn ssh-config` {#barn-ssh-config}

```text
barn ssh-config [node...] [flags]
```

打印部署的 OpenSSH 配置片段，让普通的 `ssh`、`scp` 等 OpenSSH 工具按名称访问节点（`ssh meta`）。`barn up` 等生命周期命令会自动维护默认片段 `~/.ssh/barn_config`，所以很少需要手动运行本命令。需要查看片段、只针对部分节点，或用 `--name` 安装另一份片段时再用它。

`--install` 写入片段，并在 `~/.ssh/config` 中加一行 `Include`。`--remove` 只移除以该名称安装的片段和 `Include`，不依赖部署状态，不接受节点名，也不能与 `--install` 同时使用。如果 `~/.ssh/config` 无法安全修改（例如它是符号链接），Barn 会写好片段，并打印需要你手动加入的 `Include` 行。

别名：`sc`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-i, --install` | 安装 SSH 配置片段，并在 `~/.ssh/config` 加入一条 `Include` | 1.1.0 |
| `--name string` | SSH 别名与配置片段前缀，默认 `barn` | 1.1.0 |
| `--remove` | 移除 Barn 安装的 SSH 配置片段与 `Include` | 1.1.0 |
{.wide .expand}

```bash
barn ssh-config
barn ssh-config --install meta
barn ssh-config --install --name lab
barn ssh-config --remove --name lab
```

## `barn hosts install` {#barn-hosts-install}

```text
barn hosts install [flags]
```

SSH 别名只对 OpenSSH 工具有效。要让浏览器、`psql` 等宿主程序也能解析节点名和别名，需要把它们发布到 `/etc/hosts` 中由 Barn 管理的区块；`barn up` 不做这件事。

默认发布已应用节点的名称和别名。自 1.2.0 起，`-f pigsty.yml` 改为发布清单中的节点及 `all.vars.vm_hosts`，虚拟机尚未创建也可以执行（见[本机服务域名](../../configuration/#local-hosts)）。每次执行都替换整个区块，因此之后不带 `-f` 再执行，会删掉仅来自清单的名称。

在终端中，Barn 展示变更并询问 `Apply this /etc/hosts change? [Y/n]`。没有终端或使用 `--json`、`--yaml` 时只打印计划；`--yes` 不经询问直接执行，不过 `sudo` 仍可能要求输入密码。Barn 通过 root 所有的 helper `/opt/barn/libexec/barn-hosts-helper` 修改该文件，首次使用时安装，并按摘要校验。区块已是最新时无需提权。

别名：`i`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-f, --file string` | 发布清单节点、别名与 `vm_hosts`；无需预先创建 VM | 1.2.0 |
| `-y, --yes` | 确认并执行显示的计划；系统 `sudo` 仍可能要求密码 | 1.1.0 |
{.wide .expand}

```bash
barn hosts install --json
barn hosts install --yes
barn hosts install -f pigsty.yml --yes
```

## `barn hosts uninstall` {#barn-hosts-uninstall}

```text
barn hosts uninstall [flags]
```

从 `/etc/hosts` 中移除 Barn 管理的区块，保留其他所有行。不需要清单或部署状态。确认方式与 `hosts install` 相同，只是终端提问 `Remove the Barn block from /etc/hosts? [y/N]` 默认为否。

别名：`u`。

| 选项 | 含义 / 默认值 | 可用版本 |
|---|---|---|
| `-y, --yes` | 确认并执行显示的计划；系统 `sudo` 仍可能要求密码 | 1.1.0 |
{.wide .expand}

```bash
barn hosts uninstall --json
barn hosts uninstall --yes
```

## 实现依据 {#implementation}

[command_root.go](https://github.com/pgsty/barn/blob/v1.4.0/cmd/barn/command_root.go) · [command_access.go](https://github.com/pgsty/barn/blob/v1.4.0/cmd/barn/command_access.go) · [main.go](https://github.com/pgsty/barn/blob/v1.4.0/cmd/barn/main.go)
