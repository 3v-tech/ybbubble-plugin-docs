# 文档变更记录

> 本页记录 YBBubble 插件开发文档与**公开插件契约口径**的变化：新增/调整了哪些规则、哪些旧机制不再适用、每页最后核对日期。它不是内部发布日志，也不包含平台内部实现、部署信息或验收数据。
>
> **适用版本**：插件 API 1.0 · 2027-01-02 核对（平台 OpenAPI 1.49.0）

## 2027-01-02 · 插件默认开放、opaque origin 沙箱、Overlay 管理与平台 OpenAPI 1.49.0

本版按客户端「插件全员默认放开、本地未签名包开放、体检问题全修」落地行为与平台 OpenAPI **1.49.0** 全面对齐：

- **插件总开关与安装开放**：
  - 插件功能**默认开启**，所有普通用户可用插件市场安装官方认证包，也可安装本地未签名包（本地 ZIP / 远端 URL / 本机回环 `http://127.0.0.1:60731/plugins/install?url=...`），不静默安装，未签名标「未认证」并须勾选风险确认。安装后按声明授予 `platformScopes`（平台 API 仍按用户自身权限校验，无权限返回 403）。
  - 全局「设置 → 启用插件功能」开关重启保持；环境变量 `YBBUBBLE_PLUGINS_ENABLED` 显式设置时强制覆盖有效值。关闭总开关释放全部 window/overlay、注销桥并释放热键/音频/订阅。
  - 回环安装请求进入有界待确认队列（TTL 10 分钟、上限 16），支持冷启动挂载认领与登录页轻量提示、进入语音页自动打开确认框；会话重置清空未确认弹窗。
  - 同步页面：[首页](index.md)、[常见问题 FAQ](guide/faq.md)、[本地开发与安装](guide/local-development.md)、[5 分钟写出第一个插件](guide/getting-started.md)、[发布与上下架](guide/publishing.md)、[权限、安全与沙箱](guide/permissions-and-security.md)。
- **`minClientVersion` 改为强制门禁**：安装与更新按 SemVer 强制比较，低于 `minClientVersion` 拒绝安装/更新，预览与错误提示显示所需版本。旧说法「只做格式校验、不阻断安装」作废（见[manifest 参考](guide/manifest.md)、[发布与上下架](guide/publishing.md)、[FAQ](guide/faq.md)、[排障](guide/troubleshooting.md)）。
- **iframe opaque origin 与 Web Storage 禁用**：侧栏 iframe 改为 `sandbox="allow-scripts"`（去掉 `allow-same-origin`），插件间 DOM 与桥隔离；侧栏内 `localStorage`/`sessionStorage`/IndexedDB 不可用（抛 `SecurityError`），持久化统一用 `host.kv.*`，原生 window/overlay 也推荐统一用 `kv.*`。宿主 CSP 把 `'self'` 补全为 `'self' http://ybplugin.localhost`（含 HTML CSP meta），并重写常见根相对 `/assets/...` 引用；仍推荐 `base: './'`。详见[权限、安全与沙箱](guide/permissions-and-security.md#sandbox-csp)、[界面与驻留区](guide/surfaces-and-ui.md)、[React/Vite 开发指南](guide/react-vite.md)。
- **多 sidebar、`surfaceId` 与侧栏生命周期**：支持多个不同 `id` 的 `sidebar`（`SidebarSurface` 仍只有 `id`/`title`），页面用 `getContext()` / `ready()` 新增的可选 `surfaceId` 区分；切聊天/设置/折叠右栏只隐藏侧栏不销毁 iframe，关标签/切插件且无其它存活 surface 才释放。详见[manifest 参考](guide/manifest.md)、[界面与驻留区](guide/surfaces-and-ui.md)、[Host Bridge API](reference/host-bridge.md)。
- **会话代次与热键/音频**：登出、切号、会话被替换/撤销/强制下线时递增会话代次，销毁 window/overlay、失效侧栏桥并释放热键/音频，旧代次桥调用返回新错误码 **`SESSION_CHANGED`**。window/overlay 改为**登录认证完成后**恢复可见实例，侧栏由主界面 UI 状态恢复。插件热键在至少一个 surface 存活时有效；与语音 PTT 冲突返回 `HOTKEY_CONFLICT` 且 `details.reason: "PTT_CONFLICT"`（PTT 侧反向同样拦截）。详见[Host Bridge API](reference/host-bridge.md)、[排障](guide/troubleshooting.md)、[构建、校验与测试](guide/testing.md)。
- **Overlay/Window「窗口与浮层」控制区**：官方入口位于「插件 → 已安装 → 该插件 → **窗口与浮层**」详情控制区（旧顶层标签与大型 `SurfaceManagerPanel` 页面仍不挂载）：支持打开/显示/隐藏/销毁、置顶开关、重置位置，以及 `userSwitchable: true` 时的 Overlay「鼠标穿透 ↔ 可交互」切换；`surface.close` 对原生浮层确认为**只隐藏**。
- **平台代理统一认证**：`platform.request` 走统一认证通道——普通过期 401 由宿主自动刷新重试并处理滑动续期；`AUTH_TOKEN_REVOKED`、强更、强制下线控制信号由宿主接管，桥收到结构化错误而非普通 401 body；未登录/凭证失效返回 `TOKEN_EXPIRED`（`NOT_AUTHENTICATED`）；换票临时故障返回 `UPSTREAM_ERROR`（`details.reason` 为 `TOKEN_UNAVAILABLE` / `TOKEN_NETWORK`），插件应指数退避重试而不误判退出登录。详见[平台只读 API](reference/platform-api.md) 与 [Host Bridge API](reference/host-bridge.md)。
- **语音事件 `userId` 澄清**：成员项 `userId` 为语音协议层 Mumble `user_id`（十进制字符串，未注册用户 `null`），**不是平台 `user_id` 也不是 EVE `character_id`**，禁止拿去调 `/esi/characters/{id}`；成员展示名字段为 `displayName`（内部成员模型的源名称字段映射为桥 JSON 的 `displayName`）；`tier` 不在成员事件里推送。见[Host Bridge API](reference/host-bridge.md)。
- **官方市场与平台 OpenAPI 1.49.0**：平台接口契约版本升至 **OpenAPI 1.49.0**。详情新增 `signing_keys`（保留 `signing_key` 为活跃公钥），新增 `GET /api/v1/plugins/signing-keys/{key_id}`，客户端按版本 `platform_key_id` 在 keyring 选公钥验签、找不到回退查询，支持密钥轮换不影响存量版本；`/api/v1/plugins/health` 增加 `signing_key_ready` 与 `using_default_signing_key`（生产强制显式非默认签名密钥，异常拒绝启动）。服务端上传门禁补齐 manifest 深层字段与 ZIP 结构（禁顶层 `README.md`）校验，仍建议上传前用正式客户端本地安装同一 ZIP 预验。`/me/permissions` 的 `channel_tiers` 注明当前返回 `[]`。详见[发布与上下架](guide/publishing.md#signing-keyring) 与[平台只读 API](reference/platform-api.md)。
- **「检查更新」恢复与样例 Release**：「已安装」恢复「检查更新」按钮，登录后自动检查、订阅更新事件自动刷新。官方样例 GitHub Releases 提供预构建 5 个 ZIP 与 `sha256sums.txt`；`sample-overlay-voice` 升级 `1.1.0` 内置控制侧栏开箱一键打开 HUD。样例仓库校验脚本同步支持新 sidebar 规则。详见[官方样例导览](guide/samples.md)。

## 2026-12-28 · 新增透明 Overlay 窗口能力

- **manifest 新增可选字段 `surfaces.overlay[].transparent: boolean`（缺省 `false`）**：仅 `overlay` 支持。为 `true` 时客户端创建透明窗口并让 WebView 背景透明，页面把 `html, body` 设为透明即可透出桌面/游戏画面；不改变始终置顶、不占任务栏/Alt-Tab、打开/聚焦不抢键盘焦点与 `interaction.default`（`click-through`/`interactive`）语义。`window`/`sidebar` 上写该字段按未知字段忽略；旧客户端忽略该字段并保持不透明窗口。
- [manifest.json 参考](guide/manifest.md)：`surfaces.overlay[]` 字段表新增 `transparent`，完整示例与说明同步。
- [界面与驻留区](guide/surfaces-and-ui.md#overlay)：更新「置顶浮层」形态说明，新增透明背景小节（透明窗口 + 透明 WebView 背景、页面自行绘制卡片/圆角/阴影、旧客户端降级、可见性/层级边界）。
- [常见问题 FAQ](guide/faq.md) 与 [错误码与排障](guide/troubleshooting.md)：新增「置顶浮层可以透明吗？会抢焦点吗？」问答与「透明 overlay 仍是黑/白底或不透明」排查项。
- 官方样例 `sample-overlay-voice` 更新为透明 HUD 演示：manifest 声明 `transparent: true`，`html/body` 透明 + 6px 透明边距 + 半透明圆角卡片（「不透明度」设置 60–100 控制透出程度）；样例 README、静态检查与[官方样例导览](guide/samples.md#overlay-voice)同步。原不透明 overlay 样例行为由 `transparent: false` 保持兼容。

## 2026-12-28 · 新增 React/Vite 开发指南、第 5 个官方样例与 AI 辅助开发提示

- 新增 [React/Vite 开发指南](guide/react-vite.md)：说明框架只在构建阶段使用、最终仍输出静态 `ui/**`；给出 React 19 + Vite 7 + TypeScript 的目录结构、`vite.config.ts`（`base: './'`、`outDir: 'dist/ui'`、关闭 sourcemap 与 modulepreload polyfill）、`manifest.json`、最小 Host Bridge 类型、受控输入 + 按钮保存（不使用表单提交）、CSP 对照表、开发/预览/打包自检与常见坑。适合想在插件里使用 React、Vue 等框架的作者。
- 官方样例仓库新增第 5 个样例 `sample-react-sidebar`（React + Vite + TypeScript 侧栏便签）：演示 `host.getContext` / `host.kv`、无宿主降级、紧凑偏好与便签持久化；仓库提供 `npm ci` / `npm run typecheck` / `npm run build` / `build_zip.py` / `check_static.py`，CI 增加对应校验任务。原 4 个手写静态样例保持不变。
- [首页](index.md) 顶部新增「用 AI 辅助开发？先克隆文档仓 + 样例仓」提示：给出两个公开仓库的克隆命令与可直接复用的提示词，建议让 AI 先阅读文档与样例再写代码。
- 修复首页快捷卡片未渲染 Markdown 的问题（启用 `md_in_html`），首页入口卡片与文档地图正常显示链接。
- 同步更新 [官方样例导览](guide/samples.md)、[构建、校验与测试](guide/testing.md)、[本地开发与安装](guide/local-development.md)、[常见问题 FAQ](guide/faq.md)、导航与样例仓库 README；当前官方样例共 5 个。
- 本页「2026-12-27」各节保留为当时的历史记录。

## 2026-12-27 · 首版文档

首次发布面向插件开发者的公开文档站点（MkDocs Material）。本版按当前正式客户端与平台的公开行为核对，覆盖：

- **入门与开发**：5 分钟做出第一个插件、本地开发与安装、构建/校验/测试、插件包结构、`manifest.json` 参考、驻留区与界面。
- **接口参考**：[Host Bridge API](reference/host-bridge.md)（`window.ybbubbleHost` 的方法、参数、返回与错误）与[平台只读 API](reference/platform-api.md)（9 条只读端点、scope、限流与错误分层）。
- **权限与安全**：[权限、安全与沙箱](guide/permissions-and-security.md)：能力/scope/事件/origins/热键声明、用户可见标签、安装授权、冻结 CSP、存储边界、隐私与作者安全清单。
- **发布与样例**：[发布与上下架](guide/publishing.md)、[官方样例导览](guide/samples.md)、[错误码与排障](guide/troubleshooting.md)、[常见问题 FAQ](guide/faq.md)。

### 首版契约摘要（2026-12-27 历史快照，仅供演进对照）

> 下表是首版发布时的历史记录：其中浏览器 `localStorage` 临时缓存、`minClientVersion` 仅声明、旧客户端界面等口径已被上方 **2027-01-02** 各小节取代，当前开发请以最新小节与对应参考页为准。

| 主题 | 当前口径 |
|---|---|
| 插件形态 | **纯 UI**：静态 `ui/**`（HTML/CSS/JS/图片/音频）。`logic/**` 仅预留，当前不加载、不执行；不允许 `native/`、`server/` 或可执行文件。 |
| manifest | `schemaVersion: "1.0"`、`apiVersion: "1.0"`；必填 `id`、`name`、`version`、`apiVersion`、`entry`；严格 JSON（UTF-8 无 BOM、无注释、无重复键、无浮点、整数不越界）；`version` 为 SemVer 2.0.0。 |
| 插件 API | **1.0**；平台接口契约 **OpenAPI 1.49.0**；`minClientVersion` 可选（SemVer）。 |
| 系统能力（5） | `notify.send`、`hotkey.global`、`external.open`、`file.pickRead`、`audio.play`；未声明即被宿主拒绝。 |
| 平台只读 scope（3） | `platform.me.read`、`platform.characters.read`、`platform.esi.read`；仅 9 条允许的只读目标；宿主校验声明+安装授权，平台仍按当前用户真实权限鉴权；不开放写接口。 |
| 本地事件（4） | `voice.connection.changed`、`voice.channel.changed`、`voice.members.changed`、`client.lifecycle`；订阅须在 `events` 声明。 |
| 外部直连 | `origins` 最多 8 条、每条 ≤ 200 字符、精确小写 HTTPS origin（无端口/路径/通配/本地/私网/IP）；CSP `connect-src` 仅放行这些来源，为空则 `'none'`。 |
| 热键 | manifest `hotkeys` 声明默认键/用途 + `hotkey.global` 能力 + 运行时 `host.hotkey.register`；用户可在全局设置改绑/启停；宿主统一冲突仲裁。 |
| 存储 | `host.kv`（按插件 + 当前账号隔离）与 `host.fs`（插件专属目录）；`localStorage` 等浏览器存储仅可作临时 UI 缓存；卸载默认保留数据，勾选同时清除才删除。 |
| 本地安装 | 本地 ZIP 或远端 URL 导入；未签名；来源徽标显示「未认证」；强风险确认（必须勾选，风险自负）；确认步骤仅在已安装同 ID 时显示带版本号覆盖提示；同一插件覆盖安装保留数据；不会进入市场。 |
| 官方市场 | **只由 YBBubble 官方团队（管理员）在内部管理后台上传与管理**；上传即官方认证；发布者显示名由官方团队设置（默认「官方」，可覆盖纯文本）；新插件/已上架插件的新版本自动上架；已下架插件的新版本保持下架。 |
| 来源与认证 | 官方市场插件由平台统一托管与签名，客户端显示「已认证」；本地包（本地 ZIP、远端 URL、本地链接）无平台签名，来源徽标显示「未认证」。作者无需自签，ZIP 内不得含 `signature.json`。 |
| 上架 / 下架 | **以整个插件为单位**：下架使全部版本从市场隐藏、公开下载不可用；已安装副本不受影响；重新上架后全部版本恢复；最新版本始终取 SemVer 最高的已上架版本。 |
| 版本 | SemVer 2.0.0；同一 `plugin_id` + `version` 不可覆盖；**不能单独删除或上下架某个版本**；整插件删除不可恢复。 |
| 远端 URL 导入 | 安装弹窗可切「远端 URL」；仅允许 `https://`（本机联调允许回环 `http://`）；最多 5 次重定向、总超时 60 秒、下载上限 64 MiB；先下载校验/预览（不写盘），仍需未认证强风险确认；与本地 ZIP 同等对待、不进入市场；预览后包变化（SHA-256 不一致）需重新确认。 |
| 本地链接触发 | `GET http://127.0.0.1:60731/plugins/install?url=...`（客户端运行即常驻监听 60731，无论插件功能是否启用；与登录回调共用）；插件功能未启用时返回 503 提示页、不唤起窗口；启用时只发起请求：客户端弹「收到插件安装请求」，用户点「继续安装」前不下载/不安装；之后仍走远端预览与未认证强风险确认；仅 GET；参数异常 400、非 GET 405。 |
| 客户端界面 | 面向普通用户简化：保留插件信息、来源（已认证/未认证）、实际权限、启用/停用、更新、卸载、全局设置（插件通知/插件热键）；安装弹窗默认「本地 ZIP」、可切「远端 URL」，确认步骤不重复显示未认证警告（风险由选择步骤警告与勾选框承担），简介单行省略（悬停查看全文），无旧版本时不显示通用覆盖提示；清除数据在卸载时勾选。 |
| 官方样例 | 4 个：`sample-capabilities`、`sample-sidebar-api`、`sample-overlay-voice`、`sample-data-panel`，位于公开的官方样例仓库；是参考实现，不是 SDK 依赖。 |

### 本版页面

| 页面 | 内容 |
|---|---|
| [首页](index.md) | 文档地图、核心模型、当前契约快照 |
| [5 分钟写出第一个插件](guide/getting-started.md) | 最小插件、安装、下一步 |
| [本地开发与安装](guide/local-development.md) | 本地迭代、重新构建/覆盖安装、远端 URL 导入、本地链接触发、调试 |
| [构建、校验与测试](guide/testing.md) | 构建、静态自检、逻辑测试、真实客户端验收 |
| [插件包结构](guide/package-format.md) | ZIP 允许/禁止清单、大小/条目限制 |
| [manifest.json 参考](guide/manifest.md) | 必填/可选字段、枚举、默认值、常见校验问题 |
| [权限、安全与沙箱](guide/permissions-and-security.md) | 权限模型、用户可见标签、CSP、存储、隐私、安全清单 |
| [Host Bridge API](reference/host-bridge.md) | `window.ybbubbleHost` 完整参考 |
| [平台只读 API](reference/platform-api.md) | 9 条端点、scope、限流/超时、错误分层 |
| [界面与驻留区](guide/surfaces-and-ui.md) | sidebar / window / overlay 声明与行为 |
| [发布与上下架](guide/publishing.md) | 本地 vs 官方市场、官方团队上传管理、整插件上下架、来源与认证、交付物 |
| [官方样例导览](guide/samples.md) | 4 个样例的用途、manifest、读码点、构建/安装、改造 |
| [错误码与排障](guide/troubleshooting.md) | 安装、包与 manifest 自检、宿主桥与平台错误、通知/热键/数据排障 |
| [常见问题 FAQ](guide/faq.md) | 发布、能力、网络、存储、兼容与反馈问答 |
| 文档变更记录（本页） | 公开变更、废弃项、维护规则、最后核对日期 |

## 2026-12-27 · 文档更新：保存/提交类交互不要依赖表单提交

补充「插件页面不能用 `<form>` 提交来保存」的作者指引，并让文档与官方样例保持一致：

- [错误码与排障](guide/troubleshooting.md#form-submit)：新增「点击『保存』无反应 / 偏好一直未保存」条目，说明现象、原因（冻结 CSP `form-action 'none'`，侧栏 iframe 的 `sandbox` 也不含 `allow-forms`）与正确写法，附纯 DOM 最简示例。
- [权限、安全与沙箱](guide/permissions-and-security.md#sandbox-csp)：在冻结 CSP 中补充 `form-action 'none'` 对页面内保存交互的影响，并在「常见误用与修复」中给出修复方式。
- [官方样例导览](guide/samples.md#sidebar-api)：注明 `sample-sidebar-api` 的「保存设置」使用 `<button type="button">` + `click` 写入 KV，不使用表单提交；四个样例的静态检查会拦截对表单提交的依赖。
- [本地开发与安装](guide/local-development.md) 与 [界面与驻留区](guide/surfaces-and-ui.md)：补充同一提醒与排障入口。

## 2026-12-27 · 文档更新：本地安装来源徽标调整为「未认证」

客户端将本地安装来源徽标/风险提示统一调整为「未认证」（旧称不再使用），信任语义与判定不变：本地包仍为未签名包，官方市场插件仍显示「已认证」。文档中的来源徽标、安装确认文案与安全说明已同步更新：

- [本地开发与安装](guide/local-development.md) 与 [5 分钟写出第一个插件](guide/getting-started.md)：安装流程引用新的选择步骤提示、弹窗标题、选择步骤警告与风险确认勾选文案。
- [权限、安全与沙箱](guide/permissions-and-security.md) 与 [发布与上下架](guide/publishing.md)：来源徽标统一为「已认证」与「未认证」，并说明「未认证」仅表示未经官方市场认证，本地包仍为未签名包。
- 其余相关页面（首页、样例导览、FAQ、排障、测试、插件包结构、manifest 参考、文档贡献规范）同步替换旧来源称呼。

## 2026-12-27 · 文档更新：安装弹窗支持远端 URL 与本地链接触发，精简文案与窄窗口适配

客户端「安装本地插件」弹窗与本地安装入口更新，文档已同步到最新行为：

- **弹窗文案/布局**：选择步骤顶部新增「本地 ZIP」/「远端 URL」切换（默认本地 ZIP）；标题分别为「安装本地插件」/「安装远端插件」；警告标题分别为「本地插件为未认证来源」/「远端插件为未认证来源」，正文精简为「无法确认来源与安全性，请仅安装你信任的来源。」；确认步骤标题与勾选框文案保持不变。通用覆盖提示已删除；仅已安装同 ID 插件时，确认步骤显示「已安装 vX；继续将覆盖为 vY，并保留现有数据。」。
- **远端 URL 导入**：支持在弹窗填写「插件地址」下载并校验/预览；仅允许 `https://`（本机联调允许回环 `http://`），拒绝账号密码、`#` 片段与控制字符/空白；最多 5 次重定向、总超时 60 秒、下载上限 64 MiB；先预览（不写盘），仍需未认证强风险确认；与本地 ZIP 同等对待（`source=local`、未签名、来源徽标「未认证」、不进入市场）；预览后包变化（SHA-256 不一致）会要求重新确认。详见[从远端 URL 导入](guide/local-development.md#remote-url)。
- **本地链接触发安装**：新增 `GET http://127.0.0.1:60731/plugins/install?url=<URL 编码后的地址>`（客户端运行即常驻监听 60731，无论插件功能是否启用；与登录回调共用）；插件功能未启用时返回 503 提示页、不唤起窗口；启用时客户端唤起主窗口并切到「插件 → 已安装」，弹出「收到插件安装请求」确认框，点「取消」不下载不安装，点「继续安装」才进入远端预览并继续未认证风险确认；浏览器提示页为「插件安装请求已发送」。仅 `GET`、`url` 恰好一次且非空；400/405/503 与未运行时的连接失败见[用本地链接唤起安装确认](guide/local-development.md#install-link)。
- **确认步骤与窄窗口适配**：确认步骤不再渲染未认证警告，也没有任何警告/alert 框；未认证风险由选择步骤警告与确认步骤的勾选框承担，风险确认语义不变（仍必须勾选后才能安装）。确认步骤只保留标题、插件预览（名称 / 版本 / 发布者 / 简介 / 实际权限）、仅已安装同 ID 时的带版本号覆盖提示、勾选框与按钮（「取消」/「返回重新选择」/「我已知晓风险，继续安装」）。预览中的简介只显示一行，超出用省略号，完整内容可悬停查看（`title`）；确认步骤在 902×561 窄窗口下不再纵向溢出，标题与底部按钮完整可见。
- 同步页面：[本地开发与安装](guide/local-development.md)、[5 分钟写出第一个插件](guide/getting-started.md)、[发布与上下架](guide/publishing.md)、[权限、安全与沙箱](guide/permissions-and-security.md)、[错误码与排障](guide/troubleshooting.md)、[构建、校验与测试](guide/testing.md)、[官方样例导览](guide/samples.md)、[插件包结构](guide/package-format.md)、[常见问题 FAQ](guide/faq.md)、[首页](index.md)。

## 已废弃 / 不适用（截至 2027-01-02）

以下旧机制、旧说法或旧界面**不再适用**；旧资料（含早期草案、旧截图、旧 README 片段）如与本页冲突，以当前文档与正式客户端/平台实际行为为准。

| 旧机制 / 旧说法 | 当前状态 | 说明与替代 |
|---|---|---|
| 插件默认关闭、只能靠 `YBBUBBLE_PLUGINS_ENABLED` 环境变量开启 | **已变更（2027-01-02）** | 插件默认开启；全局「设置 → 启用插件功能」持久化开关；环境变量仅在显式设置时强制覆盖。 |
| `minClientVersion` 只做格式校验、不阻断安装 | **已废弃（2027-01-02）** | 安装与更新均按 SemVer 强制比较，低于要求拒绝并提示所需版本。 |
| 侧栏 `sandbox` 带 `allow-same-origin`、`localStorage` 跨插件共享可当临时缓存 | **已废弃（2027-01-02）** | 侧栏为 `sandbox="allow-scripts"` opaque origin，Web Storage/IndexedDB 抛 `SecurityError`；存储一律用 `host.kv.*`。 |
| 切聊天/折叠右栏即卸载侧栏 iframe | **已废弃（2027-01-02）** | 切聊天/设置/折叠右栏只隐藏不销毁；关标签/切插件且无其它存活 surface 才释放。 |
| Overlay 无恢复入口、只能改 manifest 或等插件自己 `surface.open` | **已废弃（2027-01-02）** | 详情「窗口与浮层」控制区可手动打开/隐藏/销毁、切换穿透/可交互（需 `userSwitchable:true`）、置顶与重置位置。 |
| 插件热键跨会话残留、可与语音 PTT 双触发 | **已废弃（2027-01-02）** | 无其它存活 surface 即释放热键/音频；与 PTT 冲突拒绝（`details.reason: "PTT_CONFLICT"`）；登出/切号清理。 |
| 平台签名只下发当前单公钥、轮换会导致旧版本失效 | **已解决（OpenAPI 1.49.0）** | 详情提供 `signing_keys` keyring 与按 `key_id` 查询端点，客户端按 `platform_key_id` 选公钥验签。 |
| 开发者中心 / 开发者平台 | **不提供** | 没有个人上传、提交审核或自助上架入口；外部作者走本地安装，或联系官方团队由官方评估并上传。 |
| 个人自签上传 / 自签材料 / ZIP 内 `signature.json` | **不适用** | 官方市场由平台统一托管与签名；作者无需也不应签名；ZIP 内不得包含 `signature.json`（会被包规则拒绝）。 |
| 未认证的市场插件 / 认证状态 / 认证申请 / 撤回认证 | **不适用** | 上传即官方认证，市场不存在「未认证」的中间态；「未认证」仅用于本地安装包的来源徽标（本地包仍为未签名包）。 |
| 站内通知 / 审核通知 / 认证工单 | **不提供** | 没有站内通知；上架与被拒情况通过与官方团队沟通获知。 |
| 按版本上架 / 下架 | **不适用（已废弃）** | 上架/下架以**整个插件**为单位，一次影响全部版本。 |
| 单独删除某个版本 | **不支持** | 只能整插件删除（不可恢复）；坏版本通常发布更高版本修复，或由官方团队评估整插件下架/删除。 |
| 版本固定 / 回滚、最近活动、存储占用/清理入口 | **不在普通用户界面** | 当前客户端界面简化；这些不是插件开发 API。通知/热键在「全局设置」；清除数据在卸载时勾选「同时清除插件数据」。 |
| 旧 v1 插件体系 / 旧 manifest / 旧草案清单 | **已退役** | 不兼容；当前仅插件 API 1.0（`apiVersion: "1.0"`、`schemaVersion: "1.0"`）；旧插件请按当前规范重写。 |
| 「离线导入」作为客户端入口名 | **旧称** | 当前客户端入口为「插件页 → 已安装 → 安装本地插件」。 |
| 早期草案（插件规范草案、接口与权限契约草案、`manifest` 草案与字段说明等） | **不再权威** | 仅可作历史参考；以当前文档、实际样例与正式客户端/平台为准。 |
| 宿主自动注册 manifest `hotkeys` | **不成立** | `hotkeys` 只是声明与默认键来源；必须运行时调用 `host.hotkey.register`（并声明 `hotkey.global` 能力）。 |
| 「已安装」页没有「检查更新」按钮的旧状态 | **已于 2027-01-02 恢复** | 「已安装」恢复「检查更新」按钮，登录后自动检查并订阅更新事件刷新；清数据可通过卸载勾选、插件 API 或客户端提供的清理入口（先销毁 surface）。 |

!!! note "旧资料为什么不能照抄"
    早期草案中包含开发者平台、个人上传、自签、按版本上下架、旧认证/通知等设计；这些要么已退役，要么已被当前「仅官方团队上传管理、平台统一托管、整插件上下架」的口径取代。样例 README 与注释也在按公开口径维护；如发现旧说法，以当前文档与客户端实际行为为准，不要复制进你的插件或发布材料。

## 文档维护规则

1. **与产品一起更新**：插件契约、客户端界面、平台接口、样例或发布政策发生变化时，同步更新对应文档页与本页。
2. **每页标注适用版本与最后核对日期**：每页开头写「适用版本：插件 API 1.0 · 2027-01-02 核对」（平台接口相关页同时标注 OpenAPI 版本）；以当前正式客户端/平台与官方样例为准。全站出现的 OpenAPI 版本号必须一致（当前 `1.49.0`），由 `scripts/verify_docs.py` 强制检查。
3. **变更记录只增不删**：已发布的条目保留；失效内容标注「已废弃/不适用」并给出替代。重大口径变化（如发布模型、来源认证、上下架粒度）必须在此新增日期小节。
4. **页面分工**：字段/枚举变化更新 [manifest.json 参考](guide/manifest.md) 与 [权限、安全与沙箱](guide/permissions-and-security.md)；接口/错误变化更新 [Host Bridge API](reference/host-bridge.md)、[平台只读 API](reference/platform-api.md) 与 [错误码与排障](guide/troubleshooting.md)；发布/上下架变化更新 [发布与上下架](guide/publishing.md) 与 [常见问题 FAQ](guide/faq.md)；样例变化更新 [官方样例导览](guide/samples.md)；入口/导航变化更新 [首页](index.md)。
5. **样例是活文档**：样例源码与 README 是最贴近使用的参考；文档与样例不一致时先核对当前客户端行为，再同时修文档与样例说明（并在本页记录）。
6. **公开边界**：本仓库只面向插件作者，只描述公开契约、作者可观察行为与发布政策；不包含平台内部实现、部署运维或内部测试信息。
7. **不确定处标注**：无法确认的行为写「以当前客户端提示为准」，不要把猜测写成契约。
8. **文档勘误**：欢迎在文档仓库提交 Issue / Pull Request；涉及插件运行或安全问题，请按[常见问题 FAQ](guide/faq.md)与[如何报告问题](guide/troubleshooting.md#report)的渠道处理，不在公开渠道披露敏感信息或漏洞细节。

### 每页「最后核对」日期

| 页面 | 最后核对 |
|---|---|
| [首页](index.md) | 2027-01-02 |
| [5 分钟写出第一个插件](guide/getting-started.md) | 2027-01-02 |
| [本地开发与安装](guide/local-development.md) | 2027-01-02 |
| [构建、校验与测试](guide/testing.md) | 2027-01-02 |
| [插件包结构](guide/package-format.md) | 2027-01-02 |
| [manifest.json 参考](guide/manifest.md) | 2027-01-02 |
| [权限、安全与沙箱](guide/permissions-and-security.md) | 2027-01-02 |
| [Host Bridge API](reference/host-bridge.md) | 2027-01-02 |
| [平台只读 API](reference/platform-api.md) | 2027-01-02 |
| [界面与驻留区](guide/surfaces-and-ui.md) | 2027-01-02 |
| [发布与上下架](guide/publishing.md) | 2027-01-02 |
| [官方样例导览](guide/samples.md) | 2027-01-02 |
| [错误码与排障](guide/troubleshooting.md) | 2027-01-02 |
| [常见问题 FAQ](guide/faq.md) | 2027-01-02 |
| 文档变更记录（本页） | 2027-01-02 |

## 如何反馈

- 发现文档与当前客户端/平台不符、样例跑不通、链接或表述有误：欢迎在文档仓库提交 Issue / Pull Request，附页面链接、当前客户端版本与可复现的脱敏信息。
- 插件运行、安装、市场与账号权限问题：联系 YBBubble 官方团队，附客户端版本、插件名称/ID/版本、复现步骤与脱敏日志；不要粘贴 token、Cookie、密码或未脱敏的平台/玩家数据。
- **安全漏洞**：不要公开披露细节，私下联系 YBBubble 官方团队。
