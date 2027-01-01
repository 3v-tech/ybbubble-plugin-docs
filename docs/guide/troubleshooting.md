# 错误码与排障

> 按「症状 → 定位 → 修复」组织的排障手册：覆盖本地安装、包与 manifest 自检、运行空白/CSP、宿主桥未注入、权限与平台调用、通知/热键、官方市场发布、市场可见性与数据丢失。
>
> **适用版本**：插件 API 1.0 · 2027-01-02 核对（平台 OpenAPI 1.49.0）

!!! info "先分清「谁在报错」"
    - **本地安装**：客户端界面按普通用户文案显示（如「无法安装插件／插件包校验失败，请确认文件完整后重试」），**不直接展示**包/manifest 的细分分类。要定位具体原因，请用 [构建、校验与测试](testing.md) 的 `tools/check_plugin.py` 自检；脚本输出的 `PACKAGE_*` / `MANIFEST_*` 只是自检分类标签，方便对照 [插件包结构](package-format.md) 与 [manifest.json 参考](manifest.md) 修复，不是客户端界面文案或平台错误码。
    - **官方市场上架**：包或 manifest 不符合规范、版本重复等问题由 YBBubble 官方团队在上传/评估时反馈；没有作者可自助查看的上传结果或审核状态，以与官方团队的沟通为准。详见[官方市场上架被拒常见原因](publishing.md#upload-rejected)。
    - **运行时**：`window.ybbubbleHost.*` 的 Promise reject 是 `{code, message, details?, retryAfter?}`；平台上游普通业务非 2xx（403/404/429/5xx 等）通常 **不是 reject**，而是 resolve `{status, data}`；例外：未登录 `TOKEN_EXPIRED`、普通过期 401 宿主自动刷新重试，吊销/强更/强制下线控制信号由宿主接管并返回结构化错误（不透传普通 401 body）。
    - 本页未列出的错误或与客户端提示不一致时，**以当前客户端/平台实际返回为准**，并按下文「如何报告问题」附上诊断信息。

## 30 秒定位

| 症状 | 先查什么 | 去哪节 |
|---|---|---|
| 本地安装点「下一步」就失败 / 安装弹窗报错 | 先跑 `tools/check_plugin.py`；查 ZIP 结构、`manifest.json`、entry 是否存在 | [安装失败](#install-failed) |
| 安装弹窗一直要求确认 / 按钮不可用 | 是否勾选风险确认；只有已安装同 ID 时才显示版本覆盖提示 | [本地安装确认与覆盖](#local-install-confirm) |
| 远端 URL 导入提示「无法下载插件」 | 地址规则、重定向/超时/大小限制、网络 | [远端 URL 与本地链接安装](#remote-install-errors) |
| 本地链接触发安装没反应 / 浏览器打不开 | 客户端是否运行、插件功能是否启用、端口与 `url` 参数 | [远端 URL 与本地链接安装](#remote-install-errors) |
| 页面空白、黑屏、样式全丢、按钮无反应 | 控制台/CSP、脚本路径、entry、是否在客户端 | [运行异常](#runtime) |
| 点击「保存设置」无反应、一直显示「未保存」、KV 未写入 | 是否用 `<form>` 提交、`type="submit"` 或 `submit` 监听保存；CSP `form-action 'none'` 与侧栏无 `allow-forms` 会拦截 | [保存/提交类交互](#form-submit) |
| `window.ybbubbleHost` 是 `undefined` | 是否在客户端中、插件是否启用 | [宿主未注入](#host-missing) |
| 能力/平台调用失败 | 先看 `code`，再看 `details.reason`；区分宿主拒绝与上游 403 | [权限与平台调用](#permissions) |
| 通知没弹 / 弹得不对 | 是否返回 `skipped:true`（正常） | [通知被跳过](#notify) |
| 热键按了没反应 / 与别的冲突 | 是否注册、是否被用户禁用/改绑、是否保留键冲突 | [热键问题](#hotkey) |
| 官方市场未上架 / 上架被反馈有问题 | 官方团队反馈的原因；包、manifest、版本号是否合规 | [官方市场上架被拒](#upload-rejected) |
| 市场里看不到 / 不能更新 | 整插件是否被下架或删除 | [市场不可见](#market-invisible) |
| 偏好/收藏/文件不见了 | 账号命名空间、是否勾选清除、是否误用浏览器存储 | [数据问题](#data) |

## 安装失败 {: #install-failed }

### 先用自检脚本定位

在项目根目录运行 [构建、校验与测试](testing.md) 附录的 `tools/check_plugin.py`：

```powershell
python tools/check_plugin.py dist/my-plugin.zip
```

- 通过：输出 `✓ 通过自检`、条目列表与 ZIP 的 SHA-256；仍建议在真实客户端安装一次，自检不覆盖运行时/CSP 行为。
- 失败：输出 `✗ [分类] 原因` 并以非零退出；按分类对照 [插件包结构](package-format.md) 的「常见打包错误与修复」与 [manifest.json 参考](manifest.md) 的「常见校验问题与修复」。
- 脚本报错分类只是自检标签；**客户端安装界面只显示通用失败文案**。如果自检通过但客户端仍拒绝，请以客户端提示为准并附信息反馈。

### 常见现象与处理

| 现象 | 常见原因 | 处理 |
|---|---|---|
| 提示插件包校验失败 / 无法安装 | ZIP 顶层不合法（多一层目录、混入 README/tools/tests/`signature.json`）、manifest 不合规、entry/icon 缺失、路径或大小超限 | 运行自检；只打包 `manifest.json` + `ui/**`；按[插件包结构](package-format.md)与[manifest.json 参考](manifest.md)修正 |
| 提示「该插件为未认证来源，请确认风险后再安装。」或安装按钮不可用 | 未勾选风险确认，或每次打开弹窗后确认被重置 | 重新勾选「我已知晓：该插件为未认证来源，安装或覆盖现有版本的风险由我自行承担。」后确认；每次安装/覆盖都需重新确认，不可绕过 |
| 远端 URL 导入提示「无法下载插件」 | 地址不合法、下载失败/超时，或超过下载大小上限 | 核对地址规则与限制（5 次重定向、60 秒总超时、64 MiB）；修正后重试，见[从远端 URL 导入](local-development.md#remote-url) |
| 浏览器打开本地安装链接提示 400 / 405 / 503 或无法连接 | `url` 参数异常（400）、非 GET（405）、插件功能未启用（503）、客户端未运行（连接失败） | 用 `GET` 且只带一个非空 `url`；启用插件功能并保持客户端运行；见[用本地链接唤起安装确认](local-development.md#install-link) |
| 提示读取文件失败 / 无法读取所选文件 | 所选 ZIP 不存在、被占用、无权限或传输截断 | 重新选择可读的 ZIP；确认文件未被其他程序占用；重新构建后重试 |
| 提示该版本已安装 | 官方市场安装/更新的目标版本已是当前版本 | 官方市场无需重复安装；本地安装可覆盖重装同版本用于开发 |
| 官方市场包安装/更新时提示包校验失败或已被拒绝 | 下载的包损坏、不完整或来源异常 | 从官方市场重新安装；不要使用被修改或转发的包；持续出现请联系官方团队 |
| 提示插件功能未启用 | 客户端插件总开关被关闭，或环境变量强制关闭 | 在客户端全局「设置 → 启用插件功能」开启（默认开启，重启保持）；若设了环境变量 `YBBUBBLE_PLUGINS_ENABLED=0/false/off/no` 会强制覆盖界面开关，需由运维调整环境变量 |
| 提示客户端版本过低 / 要求客户端版本 ≥ X | 当前客户端版本低于插件 manifest 的 `minClientVersion`（安装/更新做 SemVer 强制比较） | 升级 YBBubble 客户端到 ≥ `minClientVersion` 后重试；本地开发可核对是否误设过高的 `minClientVersion` |
| 提示插件安装记录异常 | 本地安装记录损坏或不可读 | 在已安装列表移除损坏记录（卸载）后重新安装；仍异常请联系官方团队 |
| 提示市场暂不可用 / 登录失效 | 网络不可用、市场暂不可用，或登录态失效 | 检查网络、重新登录后重试；已安装插件不受影响 |
| 通用操作失败提示 | 本地读写/存储异常、返回数据异常或临时故障 | 重试；持续出现请按「如何报告问题」附诊断信息 |

- **本地能装、官方市场未接受**：官方市场还要求原始 ZIP ≤ 32 MiB、更新说明 ≤ 2000 字符、仓库地址合法，并按公开规则完成包与 manifest 校验。请始终按[插件包结构](package-format.md)的限制构建与自检。
- 发布前务必在**当前正式客户端**安装验收；自检通过不等于客户端一定接受全部深层结构。

## 本地安装确认与覆盖 {: #local-install-confirm }

- **必须勾选风险确认**：选择本地 ZIP 或远端 URL 后先校验/下载并展示预览（名称、版本、发布者、简介、实际权限），此时还没有写盘；按钮只有勾选「我已知晓：该插件为未认证来源，安装或覆盖现有版本的风险由我自行承担。」后才可用。每次打开弹窗都要重新勾选。
- **导入方式与文案**：弹窗默认「本地 ZIP」，选择步骤顶部可切「远端 URL」。本地/远端模式的警告标题分别为「本地插件为未认证来源」/「远端插件为未认证来源」，正文均为「无法确认来源与安全性，请仅安装你信任的来源。」；确认步骤标题仍为「确认安装未认证插件」，**不再重复显示未认证警告或任何警告/alert 框**，未认证风险由选择步骤的警告与确认步骤勾选框承担，勾选框文案不变。
- **确认步骤内容**：只保留标题、插件预览（名称 / 版本 / 发布者 / 简介 / 实际权限）、仅已安装同 ID 时的带版本号覆盖提示、风险确认勾选框与按钮（「取消」/「返回重新选择」/「我已知晓风险，继续安装」）；简介只显示一行，超出用省略号，完整内容可悬停查看（`title`）。
- **覆盖提示仅在已安装同 `id` 时出现**：没有旧版本时不显示覆盖提示；有旧版本时，确认步骤显示「已安装 vX；继续将覆盖为 vY，并保留现有数据。」。
- **同一插件会覆盖现有版本并保留数据**：以 `manifest.id` 判断是否同一插件。再次安装同一插件会覆盖当前版本并保留 `host.kv` / `host.fs` 数据与启用状态；不会保留旧版本回滚。
- **本地可以重装同版本**：本地覆盖允许重装相同版本，用于修复/迭代开发包；官方市场安装/更新到当前版本时才会提示「已安装」。
- **安装记录异常**：安装记录损坏时不自动覆盖；在已安装列表卸载损坏记录（默认保留数据），再重新安装。
- **文件读取失败**：读不到所选 ZIP 时重新选择文件，避开被占用/无权限/已被移走的路径。
- **权限变化**：新 ZIP 的 manifest 声明了新能力/scope/origins 时，预览会按新 manifest 展示实际权限；确认后方可安装。改了 manifest/代码后必须**重新构建并重新安装**才会生效。

### 远端 URL 与本地链接安装 {: #remote-install-errors }

- **远端 URL 导入**：在安装弹窗选择步骤顶部切到「远端 URL」，填写 `https://` 插件地址（本机联调可用 `http://127.0.0.1` / `http://localhost` / `http://[::1]`）。客户端先下载到内存校验/预览（不写盘），仍需勾选未认证风险确认后才能安装；与本地 ZIP 同等对待（未签名、来源徽标「未认证」、不进入市场）。详见[从远端 URL 导入](local-development.md#remote-url)。
- **本地链接触发安装**：`GET http://127.0.0.1:60731/plugins/install?url=<URL 编码后的地址>` 只发起安装请求。客户端启动后即常驻监听该回环端口（无需先启用插件功能）；插件功能未启用时返回 503 提示页、不唤起窗口；启用时会唤起主窗口并切到「插件 → 已安装」，弹出「收到插件安装请求」确认框；点「取消」不下载不安装，点「继续安装」才进入远端预览并继续走未认证风险确认。浏览器打开会看到「插件安装请求已发送」提示页。详见[用本地链接唤起安装确认](local-development.md#install-link)。

| 现象 | 可能原因 | 处理 |
|---|---|---|
| 远端 URL 提示「无法下载插件」 | 地址不合法（非 https / 非回环 http、带账号密码、`#` 片段、控制字符或空白）；下载失败/超时；超过 64 MiB 上限；重定向超过 5 次 | 修正地址（本机联调仅 `127.0.0.1` / `localhost` / `[::1]`）；检查网络与服务器；确认包 ≤ 64 MiB 且重定向不超过 5 次；见[从远端 URL 导入](local-development.md#remote-url) |
| 浏览器打开本地安装链接显示 400 / 405 / 503 | `url` 参数缺失、重复、为空或地址非法（400）；不是 `GET`（405）；插件功能未启用（503） | 用 `GET` 且只带一个非空 `url` 参数；在客户端设置中启用插件功能后重试；见[用本地链接唤起安装确认](local-development.md#install-link) |
| 打开本地安装链接连接失败 / 客户端没有弹窗 | 客户端未运行（不会自动拉起）；端口不是默认 `60731`；客户端刚启动/监听失败；或端口被其他程序占用；插件功能未启用时返回 503 且不唤起窗口 | 先启动客户端（运行即监听 60731，无需先启用插件功能）；检查地址是否为默认 `60731`；插件功能未启用时先在设置中启用后重试；重启客户端后仍异常按[如何报告问题](#report)反馈 |
| 点击「继续安装」后仍停在确认步骤 / 要求重新确认 | 下载后仍需勾选未认证风险确认；或预览后远端包发生变化（SHA-256 不一致），客户端要求重新确认 | 按提示重新勾选风险确认后点击「我已知晓风险，继续安装」；包变化时重新核对预览内容；见[从远端 URL 导入](local-development.md#remote-url) |

## 运行异常：空白 / 黑屏 / 样式错乱 / 无响应 {: #runtime }

按顺序排查：

1. **是否在桌面客户端中、插件是否已启用、驻留区是否被打开**：浏览器静态预览没有 `window.ybbubbleHost`，只会显示「未检测到插件宿主」，不是真实运行环境；侧栏/窗口/浮层需要由宿主打开对应驻留区。
2. **`entry` 是否正确**：`manifest.entry` 必须在 `ui/` 下且指向 ZIP 内真实文件（通常 `ui/index.html`）；`ui.dir` 只写 `ui/`。资源一律用 `./` 相对路径（如 `./core.js`、`./styles.css`、`./assets/chime.wav`），不要写 `/ui/...`、`file://`、盘符或 `..`。
3. **脚本加载顺序**：`core.js` 要在 `app.js` 之前；用 `defer` 时保持顺序（或 `app.js` 等 `DOMContentLoaded` 且确认 `window.<Core>` 已存在）。`styles.css` 用 `<link rel="stylesheet">` 本地引用。
4. **CSP 拦截（最常见）**：对照[冻结 CSP](permissions-and-security.md#sandbox-csp)检查——
    - 内联 `<script>`、`onclick="..."`、`javascript:`、`eval` / `new Function`：被 `script-src 'self'`（无 `'unsafe-inline'` / `'unsafe-eval'`）拦截 → 移到本地外部 JS，用 `addEventListener`。
    - 远程 CDN 的脚本/样式/字体 → 被 `script-src` / `style-src` / `font-src` 拦截 → 打进 `ui/`。
    - 远程图片/音频 → `img-src` / `media-src` 只有 `'self' data: blob:` → 随包提供；远程图片可 `fetch` 后转 `blob:` URL（需 `origins` 且对方允许 CORS）。
    - `fetch` / XHR 到未声明来源 → 被 `connect-src` 拦截 → 声明精确 `origins`，或改用 `host.platform.request` / `host.openExternal`。
    - 已声明 `origins` 但 HTML 的 CSP `meta` 仍写 `connect-src 'none'` → 响应头与 meta 取交集，`fetch` 仍被拦 → 同步改 meta 的 `connect-src`，或删掉 meta 由响应头兜底。
    - `<iframe>` / `<object>` / `<embed>` / Web Worker / 表单提交 / `<base>` → 被 `frame-src` / `object-src` / `worker-src` / `form-action` / `base-uri` 的 `'none'` 拦截 → 不要用这些元素；保存/提交类交互用普通按钮 `click`，见[保存/提交类交互](#form-submit)。
5. **JS 运行时异常**：脚本路径 404、`window.<Core>` 未定义、DOM id 拼错、在元素尚未存在时查询。开发阶段用浏览器静态预览 + 控制台或自建 mock 的未捕获异常统计定位；mock 能跑通不代表真实宿主行为完全一致。
6. **侧栏里访问 `window.parent` / `window.top` / 宿主 DOM**：侧栏是跨源沙箱 iframe，会被浏览器拦截；只用 `window.ybbubbleHost`，不要写 `postMessage` 与宿主通信（桥脚本已透明代理）。
7. **overlay 点击无反应 / 浮层打不开或点不到**：`overlay` 默认 `click-through`（鼠标穿透，点击会穿过浮层落到下层窗口），页面收不到鼠标/键盘，这是设计而非 bug。若 manifest `userSwitchable: true`，可到「插件 → 已安装 → 该插件 → **窗口与浮层**」控制区切换为「可交互」，或点该控制区的打开/显示/重置位置；也可用插件侧栏控制按钮（`surface.open({type:"overlay", id:...})`）与全局热键。若只声明 `overlay` 找不到入口，同样去详情「窗口与浮层」手动打开。页面本身读不到当前交互模式，不要显示「当前可交互」之类的硬状态。
8. **透明 overlay 仍是黑/白底或不透明**：确认 `surfaces.overlay[].transparent` 为 `true` 且客户端版本支持该字段；页面 `html, body` 是否设为 `background: transparent`，根容器是否仍铺了不透明背景/整屏渐变；透明卡片需自己绘制圆角与背景。旧客户端会忽略该字段并保持不透明窗口。透明不改变 `click-through` / `interactive` 的点击与焦点规则，见[置顶浮层](surfaces-and-ui.md#overlay)。
9. **样式/字体问题**：见[主题、样式与字体](#theme)。
10. **`localStorage` / `SecurityError` 异常**：侧栏 iframe 为 `sandbox="allow-scripts"` 的 **opaque origin**，访问 `localStorage`/`sessionStorage`/IndexedDB 会被浏览器拒绝并抛 `SecurityError`。去掉一切浏览器存储调用，持久化改用 `host.kv`（详见[数据问题](#data)）。若资源用了 `/assets/...` 仍加载失败，先确认文件在 `ui/assets/` 下且未违反路径规则（宿主已支持常见根相对路径重写，但推荐统一写 `./assets/...` 相对路径或构建工具 `base: './'`）。

## `window.ybbubbleHost` 未注入 {: #host-missing }

| 场景 | 原因 | 处理 |
|---|---|---|
| 浏览器直接打开 `ui/index.html` 或 `python -m http.server` 预览 | 没有宿主，`window.ybbubbleHost` 不存在 | 这是正常的；样例会显示「未检测到插件宿主」。真实运行请在客户端中安装并启用插件 |
| 在客户端里但页面拿不到宿主 | 插件未安装/未启用；页面不是 manifest `entry` 打开的；打开了错误的文件/地址 | 确认已安装并启用；从客户端入口打开声明的驻留区；重新安装当前 ZIP |
| `app.js` 在 `core.js` 之前执行 | 依赖初始化顺序错 | 调整 `<script defer>` 顺序或等 `DOMContentLoaded`；先确认 `window.<Core>`、再访问 `window.ybbubbleHost` |
| 在侧栏 iframe 里试图用 `parent.window.ybbubbleHost` 或自己 `postMessage` | 跨源不可访问；侧栏里宿主桥已注入到**当前页面**，直接用 `window.ybbubbleHost` | 不要访问父页面；不要绕桥 |
| 页面里硬编码了假 `window.ybbubbleHost` 或 mock 宿主 | mock 只用于测试，真实客户端不能用假宿主冒充能力/平台数据 | 测试替身不要放进 `ui/` 或 ZIP；真实环境只用宿主注入的桥 |
| 停用/卸载/更新后旧页面继续调用 | 页面实例已失效，宿主拒绝 | 以宿主返回的 `PERMISSION_DENIED` / `NOT_FOUND`（如 `PLUGIN_DISABLED`、`SURFACE_NOT_FOUND`、`PLUGIN_VERSION_CHANGED`）或登出/切号后的 `SESSION_CHANGED` 为准，停止操作并提示用户重新打开 |

确认方式：在页面启动时检查 `typeof window.ybbubbleHost === "object"`；没有就展示「未检测到插件宿主，请在 YBBubble 客户端中打开」并停止发起宿主调用——不要伪造成功或展示假数据。

## 权限不足 / 未授权 {: #permissions }

### 宿主门禁（Promise reject）

| `code` | `details.reason` / 说明 | 常见原因 | 处理 |
|---|---|---|---|
| `CAPABILITY_NOT_DECLARED` | `details.capability` 指明缺哪个能力；事件订阅未声明时为 `EVENT_NOT_DECLARED`（附 `topic`） | manifest 未声明对应 `capabilities`（或 `events`） | 在 manifest 补齐并重新安装/更新；检查 `hotkey.*` 需要 `hotkey.global`、`dialog.openFiles` 需要 `file.pickRead` 等映射；不要运行时「补救」 |
| `SCOPE_NOT_GRANTED` | `SCOPE_NOT_DECLARED`：manifest 未声明该 scope；`SCOPE_NOT_GRANTED`：已声明但安装时未授权（附 `details.scope`） | 调用了未声明的平台范围，或旧安装记录未授予 | 声明对应 scope 后重新安装/更新；提示用户重新安装并授权；scope 不可单独撤回，停用/卸载即停止调用 |
| `PERMISSION_DENIED` | `PLATFORM_TARGET_NOT_ALLOWED`：`method + path` 不在 9 条只读端点内；`PLUGIN_DISABLED` / `PLUGINS_DISABLED`：插件或功能未启用；`UNKNOWN_SURFACE` / `SURFACE_NOT_DECLARED` 等：驻留区问题 | 端点写错（如带 `/api/v1` 前缀、用 POST 调 GET 端点、路径含编码/`..`）；插件被停用；调用了未声明的驻留区 | 只用 [平台只读 API](../reference/platform-api.md) 列出的 `method + path`，路径相对 `/api/v1`、不带查询串；检查插件启用状态与 `surfaces` 声明 |
| `TOKEN_EXPIRED` | `NOT_AUTHENTICATED`：当前用户未登录或登录已失效 | 未登录/登录过期 | 提示用户重新登录后再试；不要当 scope 问题，也不要弹「重新安装」 |
| `SESSION_CHANGED` | 会话代次已变更（登出/切号/被替换/撤销/强制下线后，旧页面仍在调桥） | 会话已结束或切换 | **停止操作与定时器/自动刷新**，提示「会话已变更，请重新打开面板」；不要重试或复用旧状态 |
| `RATE_LIMITED` | 宿主限流：**60 次/分钟/插件**；`retryAfter` 秒（1–60）与 `details.limitPerMinute` | 自动刷新过快、循环调用、事件回调里无节流调用 | 按 `retryAfter` 退避；降低刷新频率（样例非零最小 15 秒）；合并/缓存请求；不要立即重试 |
| `UPSTREAM_ERROR` | `TIMEOUT`（默认 5 秒）、`NETWORK`、`RESPONSE_TOO_LARGE`（默认 8 MiB）、`TRANSPORT_UNAVAILABLE`、`TOKEN_UNAVAILABLE` / `TOKEN_NETWORK` / `TOKEN_INVALID`、`PLATFORM_NOT_CONFIGURED` 等 | 平台网络/超时/响应过大/换票服务临时故障或凭据异常等 | 显示可重试错误并退避；减少单次响应体；`TOKEN_UNAVAILABLE` / `TOKEN_NETWORK` 属临时换票失败，**指数退避稍后重试，不要直接判定用户退出登录**（`TOKEN_INVALID` 不要循环重试）；持续失败联系官方 |
| `INVALID_ARGUMENT` | 参数结构/取值错误；平台代理的 query/body 校验失败（如未知 query key、`limit` 越界、`character_ids` 超 100、带 `headers`、`/characters/enrich` body 非 `{character_ids:[…]}`） | 调用参数不符合允许范围约束 | 对照[平台只读 API](../reference/platform-api.md) 与 [Host Bridge API](../reference/host-bridge.md) 修正参数；`headers` 不能传 |
| `NOT_IMPLEMENTED` | 方法已定义但当前宿主/版本未实现 | 客户端版本与文档不匹配或功能未启用 | 以当前客户端实际支持为准；升级客户端或联系官方确认 |

!!! note "`PERMISSION_DENIED` 不一定都是「权限」"
    平台代理里，目标不在 9 条允许端点内也返回 `PERMISSION_DENIED`（`PLATFORM_TARGET_NOT_ALLOWED`），而不是 `SCOPE_NOT_GRANTED`。先核对 `method + path` 是否精确匹配，再查 scope。

### 平台上游 HTTP 状态（Promise resolve `{status, data}`）

以下**不会** reject；插件必须检查 `response.status`。

| 上游 `status` | 含义 | 插件应做 |
|---|---|---|
| `401` | 普通过期 401 已由宿主自动刷新重试；若仍收到普通 401 响应则按登录态问题处理（吊销/强更/强下控制信号不透传为普通 401 body） | 提示重新登录；停止自动重试循环；不要当网络错误反复刷 |
| `403` | 当前用户没有该数据权限（例如 `GET /characters/reports` 需管理权限、仅橙/黄马可读；无 EVE 角色的账号也可能 403） | 如实展示「无权限」；不要重试/绕过/伪造空数据 |
| `404` | 资源不存在（如角色/军团不存在） | 展示空态/未找到，区分于权限不足 |
| `429` | 平台限流 | 退避重试（指数退避/尊重平台提示，如有）；不要立即重试；不要与宿主 `RATE_LIMITED` 混淆 |
| `5xx` | 平台临时故障 | 展示可重试错误 + 退避；避免同时刷新所有接口 |
| `200` | 成功；`data` 形状异常仍需防御式归一化 | 校验字段类型与长度，缺字段时降级，不要直接信任 |

区分表：

| | 宿主拒绝（reject） | 上游 HTTP（resolve `{status, data}`） |
|---|---|---|
| 表现 | 抛 `{code, message, details?, retryAfter?}` | 正常返回 `{status: 401/403/429/5xx, data}` |
| 限流 | `RATE_LIMITED` + `retryAfter`（60 次/分钟/插件，不触达上游） | `429`（平台限流，已触达上游） |
| 未登录 / 会话结束 | `TOKEN_EXPIRED`（未登录/凭证失效）；旧会话代次页面为 `SESSION_CHANGED` | 普通过期 401 由宿主自动刷新；非控制信号的残留普通 401 才透传（吊销/强下由宿主接管） |
| 权限 | `SCOPE_NOT_GRANTED`（插件声明/授权问题） | `403`（用户真实权限不足） |
| 超时 | `UPSTREAM_ERROR` + `TIMEOUT`（默认 5 秒） | —（超时在宿主侧变成 reject；样例另设约 25 秒 UI 兜底计时防止永久等待，非宿主约定） |
| 响应过大 | `UPSTREAM_ERROR` + `RESPONSE_TOO_LARGE`（默认 8 MiB） | — |

### 常见能力错误

| `code` | 常见 `details.reason` | 修复 |
|---|---|---|
| `INVALID_URL` | `EMPTY_URL`、`URL_TOO_LONG`、`INVALID_CHARACTER`、`NON_HTTPS_SCHEME`、`MISSING_AUTHORITY`、`USERINFO_NOT_ALLOWED`、`INVALID_HOST`、`INVALID_PORT` | 仅允许 `https://`、≤ 2048 字符、无空白/控制字符/反斜杠、无 userinfo；`http:` / `file:` / `javascript:` / 自定义协议都不行 |
| `PATH_OUT_OF_SCOPE` | `ABSOLUTE_PATH`、`PARENT_TRAVERSAL`、`SYMLINK`、`RESERVED_NAME` 等 | `host.fs.*` 只用相对 POSIX 路径（如 `notes/demo.txt`），不能用 `/` 开头、盘符、`..`、反斜杠、控制字符、Windows 保留名；符号链接被拒 |
| `FILE_TOO_LARGE` | `READ_TOO_LARGE` / `WRITE_TOO_LARGE`（`host.fs` 单次 > 64 MiB）；文件选择单文件 > 16 MiB | 缩小文件/分片；文件选择默认最多 4 个、单文件 16 MiB |
| `TOO_MANY_FILES` | 文件选择数量超过上限（默认最多 4 个；不允许多选时为 1） | 减少选择数量或关闭多选；分次选择 |
| `HOTKEY_CONFLICT` | `details.source` 为 `plugin` / `system` / `reserved`（附 `chord` 等）；与语音 PTT 冲突时 `details.reason: "PTT_CONFLICT"` | 见[热键问题](#hotkey)；`PTT_CONFLICT` 需换组合键（避开语音发言键）或到设置调整 PTT；提供替代按钮操作，不要阻塞主功能 |
| `STORAGE_ERROR` | `CORRUPT_KV`、IO 等 | KV 损坏时 `clear()` 后恢复；提示用户；不要静默丢数据；写入失败要展示错误 |
| `NOT_FOUND` | `FILE_UNAVAILABLE`、`SURFACE_NOT_FOUND`、`PLUGIN_NOT_INSTALLED` 等 | 目标不存在/已失效；刷新状态或提示用户重新打开 |
| `INTERNAL_ERROR` | `NOTIFICATION_BACKEND_FAILED`、`OPEN_EXTERNAL_FAILED`、`AUDIO_*`、`FILE_*`、`HOTKEY_BACKEND_*` 等 | 展示可读失败提示；不要假装成功；检查参数/格式/设备后重试 |
| `BRIDGE_ERROR` | 桥返回值无法解析、桥调用异常等页面侧兜底 | 检查是否在客户端中、桥是否被 mock/篡改；重新加载插件 |

## 通知被跳过（`skipped:true`） {: #notify }

`await host.notify.send({title, body})` 返回 `{skipped:true, reason}` **不是错误**，而是用户通知偏好生效。宿主按以下优先级判断（命中即停止）：

| `reason` | 含义 | 用户如何恢复 |
|---|---|---|
| `MASTER_DISABLED` | 通知总开关关闭（最高优先级） | 插件页 → 全局设置 → 插件通知 → 打开总开关 |
| `DND` | 勿扰模式开启 | 关闭勿扰模式 |
| `PLUGIN_DISABLED` | 该插件的通知被单独关闭 | 打开该插件的通知开关 |

- 展示「通知已按你的设置跳过」之类的温和提示即可，**不要**当失败重试或循环弹通知；也不要绕过偏好直接走系统通知。
- 宿主不限频，但用户可能被骚扰；通知应由用户操作或明确启用的事件触发（样例默认关闭断开提醒，可选开启），不要加载即连续发送。
- 标题 ≤ 100、正文 ≤ 500 字符（Unicode 字符）；超限返回 `INVALID_ARGUMENT`（`TITLE_TOO_LONG` / `BODY_TOO_LONG`）；缺字段/空标题同样 `INVALID_ARGUMENT`。
- 未声明 `notify.send` 能力 → `CAPABILITY_NOT_DECLARED`；系统通知后端失败 → `INTERNAL_ERROR` + `NOTIFICATION_BACKEND_FAILED`（可提示稍后重试）。
- `manifest.notifications` 只用于说明用途，不是开关；实际权限 = `notify.send` 能力 + 用户偏好。

## 热键未注册 / 冲突 / 被禁用 {: #hotkey }

先对照「三件事」：

1. `capabilities` 是否包含 `hotkey.global`？（没有 → `CAPABILITY_NOT_DECLARED`；`hotkey.global` 是 `hotkey.register/unregister/list` 的硬门禁）
2. 是否在运行时调用了 `host.hotkey.register({id, default, purpose, handler})`？**只写 manifest `hotkeys` 不会自动注册**，宿主不会读取声明替你注册。`hotkeys` 声明用于安装前展示、默认键/用途说明与用户设置；推荐与 `register` 的 `id/default/purpose` 保持一致。
3. 用户是否在「插件页 → 全局设置 → 插件热键」禁用了它，或按键被占用？

| 现象 | 可能原因 | 处理 |
|---|---|---|
| 按热键完全没反应，UI 也没有错误 | 未调用 `register`；已无任何存活 surface（宿主在无存活 Bridge label 时已释放热键，例如关闭了侧栏标签且无 window/overlay 存活）；用户禁用/改绑；插件被停用或总开关关闭；该 hotkey 未注册成功 | 在注册结果与 `hotkey.list()` 中查状态；确保至少一个承载热键的 surface 存活（注意：切到聊天/折叠右栏只是隐藏侧栏，热键仍应有效；关标签/切插件且无其它 surface 才会释放）；给用户可见的按钮作为替代操作；用户禁用时不要反复重试 |
| `HOTKEY_CONFLICT`，`details.reason="PTT_CONFLICT"` | 组合键与当前客户端语音发言快捷键（PTT）相同 | 换一个非 PTT 的默认键，或提示用户调整插件热键绑定；不要循环注册重试 |
| `HOTKEY_CONFLICT`，`details.source="plugin"` | 组合已被其他插件（`ownerPluginId`/`ownerHotkeyId`）或同插件其他 hotkey 占用 | 换一个默认键，或提示用户到全局设置改绑/禁用占用项后重试；样例中冲突时降级为按钮切换 |
| `HOTKEY_CONFLICT`，`details.source="system"` | 组合被系统或其他应用占用（注册失败） | 换不常用的默认键；提示用户改绑或关闭占用程序后重试 |
| `HOTKEY_CONFLICT`，`details.source="reserved"` | 属于系统/宿主保留组合（如 `Alt+F4`、`Alt+Tab`、`Ctrl+Esc`、常见 `Win+*`、`Ctrl+C/V/X/Z/...` 等） | 换默认键；保留键不要尝试抢占 |
| `register` 成功但 `state:"disabled"` | 用户已在全局设置禁用该热键 | 这是用户选择：不要重试或报错；展示「热键已被禁用 · 用按钮切换」；用户重新启用后重试 `register` / `hotkey.list()` 刷新 |
| 返回的 `binding` 与 manifest 默认键不同 | 用户改绑过 | 以 `binding` 为准展示生效键；默认键只是初始值；用户改绑目前不一定有推送，重开/重试时刷新提示（见样例限制说明） |
| `INVALID_ARGUMENT` | chord 不合法（无修饰键、不支持的键、`default` 为空/过长）；`id` 非安全标识符；`purpose` > 200 字符；`hotkey.register` 参数缺失 | 至少一个 `Ctrl`/`Alt`/`Shift`/`Win` + 支持的主键（`F1–F12`、`A–Z`、`0–9`、`Space/Tab/Enter/Esc/Insert/Delete/Home/End/PageUp/PageDown`/方向键）；`id` 用 `[A-Za-z0-9._-]` ≤ 64；`purpose` 精简 |
| 多开时一次按键触发多次 | 宿主把 `hotkey.trigger` 推给该插件**所有**已登记驻留区；多个实例都注册了同一热键并各自执行 | 只在单实例驻留区（如侧栏）注册并承载回调（`sample-capabilities`）；或让每个实例的处理幂等（都写入同一个共享目标值，`sample-overlay-voice`） |
| 注册后停用/卸载/更新，旧按键仍生效 | 宿主应在停用/卸载/更新时释放；旧页面可能已失效 | 宿主会释放；若发现异常请附复现步骤报告；插件可在隐藏时保留注册（宿主隐藏窗口不停止插件），但不要自己重复注册多个 id |
| `INTERNAL_ERROR` + `HOTKEY_BACKEND_UNAVAILABLE` / `HOTKEY_BACKEND_FAILED` | 宿主热键后端不可用/注册失败 | 降级为按钮操作并提示；不要阻塞 UI |

- 热键 `id` 在插件内唯一；默认键建议选不常用的组合（样例：`Ctrl+Shift+F10`、`Ctrl+Shift+F9`、`Ctrl+Alt+Shift+H`）。
- 用户在全局设置的改绑/禁用/恢复默认由宿主处理；插件**不能**自行改绑或禁用热键。
- 隐藏与销毁的区别：`window`/`overlay` 被 `close` 隐藏时页面仍存活；侧栏切聊天/折叠右栏只隐藏不销毁，热键仍有效；但**关闭最后一个 surface（侧栏标签关闭且无其它 surface）时宿主会释放该插件全部热键与音频**（即使隐藏窗口的脚本还没停）。登出/切号/强制下线同样全部释放。设计时想清楚由哪个常驻 surface 承载热键，并在重新打开页面时按需重新 `register`。

## 官方市场上架被拒 {: #upload-rejected }

外部作者无法自行上传；由 YBBubble 官方团队评估并在内部管理后台上传与管理。如果官方反馈上传未通过，通常属于以下情况；完整政策与交付物见[发布与上下架](publishing.md#upload-rejected)与[作者交付物](publishing.md#deliverables)。

- **包不符合规范**：按[插件包结构](package-format.md)与自检脚本修正（顶层只放 `manifest.json` + `ui/**`，无 `signature.json`、可执行文件、符号链接、重复条目，ZIP ≤ 32 MiB 等）。
- **manifest 不符合规范**：按 [manifest.json 参考](manifest.md) 修正严格 JSON 与字段/枚举/版本号/origins/entry/icon 等。
- **同一版本已存在**：同一 `plugin_id` + `version` 不可覆盖，提升 SemVer 后重新构建、重新提交。
- **更新说明或仓库地址不合法**：更新说明 ≤ 2000 字符；`repoUrl` 须为 `https://` 绝对 URL、无空白、≤ 512 字符，不需要可省略。
- 官方市场额外要求 ZIP 原始字节 ≤ 32 MiB；本地能安装的包不保证一定满足上架要求，最终仍需当前正式客户端安装验收。
- 是否接受由官方决定；没有作者可自助查看的审核状态或通知，以官方团队反馈为准。修正后重新提交即可。

## 插件被下架 / 市场不可见 {: #market-invisible }

市场目录、详情与下载**只包含已上架插件的版本**；没有已上架版本的插件不会出现，详情/下载返回未找到（与「不存在」同样的通用提示）。

| 可能原因 | 判断方式 | 处理 |
|---|---|---|
| 官方团队**下架了整个插件** | 市场搜不到、详情/下载不可用；联系官方团队确认 | 全部版本隐藏；已安装副本不受影响但无法从市场更新；需要官方团队**重新上架**，全部版本恢复 |
| 插件**被整插件删除** | 市场彻底消失；不可恢复 | 如需再发布，重新联系官方团队走上传流程（全部版本重新上传） |
| 官方上架/更新未成功 | 以官方团队反馈为准 | 按[官方市场上架被拒](#upload-rejected)修正后重传；或联系官方确认 |
| 下架后上传了新版本，仍看不到 | 已下架插件的新版本**保持下架** | 不会自动恢复；需要官方团队重新上架（全部版本一起恢复） |
| 客户端提示市场暂不可用 / 登录失效 | 网络、市场服务或登录态问题 | 检查网络、重新登录后重试；已安装插件不受影响 |
| 市场上看到旧版本 | 最新版本 = 已上架版本中 SemVer 最高者；更高版本可能尚未成功上架 | 与官方团队确认新版本是否上传成功；上传新版本前确保 `version` 更高 |
| 搜索不到 | 搜索匹配 `name` / `plugin_id` / 摘要子串（大小写不敏感）；输入了不匹配的词 | 清空/更换关键词；让插件名称与摘要包含用户会搜的词 |

- 上下架以**整个插件**为单位：不会出现「只隐藏某个版本、其他版本还在」的状态；已下架插件的新版本保持下架；重新上架后全部版本恢复，最新版本仍按 SemVer 最高。
- 通过本地 ZIP、远端 URL 或本地链接安装的插件不会进入官方市场，不会出现在市场目录，也不会随市场自动更新；需要更新时由用户再次安装新包。
- 已安装副本不受下架影响；市场下架/删除不会远程卸载用户本机副本。
- 客户端普通用户只安装/更新到市场最新版本；没有版本选择、版本固定/回滚或历史版本列表。
- 作者没有自助上下架/查看审核状态的入口；状态以官方团队反馈为准。

## 点击「保存」无反应 / 偏好一直未保存 {: #form-submit }

**现象**：点击「保存设置」后界面没有反应，状态一直显示「未保存」，重新打开后偏好丢失；`host.kv` 里没有写入，页面可能没有任何错误提示。按 Enter 提交或调用 `form.submit()` 同样无效。

**原因**：所有驻留区的插件页面（`sidebar` / `window` / `overlay`）响应都带**冻结 CSP**，其中 `form-action 'none'` 禁止表单提交；侧栏页面还运行在 `sandbox="allow-scripts"` 的 iframe 中，**没有 `allow-forms`**。因此：

- `<button type="submit">` / `<input type="submit">` 触发的 `<form>` 提交被浏览器拦截；
- `form.addEventListener("submit", ...)` 收不到可用的提交事件，`form.submit()` / `form.requestSubmit()` 也不能作为保存路径；
- 在表单里按 Enter 提交同样不可用。

输入框、下拉框、复选框本身没有坏，仍可正常输入/选择——只是不能靠表单提交把值交出来。

**正确做法**：把「保存」做成普通按钮，用 `click` 监听，自己用 JS 读取输入控件的值，再写 `host.kv` 或调用其他宿主能力；成功/失败都更新状态文案。`<form>` 最多作为本地布局容器（不要写 `action`），不要放 `type="submit"` 控件或监听 `submit` 事件，也不要依赖 Enter 提交。`sample-sidebar-api` 的「保存设置」就是这个写法：`<button id="btn-save-prefs" type="button">` + `btnSavePrefs.addEventListener("click", onSavePrefs)`，输入值由 `readFormDraft()` 读取后经 `host.kv.set` 写入。

最简正确示例（纯 DOM，无第三方库；输入控件的值由 JS 读取）：

```html
<label for="pref-theme">主题</label>
<select id="pref-theme">
  <option value="auto">跟随系统</option>
  <option value="light">浅色</option>
  <option value="dark">深色</option>
</select>

<button id="btn-save-prefs" type="button">保存设置</button>
<span id="settings-status" role="status" aria-live="polite"></span>
```

```js
// ui/app.js：本地外部脚本（CSP 不允许内联脚本）
document.getElementById("btn-save-prefs").addEventListener("click", async function () {
  var theme = document.getElementById("pref-theme").value;
  var status = document.getElementById("settings-status");
  try {
    await window.ybbubbleHost.kv.set("prefs.v1", { theme: theme });
    status.textContent = "已保存";
  } catch (error) {
    status.textContent = "保存失败，请重试";
  }
});
```

**自查清单**：

- 在 `ui/` 里搜索 `type="submit"`、`addEventListener("submit"`、`onsubmit`、`form.submit()`、`requestSubmit()`：命中就改成按钮 `click`。
- 每个 `<button>` 都显式写 `type="button"`：`<form>` 内不写 `type` 的按钮默认就是 `submit`。只想借用表单样式时，更简单的做法是改用 `<div>` / `<section>` 承载布局。
- 官方样例的 `tools/check_static.py` 会检查表单提交依赖与按钮 `type`；`sample-sidebar-api` 的「保存设置」、`sample-data-panel` 的保存按钮都是 `<button type="button">` + `click`；`sample-react-sidebar` 用 React 受控输入 + `<button type="button" onClick>` 保存便签（见 [React/Vite 开发指南](react-vite.md)）。

!!! note "浏览器静态预览不能替代客户端验收"
    静态预览没有真实客户端的响应头 CSP 与侧栏 iframe sandbox；即使预览里能提交，也不代表客户端可用。修改后请重新打包并在客户端里验证「点击保存 → 状态更新 → 重载后仍保留」。

## 数据丢失 / 偏好不生效 {: #data }

| 现象 | 可能原因 | 处理 |
|---|---|---|
| 换账号 / 重新登录后偏好像「丢了」 | `host.kv` 按「插件 ID + 当前账号」隔离；guest 与登录账号是两个命名空间，切换账号读到的是对应账号的数据 | 这是设计行为；需要跨账号共享的数据不要放 KV；可在 UI 说明；不要把 guest 数据当登录账号数据 |
| 重启客户端后偏好没了 | 偏好只存在页面内存未落 KV；或 KV 写入失败未处理 | 用 `host.kv.set` 并等待成功；启动时 `kv.get` 读回、读不到回退默认值；检查宿主返回的错误（不要用侧栏禁用的浏览器存储） |
| 点「保存设置」一直显示未保存 / 偏好没写入 | 用 `<form>` 提交、`type="submit"` 或 `submit` 监听保存，被 CSP `form-action 'none'`（侧栏 iframe 还无 `allow-forms`）拦截；或脚本因调用 `localStorage` 抛 `SecurityError` 提前中断 | 改用 `<button type="button">` + `click` + `host.kv`，输入值由 JS 读取；见[保存/提交类交互](#form-submit) |
| 卸载重装后收藏/文件没了 | 卸载时勾选了「同时清除插件数据（清除后无法恢复）」 | 默认卸载保留数据；勾选清除会同时删 `host.kv` 与 `host.fs` |
| 点击「卸载」后数据还在 | 默认保留数据——这是预期 | 需要清空时，卸载时勾选同时清除；或插件 UI 调 `host.kv.clear()` / `host.fs.delete(...)`；或卸载后重装并勾选清除（若详情提供清除数据操作，宿主会先销毁该插件 surface 再清理） |
| 多个窗口/侧栏不同步 | 只改了本地状态没写 KV；或没订阅 `kv.onChange`；注意「自己写入不会收到自己的 onChange」 | 写入 `host.kv` 并订阅 `onChange`；本页写入后自行更新本地状态，其他实例通过 `onChange` 对齐 |
| 多开后互相覆盖偏好 | 多个实例同时写同一个 KV key，后写覆盖先写 | 明确单一来源或让写入基于最新读值；样例用「表单草稿 dirty 保护 + onChange 不覆盖未保存草稿」 |
| 文件读取/写入失败 | 路径非法（绝对路径、`..`、反斜杠）、越界、超过 64 MiB、目标为目录、编码不对 | 只用相对 POSIX 路径；单次 ≤ 64 MiB；二进制用 `base64`；UTF-8 读二进制会 `INVALID_UTF8`；看 `details.reason` |
| 保存的偏好偶尔丢失 | KV 损坏（`CORRUPT_KV`）或写入未处理错误 | `STORAGE_ERROR` 时提示用户；`host.kv.clear()` 可清除损坏文件后恢复；不要静默吞掉写入失败 |
| 清空后仍有残留 | 只清了 KV 没清 `host.fs`，或反之；或还有存活的旧浮层脚本在回写 | 清除数据要同时清 `host.kv` 与 `host.fs`；先关闭/销毁插件 surface 再清理（客户端清除数据流程会先销毁原生窗口/浮层再清数据） |
| 平台数据看起来「没了」 | 平台数据来自实时只读接口，不落在插件本地；未登录/权限不足/角色为空都会导致空列表 | 区分 401/403/429/5xx 与空数据；平台数据不要指望本地缓存永久保留 |

- 覆盖安装/更新保留 `host.kv`、`host.fs` 数据与启用状态；卸载默认保留；勾选「同时清除插件数据」才删除（且不可恢复）。
- 专属目录 `host.fs` 按插件隔离、**不区分平台账号**；同一系统用户切换平台账号会共用同一份插件专属目录。按账号隔离的内容优先 KV，或不要落盘。

## 主题、样式与字体 {: #theme }

- **宿主不会向插件页面注入 CSS 变量或主题 class**；插件页面是独立来源，读不到宿主 DOM。需要深/浅色适配就自己实现：监听 `prefers-color-scheme`，或提供 auto/light/dark 偏好并写到 `<html data-theme>`，同步 `color-scheme`。可参考四个样例的 `styles.css`（自包含 token，不依赖宿主变量）。
- **字体**：`font-src 'self' data:`——可用系统字体栈，或把 `woff2` 等放进 `ui/` 本地引用；**不要**引 Google Fonts/远程 CDN 字体（会被 CSP 拦截）。
- **图标/图片**：包内 SVG/PNG/WebP 或 `data:`/`blob:`；远程 `https://` 图片被 `img-src` 拦截。图标用 `<img src="./icon.svg">` 或内联本地 SVG；不要依赖远程图标字体。
- **样式**：本地 `styles.css`；`style-src 'self' 'unsafe-inline'` 允许 `<style>` 与 `style` 属性，但远程样式表、`@import` 远程 CSS 会被拦截。不要用 `expression()` 等旧 IE 写法。
- **响应式**：侧栏窄（约 300–400 px）、窗口宽、overlay 小而固定；用容器宽度/媒体查询适配（样例有 380px 侧栏与 560/900/1000 断点）；overlay 视口以样例 320×180 为参考，避免内容溢出。
- **Overlay 不透明度/紧凑**：`overlay` 页面透明背景由自身 CSS 控制（样例用 `opacityPercent` 整数 60–100 转 CSS 变量，manifest 禁浮点）；`click-through` 模式下按钮不可点，不要依赖 hover/click 才能看到关键信息。
- **动效**：尊重 `prefers-reduced-motion`（样例有对应处理），避免持续闪烁/高频动画。
- 如果样式在浏览器静态预览正常、客户端异常：优先查远程资源是否被 CSP 拦截、路径是否相对 `ui/`、是否依赖了宿主不存在的 CSS 变量或外部字体。

## 如何报告问题 {: #report }

报告前先做最小复现：换一个干净客户端账号/重启客户端/重新安装当前离线包是否能复现；记录你看到的确切提示与错误码。

请附上（**不要**附敏感信息）：

1. **客户端版本**（客户端「关于」或设置中显示的版本）与操作系统。
2. **插件信息**：名称、插件 ID、版本、来源（官方市场 / 本地 ZIP / 远端 URL / 本地链接安装）、安装/更新时间。
3. **复现步骤**：从打开哪个驻留区、点了什么、期望什么、实际什么；是否稳定复现。
4. **可读的错误信息**（如果能看到）：自检脚本输出、宿主桥的 `code` / `details.reason`、平台上游的 `status`（401/403/429/5xx）。
5. **脱敏日志/截图**：只保留诊断必需内容；截图请打码账号、频道成员、角色名等个人信息。

**不要**在 Issue/群聊中粘贴：token、Cookie、`Authorization`、账号密码、完整 `host.fs` 文件内容、未脱敏的平台响应、含个人信息或未公开数据的日志。安全漏洞请不要在公开 Issue 披露细节，直接联系 YBBubble 官方团队；文档/样例的勘误可在文档仓库提交 Issue/PR。

| 问题类型 | 渠道 |
|---|---|
| 插件运行、安装、市场、账号权限问题 | 联系 YBBubble 官方团队（附上述信息） |
| **安全漏洞** | 私下联系 YBBubble 官方团队，说明影响范围与复现条件；不在公开渠道披露利用细节 |
| 文档/样例错误、示例建议 | 文档仓库 Issue / Pull Request（不含敏感信息） |

## 延伸阅读

- [权限、安全与沙箱](permissions-and-security.md)：权限模型、CSP、存储与隐私规则。
- [Host Bridge API](../reference/host-bridge.md)：每个 `code`、参数与返回的权威参考。
- [平台只读 API](../reference/platform-api.md)：9 条端点、限流/超时/上限、上游状态与错误分层。
- [发布与上下架](publishing.md)：本地/官方市场、官方团队上传管理、整插件上下架、版本与来源认证规则。
- [官方样例导览](samples.md)：在样例中对照错误处理与降级方式。
- [常见问题 FAQ](faq.md)：快速问答。
