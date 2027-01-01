# YBBubble 插件开发文档

> 面向插件作者的 YBBubble 插件开发指南、Host Bridge API 参考、清单规范与发布说明。
> **适用版本**：插件 API 1.0（`apiVersion: "1.0"`）· 平台 OpenAPI 1.49.0 · 最后核对 2027-01-02。

YBBubble 插件是运行在 YBBubble 桌面客户端内的**纯 UI 扩展**：用 HTML / CSS / JavaScript 编写界面，通过宿主注入的 `window.ybbubbleHost` 使用受限的系统能力与平台只读数据。插件以 ZIP 包分发，入口是包内的 `ui/index.html`，所有运行资源随包携带。

!!! tip "用 AI 辅助开发？先克隆文档仓 + 样例仓"
    如果你让 AI 编程助手（Claude Code、Codex、Cursor、Copilot 等）帮你开发 YBBubble 插件，请先让它**直接克隆并阅读**下面两个公开仓库，再开始设计或写代码——比只贴零散提示更可靠：

    ```bash
    git clone https://github.com/3v-tech/ybbubble-plugin-docs.git
    git clone https://github.com/3v-tech/ybbubble-plugin-sample.git
    ```

    可直接这样对 AI 说：

    > 请先阅读 `ybbubble-plugin-docs`（重点：`guide/package-format.md`、`guide/manifest.md`、`guide/permissions-and-security.md`、`reference/host-bridge.md`、`guide/react-vite.md`、`guide/samples.md`）和 `ybbubble-plugin-sample` 里的当前样例；以仓库中的公开文档与样例为准，不要臆造 API/字段。用 React 开发时以 `sample-react-sidebar` 为起点，保持纯静态 `ui/**` 产物，不要引入内联脚本、远程资源、表单提交或浏览器本地存储；完成后运行样例自带的构建与静态检查，并列出需要在真实客户端验收的项目。

!!! info "先了解发布边界与开关"
    - **插件默认开启**：客户端插件功能对全员默认开放；用户可在全局「设置 → 启用插件功能」随时开关（重启保持），运维也可用环境变量 `YBBUBBLE_PLUGINS_ENABLED` 显式强制覆盖。
    - **本地安装**：任何用户都可通过「本地 ZIP / 远端 URL / 浏览器访问本机回环 `http://127.0.0.1:60731/plugins/install?url=...`」安装外部包。不会静默安装：都会在客户端弹确认；未签名包标记「未认证」并必须勾选风险确认。安装后按声明授予 `platformScopes`（平台 API 仍按用户自身权限校验，无权限返回 403），请只安装可信来源插件。
    - **官方市场**：普通用户可在插件市场直接安装官方认证包，无额外等级门槛。市场只由 YBBubble 官方团队（管理员）在内部管理后台上传与管理，**不提供开发者中心或个人上传入口**。上传成功的插件作为官方插件自动上架，由平台统一托管与签名（客户端显示「已认证」）。
    - **上架/下架**由官方团队对整个插件操作：下架后全部版本从市场隐藏；重新上架后全部版本恢复。详见 [发布与上下架](guide/publishing.md)。

## 从这里开始

<div class="grid cards" markdown>

-   **第一次写插件？**

    跟着 [5 分钟写出第一个插件](guide/getting-started.md) 做出一个能安装、能打开的最小插件，再读 [本地开发与安装](guide/local-development.md) 调试与迭代。

-   **要查 API？**

    [Host Bridge API](reference/host-bridge.md) 列出 `window.ybbubbleHost` 的方法、参数、返回与错误；[平台只读 API](reference/platform-api.md) 说明插件能读到哪些平台数据。

-   **准备打包/自检？**

    [插件包结构](guide/package-format.md)、[manifest.json 参考](guide/manifest.md)、[构建、校验与测试](guide/testing.md) 和 [错误码与排障](guide/troubleshooting.md)。

-   **想参考现成实现？**

    [官方样例导览](guide/samples.md) 介绍 5 个可运行样例（侧栏·账号与角色、置顶语音 HUD、角色数据面板、系统能力演示、React 侧栏便签）。想用 React / Vite 开发？直接看 [React/Vite 开发指南](guide/react-vite.md) 与 `sample-react-sidebar`。

</div>

## 文档地图

| 阶段 | 读什么 | 你会得到 |
|---|---|---|
| 入门 | [5 分钟写出第一个插件](guide/getting-started.md) · [界面与驻留区](guide/surfaces-and-ui.md) | 最小目录、最小 manifest、合法 HTML/JS、打包与安装 |
| 理解规则 | [插件包结构](guide/package-format.md) · [manifest.json 参考](guide/manifest.md) | ZIP 允许/禁止清单、大小限制、字段与枚举 |
| 调用能力 | [Host Bridge API](reference/host-bridge.md) · [平台只读 API](reference/platform-api.md) | KV/文件/通知/热键/外链/音频/界面事件/平台数据 |
| 安全 | [权限、安全与沙箱](guide/permissions-and-security.md) | 5 项系统能力、3 个平台只读 scope、CSP、隐私与最小权限 |
| 测试 | [构建、校验与测试](guide/testing.md) · [错误码与排障](guide/troubleshooting.md) | 自检脚本、真实客户端验收清单、常见错误定位 |
| 框架构建 | [React/Vite 开发指南](guide/react-vite.md) | React + Vite + TypeScript 工程结构、CSP 约束、Host 类型、打包自检与官方样例 |
| 发布 | [发布与上下架](guide/publishing.md) · [常见问题 FAQ](guide/faq.md) | 本地分发 vs 官方市场、整插件上下架、版本规则 |
| 参考 | [官方样例导览](guide/samples.md) · [文档变更记录](changelog.md) | 5 个样例的阅读路线、当前契约快照 |

## 核心模型

```text
┌──────────────────────────── YBBubble 桌面客户端 ────────────────────────────┐
│                                                                              │
│   插件界面（沙箱 WebView / 同层沙箱 iframe）                                  │
│   ┌───────────────────────────────────────────────┐                          │
│   │ ui/index.html + 你自己的 HTML / CSS / JS       │                          │
│   │ 通过 window.ybbubbleHost 调用宿主能力           │                          │
│   └───────────────────┬───────────────────────────┘                          │
│                       │ window.ybbubbleHost（Promise API）                     │
│   ┌───────────────────▼───────────────────────────┐                          │
│   │ YBBubble 宿主：能力门禁 / KV / 文件 / 通知 / 热键 / │                          │
│   │ 外链 / 音频 / 本地事件 / 平台只读代理              │                          │
│   └───────────────────┬───────────────────────────┘                          │
│                       │ 仅允许的只读端点（按当前用户权限）                       │
└───────────────────────┼──────────────────────────────────────────────────────┘
                        ▼
             YBBubble 平台（/api/v1）
             ├─ 市场目录 / 详情 / 包下载
             └─ 当前用户的只读平台数据
```

| 概念 | 说明 |
|---|---|
| **插件包（ZIP）** | 根 `manifest.json` + `ui/**`（可选预留 `logic/**`，当前不执行）；详见 [插件包结构](guide/package-format.md) |
| **manifest（`manifest.json`）** | 声明 `id`、`name`、`version`、`entry`、驻留区 `surfaces`、系统能力 `capabilities`、平台只读范围 `platformScopes`、外部直连 `origins`、事件 `events`、热键 `hotkeys` 等 |
| **驻留区（surface）** | 插件界面出现的位置：`sidebar`（右侧栏，可声明多个不同 `id`）、`window`（独立窗口）、`overlay`（置顶浮层）；入口统一是 `entry` 指向的页面，桥上下文以 `surfaceId` 标识当前声明项 |
| **Host Bridge** | 宿主注入的 `window.ybbubbleHost`：插件唯一可用宿主能力入口；普通浏览器中没有此对象 |
| **平台只读代理** | `host.platform.request` 以当前用户身份调用平台只读接口；插件不接触 token/cookie |
| **本地安装** | 客户端「安装本地插件」选择本地 ZIP 或远端 URL（`https://`；本机联调可用回环 `http://`）；未签名 → 来源徽标「未认证」+ 强风险确认；适合自用/测试/本地分发 |
| **官方市场** | YBBubble 官方团队上传 ZIP → 平台校验并统一托管签名 → 自动上架，显示「已认证」；官方团队按整个插件上架/下架 |

## 当前契约快照（2027-01-02）

- 插件形态：**纯 UI 插件**（静态 `ui/**`）；`logic/**` 仅预留、当前不加载/不执行；不允许 `native/`、`server/` 或可执行文件。
- 插件包：ZIP ≤ 32 MiB（官方市场要求；自检脚本按此上限）；根 `manifest.json` + `ui/**`（+ 可选 `logic/**`）；顶层只允许规定条目（含禁止顶层 `README.md`），禁止符号链接/加密/重复条目/路径穿越/可执行扩展名；manifest 为严格 JSON。客户端安装时与平台上传门禁都会校验 ZIP 结构及 manifest 深层字段（仍建议上传前用正式客户端本地安装预验）。详见 [插件包结构](guide/package-format.md)。
- 插件 API：`apiVersion: "1.0"`、`schemaVersion: "1.0"`；`manifest.json` 必填 `id / name / version / apiVersion / entry`。
- 版本兼容门禁：`minClientVersion` 在安装与更新时做 **SemVer 强制比较**，客户端版本低于要求会拒绝安装/更新，预览与错误提示显示所需版本。
- 平台接口契约：OpenAPI **1.49.0**（平台签名公钥支持 keyring 轮换：详情含 `signing_key` 与 `signing_keys`，客户端按版本 `platform_key_id` 选公钥验签并支持回退按 key 查询；`/api/v1/plugins/health` 增加 `signing_key_ready` / `using_default_signing_key`）。
- 沙箱与存储：侧栏 iframe 为 `sandbox="allow-scripts"` 的 **opaque origin**（不含 `allow-same-origin`），插件间 DOM 与 Web Storage/IndexedDB 隔离，侧栏内浏览器存储不可用，持久化一律用 `host.kv.*`；宿主已支持重写常见根相对 `/assets/...` 资产路径，仍推荐打包工具 `base: './'`。
- 会话与生命周期：登出/切号/被强制下线会关闭插件 window/overlay、失效侧栏桥并释放热键/音频，旧代次桥调用返回 `SESSION_CHANGED`；window/overlay 在重启后于登录完成时恢复可见实例，侧栏由主界面 UI 状态恢复。切聊天/折叠右栏只隐藏侧栏不销毁 iframe。
- 窗口/浮层控制与更新：插件详情提供「窗口与浮层」控制区（打开/显示/隐藏/销毁、Overlay 鼠标穿透 ↔ 可交互切换、置顶、重置位置）；「已安装」恢复「检查更新」按钮，并在登录后自动检查、随更新事件自动刷新。
- 官方市场：平台统一托管签名 + 官方认证（来源徽标「已认证」）；本地安装：未签名、来源徽标「未认证」，本地 ZIP、远端 URL 与本地链接同等对待且不进入市场；**无开发者中心、无个人上传、无自签上架**。
- 版本上下架：**整插件级**——官方团队一次操作影响该插件全部版本；不能单独删除/上下架某个版本；新插件/已上架插件的新版本自动上架；已下架插件的新版本保持下架。
- 安装入口：安装弹窗默认「本地 ZIP」，可切换「远端 URL」；本机也可用 `GET http://127.0.0.1:60731/plugins/install?url=...` 发起安装请求（客户端运行即监听 60731；插件功能未启用时返回 503 提示页、不唤起窗口；用户在确认框点「继续安装」前不下载/不安装，详见[用本地链接唤起安装确认](guide/local-development.md#install-link)）。

## 官方样例

5 个官方样例既是可运行参考，也是当前最佳实践的活文档。除自行构建外，也可在样例仓库的 [GitHub Releases](https://github.com/3v-tech/ybbubble-plugin-sample/releases) 下载预构建的 5 个样例 ZIP 与 `sha256sums.txt` 校验清单直接试用。详见 [官方样例导览](guide/samples.md)。

| 样例 | 形态 | 主要学习点 |
|---|---|---|
| `sample-sidebar-api` | 右侧栏 | 平台只读调用、KV 偏好、通知、主题/紧凑、自动刷新、请求预算 |
| `sample-capabilities` | 右侧栏 | 5 项系统能力：通知、全局热键、外链、文件选择读取、本地音频 |
| `sample-overlay-voice` | 侧栏控制面板 + 置顶浮层 | 透明窗口圆角卡片、侧栏一键打开/聚焦/隐藏浮层（`surface.open/focus/close`）、本地语音事件、KV 多实例同步、热键切换 |
| `sample-data-panel` | 侧栏 + 独立窗口 | 多驻留区复用同一份代码、ESI 档案补全、角色报告聚合（需管理权限）、收藏/偏好 |
| `sample-react-sidebar` | 右侧栏 | **React + Vite + TypeScript** 工程结构、相对资源与 CSP 友好构建、`host.getContext` / `host.kv`、无宿主降级、不用表单提交的保存 |

## 参与与反馈

- 文档勘误、补充、示例建议：欢迎在本仓库提交 Issue / Pull Request。
- 写文档前请看 [CONTRIBUTING.md](https://github.com/3v-tech/ybbubble-plugin-docs/blob/main/CONTRIBUTING.md)（仓库根目录）与 [文档变更记录](changelog.md)。
- 插件运行问题：请附客户端版本、插件名称与版本、复现步骤和脱敏日志；**不要公开粘贴 token、Cookie、账号凭证或未脱敏的玩家数据**。
- 安全漏洞：请不要在公开 Issue 披露细节，直接联系 YBBubble 官方团队。

!!! warning "公开文档边界"
    本仓库只包含面向插件作者的内容，**不包含**平台内部实现、运维部署或内部测试信息；文档中的接口与行为以当前正式客户端/平台为准，如有差异以实际版本为准并欢迎反馈。
