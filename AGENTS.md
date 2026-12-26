# Barn 伴生文档站

本仓库维护 `barn.pgsty.com` 的英文（`/`）与简体中文（`/zh/`）文档、设计文章和发布记录；产品源码在 `../barn`。写作规范见 [STYLE_GUIDE.md](STYLE_GUIDE.md)，构建入口见 [Makefile](Makefile)。

## 内容归属

- 已发布的 1.4 中英文站从 `bin/build_versions.py` 指定的发布提交构建，继续使用 `/docs/` 和 `/zh/docs/`。1.5 和 1.6 历史版分别保留在 `/v1.5/` 和 `/v1.6/`。1.7 历史手册和 1.8 当前手册分别增量存放在 `versions/manuals/1.7/docs/` 与 `versions/manuals/1.8/docs/`，未覆盖的页面依次从 1.6、1.5 稿件和共用底稿取得，目录结构与共用底稿 `content/docs/` 一致。只为行为变化的页面添加中英文稿件，并把变更记入对应发布说明或验收记录。
- `content/docs/start/` 放任务指南，`content/docs/reference/` 放命令与配置契约，`content/docs/about/` 放项目说明。
- 新的架构设计、方案取舍、可复用研究结论与验收记录统一维护在本站：设计内容放 `content/blog/design/`，发布记录放 `content/release/`，任务与契约放 `content/docs/`。源码仓库不再维护 `docs/` 目录；涉及代码的文章直接链接源码、测试或发布提交。
- 每篇英文 `page.md` 与中文 `page.zh.md` 成对维护；路由、日期、权重、显式标题锚点、命令和技术事实对齐。中文段落不在汉字之间硬换行。
- 按 `../barn` 的当前代码、测试和已发布标签核对行为，明确区分稳定版、未发布的 `main` 与未来提案。临时研究笔记放仓库外，不再建立 `reports/`、`research_notes/` 归档。

## 构建与检查

- 主题版本由 `go.mod` 锁定（当前为 OINK `v1.9.1`），样式使用纯 CSS。CI 和 Cloudflare Pages 的生产、预览环境统一使用 Hugo `0.171.0`。升级时同步修改 `.github/workflows/pages.yml` 与 `wrangler.toml`。
- `make check` 校验模块，用锁定主题构建 1.4、1.5、1.6、1.7 历史版与 1.8 稳定版，并检查内链、锚点、资源、版本隔离和双语搜索索引。`make preview` 在本机提供完整五版本预览。`make dev` 挂载 1.8 手册并使用相邻 `../oink` 热更新。Cloudflare Pages 的构建命令为 `make build`，输出目录为 `public`。浅克隆缺少稳定版提交时，构建器只在临时仓库获取指定提交。
- 保留并审查构建警告，不启用 `--panicOnWarning` / `HUGO_PANICONWARNING`。
- CLI/YAML 示例对照源码和帮助校验；需要执行 Barn 时使用临时 `BARN_HOME`。本地构建、提交、推送、部署与公开验收分别报告，修改文档不自动发布站点。

## 本站扩展

- `layouts/_partials/landing/barn-quickstart.html` 渲染首页快速上手，数据来自 `data/home/<lang>.yaml`；Pigsty full 四节点说明与录像并排，下方显示 macOS/Linux 命令。
- 首页使用 `static/images/barn-debian13-plan.cast`，实录 Debian 13 四节点的 `barn plan`。`static/images/barn-first-run.cast` 是 1.1.0 发布页的 Homebrew 安装与 Pigsty full 启动实录；重录方法在 `bin/first-run-cast/`。输出变化后重新录制，输入命令与首页 macOS 命令一致。
- 首页终端示例必须匹配对应 Barn 版本的真实输出。首页样式放在 `assets/css/project.css`，选择器限定在 `.td-home` 或 `.barn-quickstart` 组件内。

## Git 与制品

- 修改前检查 Git 状态，保留其他未提交工作，不自动 reset/stash/clean。
- Git 只收源代码、配置、必要的轻量文档与元数据。构建输出、可执行文件、包、镜像、压缩包、数据库导出和大体积数据放仓库外，或先设忽略规则并用 `git check-ignore` 验证。
- 暂存或提交前核对新增文件的类型、大小和 staged 列表，不强制添加被忽略文件；优先保留来源、摘要和复现方法。二进制素材、数据集或生成文件是否入库不明确时先询问用户，例外须明确授权。
- 忽略规则不授权删除已有文件、stash、恢复快照、清理 Git 对象或改写历史；清理须另有明确范围。
