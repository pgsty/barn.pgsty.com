---
title: 自动化与客机脚本
linkTitle: 自动化
description: 准备无人值守实验环境，检查 JSON 结果，并在选定客机内运行可重复执行的脚本。
weight: 60
lastmod: 2026-12-03
icon: fa-solid fa-gears
---

Barn 命令加上 `--json` 即输出 JSON，并返回有文档约定的退出码，CI 任务和 AI 代理无需终端就能驱动实验环境。本页先给出一套完整的无人值守流程，再说明脚本需要检查什么，以及如何在客机内执行命令。请始终以拥有该部署的 Unix 用户执行命令，并且每次使用相同的 `BARN_HOME` 和 `-f <清单>`。

## 端到端运行实验环境 {#run-a-lab-end-to-end}

这个示例使用专用 CI 账号，同一宿主上每次运行一个实验环境。`BARN_HOME` 隔离虚拟机状态，宿主私网和该账号的 SSH 别名由运行中的任务共用。

```bash {title="ci-lab.sh"}
#!/usr/bin/env bash
set -euo pipefail
export BARN_HOME="$HOME/.barn-ci"      # 专供此 CI 实验环境使用
trap 'barn purge' EXIT                 # 任务结束时丢弃实验环境，失败时也一样

barn validate -f barn.yml              # 纳入版本控制、锁定 vm_image 的清单
barn setup -f barn.yml --yes           # 安装宿主软件包和 Barn 网络
barn up -f barn.yml --json > up.json   # 任一节点失败即返回非零
jq -e '
  ((.warnings // []) | length == 0) and
  (.nodes | length > 0 and all(.ready and
    ((.warnings // []) | length == 0) and
    ((.repairs // []) | length == 0)))
' up.json

barn exec meta -- hostname
barn provision --script ./check-lab.sh --json > provision.json
```

1. `barn setup --yes` 直接接受宿主准备计划，不再询问。它要求 `sudo` 无需输入密码（已缓存凭据或配置了 `NOPASSWD` 规则）；具体安装内容见 [`barn setup`](../../reference/commands/setup/#barn-setup)。
2. 有节点失败时 `barn up` 返回非零。Barn 经管理 SSH 核对节点的就绪标记。客机带警告时 `up` 仍可成功，示例中的 `jq` 会检查命令级 `warnings` 以及各节点的 `warnings` 和 `repairs`。
3. `barn exec` 和 `barn provision` 在客机内执行命令和脚本，见[下文](#run-single-commands-or-batch-scripts)。
4. `barn purge` 不经询问删除当前 `BARN_HOME` 中的部署，包括持久数据盘和密钥。镜像缓存保留，下次运行无需重新下载。想保留持久数据盘时改用 `barn destroy --yes`。
{.steps}

## 准备可预测的实验环境 {#prepare-a-predictable-lab}

把清单纳入版本控制，并将 `vm_image` 锁定到精确版本，例如 `vm_image: d13@20261123.2671.1`；`d13:stable` 这样的频道在 `barn update` 之后可能指向新镜像。始终传入 `-f`，这还能防止首次 `setup` 把未修改过的生成模板挪到别的子网。使用自定义镜像仓库时，先运行 `barn update --repo URL`，再给 `setup` 和 `up` 传入相同的 `--repo`。

编写并检查清单，然后预览宿主变更：

```bash
mkdir -p ~/barn-lab
cd ~/barn-lab
release=$(barn --json image info d13 | jq -er '.entry.release')
barn init dual -I "d13@$release"
barn version
barn validate -f barn.yml
barn plan -f barn.yml
barn setup -f barn.yml --dry-run
```

`barn init [模板] --image <引用>` 把镜像写入 `all.vars.vm_image`，所有节点使用同一个镜像；引用可以是别名（`el9`）、频道（`d13:stable`）或版本（`d13@20261123.2671.1`）。`barn init full -I d13 -A amd64` 同时保存镜像和架构。`barn setup [模板] --image` 用法相同，但只在生成模板时有效。

在 `validate`、`plan`、`up`、`reload`、`recreate` 和 `resize` 上，`--image/-I`、`--arch/-A`、`--cpu/-C`、`--mem/-M`、`--scale/-S` 和 `--disk/-D` 只覆盖本次调用的清单取值。每个值依次取自命令行参数、非空的 `BARN_*` 环境变量、清单和默认值，因此 `plan` 与实际应用计划的命令要使用相同的参数和环境：先 `barn plan -f barn.yml -I d13 -A arm64 --json`，再 `barn up -f barn.yml -I d13 -A arm64`。已有虚拟机更换镜像或架构需要 `recreate`（见[镜像与架构](../../reference/configuration/#image-and-architecture)）。

没有终端时，`up`、`start`、`restart` 和 `reload` 不会自行准备宿主，只报告缺少什么并失败退出。请先运行 `barn setup --yes`。

## 结合退出码校验 JSON 结果 {#validate-json-output-alongside-the-exit-code}

Barn 把 JSON 或 YAML 结果写到 `stdout`，诊断信息写到 `stderr`。默认等待模式下，`barn up` 会通过管理 SSH 核对每个所选节点的就绪标记。即使附加数据盘、Virtio-9p 共享或节点间 SSH 配置等可选阶段报告了限制（`nodes[].warnings`），或者 Barn [重新格式化了损坏的测试盘](../storage/#when-barn-resets-a-data-disk)（`nodes[].repairs`），命令也可能返回 `0`。需要完整可用实验环境的脚本应同时检查两者：

```bash {title="up-check.sh"}
#!/usr/bin/env bash
set -euo pipefail

if barn up -f barn.yml --json > up.json 2> up.stderr; then
  jq -e '
    (.nodes | type == "array" and length > 0) and
    all(.nodes[];
      .state == "running" and .ready == true and
      ((.warnings // []) | length == 0) and
      ((.repairs // []) | length == 0)) and
    ((.warnings // []) | length == 0)
  ' up.json || exit 1
else
  barn_exit=$?
  cat up.stderr >&2
  cat up.json
  exit "$barn_exit"
fi
```

后续步骤需要客机就绪时，不要给 `barn up` 加 `--no-wait`。`barn status --json` 只报告已记录的状态，不会重新探测客机 SSH。

### 错误退出码与专用报告结构 {#exit-codes-and-command-specific-payloads}

完整的退出码表和 JSON 失败对象见[退出码](../../reference/cli/#exit-codes)与[结构化失败](../../reference/cli/#structured-failures)。脚本最常需要区分的几种：

| 退出码 | `error` | 自动化中的典型原因 |
|---:|---|---|
| `2` | `usage` | 首次运行缺少清单、参数非法、镜像别名未知，或标准输入不是终端时执行 `destroy`/`recreate` 而未传 `--yes` |
| `4` | `conflict` | 需要显式命令处理的漂移（`reason: recreate_required` 或 `nodes_removed`），`recreate` 预检期间状态发生变化（`deployment_changed`），或另一条命令持有部署锁超过 10 分钟（`deployment_busy`） |
| `5` | `partial` | 多节点 `up` 或 `provision` 中部分节点失败；重试前先查看 `nodes[]` 或 `results[]` |
| `7` | `integrity` | 摘要、签名或身份校验失败，包括 `reason: catalog_signature` 或 `catalog_equivocation` |
{.wide .expand}

以下命令报告结果的方式有所不同：

- `barn doctor --json` 在宿主计算能力检查通过时返回 `0`，即使某项 `class: network` 检查报错。依赖固定 IP 网络之前，请查看 `checks[]` 和 `barn network status --json`。
- `barn ssh` 和 `barn exec` 以远端命令的状态码退出（`255` 也可能表示 OpenSSH 连接失败）；使用 `--json` 时返回 `success`、`exit_code`、`stdout` 和 `stderr`。
- `barn network` 和 `barn hosts` 的 `install`/`uninstall` 未传 `--yes` 时，若标准输入不是终端或输出为 `--json`/`--yaml`，只打印计划并返回 `0`。请传入 `--yes`，或检查结果中的 `applied`。

## 执行单条命令或批量脚本 {#run-single-commands-or-batch-scripts}

在节点名和远端命令之间加 `--`，`--json` 等 Barn 参数放在 `--` 之前：

```bash
barn exec meta -- hostname
barn exec node-1 -- sh -c 'id; df -h /data'
barn exec meta --json -- uname -a > uname.json
```

`barn exec` 把程序名和每个参数分开传递，因此管道、重定向或变量展开需要用 `sh -c`（见 [远程命令](../../reference/commands/access/#remote-commands)）。

更长的操作写成本地 Bash 脚本（普通文件或指向普通文件的符号链接，不超过 4 MiB）：

```bash {title="check-lab.sh"}
#!/usr/bin/env bash
set -euo pipefail
hostname
id
findmnt /data
test -d /data
```

在选定节点上运行；不指定节点则作用于全部节点。所有目标节点都必须处于运行状态：

```bash
barn provision --script ./check-lab.sh meta node-1
barn provision --script ./check-lab.sh --parallel 2 --timeout 5m --json > provision.json
```

Barn 通过 SSH 把脚本以流的方式交给 Bash 执行，客机里不留副本，并在事件日志和结果（`script.sha256`）中记录脚本的 SHA-256。

| 选项或限制 | 行为 |
|---|---|
| `--parallel` | 正整数，默认 `1`（串行）；工作线程数不超过选中节点数 |
| `--timeout` | 整次操作的期限；默认 `1h`，接受任意正时长 |
| `--sudo` | 通过免交互的 `sudo -n` 执行脚本 |
| 输出 | 每个节点最多捕获 1 MiB `stdout` 和 1 MiB `stderr`；被截断时标记 `stdout_truncated` / `stderr_truncated` |
| 退出码 | 部分节点成功、部分失败时为 `5`；单个目标失败时透传其大于 `0` 且不为 `255` 的退出码；其余情况为 `1` |
{.wide .expand}

运行失败不会撤销客机中已经执行的操作，所以脚本要写成可以安全重跑的形式。

## 与 Pigsty 配合使用 {#pair-the-lab-with-pigsty}

Barn 读取的正是 [Pigsty](https://pigsty.cc/docs/) 使用的 Ansible 清单，因此虚拟机启动后的节点名和固定 IP 与 Pigsty 预期的部署目标完全一致。先让 Pigsty 生成清单，再据此创建虚拟机：

```bash
cd pigsty                 # 你的 Pigsty 代码目录
./configure -c full       # 生成四节点的 pigsty.yml
barn validate -f pigsty.yml -I d13
barn plan -f pigsty.yml -I d13
barn up -f pigsty.yml -I d13
barn ssh
```

`barn up` 在每台客机上创建管理员账号，并为 `admin_ip` 所在的控制节点安装部署密钥和 SSH 配置，使其能通过固定 IP 访问所有其他节点，这正是 Ansible 所需要的（见[安全与信任](../../about/security/)）。`barn ssh` 登录到这台控制节点，在那里运行 Pigsty 的部署剧本即可。
