---
title: "Pigsty 完整替换 Vagrant：Barn 还需要补哪些能力"
linkTitle: "替换 Vagrant 的能力缺口"
description: "对照 Pigsty 实际依赖的 Vagrant 行为核查 Barn，给出就绪门禁、强制断电、VIP 地址、持久盘与故障注入的优先级和验收条件。"
date: 2026-11-27
lastmod: 2026-11-27
weight: 75
categories: [设计]
tags: [Vagrant, Pigsty, 高可用]
icon: fa-solid fa-list-check
---

Pigsty 的 `vagrant/` 目录、Makefile 与公开教程共同决定了 Barn 必须接住哪些行为。[沙盒迁移清单](/zh/blog/design/pigsty-barn-migration/)已经处理资源缩放、本机域名和入口切换，[Vagrant 与开发循环](/zh/blog/design/vagrant-workflow-boundary/)列出了配置步骤、文件传输与快照等候选能力。本文补上剩下的一层：逐项核对 Pigsty 真正依赖的 Vagrant 行为，确定退役 Vagrant 之前 Barn 必须补齐的能力，再列出 Vagrant 本身也没有、但 Pigsty 高可用教程需要的能力。

**状态（2026-11-27）**：本文是设计提案，依据是 Barn 未发布的 `main`（`22f6a28`）、Pigsty `main` 和 pigsty.cc 文档的源码核查。文中的新能力都尚未实现，优先级不对应具体发布版本。

## Pigsty 依赖的 Vagrant 行为 {#vagrant-contract}

| Pigsty 当前用法 | Barn 现状 | 缺口 |
|---|---|---|
| `vagrant/config` 与 `spec/*.rb`：拓扑、镜像别名、资源倍数、架构 | `vm_*`、`vm_scale`、`-I`/`-A`、镜像短别名 | 无；spec 迁入 Pigsty 清单 |
| `BOX_VERSION_PINS` 固定 box 版本 | 清单写精确版本，签名目录解析 | 缺可导出、可校验的锁定记录 |
| 私网固定 IP，NAT 网卡修正（`bin/el-fix`） | 双网卡；`private-network` 阶段检查客机网卡配置 | 不验证宿主与同伴的实际连通，失败只报告 `limited` |
| `/data` 数据盘、MinIO 四盘、`root_disk` | `vm_disks`、`vm_disk` | 持久盘被判定损坏时会被重置 |
| `vagrant/ssh` 生成节点名和 IP 别名 | `ssh-config` 覆盖节点名、IP 与 `vm_alias` | 无 |
| `vagrant/dns` 写入 `/etc/hosts` | `vm_hosts` 与 `hosts install -f`（1.2.0 起） | Pigsty 侧域名提取器待补 |
| `up-test` 等子集操作 | 选择器只接受解析后的节点名 | 不能按分组、IP 或别名选择 |
| `halt`、`destroy`、`nuke` | `stop`、`destroy`、`purge` | `stop` 只发 ACPI 关机，没有 `halt --force` 那样的强制断电 |
| `suspend`、`resume` | 无 | 不承诺内存态，见[范围](#scope) |
| Windows 宿主 | macOS、Linux | 需要产品决定，见[范围](#scope) |
{.wide .expand}

两处对照需要说明。`ssh 10.10.10.11` 经 Barn 的 OpenSSH 配置连到 `127.0.0.1` 上的管理转发端口；Pigsty 的 `vagrant/ssh` 在 VirtualBox provider 下也是把 `vagrant ssh-config` 给出的 `127.0.0.1:2222` 条目复制成 IP 别名。所以这一点不是回归，而是 Barn 可以比 Vagrant 做得更好的地方。数据盘则相反：Vagrant 模板只在 `blkid` 认不出任何签名时格式化，签名还在但挂载失败时只是 `mount -a || true` 静默失败，Barn 却会在检查器认定损坏后重建文件系统。

## 退役 Vagrant 之前必须补齐 {#p0}

### 严格就绪门禁 {#readiness}

客机初始化的 `private-network`、`control-ssh` 与 `data-disks` 都是可选阶段，失败时写入 `nodes[].warnings`，`up` 汇总为 `limited` 并以 `0` 退出。`private-network` 只检查客机本地的网卡配置，即地址正确、没有默认路由和 DNS，最后向宿主 `.1` 发出一个 UDP 包，并不等待回应。它证明不了宿主能直达私网地址，也证明不了控制节点能免密登录同伴。而 PostgreSQL 流复制、etcd 和 Silo 依赖的正是这些。

提案：

- `up` 在客机就绪后再做三项探测：宿主绕过 OpenSSH 配置，直接连接每个节点私网地址的 `22` 端口；控制节点对每个同伴执行 `ssh -o BatchMode=yes <ip> sudo -n true`；每个声明的挂载点都由对应的独立块设备承载，并且可读写。
- 新增 `--strict`：出现任何客机警告都返回非零退出码，虚拟机保持运行，结构化结果按节点和阶段给出原因。
- 同一组探测提供为可单独重跑的命令（名称待定，例如 `barn verify`），供宿主重启或重装 socket_vmnet 之后使用。

Barn 实现之前，Pigsty 可以先按[自动化指南](/zh/docs/start/automation/#run-a-lab-end-to-end)检查 `barn --json up` 的结果，拒绝带有 `warnings` 或 `repairs` 的节点。

**验收**：健康的四节点 `full` 在 `--strict` 下返回 `0`；在宿主或客机侧阻断私网后，`--strict` 返回非零，并指出节点和阶段；控制节点私钥缺失时同样失败。

### 强制断电 {#power-off}

Linux `stop` 通过 QMP 发送 `system_powerdown`，最多等待 `GracefulGuestShutdownTimeout`（2 分钟），没有强制选项。正常关机时 Patroni 会主动交出 leader，测不到 Pigsty [故障模型](https://pigsty.cc/docs/concept/ha/failure/)中依赖被动检测的“节点宕机”；[3 坏 2 应急演练](https://pigsty.cc/docs/pgsql/tutorial/drill/)也要求直接断电或断网。Pigsty 的 MySQL 实机测试还记录到，`purge` 曾因关机宽限期超过测试设定的 120 秒超时而失败。

提案：

- `stop --force`：核验进程身份后执行 QMP `quit`，和启动补偿使用同一条路径。节点记为已停止，之后照常 `start`。
- `purge` 本来就要丢弃全部数据，改走强制路径；保留持久盘的 `destroy` 仍然先尝试正常关机。

**验收**：在 `full` 中强制断电主库后，Patroni 在 TTL 内提升从库；该节点 `start` 后重新加入集群；四节点 `purge` 不再等待客机关机。

### VIP 地址规则 {#vip}

现有规则自相矛盾。代码拒绝把节点地址和 `vm_hosts` 放在 `.2`–`.8`，[沙盒迁移清单](/zh/blog/design/pigsty-barn-migration/#audit)也据此要求 Pigsty 迁走 `.2/.3/.4` 上的 VIP；[双网卡设计](/zh/blog/design/fixed-ip-two-nics/)却写着这一段“可供二层 VIP 使用”。迁移代价不小：2026-11-27 统计，Pigsty 的 `conf/` 与 `roles/` 中有 14 个文件引用 `10.10.10.2`–`10.10.10.4`，pigsty.cc 和 pigsty.io 各有 25 页。

| 方案 | 做法 | 代价与风险 |
|---|---|---|
| A：Pigsty 迁出 | VIP 改到 `.100` 起的地址 | 改 14 个配置文件、约 50 个文档页及其中的连接串和示例；Barn 不变 |
| B：Barn 接受声明的服务地址 | 新增服务地址声明（例如 `vm_vips`），允许落在 `.2`–`.8`，`up` 与 `hosts install` 时检查冲突 | Linux `barn0` 没有 DHCP；macOS vmnet 地址池只服务 DHCP 客户端，而 Barn 客机的私网卡用静态地址。风险来自同一 vmnet 网段上的其他客户端，尤其可能拿到 `.2`，需要检查租约并做 ARP 探测 |
{.wide .expand}

建议采用方案 B，前提是先实测两件事：EL 首次启动时私网卡不会先走 DHCP；macOS 宿主收到 gratuitous ARP 后会刷新 ARP 缓存。无论选哪个方案，服务地址都要参与地址冲突校验和 hosts 发布，并同步修正矛盾的那份文档。

**验收**：在 macOS socket_vmnet 与 Linux `barn0` 上各跑一次：`pg-test` 的 VIP 经主动切换和强制断电两种方式从节点 A 漂到节点 B 后，宿主与第三台客机都能用原地址重新连上服务，宿主 ARP 表指向新的 MAC。

### 持久盘保留故障现场 {#persistent-disks}

数据盘挂载失败、且检查器认定 ext4 或 XFS 损坏时，初始化脚本会重建文件系统，标记为 persistent 的盘也不例外，现行规则见[存储与访问](/zh/docs/start/storage/)。对数据库故障演练来说，这会抹掉最需要分析的现场。另外，`--delete-persistent` 只能用于整套部署的 `destroy`。Pigsty 的 MySQL 整机替换测试只好改用“新根盘加脱离旧数据盘”的办法绕过。

提案：

- 持久盘不再自动重置：标记为故障，并报告节点、挂载点、设备和检查器输出。非持久盘维持现有行为。
- 提供两个显式操作：按节点删除持久盘，以及按盘重置（名称待定，例如 `barn disk reset NODE MOUNT`）。两者都沿用 `destroy` 的范围确认。

**验收**：对 ext4 与 XFS 持久盘分别制造受控损坏后再次执行 `up`，磁盘文件的摘要保持不变，状态指向故障盘；显式重置后得到空文件系统；单节点替换只删除该节点的持久盘。

## 让 Pigsty 实验更顺手 {#p1}

### 按分组、地址和别名选择节点 {#selectors}

选择器目前只接受解析后的节点名。Barn 已经读取 Ansible 清单的分组结构，提案是让 `plan`、`up`、`start`、`stop`、`restart` 与 `destroy` 同时接受分组名（如 `pg-test`、`minio`）、私网 IP 和唯一的 `vm_alias`，执行前先打印展开后的节点列表。同一个名字既是分组又是节点时直接报错；`destroy` 的确认范围列出展开结果。

**验收**：在 `full` 中执行 `barn stop pg-test`，只停止 `pg-test` 分组的三个节点；有歧义的选择器返回用法错误。

### 故障注入 {#fault-injection}

Pigsty 的高可用教程需要三类故障：节点宕机、进程假死和网络分区。三者都能用 QMP 实现，并且不碰客机配置：

| 操作 | QMP 命令 | 模拟的故障 |
|---|---|---|
| 强制断电 | `quit` | 节点宕机，见[上文](#power-off) |
| 暂停、恢复 | `stop`、`cont` | 节点假死：vCPU 冻结、内存保留；恢复后由 `barn time sync` 纠正时钟 |
| 断开、恢复私网 | `set_link`，只作用于私网卡 | 网络分区；管理 SSH 仍可用于观察和恢复 |
{.wide .expand}

暂停也覆盖了 Vagrant `suspend` 的一部分用途，即临时让出 CPU，但不释放内存。非对称分区，比如只切断 A 与 B 之间的连接，仍由 Pigsty 脚本在客机内用防火墙规则实现。

**验收**：暂停主库超过 Patroni TTL 后，从库被提升；恢复后旧主库降级为从库。断开主库私网后发生切换，恢复后节点重新加入；全程可以通过管理 SSH 登录该节点。

### 镜像发布纪律与锁定记录 {#image-lock}

替换 Vagrant 并不依赖锁文件。Pigsty 的 profile 直接在清单里写精确版本（例如 `vm_image: d13@20261123.2671.1`），效果就等同于旧的 `BOX_VERSION_PINS`。更紧迫的是两条发布纪律：

- Pigsty 入口检查 Barn 的最低版本。1.4.0 更换了镜像目录签名密钥，1.3.0 会拒绝 `2026112601` 起的目录签名，见 [1.4.0 升级说明](https://github.com/pgsty/barn/blob/main/.github/releases/1.4.0.md)。Pigsty 应在 1.4.0 正式发布之后再切换。
- 官方镜像仓库保留每个已发布 Pigsty 版本引用过的制品。

在此之后，再按 [Vagrant 与开发循环](/zh/blog/design/vagrant-workflow-boundary/#priorities)中的环境记录实现锁定：导出每个节点的镜像、架构、完整版本、摘要和目录 revision，并提供拒绝漂移的重放模式。

### 冷快照 {#snapshots}

[Vagrant 与开发循环](/zh/blog/design/vagrant-workflow-boundary/#priorities)已把冷快照列为 P1。对 Pigsty 来说，它最大的价值是部署完成后存一份基线，PITR 教程和升级回归的每一轮都从基线恢复，省去每轮十多分钟的重新安装。从停机状态做快照也绕开了 9p 共享无法迁移的限制。

## 本轮不做的需求 {#scope}

- **具名多环境**：Vagrant 时代各目录的环境同样共用 `10.10.10.0/24` 这一个 host-only 网络，Pigsty 从来不能同时跑两套，所以 Barn 的单部署不算回归。切换 profile 时，`up` 会以 `nodes_removed` 拒绝执行；Pigsty 入口显式执行 `barn destroy --yes`，对应旧的 `del`。
- **部署身份校验**：`nodes_removed` 已经拦住了大多数跨 profile 的误操作。
- **内置上传和下载**：Pigsty 的两套 provider 都关闭了默认共享目录，源码和离线包本来就用 scp 交付，现有 `ssh-config` 已经能承接。Pigsty 默认用 EL 镜像，RHEL 系内核是否带 9p 模块需要实测；如果不带，`vm_shares` 就替代不了 scp。
- **厂商变体镜像**：旧 `config` 中 Alma、Oracle 和 RHEL 的别名改用 `image import` 或自建仓库承接。
- **内存态挂起**：不承诺。暂停能满足临时让出 CPU 的需求。
- **Windows 宿主**：需要产品决定。可选做法有两种：一是过渡期保留冻结的 `vagrant/` 作为 Windows 入口，等 [WSL2 验收](/zh/blog/design/windows-host-boundary/)通过后再删除；二是在 Pigsty 文档里直接收窄宿主平台。

## Pigsty 侧配套工作 {#pigsty-side}

- 入口脚本始终显式传 `-f`，按顺序执行配置、规划和启动，并在切换 profile 时显式销毁旧环境。这样 `make -j` 也不会让销毁和启动并发。
- 入口脚本检查 Barn 的最低版本，并根据 [VIP 地址规则](#vip)的决定迁移或保留 VIP。
- 迁移清单记录 `bin/sandbox-dns` 已在本地实现，但 Pigsty 仓库没有任何提交包含它，需要找回或重写。
- `bin/release` 仍打包 `vagrant/`，切换后同步更新发布清单和中英文文档。
- 在 Apple Silicon 与 Linux amd64 上各用发布包验收一次：`full` 覆盖门户、主从切换和 VIP 重连；`demo/minio` 覆盖四盘挂载及重启后读写；`simu` 覆盖 20 节点、部分失败重试和按分组操作；`build/oss` 覆盖实际取回构建制品。默认的 EL9 入口单独覆盖一遍。
{.steps}

## 核查依据 {#evidence}

| 结论 | 依据 |
|---|---|
| 私网、控制 SSH、数据盘阶段只记警告 | [finalize.sh](https://github.com/pgsty/barn/blob/main/internal/cloudinit/scripts/finalize.sh)、[render.go](https://github.com/pgsty/barn/blob/main/internal/cloudinit/render.go)、[private-contract.sh](https://github.com/pgsty/barn/blob/main/internal/cloudinit/scripts/private-contract.sh) |
| 宿主 SSH 别名指向回环转发 | [access.go](https://github.com/pgsty/barn/blob/main/internal/linuxvm/access.go)；Pigsty [vagrant/ssh](https://github.com/pgsty/pigsty/blob/main/vagrant/ssh) |
| `stop` 只做正常关机 | [vm/lifecycle.go](https://github.com/pgsty/barn/blob/main/internal/vm/lifecycle.go)、[qmp.go](https://github.com/pgsty/barn/blob/main/internal/qmp/qmp.go) |
| 保留地址段与 `vm_hosts` 校验 | [subnet/layout.go](https://github.com/pgsty/barn/blob/main/internal/network/subnet/layout.go)、[config/file.go](https://github.com/pgsty/barn/blob/main/internal/config/file.go)；Pigsty [vip.yml](https://github.com/pgsty/pigsty/blob/main/roles/node/tasks/vip.yml) 按清单 IP 选择网卡 |
| 损坏的持久盘被重置 | [init-disks.sh](https://github.com/pgsty/barn/blob/main/internal/cloudinit/scripts/init-disks.sh)；Pigsty [Vagrantfile.libvirt](https://github.com/pgsty/pigsty/blob/main/vagrant/Vagrantfile.libvirt) |
| 单节点不能删除持久盘、`purge` 等待关机 | [cmd/barn/lifecycle.go](https://github.com/pgsty/barn/blob/main/cmd/barn/lifecycle.go)；Pigsty [MySQL 实机测试记录](https://github.com/pgsty/pigsty/blob/main/roles/mysql/TESTING.zh-CN.md) |
| 选择器与 `nodes_removed` | [cmd/barn/lifecycle.go](https://github.com/pgsty/barn/blob/main/cmd/barn/lifecycle.go)、[diff.go](https://github.com/pgsty/barn/blob/main/internal/linuxvm/diff.go) |
| Pigsty 入口与默认镜像 | Pigsty [Makefile](https://github.com/pgsty/pigsty/blob/main/Makefile)、[vagrant/Makefile](https://github.com/pgsty/pigsty/blob/main/vagrant/Makefile)、[vagrant/config](https://github.com/pgsty/pigsty/blob/main/vagrant/config) |
{.wide .expand .evidence-table}
