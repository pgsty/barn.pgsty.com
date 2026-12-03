---
title: 配置
description: 定义 Linux 实验环境的主机清单：文件结构、Barn 读取的变量与默认值，以及命令行参数和环境变量如何覆盖它们。
weight: 10
icon: fa-solid fa-file-code
aliases: [/docs/concepts/project-model/]
lastmod: 2026-12-03
---

一套 Linux 实验环境就是一份 YAML 文件，每个节点以固定 IPv4 地址登记在其中。本页说明这份文件的结构、Barn 读取的每个变量及其默认值，以及命令行参数和环境变量如何覆盖它们。
{#a-complete-inventory}

```yaml {title="barn.yml"}
all:
  vars:                                  # 作用于下面所有主机
    admin_ip: 10.10.10.10                # 控制节点
    vm_image: d13                        # Debian 13
  children:                              # 普通 Ansible 分组，可以嵌套
    lab:
      vars:
        vm_mem: 4GiB                     # 组级默认值，覆盖 all.vars
      hosts:
        10.10.10.10: { nodename: meta }  # 键即节点在实验网段 /24 中的地址
        10.10.10.11: { nodename: node-1 }
        10.10.10.12: { nodename: node-2, vm_cpu: 2 }  # 主机变量优先于分组变量
```

这是一份普通的 Ansible 主机清单。Barn 只读取 `vm_*` 变量和少数 Pigsty 字段，其余内容一概忽略，因此同一份文件也能交给 Pigsty 或 Ansible 使用：在 Pigsty 的 `pigsty.yml` 里加上 `vm_*` 变量，Barn 就会创建出剧本所要操作的那些节点。

启动任何虚拟机之前，先校验文件并预览效果：

```bash
barn validate -f barn.yml
barn --json validate -f barn.yml
barn plan -f barn.yml
```

`validate` 对照本地镜像目录检查 YAML 语法、字段规则与镜像引用，不启动虚拟机，也不下载镜像。JSON 输出包含 `valid`、`source`、`spec_hash` 与 `resolved`；本地镜像目录无法读取时，结果会附带警告，镜像选择器保持未解析。要对照其他仓库的镜像目录校验，请传入 `--repo`，例如中国镜像源用 `--repo https://repo.pigsty.cc/barn`（`validate` 没有 `--mirror`）。`validate` 查不到的内容由之后的 `up` 校验：`local-*` 镜像字节、宿主能力、共享目录、网络与客机 SSH。

如果想从模板起步，`barn init [meta|dual|trio|full]` 会写出 1、2、3、4 节点的清单：`meta` 位于 `.10`，`node-1`、`node-2`、`node-3` 依次位于 `.11`–`.13`。模板只定义虚拟机，Pigsty 服务角色仍由你的剧本决定。`--cidr` 可把模板换到另一个 `/24` 并保留末位主机号，`barn init full -o -` 则把模板打印到标准输出而不写文件。

## 发现顺序 {#discovery}

需要期望状态的命令按以下顺序查找清单，采用第一个存在的来源：

1. `-f` 指定的路径。
2. 当前目录下的 `barn.yml`、`barn.yaml`、`pigsty.yml`、`pigsty.yaml`，四者格式相同。第一个命中的文件若有解析或校验错误，命令直接报错，不会继续尝试下一个文件名。
3. `BARN_HOME` 中保存的已应用规格，仅限 `plan`、`up`、`reload`、`recreate` 与 `resize`。

| 命令 | 期望状态来源 |
|---|---|
| `plan`、`up`、`reload`、`recreate`、`resize` | `-f`，其次本地发现，最后是已应用规格 |
| `validate` | `-f`，其次本地发现；两者都没有时报错，即使已有部署 |
| `setup [template]` | `-f`，其次本地发现，否则生成 `meta`；模板参数与 `-f` 互斥 |
| `init [template]` | 不读取任何状态，直接写出新清单；`--force` 覆盖已有文件 |
| `hosts install` | 默认从已应用状态发布节点名称，显式传入 `-f` 时读取该清单及其中的 `vm_hosts` |
| `start`、`stop`、`restart`、`status`、`destroy`、`purge` | 操作 `BARN_HOME` 中的已应用部署 |
{.wide .expand}

清单最终必须解析为不超过 4 MiB 的普通文件；Barn 会跟随符号链接，共享目录的相对路径以清单真实文件所在目录为基准。

### 每个 `BARN_HOME` 一套 Linux 部署 {#one-deployment-per-barn-home}

每个 `BARN_HOME`（默认 `~/.barn`）只保存一套 Linux 部署。清单描述期望状态，`BARN_HOME` 记录实际已应用的状态。实验环境由固定地址定义，而不是由你所在的目录定义，所以重命名或移动清单不会产生第二套部署，使用已应用状态的命令（`status`、`ssh`、`stop`、`start`、`destroy` 等）在任何目录下都能执行。如果自行设置 `BARN_HOME`，请使用绝对路径，确保各个工作目录指向同一套部署。设计取舍见[设计说明](../../about/design/#one-linux-lab-per-user)。

## Barn 读取什么 {#what-barn-reads}

清单需要顶层 `all:` 分组。Barn 遍历其中的 `hosts` 与嵌套 `children`，只读取节点 IPv4 键、`nodename`、`admin_ip`、`pg_cluster`、`pg_seq`、`node_admin_username`、`node_admin_uid` 以及 [`vm_*` 变量](#vm-variables)。Barn 直接解析静态 YAML，不执行 Ansible 清单插件和 Jinja 表达式，也不加载 `group_vars`、`host_vars`。

- **其他字段**：`pg_role`、`pg_version`、`repo_*`、`node_packages` 等不在上述范围内的变量一律忽略，修改它们不会产生虚拟机漂移。
- **继承**：变量按 `all.vars` → 嵌套 `children.<group>.vars` → 主机变量逐层继承，层级最深者生效。主机上声明的 `vm_disks` 等列表会整体替换继承来的列表。同一深度的两个兄弟分组给同一节点设了不同值时，请在主机上显式设置该变量。
- **重复主机**：同一个 IPv4 地址出现在多个分组中时视为同一节点，各组继承的变量合并。
- **控制节点**：`all.vars` 中的 `admin_ip` 指定控制节点。未设置或未命中任何托管节点时，Barn 按遍历顺序（每个分组先读 `hosts`，再读 `children`）选第一个托管节点。请显式设置 `admin_ip`，避免调整分组顺序时控制角色随之改变。
- **登录账号**：所有节点共用一个匹配 `[a-z_][a-z0-9_-]{0,31}` 的登录用户，默认 `dba`。使用 `dba` 时，显式设置的 `node_admin_uid` 必须为 `88`；使用自定义用户时，`node_admin_uid` 只需是整数，实际 UID 由客机分配。
- **跳过的主机**：`vm_skip: true` 标记物理机或外部主机。这类主机可以用主机名或 IPv6 作为键，也不参与托管 `/24` 的推导；清单中至少要保留一个托管节点。已部署的节点被跳过后，`plan` 会将其标记为 `missing`，但不会销毁。
- **严格的 `vm_*` 命名空间**：未知 `vm_*` 键（附拼写建议）、类型错误、Jinja 模板、重复键和多文档 YAML 都会报错，并给出行号与违反的规则。支持 YAML 锚点与 `<<` 合并键：显式键优先，其次是合并序列中排在前面的映射。

## VM 变量 {#vm-variables}

| 变量 | 默认值 | 含义 |
|---|---|---|
| `vm_skip` | `false` | 跳过该物理机或外部主机，不为它创建虚拟机 |
| `vm_image` | `d13`（1.5.0 新建环境） | 镜像系列、`:channel` 通道引用或 `image@version` 版本选择器，见[镜像与架构](#image-and-architecture) |
| `vm_version` | 未设置 | 匹配该数值前缀的最新版本，例如 `9` 或 `9.7` |
| `vm_arch` | `native` | 部署级客机架构，默认跟随宿主，可设为 `amd64` 或 `arm64` |
| `vm_cpu` | `1` | 基础 vCPU 数，缩放后的有效值必须在 `1`–`256` 内 |
| `vm_mem` | `2048` | 基础内存：裸整数按 MiB 计，也可写 `8GiB` 等容量字符串（最低 `512MiB`） |
| `vm_scale` | `1` | 只倍乘 CPU 和内存的正整数 |
| `vm_hosts` | `[]` | 额外的宿主 `/etc/hosts` 映射，只能在 `all.vars` 中声明 |
| `vm_disk` | `64` | 根盘容量：裸整数按 GiB 计，也可写 `64GiB` 等容量字符串 |
| `vm_disks` | `[{path: /data}]` | 额外数据盘；默认是一块挂载到 `/data` 的 128 GiB 非持久盘 |
| `vm_alias` | `[]` | 写入客机 `/etc/hosts`、SSH 配置及可选宿主 `/etc/hosts` 的附加名称 |
| `vm_shares` | `[]` | QEMU 9p 宿主目录共享，适用于 Linux 与 macOS 宿主 |
{.wide .expand}

空的主机条目（`10.10.10.10: {}`）即按上述默认值定义一台完整虚拟机。

裸整数在 `vm_mem` 中表示 MiB，在磁盘容量中表示 GiB。容量字符串由正整数加不区分大小写的单位组成，`8G`、`512m`、`4gib`、`64GB` 都有效。`K/M/G/T` 与 `KiB/MiB/GiB/TiB` 按二进制倍率计算，`KB/MB/GB/TB` 按十进制倍率计算。小数（`1.5GiB`）和无单位字符串（`"8192"`）无效。`up` 会检查根盘不小于基础镜像的虚拟大小。

## 名称与地址 {#names-and-addresses}

节点名称依次取自显式 `nodename`、`<pg_cluster>-<pg_seq>`、`node-<IP末段>` 中第一个可用的来源。名称在部署内必须唯一，长度 1–63 个字符，只含小写字母、数字和连字符，且不能以 `-` 开头或结尾。`vm_alias` 可追加小写 DNS 名称（允许点号），不得与任何节点名或其他别名重复。请为每台主机显式设置 `nodename`，否则修改 `pg_cluster` 会让已有节点变成一个 `missing` 的旧节点外加一个新节点。

每个节点有两块网卡：一块经 QEMU 内置 NAT 访问互联网，另一块接入固定的 `/24`，节点之间按清单中的地址互访。所有托管节点必须位于同一个 RFC1918 `/24`：`.1` 是宿主网关，`.2`–`.8` 保留，`.9`–`.254` 分配给节点。在客机内执行 `ip -br addr`，可以看到固定 IP 网卡上的清单地址。

## 资源缩放 {#resource-scaling}

`vm_scale` 倍乘 CPU 和内存，用一个数字就能整体放大或缩小实验环境。Barn 先按继承关系分别解析 `vm_cpu`、`vm_mem` 和 `vm_scale`，再只乘一次：

```text
CPU  = 解析后的 vm_cpu（默认 1）× 解析后的 vm_scale（默认 1）
内存 = 解析后的 vm_mem（默认 2048 MiB）× 解析后的 vm_scale（默认 1）
```

| 配置 | 有效 CPU | 有效内存 |
|---|---:|---:|
| 均未配置 | 1 | 2 GiB |
| `vm_scale: 3` | 3 | 6 GiB |
| `vm_cpu: 2`、`vm_scale: 3` | 6 | 6 GiB |
| `vm_mem: 4GiB`、`vm_scale: 3` | 3 | 12 GiB |
| `vm_cpu: 2`、`vm_mem: 4GiB`、`vm_scale: 3` | 6 | 12 GiB |

倍数不会逐层累乘：主机上的 `vm_scale: 1` 会替换分组的 `vm_scale: 3`。倍数取 1–256 的整数，同时受 256 vCPU 上限与内存溢出检查约束；带引号的数字、小数、布尔值、null、零和负数均无效。基础内存仍需至少 512 MiB。根盘、数据盘和共享目录不参与缩放。键名只能是 `vm_cpu` 和 `vm_mem`（`vm_memory` 不是别名）。

先用 `barn plan -f pigsty.yml` 预览 CPU 或内存变更，再用 `barn resize -f pigsty.yml` 应用。这些默认值在 1.2.0 中有变化，省略它们的清单从 1.1.0 升级后会得到不同结果（见[升级 Barn](../../start/installation/#upgrade-barn)）。没有清单、直接使用已应用状态的命令保留记录中的资源。

## 规格覆盖 {#specification-overrides}

有六个字段也可以按命令设置，脚本和临时试验无需修改文件就能调整实验环境（1.2.0 起提供；1.1.0 只有 `--image` 与 `--arch`，且不支持环境变量）。

| 清单字段 | 命令行 | 环境变量 | 默认值 |
|---|---|---|---|
| `vm_image` | `--image/-I` | `BARN_IMAGE` | `d13`（1.5.0 新建环境） |
| `vm_arch` | `--arch/-A` | `BARN_ARCH` | `native` |
| `vm_cpu` | `--cpu/-C` | `BARN_CPU` | 1 |
| `vm_mem` | `--mem/-M` | `BARN_MEM` | 2048 MiB |
| `vm_scale` | `--scale/-S` | `BARN_SCALE` | 1 |
| `vm_disk` | `--disk/-D` | `BARN_DISK` | 64 GiB |
{.wide .expand}

```bash
barn init full -C 2 -M 4GiB -S 2 -D 128GiB
barn plan -f barn.yml -S 3
BARN_SCALE=2 barn validate -f barn.yml -S 1
```

每个字段按节点分别解析，取第一个设置了它的来源：

1. 命令行参数
2. 非空环境变量
3. 主机变量
4. 最深层子组
5. 父组
6. `all.vars`
7. 默认值

- CPU 和内存始终是基础值，最后各乘一次最终倍数。`-S 3` 会替换倍数而不是再乘一次；要指定精确的 CPU 和内存，请加 `-S 1`。
- 命令行和环境变量的值覆盖所选节点上的主机变量。希望保留节点特例时，把公共默认值写在 `all.vars`。
- 清单本身仍须有效：语法、字段类型与继承冲突照常检查。
- 只含空白的环境变量视为未设置；被命令行参数遮蔽的无效环境值不会报错，例如 `BARN_CPU=bad barn plan -C 2` 使用 2。Barn 给出的后续命令会把生效的环境覆盖写成显式参数。

| 命令 | 接受的覆盖 | 效果 |
|---|---|---|
| `init`、生成模板的 `setup` | 全部六项 | 连同默认值写入新清单；CPU 与内存按基础值加倍数保存 |
| 交互式生成清单的 `up` | 全部六项 | 保存在生成的清单中 |
| `validate`、`plan`、`up`、`reload`、`recreate` | 全部六项 | 只改变本次的期望规格，不回写 YAML，因此下次按原文件执行时会报告漂移 |
| `resize` | 全部六项 | 应用 CPU 与内存变更并扩大根盘；`-I`/`-A` 只做一致性检查 |
| 复用已有清单的 `setup` | 无 | 拒绝这些参数，忽略环境变量 |
| `start`、`stop`、`restart`、`status`、`destroy`、`purge` | 无 | 使用已应用状态，忽略环境变量 |
{.wide .expand}

镜像命令和 `barn mac` 同样忽略这六个变量；`image info` 与 `image pull` 有自己的 `-A`。没有清单、只有已应用状态时，`--scale` 或 `BARN_SCALE` 要求提供 `-f`；此时 `-C` 和 `-M` 按隐含倍数 1 设置绝对值。

`--disk` 设置根盘的绝对容量，必须不小于基础镜像的虚拟大小：`plan` 用镜像目录元数据检查，创建时再按实际镜像检查一次。它在创建、显式 `recreate` 以及 `resize -D` 原地扩容时生效（`BARN_DISK` 配合 `resize` 只能扩大）。扩容只支持末尾的普通 ext4/XFS 根分区，且不能缩小，详见[根盘扩容](../cli/#root-disk-growth)。默认的 128 GiB `/data` 盘与根盘相互独立。

## 镜像与架构 {#image-and-architecture}

`vm_image` 按节点选择客机操作系统，`vm_arch` 为整套部署选择一种 CPU 架构。1.5.0 新建的环境默认使用 Debian 13（`d13`），架构跟随宿主。在 Barn 1.4.0 上，用 `barn init -I d13` 即可把同一镜像写入新清单。

```bash
barn plan -I d13                 # Debian 13，架构仍取自环境变量、清单或宿主
barn up -I d13 -A amd64          # 本次使用 amd64 的 Debian 13
barn plan -A native              # 用宿主架构覆盖清单架构
barn init full -I d13 -A arm64   # 把两项选择写入新清单
```

### 优先级 {#image-and-architecture-precedence}

| 顺序 | 镜像（按节点） | 架构（整套部署） |
|---:|---|---|
| 1 | `--image/-I`，作用于所选节点 | `--arch/-A` |
| 2 | `BARN_IMAGE` | `BARN_ARCH` |
| 3 | `vm_image` 与 `vm_version`：主机，其次各级分组，最后 `all.vars` | `vm_arch` |
| 4 | 已有部署取保存的默认值，新环境取内置默认值 | `native`：宿主架构 |
{.wide .expand}

`-I` 与 `BARN_IMAGE` 同时替换 `vm_image` 和 `vm_version`。`d13` 这类不带后缀的系列名不改变架构；`-A native` 会覆盖环境变量与清单，重新跟随宿主。

| 架构值 | 别名 | 含义 |
|---|---|---|
| `native` | — | 跟随当前宿主，也是默认值 |
| `amd64` | `x86_64`、`x64` | x86-64 客机 |
| `arm64` | `aarch64`、`a64` | ARM64 客机 |
{.wide .expand}

### 带架构后缀的别名 {#architecture-suffixed-aliases}

以 `a`（`arm64`）或 `x`/`i`（`amd64`）结尾的镜像别名，如 `el10a`、`d13x`、`d12i`、`ea`、`ua`、`da`，自带架构。读取清单的命令按以下规则解析：

- 通过 `-I` 或 `BARN_IMAGE` 传入时，后缀决定部署架构，并覆盖 `vm_arch`。
- 写在 `vm_image` 中时，后缀优先于模板生成的 `vm_arch: native`。具体的 `vm_arch` 若指向另一种架构则校验失败，各节点后缀不一致时同样失败。
- `-A` 与 `BARN_ARCH` 必须与仍在生效的每个后缀一致：指定另一种架构或 `native` 都会以退出码 `2` 失败；取值一致时（如 `el10a -A arm64`）可以通过。

### 镜像选择细节 {#image-selection-details}

- `vm_arch` 属于整套部署，请在 `all.vars` 中统一设置一次；每个托管节点必须解析为同一架构。
- 镜像目录必须提供所需架构。缺少该变体时直接报错，Barn 不会改用其他架构。
- 已有环境省略 `vm_image` 时，原有节点和新增节点都使用部署保存的默认镜像。单独指定的 `vm_version` 从这个系列中选择版本。新环境使用二进制内置的默认镜像，即使自定义仓库另有默认值。
- 解析清单时，内置别名会先归一化：`ubuntu` → `u26`、`rocky` → `el10`、`debian` → `d13`。使用自定义仓库时，请在 `vm_image` 中填写规范系列名，不要把内置别名改指其他系列。

`vm_version` 可以把系列与版本前缀分开书写：

```yaml {title="barn.yml"}
vm_image: el9
vm_version: "9.9"
```

镜像目录中存在完全相同的版本号时精确匹配；否则按点号分段匹配数值前缀并选最高版本（`9.9` 选最新的 `9.9.*` 构建，`9` 选最新的 `9.x` 版本，`9.10` 排在 `9.9` 之后）。`vm_version` 只能配合不带 `:channel` 或 `@version` 的系列名使用。

### 保留或更改选择 {#keep-or-change-image-and-architecture}

- `up`、`plan`、`reload`、`recreate`、`resize` 和 `validate` 上的覆盖只对本次执行有效。要长期保留，请设置 `all.vars.vm_arch` 和相应节点或分组的 `vm_image`，并删掉被替代的 `vm_version`。`init` 和生成模板的 `setup` 会把两者写入新清单；`setup` 遇到已有清单时拒绝 `-I`/`-A`。
- 没有清单文件时，生命周期命令在已保存规格的基础上应用覆盖。`start` 和 `restart` 始终使用已应用状态。
- Barn 不会就地转换已有虚拟机。修改 `vm_arch` 或省略 `-A` 后，`up` 会报告漂移；切换架构需要选中全部已有节点执行 `recreate`。`resize` 不能更改镜像或架构。
- 客机架构与宿主不同时，Barn 使用 QEMU TCG 软件模拟。Linux 上的 `barn setup` 只安装本机架构的模拟器，请先自行安装目标 `qemu-system-*` 与 UEFI 固件。详见[运行时策略](../images/#runtime-policy)。

## 数据盘 {#data-disks}

每个节点默认有一块独立于根盘的 128 GiB `/data` 盘，测试数据放在单独的设备上；设置 `persistent: true` 后，它还能在 `destroy` 和 `recreate` 之后保留下来。`vm_disks` 会替换这个列表，`vm_disks: []` 则不创建任何数据盘。

```yaml {title="barn.yml"}
vm_disks:
  - path: /data
    size: 128
    fs: auto
    persistent: false
```

| 字段 | 默认值 | 含义 |
|---|---|---|
| `path` | 必填 | 绝对挂载路径，自动规范化，可含空格、Unicode 与 shell 标点。简单路径沿用原有磁盘名，其他路径使用稳定的摘要名。同一节点内磁盘标识必须唯一，系统目录与重叠的挂载路径会被拒绝 |
| `size` | `128` | 容量：GiB 整数或容量字符串 |
| `fs` | `auto` | `auto`、`xfs` 或 `ext4`。空白的 `auto` 盘在客机有 `mkfs.xfs` 时格式化为 XFS，否则用 ext4；显式指定 `xfs` 或 `ext4` 时必须具备对应工具，不会降级。健康的已有文件系统直接挂载 |
| `persistent` | `false` | 设为 `true` 时，普通 `destroy` 与 `recreate` 会在宿主上保留磁盘镜像；只要磁盘标识与定义保持兼容，重建后的节点会重新挂载它 |
{.wide .expand}

数据盘是测试存储：`up` 可能重置已损坏的 ext4 或 XFS 文件系统，持久盘也不例外。具体规则见[Barn 何时重置数据盘](../../start/storage/#when-barn-resets-a-data-disk)。

## 目录共享 {#shares}

`vm_shares` 通过 QEMU Virtio-9p 把宿主目录挂载进 Linux 客机，适合在宿主上编辑的源码与构建产物。Linux 和 macOS 宿主均可使用。原生 macOS 客机通过 VirtioFS 挂载目录，可用 [`barn mac up`](../commands/mac/#barn-mac-up) 或 [`barn mac configure`](../commands/mac/#barn-mac-configure) 的 `--share` 选项配置。

```yaml {title="barn.yml"}
vm_shares:
  - host: ./src
    guest: /src
    readonly: true
```

| 字段 | 默认值 | 含义 |
|---|---|---|
| `host` | 必填 | 绝对路径、`~/`、相对清单的路径或目录符号链接。目录必须存在、当前用户可访问（无须归其所有），且不与 `BARN_HOME` 重叠 |
| `guest` | 必填 | 绝对挂载点，自动规范化；接受空格、Unicode 与 shell 标点，不接受控制字符 |
| `readonly` | `true` | 设为 `false` 即为可写共享 |
{.wide .expand}

- 宿主 QEMU 与客机内核须支持 9p，共享数量受后端设备限制。
- 共享按当前用户的实际文件系统权限访问。宿主源目录可以重叠，也可以有多个读者或写者，并发写入由你自行协调。
- 客机挂载点不能彼此重叠，也不能与数据盘挂载点、系统目录或登录用户的 `.ssh` 目录重叠。不要把 PostgreSQL 数据目录放在 9p 上。
- 客机用户无法写入 `readonly: false` 的共享时，Barn 以只读方式挂载并给出警告，不改动宿主文件属主；修正宿主权限后重新执行 `barn up` 即可升级为可写挂载。
- 修改已有节点的 `vm_shares` 需要 `barn recreate`。`up` 或 `start` 时宿主目录缺失只会让该节点失败；`restart`、`reload` 和 `recreate` 会在停止任何运行中的虚拟机之前校验共享路径。

## 本机服务域名 {#local-hosts}

`all.vars.vm_hosts`（1.2.0 起）把 Pigsty 服务域名等额外名称，连同节点名和 `vm_alias` 一起发布到宿主的 `/etc/hosts`：

```yaml {title="pigsty.yml"}
all:
  vars:
    vm_hosts:
      - {address: 10.10.10.10, names: [i.pigsty, m.pigsty]}
      - {address: 10.10.10.100, names: [pg-dns-service]}
  hosts:
    10.10.10.10: {nodename: meta}
```

```bash
barn hosts install -f pigsty.yml --json  # 预览，VM 创建前也可使用
barn hosts install -f pigsty.yml --yes  # 发布，sudo 可能要求密码
barn hosts uninstall --yes
```

- 每条记录需要 `address` 与非空的 `names` 列表。地址必须是清单 `/24` 内的规范 IPv4，范围 `.9`–`.254`（`.1`–`.8` 保留给宿主与 DHCP）。
- 名称与地址完全相同的记录自动去重。名称比较不区分大小写；同一名称对应两个地址时校验失败，Barn 管理块之外已有冲突名称时同样失败。
- 这些映射只影响宿主的 `/etc/hosts`：不改变 VM 规格摘要，不配置客机 DNS，不设置 VIP，也不产生漂移。`up` 从不发布它们。
- 不带 `-f` 的 `hosts install` 只发布已应用状态中的节点名与别名，并替换整个 Barn 管理块，这些服务域名会随之消失；要保留它们，请重新执行带 `-f` 的命令。
- 管理块内容不变时无需 sudo。通配符、SRV 记录和动态主库发现需要真正的 DNS 服务。

Pigsty 开发版的 `bin/sandbox-dns` 会提取 portal、节点、PostgreSQL、VIP 和 MinIO 名称交给此接口，见[迁移排查](/zh/blog/design/pigsty-barn-migration/)。

## 漂移 {#drift}

Barn 为每个节点解析后的定义计算哈希并与已应用状态比较，因此修改清单不会改变任何虚拟机，直到你执行对应类型变更的命令：

| 变更 | 应用方式 |
|---|---|
| 新增节点 | `barn up` |
| CPU 或内存，包括 `vm_scale` | `barn resize <node>`，保留身份与磁盘 |
| 增大 `vm_disk` | `barn resize <node>`，或不改清单直接 `barn resize -D <size> <node>`；只增不减 |
| 镜像、数据盘、共享目录或其他虚拟机定义 | `barn recreate <node>` |
| `vm_arch`、登录用户或 `/24` | 对整套部署执行 `barn recreate` |
| 从清单删除节点或设为 `vm_skip: true` | `plan` 中显示为 `missing`；用 `barn destroy <node>` 删除 |
{.wide .expand}

`barn up` 还会启动已停止的节点，并在不重启 QEMU 的前提下重试运行中节点未完成的客机初始化。执行 `barn update` 后，配置未变的已有节点继续使用先前记录的基础镜像。新建节点或显式重建节点时，Barn 按当前目录解析镜像。

节点选择器把命令限定在指定节点上：`plan node-1`、`up node-1`、`reload node-1`、`recreate node-1` 和 `resize node-1` 保留未选节点的已应用定义，即使清单修改或省略了它们。整份清单仍须能解析，与已应用地址、别名、控制节点角色或部署级设置的冲突仍会被拒绝；未创建且未选中的节点不解析镜像。
