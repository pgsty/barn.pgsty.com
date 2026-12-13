---
title: 存储、文件与服务访问
linkTitle: 存储与访问
description: 配置测试数据盘，理解保留规则，传输文件，并通过 OpenSSH 访问客机服务。
weight: 40
lastmod: 2026-12-13
icon: fa-solid fa-hard-drive
---

每个 Linux 节点都有一块可以随时丢弃的根盘，以及独立的数据盘。根盘是基础镜像之上的写时复制层，镜像或节点定义一变，`recreate` 就会替换它。数据盘在独立设备上存放测试数据，因此可以重建下面的系统而不动数据；设置 `persistent: true` 的数据盘还能在 `recreate` 和 `destroy` 之后保留下来。本页先介绍磁盘布局与保留规则，再介绍文件传输和服务访问，示例沿用 [Linux 快速上手](../tutorial/)中位于 `10.10.10.10` 的 `meta` 节点。

## 创建虚拟机前配置磁盘 {#configure-disks-before-creating-the-vm}

默认情况下，每个节点有一块 64 GiB 根盘和一块挂载在 `/data` 的 128 GiB 非持久数据盘。`vm_disk` 以 GiB 为单位设置根盘大小（`64` 或 `64GiB`）；`vm_disks` 替换整个数据盘列表，设为 `vm_disks: []` 则不创建数据盘。

下面的单节点清单让 `/data` 在重建后保留，另加一块用完即弃的 `/scratch`：

```yaml {title="storage.yml"}
all:
  vars:
    admin_ip: 10.10.10.10
    vm_image: d13
  children:
    nodes:
      hosts:
        10.10.10.10:
          nodename: meta
          vm_cpu: 2
          vm_mem: 4096
          vm_disk: 64
          vm_disks:
            - {path: /data, size: 64, fs: auto, persistent: true}
            - {path: /scratch, size: 32, fs: ext4, persistent: false}
```

创建虚拟机并检查挂载：

```bash
barn validate -f storage.yml
barn plan -f storage.yml
barn up -f storage.yml
barn exec meta -- findmnt /data
barn exec meta -- findmnt /scratch
barn exec meta -- df -h / /data /scratch
```

容量（`size: 64` 或 `size: 64GiB`）采用精简分配，宿主上的文件随客机写入逐步增长。`fs: auto` 时，客机有 `mkfs.xfs` 就把新盘格式化为 XFS，否则用 ext4。`findmnt` 没有输出时，原因写在 `barn up` 的警告中。

如果 `meta` 已经存在且磁盘布局不同，`barn up` 只报告漂移，不做修改。先查看 `barn plan`，把需要的文件拷出来，再执行 `barn recreate meta`；重建会替换根盘和非持久数据盘。

## 各操作的保留规则 {#what-survives-each-operation}

Barn 1.7.0可用 `barn df` 按类别查看宿主存储占用。扩盘、重建或移除节点前，先用 `barn snapshot list` 检查快照。只要仍有受管理的快照引用节点，Barn 就会阻止根盘扩容、`recreate` 和普通的 `destroy`。要[回滚到快照](../../reference/commands/snapshot/#roll-back)，只需停止快照内的节点。要保留当前磁盘、放弃回滚点，请使用 `barn snapshot delete NAME`。彻底清理部署会连同受管理的快照一起删除。

| 操作 | 根盘与非持久数据盘 | 持久数据盘（`persistent: true`） |
|---|---|---|
| `stop` 后 `start`、`restart` 或 `reload` | 保留 | 保留 |
| `resize`，包括根盘扩容 | 保留 | 保留 |
| 在健康节点上重复执行 `up` | 保留 | 保留 |
| `snapshot restore` | 换成快照里的副本 | 单独确认后换成快照里的副本 |
| `recreate` | 替换 | 保留并重新挂载 |
| `destroy`（单个节点或整套环境） | 删除 | 保留 |
| `destroy --delete-persistent`、`destroy --purge` 或 `purge` | 删除 | 删除，包括之前销毁时保留下来的盘 |
{.wide .expand}

新格式化的数据盘文件系统归 `root` 所有。用下面的命令验证 `/data` 在停机重启后依然保留：

```bash
barn exec meta -- sudo -n sh -c \
  'printf "retention check\n" > /data/barn-retention.txt'
barn stop meta
barn start meta
barn exec meta -- cat /data/barn-retention.txt
```

### 重新挂载持久数据盘 {#reattach-a-persistent-disk}

Barn 按节点名和磁盘定义匹配保留下来的数据盘。要在 `recreate` 或 `destroy` 之后重新挂上它，节点名、挂载路径 `path`、容量 `size` 和文件系统 `fs` 都不能改；`fs: auto` 与磁盘现有的任一文件系统都匹配。定义不一致时 Barn 直接拒绝，不会自动扩容、改名或转换文件系统。

要从节点定义中去掉一块持久数据盘，必须先拆掉整套环境：清单删除了已挂载的持久数据盘时 `recreate` 会拒绝执行，因此请先运行 `barn destroy --delete-persistent --yes` 或 `barn purge`。已移除节点留下的数据盘会一直留在宿主上，直到这两条命令之一将其删除。

### Barn 何时重置数据盘 {#when-barn-resets-a-data-disk}

> [!WARNING]
> **数据盘都是测试存储，`persistent: true` 的也一样。** Barn 发现文件系统损坏时会重新格式化数据盘。重要数据请放在宿主上。

Barn 在虚拟机首次启动时检查数据盘；此后每当 `barn up`（或内部执行 `up` 的 `reload`）发现客机的数据盘没有正常挂载，也会再检查一次。`--no-wait` 会把检查推迟到下一次 `barn up`。

| Barn 发现的情况 | 处理方式 | 记录位置 |
|---|---|---|
| 空白磁盘，没有任何签名 | 按 `fs` 格式化 | `nodes[].repairs`；首次格式化不记录 |
| 健康的 ext4 或 XFS 文件系统 | 原样挂载 | — |
| ext4 或 XFS 无法挂载，且 `e2fsck -fn` 或 `xfs_repair -n` 报告可识别的损坏 | 重新格式化，原有内容全部丢失 | `nodes[].repairs` |
| 分区表、缺少文件系统 UUID 的签名、其他文件系统类型、客机工具不支持的特性，或 Barn 无法识别的检查失败 | 不动数据 | `nodes[].warnings` |
| 设备缺失、探测失败、挂载点繁忙、设备只读或宿主 I/O 错误 | 不动数据 | `nodes[].warnings` |
{.wide .expand}

根盘和宿主共享目录永远不会被格式化。排除警告的原因后，再次运行 `barn up` 即可挂载该盘。以上所有情况下 `barn up` 都返回 `0`，因此脚本应当[检查 `repairs` 和 `warnings`](../automation/#validate-json-output-alongside-the-exit-code)。

## 通过管理 SSH 传输文件 {#copy-files-over-managed-ssh}

导出 OpenSSH 配置后，即可直接使用 `ssh`、`scp` 或 `rsync`：

```bash
barn ssh-config > barn-ssh.conf
ssh -F ./barn-ssh.conf meta hostname
scp -F ./barn-ssh.conf ./storage.yml meta:/tmp/storage.yml
scp -F ./barn-ssh.conf meta:/data/barn-retention.txt ./barn-retention.txt
```

该文件指向当前的回环 SSH 端口、部署密钥路径和按实例隔离的 `known_hosts`，本身不包含密钥。重建节点或回环端口变化后请重新导出；也可以运行 `barn ssh-config --install`，之后直接用 `ssh meta` 和 `scp`，无需 `-F`。

## 访问客机内的服务 {#reach-services-inside-the-guest}

监听在节点固定 IP 上的服务（例如 `10.10.10.10:5432` 上的 PostgreSQL），只要客机防火墙放行，宿主和其他节点都能通过该地址访问。

对于只监听客机 `127.0.0.1` 的服务，通过 SSH 转发一个宿主端口，宿主上的客户端连接 `127.0.0.1:15432` 即可；按 `Ctrl-C` 关闭隧道：

```bash
ssh -F ./barn-ssh.conf -N \
  -L 127.0.0.1:15432:127.0.0.1:5432 meta
```

管理 SSH 使用独立的回环端口，因此即使固定 IP 网络报告受限，`barn ssh` 和 `-L` 隧道仍然可用。清单中没有 `vm_ports` 或 `vm_forwards` 设置，请使用固定 IP 或 SSH 隧道。

`ssh meta` 这类 SSH 别名只对 OpenSSH 工具有效。要让浏览器、`psql` 等宿主程序也能解析节点名和 `vm_alias`，先预览再应用 `/etc/hosts` 集成：

```bash
barn hosts install --json
barn hosts install --yes
```

`barn hosts install --yes` 会修改宿主的 `/etc/hosts`，必要时调用 `sudo`。新增节点或修改地址后请重新执行。

## 共享宿主目录 {#host-directory-sharing}

想在宿主上编辑代码、在客机里构建时，可以通过 Virtio-9p 挂载宿主目录（Linux 与 macOS 宿主均支持）。首次 `barn up` 之前，在 `all.vars` 或某个主机条目下设置 `vm_shares`：

```yaml {title="barn.yml"}
vm_shares:
  - host: ./src
    guest: /workspace
    readonly: true
```

`host` 可以是相对清单真实位置的路径、以 `~/` 开头的路径，或指向目录的符号链接。该目录必须存在、当前用户可以访问，且不与 `BARN_HOME` 重叠，但不要求归当前用户所有。多个客机可以写同一目录树，写入冲突由你自行协调。

宿主 QEMU 和客机内核都必须支持 9p。客机用户无法写入可写共享时，Barn 以只读方式挂载并给出警告，不会修改宿主文件属主。修改已有节点的共享目录需要执行 `barn recreate <node>`。完整字段见[共享目录](../../reference/configuration/#shares)；macOS 客机改用 VirtioFS 共享目录（见 [macOS 共享文件夹](../macos/#shared-folders)）。
