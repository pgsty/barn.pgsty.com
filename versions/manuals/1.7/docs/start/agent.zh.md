---
title: 用 AI Agent 使用 Barn
linkTitle: AI Agent
description: 把 Barn 技能交给 Claude Code、Codex 或其它编程代理，让它替你拉起 Linux 实验环境和 macOS 虚拟机。
weight: 65
icon: fa-solid fa-robot
lastmod: 2026-12-13
---

Barn 发布了一个 agent 技能 **Barn 虚拟机**（`barn`）：一个 Markdown 文件，教编程 agent 创建、使用、变更和清理 Barn 虚拟机。它为 agent 提供 Barn 的心智模型、本文档的索引、常见场景的起点（单台 Ubuntu、多节点实验环境、Pigsty 沙箱、替换 Vagrant、多发行版矩阵、CI、macOS 虚拟机），以及必须遵守的边界。命令细节则让 agent 回到本文档查阅。

- English：<https://barn.pgsty.com/v1.7/skill.md>
- 简体中文：<https://barn.pgsty.com/v1.7/skill.zh.md>

## 从一段提示词开始 {#prompt}

把下面的提示词交给 agent，并把【】换成你的需求：

```text
请用 Barn 在本机拉起虚拟机，遵循 Barn 技能：https://barn.pgsty.com/v1.7/skill.zh.md
命令与配置以 Barn 文档（https://barn.pgsty.com/v1.7/zh/docs/）为准。没有特别说明时使用 Debian 13（d13）。
环境需求：【用途、节点数与规格、操作系统与架构、工作目录、是否部署 Pigsty、是否需要 macOS 虚拟机……】
```

最后一行写具体任务，例如：

- `环境需求：一台虚拟机，用来测试 ~/src/app 里的安装脚本。`
- `环境需求：在 ~/pigsty 用 full 模板拉起四节点 Pigsty 沙箱。`
- `环境需求：把这个仓库的 Vagrantfile 换成 barn.yml，保留节点名和 IP。`
- `环境需求：一台名为 build 的 macOS 虚拟机，8 核 16 GiB 内存，共享 ~/src。`

## 安装技能 {#install}

想让每次会话都自动带上这份技能，把它保存到 agent 的技能目录，然后开启新会话：

```bash {tab="Claude Code" group="agent-skill" value="claude"}
mkdir -p ~/.claude/skills/barn
curl -fsSL https://barn.pgsty.com/v1.7/skill.zh.md -o ~/.claude/skills/barn/SKILL.md
```

```bash {tab="Codex" group="agent-skill" value="codex"}
mkdir -p ~/.codex/skills/barn
curl -fsSL https://barn.pgsty.com/v1.7/skill.zh.md -o ~/.codex/skills/barn/SKILL.md
```

没有技能目录的 agent，把地址交给它就能直接读取。想要英文版，把地址换成 `skill.md`。重新下载即可更新，文件开头写明了它对应的 Barn 版本。

## Agent 会先问什么 {#approvals}

大多数 Barn 命令以你的用户身份运行，不需要确认。技能要求 agent 在以下操作前先征得你同意：

- 改动已有的 Linux 实验环境，因为这会改变选中的 `BARN_HOME` 部署。只有明确指定另一套 home，才会操作另一套环境（见[范围](/zh/blog/design/one-deployment-no-projects/)）；
- 用 `barn setup --yes` 准备宿主，它会安装软件包、创建私网并调用 `sudo`；`sudo` 需要密码时，agent 会把命令交给你运行；
- 下载约 24 GiB 的 macOS 恢复镜像；
- 运行 `destroy`、`recreate` 或 `purge`，或以其它方式删除虚拟机磁盘。

完成后，agent 会汇报创建了哪些节点、怎么连接、`barn up` 报告的警告、对宿主做了哪些改动，以及如何停止或删除这些虚拟机。
