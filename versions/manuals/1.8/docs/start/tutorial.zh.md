---
title: Linux 快速上手
linkTitle: Linux 快速上手
description: 启动一台 Debian 13 虚拟机并登录，再改一份 YAML 文件把它扩成四节点固定 IP 实验环境。
weight: 10
lastmod: 2026-12-26
icon: fa-brands fa-linux
aliases: [/docs/start/lab/, /docs/start/pigsty/, /docs/features/]
---

本文带你启动一台 Debian 13 虚拟机并登录，然后只改一份 YAML 文件，把它扩成四节点实验环境。所有命令都在宿主机上以普通用户身份执行。需要 macOS 客机请看 [macOS 虚拟机](../macos/)。

## 开始之前 {#install}

- 先[安装 Barn](../installation/)。
- 每台虚拟机预留约 2 GiB 空闲内存；节点默认 1 vCPU、2 GiB。
- 使用交互式终端。首次运行会准备宿主环境，改动前只询问一次；随后 `sudo` 可能要求输入密码。CI 等无人值守场景见[自动化](../automation/)。
- 在中国大陆，首次 `barn up` 时加上 `--mirror`，从 `repo.pigsty.cc` 下载镜像。

## 启动虚拟机 {#start}

新环境运行 `barn up` 默认使用 Debian 13。首次启动也可以用 `barn up -I d13` 显式指定镜像。

```bash
mkdir -p ~/barn-lab && cd ~/barn-lab
barn up -I d13
```

在全新的宿主上，`barn up` 会先列出要准备的内容并请你确认。只显示实际需要的行：`dependencies`（QEMU、UEFI 固件、OpenSSH）、`network`（实验网段）、`config`（在当前目录写入的单节点 `barn.yml`）以及 `sudo`（其中哪些步骤需要 root）。已装好 QEMU 的宿主上显示如下：

```text
ITEM     STATE    MESSAGE
network  planned  prepare 10.10.10.0/24
config   planned  create /home/alice/barn-lab/barn.yml
sudo: network (root-owned barn0 bridge)
Continue with this setup? [Y/n]
```

接着 Barn 下载并校验 Debian 镜像，启动虚拟机，等到 SSH 可以连接：

```text
NAME  ADDRESS      STATE  MESSAGE
meta  10.10.10.10  ready  SSH ready: barn ssh meta
boot 1/1 nodes: 39s [DONE]
```

如果本机已有到 `10.10.10.0/24` 的路由，Barn 会为这套首次生成的实验环境另选一个空闲的私有 `/24`，用 `barn status` 查看实际地址。

如果 `barn up` 报错退出，先用 `barn doctor` 检查宿主，用 `barn logs meta` 查看客机控制台，按提示修复后再次执行 `barn up`。它会从中断处继续，正常运行的虚拟机不受影响。常见问题见[故障排查](../troubleshooting/)。

## 登录并查看 {#inspect}

```bash
barn ssh
```

现在你以 `dba` 用户登录了 `meta`，使用密钥认证，`sudo` 无需密码。`barn up` 还配置了 SSH 别名，在任何终端里直接 `ssh meta` 也行。输入 `exit` 回到宿主。

在宿主上可以查看整个环境，也可以在客机里执行命令。`--` 之后的内容都在虚拟机里运行：

```bash
barn status
barn exec meta -- df -h / /data
```

镜像版本取决于当前启用的目录。

```text
NAME  ADDRESS      STATE    IMAGE                SPEC  ROOT
meta  10.10.10.10  running  d13@20261217.2695.1  1c2g  64 GiB
```

| 刚创建的虚拟机 | 值 |
|---|---|
| 节点与地址 | `meta`，`10.10.10.10` |
| 镜像 | Debian 13（`d13`），CPU 架构与宿主相同 |
| CPU 与内存 | 1 vCPU，2 GiB |
| 磁盘 | 64 GiB 根盘，128 GiB 数据盘挂载于 `/data` |

两块盘都是精简置备，客机写入多少数据才占用多少宿主空间。`/data` 是测试用存储，不要放重要文件：`barn up` 恢复节点时如果发现其文件系统损坏，会重新格式化。各命令会保留哪些数据，见[存储与访问](../storage/#what-survives-each-operation)。

实验环境的状态保存在 `BARN_HOME`（默认 `~/.barn`），而不是 `~/barn-lab`，所以在任何目录都能对选中的 home 执行 `barn status`、`barn ssh` 和 `barn stop`。每个 `BARN_HOME` 管理一套 Linux 实验环境，同一用户可以登记多个 home。在没有主机清单的其他目录执行 `barn up`，会继续管理选中的 home，而不会新建第二套部署（[原因](/zh/blog/design/one-deployment-no-projects/)）。

## 扩成四节点 {#scale}

打开首次运行时写入的 `~/barn-lab/barn.yml`，在 `nodes` 下添加三台主机，地址与 `meta` 处于同一个 `/24`：

```yaml {title="barn.yml"}
all:
  vars:
    admin_ip: 10.10.10.10
    vm_image: d13
  children:
    nodes:
      hosts:
        10.10.10.10: { nodename: meta }
        10.10.10.11: { nodename: node-1 }   # new
        10.10.10.12: { nodename: node-2 }   # new
        10.10.10.13: { nodename: node-3 }   # new
```

先预览，再应用：

```bash
barn plan
barn up
```

`barn plan` 显示 `create: node-1, node-2, node-3`，`barn up` 创建这三台虚拟机，`meta` 不会重启。四个节点现在可以按这些地址互相访问，这正是数据库集群或 Ansible 剧本所需要的。按默认规格，整个环境占用 8 GiB 客机内存。

之后的每次变更都是同一个循环：修改 `barn.yml`，执行 `barn plan`，再应用。用哪个命令应用取决于改了什么，因为 `barn up` 从不替换已有虚拟机的磁盘：

| `barn.yml` 中的变更 | 应用命令 | 结果 |
|---|---|---|
| 新增节点 | `barn up` | 创建新虚拟机 |
| CPU 或内存 | `barn resize <node>` | 同一台虚拟机、同样的磁盘，规格更新 |
| 镜像或磁盘布局 | `barn recreate <node>` | 重建根盘和非持久数据盘，保留持久数据盘 |
| 删除节点 | `barn destroy <node>` | 删除虚拟机；执行前它一直保留在磁盘上 |
{.wide}

## 选择镜像、规格或网段 {#customize}

默认配置适合第一次试用。想换个起点，就在首次 `barn up` 之前，在空目录里自己生成 `barn.yml`：

| 想要 | 执行 |
|---|---|
| 两、三或四个节点 | `barn init dual -I d13`、`barn init trio -I d13` 或 `barn init full -I d13` |
| 所有节点换一个系统 | `barn init -I el9`，可用名称见[镜像](../images/) |
| 换一个网段 | `barn init -c 10.20.30.0/24 -I d13` |
| 在 Apple Silicon Mac 上运行 amd64 客机 | `barn init -A amd64 -I d13`，走软件模拟，速度较慢 |
{.wide}

这些选项可以组合，例如 `barn init full -I el9`。`barn init` 把结果写入 `barn.yml`，其他设置直接改文件，比如统一设置所有节点的规格：

```yaml {title="barn.yml"}
all:
  vars:
    admin_ip: 10.10.10.10
    vm_image: d13
    vm_cpu: 1
    vm_mem: 2GiB
  children:
    nodes:
      hosts:
        10.10.10.10: { nodename: meta }
```

启动之前先检查文件：

```bash
barn validate
barn plan
```

`validate` 和 `plan` 既不需要 QEMU，也不需要宿主网络，在任何机器上都能检查主机清单。全部变量见 [Linux 配置](../../reference/configuration/)，`-I`、`-A` 与文件设置的优先关系见[镜像与架构设置](../../reference/configuration/#image-and-architecture)。

## 停止、启动与清理 {#cleanup}

```bash
barn stop      # 关闭所有节点，磁盘全部保留
barn start     # 重新启动
barn destroy   # 删除实验环境，需要输入 "destroy" 确认
```

`barn destroy` 删除虚拟机及其根盘和非持久数据盘、部署状态，以及它安装的 SSH 别名；持久数据盘、部署的 SSH 密钥、已下载的镜像和宿主网络都会保留。之后在 `~/barn-lab` 再执行 `barn up`，会按 `barn.yml` 重建实验环境，无需重新下载。要彻底清除，见[卸载](../uninstall/)。

## 接下来 {#next}

- [日常运维](../operations/) — 重启节点、查看日志、安全地应用清单变更。
- [存储与访问](../storage/) — 添加持久数据盘、复制文件、访问客机里的服务。
- [镜像](../images/) — 运行 Ubuntu、Rocky Linux、其他 Debian 版本或自己的 `qcow2`。
- [自动化](../automation/) — 从脚本、CI 或 Pigsty 驱动 Barn。
{.cards}
