---
title: "在线保存 Linux 实验环境，停机后回退"
linkTitle: "Linux 快照提案"
description: "为 Pigsty 升级演练设计具名磁盘快照，支持在线与离线保存，明确多盘一致性、持久盘回退和失败处理。"
date: 2026-12-12
lastmod: 2026-12-12
weight: 79
categories: [设计]
tags: [QEMU, CLI, Pigsty, 存储]
icon: fa-solid fa-camera
---

做完一次 Pigsty 部署，在实验环境仍然运行时执行 `barn snapshot save baseline`。之后每轮升级、故障演练或 PITR 教程都从这份基线开始，省掉重复装机和初始化的时间。**保存时维持各节点的电源状态，回退前停掉要覆盖的节点。**

**这是 2026 年 12 月 12 日的设计提案。** Barn 1.6.0 和本次检查的本地开发版本 `d26ebe4` 均未提供 `barn snapshot`。下文的命令展示拟议接口。实验使用隔离的 QEMU 进程与临时磁盘。需求背景见[替代 Vagrant 的差距](../vagrant-replacement-gaps/#snapshots)。

## 先走一轮升级演练 {#workflow}

第一版面向 macOS 和 Linux 宿主上的 QEMU Linux 客机。只想保留一个可从断电状态重启的时间点时，可在正常业务写入期间直接保存。每个目标都应启动过，留有 Barn 管理的 SSH 主机密钥记录。

若要让多轮实验从相同的业务状态开始，先检查集群健康，协调各节点停写，等事务完成、数据落盘、复制追平，再保存。所有运行节点都建立捕获点后，进度输出应提示可以恢复写入。后台复制和校验结束后才算保存成功。

```bash {title="在线保存实验基线（拟议）"}
barn status
barn snapshot save baseline --dry-run
barn snapshot save baseline
barn snapshot list
```

`save` 成功返回后再继续实验。运行中的节点由 QEMU 在线复制磁盘，已经停机的节点直接克隆文件。在线保存会增加 I/O 延迟，也可能有短暂阻塞。若宿主缺少安全在线复制所需的能力，Barn 应提前列出受影响的节点，保留原状。用户可以选择执行 `barn stop` 后重试同一条保存命令。

回退前先停掉目标虚拟机。运行中的内核和数据库仍持有较新时刻的缓存，直接换回旧盘会让内存与磁盘状态冲突。停机后预览恢复范围。要保留当前实验结果，可以另存为 `after-upgrade`。

```bash {title="检查恢复范围（拟议）"}
barn stop
barn snapshot show baseline
barn snapshot restore baseline --dry-run
barn snapshot save after-upgrade
```

> [!WARNING]
> 恢复会丢弃所选根盘、数据盘和 UEFI 变量在保存之后的所有变化，**包括已挂载给虚拟机的持久数据盘**。宿主共享目录、外部数据库和对象存储仍保留当前内容。先检查回退后的客机能否安全连接这些外部服务。

```bash {title="确认恢复后单独启动（拟议）"}
barn snapshot restore baseline
barn status
barn start
```

恢复后所有目标节点保持停机，`baseline` 可以重复使用。启动后检查挂载点、数据库时间线、集群成员与服务健康。需要重新收敛客机配置时再执行 `barn up`。快照保存的是本机实验状态，宿主磁盘损坏仍可能同时毁掉原件和快照。重要数据需要独立备份。

## 运行中能保存什么 {#consistency}

能否开着机保存、能否恢复内存、磁盘上的数据是否一致，是三个独立的问题。常见产品对这三件事给出了不同的保证。

| 产品 | 运行中保存的语义 |
| --- | --- |
| [VirtualBox](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/working-with-vms.html) | 创建快照时暂停虚拟机，完成后继续。运行中保存会包含内存，恢复后可以从原执行点继续。 |
| [Hyper-V](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/checkpoints) | 标准检查点包含内存。生产检查点通过 VSS 或 Linux 文件系统冻结协调写入，不保存内存。 |
| [AWS Backup 与 EBS](https://docs.aws.amazon.com/aws-backup/latest/devguide/multi-volume-crash-consistent.html) | 可为运行中的同一台 EC2 实例同步捕获多个 EBS 卷，保证崩溃一致性。[单卷操作指南](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-creating-snapshot.html)仍建议暂停写入，捕获根卷时建议停机。 |
| [Google Compute Engine](https://docs.cloud.google.com/compute/docs/machine-images) | 机器映像能捕获同一实例多个磁盘的一致时间点，内存不在范围内。应用一致性还要[协调客机写入](https://docs.cloud.google.com/compute/docs/disks/snapshot-best-practices)。 |

**Barn 的默认承诺是单机多盘崩溃一致。** 假设某一刻突然断电，重启时磁盘上能找回的状态，就是在线磁盘快照要保留的状态。客机中尚未落盘的内存数据、进程、SSH 会话和 TCP 连接不随之恢复。即使保存了内存，远端连接和共享目录也不会随虚拟机一起倒退。

这对 PostgreSQL 有一个硬要求。数据目录、WAL 和表空间若分布在不同虚拟盘上，必须在同一时间点捕获全部相关磁盘。恢复启动时，PostgreSQL 可能回放 WAL。若其中一部分在宿主共享目录，整套数据库就超出了快照能保证的范围。详见 [PostgreSQL 文件系统级备份](https://www.postgresql.org/docs/current/backup-file.html)。

**一组节点作为一份快照发布和恢复。** 各节点由不同的 QEMU 进程管理，捕获点会有先后。预检全部通过后，并发向各实例发送请求，记录每台机器的请求和响应时间，再报告整组的捕获时间窗口。任一节点失败就不发布这份快照。即使四个节点全部成功，也不能由此推断 PostgreSQL、etcd 与外部服务完成了一次共同的业务提交。

后续可以按需增加[客机文件系统冻结](https://www.qemu.org/docs/master/interop/qemu-ga-ref.html)。只在建立捕获点的短窗口冻结本地文件系统，随即解冻，后台复制继续。上线前要有独立于 CLI 存活的超时解冻机制。数据库停写和分布式协调仍由应用负责。

## 命令和自动化 {#cli}

[Vagrant](https://developer.hashicorp.com/vagrant/docs/cli/snapshot) 的快照能力取决于 provider，支持具名快照、`push` / `pop` 和恢复后的启动选项。Barn 可以沿用用户熟悉的动词，先把多节点保存、反复恢复同一基线和清理做完整。

| 拟议命令 | 行为 |
| --- | --- |
| `barn snapshot save NAME [NODE...]` | 默认保存当前整套已应用部署。显式节点决定唯一恢复范围，例如 `barn snapshot save before-ddl node-1 node-2`。同名拒绝覆盖。任一目标不符合保存条件就整组拒绝。 |
| `barn snapshot save NAME [NODE...] --dry-run` | 逐节点列出 `live` 或 `offline`、磁盘、共享目录、空间需求和阻塞原因。缺少在线能力返回 3，不关机、不创建文件。 |
| `barn snapshot list` | 只读列出当前 `BARN_HOME` 的名称、保存时间、节点、持久盘数量和文件长度总和。另列缺失或损坏的记录。 |
| `barn snapshot show NAME` | 展示快照 ID、逐节点捕获方式、时间窗口、一致性保证、身份、镜像版本与摘要、盘容量、外部共享和当前兼容性。快速查看不声称已校验全部内容。 |
| `barn snapshot restore NAME --dry-run` | 执行完整的只读预检，列出会覆盖的文件、排除项和阻塞原因。运行中的节点可查看清单，恢复预检返回冲突。 |
| `barn snapshot restore NAME` | 只能整体恢复保存时的节点集合。终端显示范围并要求输入 `restore NAME`。不自动关机、启动或运行 provision。 |
| `barn snapshot delete NAME` | 确认后只删除这一份快照，保留活动磁盘和其他快照。 |
{.wide}

第一版限定名称在当前 Linux 部署中唯一，采用 1–63 个小写字母、数字或短横线，首尾为字母或数字。内部用随机 ID 存储，禁止依靠名称拼接用户路径。恢复与删除都拒绝在等待确认期间被同名替换的快照。交互确认时逐一列明将覆盖的持久盘，要求额外确认这份清单。

自动化沿用全局 `--json`。建议输出 `id`、`scope`、`nodes`、`disks`、`persistent_disks`、`file_bytes`、`blockers` 和 `operation_id`。恢复预检另返回 `plan_hash`，覆盖快照 ID、清单摘要、目标身份和当前文件的设备号、inode、长度和修改时间，排除读取本身可能改变的访问时间。自动化可用 `--expect-plan` 绑定这次预检，避免两条命令之间同名快照或目标被替换。参数问题返回 2，恢复目标运行中或身份变化返回 4，空间不足返回 6，完整性失败返回 7，用户取消返回 130。预检不做写入，操作本身仍要重新验证。

> [!CAUTION]
> 非交互恢复和删除需要 `--yes`。覆盖持久盘时，自动化还要显式传 `--restore-persistent`。缺少此确认就整组拒绝，禁止只退根盘。下面假设 `baseline` 包含持久盘，宿主安装了 `jq`。

```bash {title="自动化恢复（拟议，目标已停机）"}
set -euo pipefail
plan=$(barn --json snapshot restore baseline --dry-run | jq -er '.plan_hash | select(length > 0)')
barn --json snapshot restore baseline --expect-plan "$plan" --yes --restore-persistent
```

## 如何看恢复预览 {#preview}

假设用 `barn snapshot save before-ddl node-1 node-2` 保存了两个数据库节点，两个节点都把持久盘挂在 `/data`，另有一台独立的控制节点 `meta`。执行 `barn snapshot restore before-ddl --dry-run` 时，如果 `node-2` 仍在运行，预检可以先从记录中列出范围，再返回 4。容量取自清单，此时不打开活动磁盘做离线检查。

```text {title="预览示意，拟议输出"}
Snapshot     before-ddl    scope=group    nodes=2
Replace      node-1        root 64 GiB    /data 128 GiB (persistent)    seed    NVRAM
Replace      node-2        root 64 GiB    /data 128 GiB (persistent)    seed    NVRAM
Keep         meta          outside the group
Keep         /workspace    9p host content
Requires     persistent disk confirmation (2)
Blocker      node-2        still running
```

这次预检不会改动任何节点。确认业务已经停写后，执行 `barn stop node-2`，重新预检，再决定是否覆盖两块持久盘。`meta` 上的监控数据和共享目录中的文件仍停留在当前时间点。若阻塞原因是基础镜像缺失，必须找回摘要一致的原件，不能用同名的新版镜像代替。

## 一份快照包含什么 {#scope}

从磁盘上的[已应用状态](https://github.com/pgsty/barn/blob/v1.6.0/internal/state/state.go)读取节点和制品。当前目录的清单可能已经切到下一个实验版本，保存和恢复都不重新发现清单、解析镜像别名或下载镜像。

| 对象 | 第一版建议 |
| --- | --- |
| 根盘 | 保存当前 qcow2 写时复制层，固定共享基础镜像的[绝对引用路径](https://github.com/pgsty/barn/blob/v1.6.0/internal/disk/disk.go)、格式、虚拟容量和 SHA-256。第一版只接收可验证的一层写时复制层加一份独立基础镜像。 |
| 数据盘 | 保存所有已连接的数据盘，包括临时盘和持久盘。记录名称、序列号、大小、挂载点、文件系统和持久属性。覆盖节点目录及 `disks/<node>/<disk>/disk.qcow2` 两种实际位置。保留并核对当前有效的 `ownership.json`，排除脱离节点的留存盘。 |
| 启动与身份 | 保存 `seed.iso` 和存在时的 `nvram.fd`。记录 VM UUID、代次、节点规格摘要、客机就绪摘要、架构、固件类型、镜像摘要、控制角色和部署公钥指纹。 |
| 当前宿主状态 | 保留当前 SSH 端口和主机配置、密钥目录、已应用规格、启动参数与共享源路径。禁止回放旧 PID、QMP 套接字、日志、锁和临时状态。 |
| 外部数据 | 9p 共享只记录映射，宿主目录中的文件不会回退。内存、设备运行状态、宿主网络及外部服务均在范围外。 |

[控制节点的种子](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/seed.go)和根盘可能含有部署私钥。快照目录仅限当前用户访问，目录模式 `0700`，文件最多 `0600`，不额外打包宿主私钥。清单和 JSON 输出只暴露指纹及必要元数据。

**恢复同一批虚拟机。** 对照 `BARN_HOME` 身份、选中节点的 UUID、代次、创建时间、[节点摘要](https://github.com/pgsty/barn/blob/v1.6.0/internal/spec/spec.go)、客机就绪摘要、磁盘映射和公钥指纹。在线扩容或控制节点改选后，`GuestSpecHash` 可能与 `SpecHash` 不同，两者分别核验。保留合法的下次启动参数 `PendingInvocation`。整套快照要求成员集合相同，显式选组只约束组内节点和共用部署设置。未选节点可以继续运行，操作者须自行处理它们与回退节点的业务关系。

Barn 按 [VM UUID 为 SSH 主机密钥设置别名](https://github.com/pgsty/barn/blob/v1.6.0/internal/openssh/ssh.go)。若在首次开机前保存，客机回退后可能重新生成主机密钥，与宿主已经信任的密钥冲突。第一版只接受已有主机密钥记录的节点。保存各节点对应的公钥指纹，恢复时按别名核对，记录缺失或变化就拒绝恢复。保留宿主上的 `known_hosts` 和现有信任检查。

停机保存也有边界。强制断电后捕获的文件系统可能仍需日志恢复，集群逐台停机也没有共同的业务时间点。单机回退可能让复制进度和成员信息与其他节点不一致。

## 在线捕获磁盘 {#online}

在线路径使用 [QEMU 的 `blockdev-backup`](https://www.qemu.org/docs/master/interop/live-block-operations.html)。复制过程中，客机可以继续写入。对后台尚未复制的块，QEMU 先保存覆盖前的内容，再让新写入通过。快照记录的是任务开始时的磁盘内容，数据量决定多久才能复制完。

1. **识别全部写入对象。** 根据 [Barn 的启动参数](https://github.com/pgsty/barn/blob/v1.6.0/internal/qemu/argv.go)和实际块设备图核对 `root`、`data0` 等节点。按设备、真实路径和格式定位可写的 UEFI 变量盘。QEMU 为它临时分配的名称可能随进程变化。拒绝漏盘、未知写入对象和冲突任务。只读种子可单独复制。
2. **先保护客机写入。** 探测 [QMP 的 `on-cbw-error` 能力](https://www.qemu.org/docs/master/interop/qemu-qmp-ref.html)，要求 `blockdev-backup` 支持 `break-snapshot`。该参数从 QEMU 10.1 引入，默认值 `break-guest-write` 可能把备份目标的错误传给客机。Barn [支持的 QEMU 版本](https://github.com/pgsty/barn/blob/v1.6.0/internal/platform/platform.go)包含更早的版本，应按实际能力启用在线保存。预留空间并控制并发，避免快照写满活动盘所在卷。
3. **为每台虚拟机建立一个捕获点。** 在私有工作目录准备目标，根盘采用 `sync=top`，目标引用已核验的同一基础镜像。独立数据盘和可写 UEFI 变量盘采用 `sync=full`，保持各自格式。持久化操作 ID、进程身份、目标和任务 ID，核对全部目标后，在每台虚拟机的一次 `transaction` 中提交所有 `blockdev-backup` 操作。
4. **逐任务确认完成。** 采用 `completion-mode=individual` 和 `auto-dismiss=false`。事务成功只表示任务启动，[异步复制仍会失败](https://www.qemu.org/docs/master/interop/bitmaps.html)。当前 [QMP 客户端](https://github.com/pgsty/barn/blob/v1.6.0/internal/qmp/qmp.go)每条命令重新连接。用 `query-jobs` 核对每个任务的终态和错误，持久化结果，再移除任务和目标设备。确认文件脱离 QEMU 后才做离线检查和同步。
5. **处理失败与中断。** 一项失败就取消本次其余未完成任务，确认文件已释放后再清理。连接中断时，按进程身份和任务 ID 重新查询。状态不明时保留工作目录，阻止冲突操作，不盲目重发、不终止客机。只有全部节点都成功并通过验证后才发布。

## 在线与离线共用的存储布局 {#storage}

两条路径都生成独立的快照文件，活动根盘继续直接引用原基础镜像。已停机时直接克隆现有文件，恢复时再从快照克隆一个可写副本，保持快照只读使用。任何一份快照都能独立删除，重复保存不会拉长基础镜像链。

| 方案 | 判断依据 |
| --- | --- |
| 宿主文件克隆或稀疏复制 | 用于停机保存和恢复。macOS 优先 [`clonefile`](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/clonefile.2)，Linux 优先 [`FICLONE`](https://www.man7.org/linux/man-pages/man2/ioctl_ficlone.2.html)。仅在文件系统明确不支持时回退到保留空洞的复制。拒绝硬链接和未核验的跨卷替换。 |
| [`qemu-img snapshot`](https://www.qemu.org/docs/master/tools/qemu-img.html) | 每次对一份镜像生效。中途退出会让不同盘停在不同时间点，另需协调 NVRAM、种子和恢复日志。 |
| [外部写时复制层](https://www.qemu.org/docs/master/interop/live-block-operations.html) | 保存时创建新活动层很快。每层都增加依赖，删除中间版本需要处理子层和合并。 |
| `qemu-img convert` 展平 | 可以摆脱基础镜像依赖，适合将来独立导出。重复保存会反复复制各节点共用的内容。 |
| [`savevm` 与临时 `-snapshot`](https://www.qemu.org/docs/master/system/images.html) | 前者包含内存和设备状态，后者把写入放在临时文件中。第一版保存可反复使用的具名磁盘集。 |
{.wide}

同一文件系统内的文件克隆只解决单个文件的复制成本。校验、空间耗尽和多文件切换仍由 Barn 负责。空间预检分别显示文件长度、保守的复制空间需求与可用空间。克隆后的独占字节数未知，后续写入仍可能耗尽空间。

## 保存、恢复与中断处理 {#transaction}

建议把新文件集中在 `$BARN_HOME/snapshots/`，避开有严格文件白名单的节点目录和[持久盘目录](https://github.com/pgsty/barn/blob/v1.6.0/internal/persistent/store.go)。保存清单写入版本、快照 ID、名称、UTC 时间、范围、各节点的捕获方式、时间窗口、一致性保证、节点身份和每个制品的逻辑角色、相对路径、长度及 SHA-256。目录名使用 ID。扫描已发布清单即可列举快照，第一版无需另建可变索引。

```filetree
$BARN_HOME/snapshots/
├── saved/<id>/
│   ├── manifest.json
│   └── nodes/<node>/          # 根盘写时复制层、数据盘、种子、UEFI 变量
├── work/<operation-id>/
│   ├── journal.json           # 预期身份、原件与候选件、提交阶段
│   ├── stage/                 # 完整候选文件
│   └── undo/                  # 已移出的当前文件
└── trash/<id>/                # 已取消发布，等待清理
```

1. **确认范围。** 短暂持共享锁读取快照 ID、清单摘要、目标节点、磁盘身份和变更信息。释放锁后等待输入。真正写入时按[镜像清理](https://github.com/pgsty/barn/blob/v1.6.0/internal/image/prune.go)和 [`up`](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/up.go) 的锁顺序，先取镜像引用分配锁 `allocator.lock`，再取部署独占锁。锁内不再申请上游镜像锁或访问远程镜像目录。复核预览，即便同名节点被重建也应中止。
2. **核验运行状态和磁盘。** 保存只接受已完整提交的 `running` 或 `stopped` 节点，恢复只接受 `stopped`。用[进程与 QMP 审计](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/audit.go)和全局 QEMU 发现核对实际身份，排除孤儿与状态不明的实例。存在未完成的准备、扩容、持久盘转移或恢复时先处理原操作。核验所有者、路径、链接、格式、backing 链和每份基础镜像摘要。活动盘经 QMP 检查，禁止直接克隆活动文件。[离线工具](https://www.qemu.org/docs/master/tools/qemu-img.html)只对已释放的镜像运行 `qemu-img check`，不强制共享、不修复、不格式化。恢复前逐项核验快照文件的长度与摘要。
3. **保存。** 按节点状态在工作目录生成全部制品，核对文件内容并同步，最后写清单并同步目录。通过同卷目录改名单次发布，再同步源和目标父目录。发布前失败只留下工作目录，发布后的重试按 ID 判断提交结果。删除只要求核验本地快照的归属、清单和文件边界，无需原虚拟机或基础镜像仍然可用。删除时不要求节点停机。先把快照移入回收目录，再按清单清理。
4. **恢复。** 根据当前状态重建允许写入的路径，不直接执行清单中的命令或使用清单指定的绝对目标。先准备并验证全部候选件，确认每个目标都能同卷改名。写入并同步包含全部新旧文件身份的预写日志，再逐项把原件移到 `undo/`，把候选件移到原位置，每次同步涉及的目录。整组复验通过后，原子发布并同步唯一提交标志。
5. **重放。** 先按日志核对全部文件身份。日志完整且确认没有提交标志时，按逆序退回恢复前的整组文件。提交标志落盘后中断，保留已恢复的一组并继续清理。恢复中再次中断应能重复执行。若提交标志损坏，或原件、候选件与日志对不上，保留现场并阻止启动。读命令只报告未完成状态，下一次独占操作先重放。显式 `--dry-run` 不触发重放。

多次改名本身不具备整组原子性。所有启动、修改、清理入口都必须先检查恢复日志，包含可以绕过常规加锁入口的全局清理。只读状态在切换期间应报告忙或恢复待处理。复制阶段允许取消。一旦开始切换，必须先完成提交或回退再返回。提交后即使清理失败，也要明确报告恢复已生效、清理待完成。所有清理和就绪状态更新都应能按操作 ID 重试，最后再将包含日志和提交标志的整个工作目录移出待重放范围。需要业务上的再次回退时，使用事先另存的 `after-upgrade`。

## 与现有命令衔接 {#lifecycle}

| 操作 | 建议规则 |
| --- | --- |
| 启停、`up`、`plan` | 继续使用当前状态。恢复不改变清单，清掉目标节点的过期就绪告警和时钟采样，保留事件历史并记录恢复。启动时按现有机制复查身份、端口和共享目录。 |
| `resize` | CPU 和内存可改，恢复前须调回匹配的规格。影响已存快照的根盘扩容先拒绝，列出依赖项，遵守[根盘只增不减](../root-disk-growth/)的约束。 |
| `destroy`、`recreate` | 普通操作遇到依赖目标节点的快照就提前拒绝，列出需要显式删除的快照。整套快照存在时阻止新增节点。即便只删除未选节点，若会引起组内控制角色或共用设置变化，也要提前阻止。 |
| `destroy --purge`、`purge`、`nuke` | 沿用现有终止清理范围，连同目标内的快照一起删除。把数量、范围、文件身份和清单摘要纳入确认及锁内复核。保留既有 `--ask` 语义。遇未知文件或损坏记录先停止该范围的删除。 |
| `ps`、镜像清理与密钥清理 | 只有快照的目录也要可发现。扩展[镜像引用检查](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/deployment.go)与[全局清理](https://github.com/pgsty/barn/blob/v1.6.0/internal/linuxvm/global_nuke.go)，保护被引用的旧基础镜像及密钥，直至移除最后的依赖。 |

这些保护需要新版 CLI 才能执行。上线前还要验证旧版二进制访问包含快照的目录时会发生什么，明确降级步骤。第一版暂缓跨部署导入、从已销毁实例复活、自动保存、栈式快照、在线内存快照和原生 `barn mac`。后者还需单独处理 Apple 平台身份、辅助存储与磁盘父子关系。

## 本机实验和发布条件 {#evidence}

### 在线保存与错误处理 {#live-tests}

2026 年 12 月 12 日，在 macOS arm64、HVF、QEMU 11.1.4 上启动隔离的 QEMU 进程，挂接根盘写时复制层、独立数据盘、可写的 64 MiB UEFI 变量盘、只读种子和 9p 共享。通过 QEMU 监视器向设备后端写入标记，限制后台复制速度，在任务启动后再次写入。

- 三轮单机实验中，三份快照都保留了首次写入，活动文件都收到了后续写入。根盘保留基础镜像引用，也保留覆盖基础镜像的零块。监视器没有收到 `STOP` 或 `RESUME` 事件。另一次断开 QMP 后重连找到了三个任务，结果仍符合预期。
- 在备份目标的指定扇区模拟写入错误。默认策略下，活动盘的同一笔写入也报错，标记停留在旧值。改用 `break-snapshot` 后，快照失败，活动盘留下新值。另一次三盘实验中，两个任务成功，一个报错，因此必须检查每项结果。
- 故意缺少最后一个目标时，`completion-mode=grouped` 在本机两次超时，`completion-mode=individual` 返回明确错误、没有遗留任务，活动盘仍可写。这里只记录该版本与该构造下的现象。

这些实验覆盖块设备、固件与控制通道。没有启动完整 Linux 系统或运行数据库，未测量客机业务停顿时长。在线保存的耗时不能套用下一节的文件克隆数字。

### 离线复制与恢复 {#offline-tests}

2026 年 12 月 12 日，在 macOS arm64、APFS、QEMU 11.1.4 上构造 4 个模拟节点。共用一份虚拟容量 2 GiB 的基础镜像，写入 256 MiB。每节点一块 2 GiB 根盘写时复制层和一块 1 GiB 独立数据盘，各额外写入 32 MiB。串行复制 8 个文件，逐文件及目录同步。轮换顺序跑三轮，各列取中位数，使用 `qemu-img compare` 对照客机可见内容。

| 方案 | 复制与同步 | 逐文件 SHA-256 | 8 次离线检查 | 8 份文件长度总和 | 根盘链深度 |
| --- | ---: | ---: | ---: | ---: | ---: |
| APFS `clonefile` | 0.89 ms | 109.90 ms | 91.81 ms | 258.5 MiB | 2 |
| 遍历数据区间的稀疏复制 | 45.37 ms | 102.96 ms | 95.53 ms | 258.5 MiB | 2 |
| `qemu-img convert -O qcow2` 展平 | 310.50 ms | 500.50 ms | 90.30 ms | 1,282.5 MiB | 1 |

文件长度合计不含共享基础镜像，也无法衡量 APFS 独占空间。计时未包含基础镜像哈希、种子、NVRAM、应用停写、虚拟机启停和完整 Barn 事务。数据较小且可能命中缓存，适合比较机制。首版应分别显示复制进度和验证进度。

- 在 8 份原件移出和 8 份候选件就位后分别强制退出，另在提交标志落盘后退出。临时文件原型每次连续重放两遍，提交前 16 个断点全部回到原组，提交后 1 个断点保留恢复组。恢复后连续两轮修改活动盘，基线摘要始终相同。
- 用较小的 8 盘样本，在退回原组的途中再次中断 72 种组合，在提交后清理时再次中断 8 种组合。各组合再重放两次，文件身份与摘要都符合预期。另将 `undo/` 中的一份原件分别移走或替换，原型均在移动任何文件前停止。这些实验模拟进程退出，物理断电还需另测。
- 对根盘和数据盘逐个应用内部快照，在两次操作之间观察到根盘为旧值、数据盘为新值。另加三层外部写时复制层后，根盘链深度由 2 变为 5。
- 移走基础镜像后，完整 backing 链检查报错。另一次在原路径改变基础镜像内容，链深度不变，`qemu-img check` 通过，客机可见字节却变了。恢复前必须验证基础镜像摘要。

**交付顺序。** 先在 `internal/linuxvm` 实现只读清点和兼容性判断，在独立的 `internal/snapshot` 包实现文件复制、清单与事务重放，在 `internal/qmp` 补齐在线复制所需的接口。先接入全部生命周期保护和缓存引用，再在 `cmd/barn` 开放命令。发布前补齐 Linux 支持和不支持文件克隆两种路径、磁盘满与取消、恢复过程再次中断、主机密钥变化、名称复用、旧镜像下架、持久盘重新挂载、并发启动与全局清理等测试。最后在 HVF 和 KVM 上实际启动多节点客机，验证两轮回退后的根盘与数据标记、SSH 身份、NVRAM、文件系统、业务健康及未选节点。还要在数据库持续写入、WAL 单独挂盘的条件下验证恢复，实测写入延迟和故障时的行为。
