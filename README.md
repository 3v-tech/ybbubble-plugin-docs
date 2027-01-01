# YBBubble 插件开发文档

本仓库是 **YBBubble 插件开发者文档**的源仓库，使用 [MkDocs Material](https://squidfunk.github.io/mkdocs-material/) 构建为静态站点，通过 GitHub Pages 发布。

- 文档站：<https://3v-tech.github.io/ybbubble-plugin-docs/>
- 插件示例仓库：<https://github.com/3v-tech/ybbubble-plugin-sample>
- 适用契约：插件 API 1.0（`apiVersion: "1.0"`）· 平台 OpenAPI 1.49.0 · 最后核对 2027-01-02

本文档面向插件开发者，覆盖：入门、插件包与 manifest、Host Bridge API、平台只读 API、权限与安全、本地开发/测试、React/Vite 框架开发、发布政策、官方样例导览、排障与 FAQ。

## 目录结构

```text
.
├─ README.md                 本文件（仓库说明/本地预览/发布）
├─ CONTRIBUTING.md           文档贡献与审核规范
├─ mkdocs.yml                MkDocs Material 配置与导航
├─ requirements.txt          文档构建依赖
├─ docs/                     文档正文（Markdown，16 页）
│  ├─ index.md
│  ├─ changelog.md
│  ├─ guide/                 入门、包结构、manifest、本地开发、测试、React/Vite 开发、驻留区与 UI、权限与安全、发布与上下架、样例、排障、FAQ
│  └─ reference/             Host Bridge API、平台只读 API
├─ scripts/verify_docs.py    文档校验（站内链接、导航、公开边界、内嵌 manifest 示例与 OpenAPI 版本一致性）
└─ .github/workflows/docs.yml GitHub Actions：校验 + 构建 + 发布 GitHub Pages
```

## 本地预览

需要 Python 3.11+（CI 使用 3.12）。

```powershell
# 在仓库根目录
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m mkdocs serve
# 打开 http://127.0.0.1:8000
```

Linux / macOS：

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
mkdocs serve
```

构建并做本地校验：

```powershell
.\.venv\Scripts\python.exe scripts\verify_docs.py
.\.venv\Scripts\python.exe -m mkdocs build --strict
```

`mkdocs serve` 支持热更新；`mkdocs build --strict` 会把失效链接、缺失导航等视为构建失败。

## CI 与 GitHub Pages

`.github/workflows/docs.yml` 在 **push / PR 到 `main`** 以及手动 `workflow_dispatch` 时运行：

1. 安装 `requirements.txt`（MkDocs Material）；
2. `python scripts/verify_docs.py`：站内链接、图片、导航文件、公开边界/禁词检查、内嵌 manifest JSON 示例合法性校验与全站 OpenAPI 版本一致性检查；
3. `python -m mkdocs build --strict` 生成 `site/`；
4. 非 PR 的 `main` 构建通过后，上传 Pages artifact 并部署到 GitHub Pages。

首次发布需在 GitHub 仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**（若 Actions 权限允许，工作流中的 `configure-pages` 也会自动尝试开启）。发布地址：<https://3v-tech.github.io/ybbubble-plugin-docs/>。

> 仅 `main` 分支的构建会部署；PR 只做校验/构建，不发布。

## 贡献

见 [CONTRIBUTING.md](CONTRIBUTING.md)。核心原则：

- 准确优先：以当前客户端/平台实际行为与插件示例为准；不写未核实或已不适用（如旧开发者中心、自签等）的内容。
- 只写插件作者需要的契约与用法；不写入内部实现、管理员/登录细节、内部任务或部署信息。
- 文档随契约更新：涉及 manifest、Host Bridge、平台接口或发布政策变更时，同步对应页面与 `docs/changelog.md`。
- 提交前本地运行 `scripts/verify_docs.py` 与 `mkdocs build --strict`，并通过 GitHub Actions 校验。

## 版权与联系

文档内容 © YBBubble。问题与勘误请在本仓库 Issues / Pull Requests 反馈；安全漏洞请勿公开披露，直接联系 YBBubble 官方团队。
