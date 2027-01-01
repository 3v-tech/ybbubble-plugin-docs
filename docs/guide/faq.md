# 常见问题 FAQ

> 面向插件作者的快速问答：发布与上架、开发能力与网络、数据与存储、版本兼容与反馈。每条只给结论，细节请点进对应页面。
>
> **适用版本**：插件 API 1.0 · 2027-01-02 核对（平台 OpenAPI 1.49.0）

## 发布与市场

### 我能自己上传插件到官方插件市场吗？

**不能。** 官方市场只由 YBBubble 官方团队（管理员）在内部管理后台上传与管理；没有个人上传/提交入口，也没有开发者中心。外部作者可以把 ZIP 在客户端「安装本地插件」里加载，也可切到「远端 URL」填写 HTTPS 下载地址（未签名、未认证、强风险确认，适合自用或向信任的用户分发）；想进入官方市场，只能联系官方团队，由官方评估并上传。详见[发布与上下架](publishing.md)。

### 如何申请上架？需要准备什么？

联系 YBBubble 官方团队，提交：符合规范的 ZIP、SemVer 版本号、更新说明（changelog）、可选的仓库地址（repoUrl），以及权限/隐私说明与使用说明。官方团队评估后在内部管理后台上传；发布者显示名由官方团队设置（默认「官方」）；上传并校验通过后由平台统一托管与签名、自动上架。没有作者可自助查看的审核队列或认证申请；评估与否由官方决定。完整交付物见[作者交付物](publishing.md#deliverables)。

### 开发者中心在哪？还能自己提交、自签上架吗？

**不提供。** 当前没有开发者中心/开发者平台，没有个人上传或提交审核，也不能自签上架；没有站内通知或认证申请。旧的自签、`signature.json`、认证申请与旧的市场认证状态等机制已不适用；官方市场由平台统一托管与签名，ZIP 内不得包含 `signature.json`。历史口径见[文档变更记录](../changelog.md)。

### 为什么我的插件在市场上看不到，或更新没生效？

常见原因：官方团队**整插件下架**（全部版本隐藏，已安装副本不受影响）、插件被**整插件删除**（不可恢复）、上传从未成功/被拒，或**已下架插件上传的新版本保持下架**（不会自动恢复，需官方团队重新上架）。上传了更高版本后，市场最新版本才随之变化。作者不能自行查看或修改上架状态；请联系官方团队确认。排障见[插件被下架 / 市场不可见](troubleshooting.md#market-invisible)。

### 本地安装和官方市场有什么区别？本地包安全吗？

- **本地安装**：ZIP 未经平台签名，客户端来源徽标显示「未认证」，必须勾选风险确认，**风险由用户自行承担**；没有官方审核或背书，也不会自动更新。安装弹窗支持本地 ZIP 与远端 URL（`https://`；本机联调可用回环 `http://`），两者同等对待、都不会进入官方市场。
- **官方市场**：YBBubble 官方团队上传、平台统一托管与签名，客户端显示「已认证」，安装前做普通确认。
- 本地包不是「不安全」的同义词，但安全性完全取决于作者与来源：请只安装你信任的来源，并核对作者公布的 SHA-256。详见[两条路径对比](publishing.md#paths)。

### 安装弹窗里的「远端 URL」和本地链接是什么？能静默安装吗？

- **远端 URL**：安装弹窗顶部可在「本地 ZIP」与「远端 URL」间切换；远端 URL 只接受 `https://` 地址（本机联调额外允许 `http://127.0.0.1` / `http://localhost` / `http://[::1]`），拒绝账号密码、`#` 片段、控制字符/空白；最多跟随 5 次重定向、总超时 60 秒、下载上限 64 MiB（压缩 ZIP 原始字节）。客户端先下载到内存校验/预览（不写盘），必须勾选未认证风险确认才会安装；下载的包按未签名本地包处理（`source=local`），来源徽标「未认证」，不进入官方市场；同 `id` 已安装会覆盖当前版本并保留数据。详见[从远端 URL 导入](local-development.md#remote-url)。
- **本地链接**：打开 `http://127.0.0.1:60731/plugins/install?url=<URL 编码后的插件地址>` 只是在**本机**发起安装请求，**不能静默安装**。客户端启动后即常驻监听 60731（无需先启用插件功能）；插件功能未启用时返回 503 提示页、不唤起窗口；启用时会唤起主窗口、切到「插件 → 已安装」并弹出「收到插件安装请求」确认框；点「取消」不下载不安装，点「继续安装」才进入远端预览，之后仍需勾选未认证风险确认。详见[用本地链接唤起安装确认](local-development.md#install-link)。
- 两者都只适用于你信任的来源；不要把敏感 token 放进安装链接——完整 URL 会显示在客户端弹窗中，临时签名 token 可能因此被他人看到或进入浏览器历史/日志。

### 版本号怎么选？能删除或下架某个版本吗？

用 **SemVer 2.0.0**（如 `1.0.0`、`1.2.0`、`1.3.0-beta.1`）；每次新上传递增，且高于当前已发布的最新版本——市场「最新版本」取**已上架版本中 SemVer 最高者**，不是最后上传者。官方市场同一 `plugin_id` + `version` 不能覆盖（必须递增版本）；本地安装可以重装同版本用于开发迭代。**不能单独删除或上下架某个版本**；上架/下架/删除都以整个插件为单位（官方团队操作）。坏版本通常通过发布更高的修复版本止损，严重时联系官方团队整插件下架/删除。详见[版本规则](publishing.md#versions)与[上架、下架与删除](publishing.md#listing)。

### 发布者显示名能自己设置吗？为什么默认是「官方」？

不能。官方市场的发布者显示名由官方团队在内部管理后台设置，**默认「官方」**，可改成其他纯文本名称（≤ 64 字符、无控制字符）。`manifest.json` 里的 `author` / `publisher` 只是包内自述：本地安装预览展示 `author`（缺失回退 `publisher.id`），市场展示的是官方团队设置的显示名。不要用这两个字段冒充官方或他人。见[发布者显示名与作者署名](publishing.md#publisher-name)。

### 发布后想修改内容、下架或删除，怎么办？

作者没有自助后台；变更、下架、重新上架、删除都由 YBBubble 官方团队在内部管理后台操作。**下架**是整插件临时隐藏、可恢复；**删除**是整插件硬删除、**不可恢复**。修改已发布内容需要提升版本号后由官方团队上传新版本；同版本不可覆盖。详见[变更、下架与删除请求](publishing.md#change-requests)。

## 开发与能力

### 需要写原生代码吗？可以用 WASM 吗？

不需要，也不能。当前插件是**纯 UI**：静态 HTML / CSS / JavaScript 运行在沙箱 WebView / iframe 中；`logic` 仅预留，当前不加载、不执行；ZIP 里不允许 `native/`、`server/` 或可执行文件。所有系统能力与平台数据都经 `window.ybbubbleHost`。见[权限、安全与沙箱](permissions-and-security.md)与[插件包结构](package-format.md)。

### 插件功能默认开启吗？在哪里开关？

默认**开启**，所有普通用户都可使用插件市场安装官方认证包，也可安装本地未签名包（本地 ZIP / 远端 URL / 本机回环链接 `http://127.0.0.1:60731/plugins/install?url=...`，都会弹确认、未签名标「未认证」并需勾选风险确认，不会静默安装）。用户可在客户端全局「**设置 → 启用插件功能**」开关插件功能（重启保持）；运维也可显式设置进程环境变量 `YBBUBBLE_PLUGINS_ENABLED`（`1/true/on/yes` 为开，`0/false/off/no` 为关）强制覆盖持久化开关。关闭插件功能会释放全部插件 window/overlay、注销桥与热键/音频/订阅；未签名本地包安装后按声明授予 `platformScopes`，但平台 API 仍按用户自身权限校验（无权限返回 403），请只安装可信来源插件。

### 插件能访问网络吗？能直接读/写平台数据吗？

只能按规则访问：**页面直连**仅限 `origins` 中声明的精确 HTTPS 来源（且受 CORS 限制），CSP 的 `connect-src` 也只放行这些来源；**平台数据**只能走 `host.platform.request`，由宿主以当前登录用户身份代发只读请求。平台不提供写接口（`POST /characters/enrich` 也是语义只读的补全）。不能直连平台 API、不能发任意请求、不能加载远程脚本/样式/字体。详见[外部直连](permissions-and-security.md#origins)与[平台只读 API](../reference/platform-api.md)。

### 外链需要声明 origins 吗？

不需要。`host.openExternal(url)` 由能力 `external.open` 控制，只接受 `https://` 地址（≤ 2048 字符），交给系统默认浏览器打开；它不受 `origins` 限制，也不需要在 `origins` 里写目标网站。`origins` 只影响插件页面自己的 `fetch`/XHR 等直连。外链应由用户主动触发，不要自动打开。见[系统能力](permissions-and-security.md#capabilities)。

### 能用 Vue / React 等框架、npm 或 CDN 吗？

可以**在构建阶段**用框架、npm 包和构建工具，但最终必须输出静态 `ui/**`：运行时脚本、样式、字体、图片都随包提供，不能从 CDN/远程加载，不能有内联 `<script>`、内联事件、`eval` / `new Function`；插件里没有 Node 运行时，也没有构建服务器。字体可用系统字体或打包进 `ui/`；远程图片/字体/样式会被 CSP 拦截。只要构建产物符合静态规则即可，要求见[沙箱与 CSP](permissions-and-security.md#sandbox-csp)；完整步骤、Vite 配置、TypeScript 最小类型与常见坑见 [React/Vite 开发指南](react-vite.md)，可直接从官方样例 `sample-react-sidebar` 起步。

### 能发通知、注册热键、读账号数据吗？

可以，但要先声明并由用户安装确认：

- **通知**：声明 `notify.send` 能力，调用 `host.notify.send`；受通知总开关、勿扰、单插件开关约束，可能返回 `{skipped:true, reason}`（这是正常结果）。
- **热键**：声明 `hotkeys` + `hotkey.global` 能力，并在运行时 `host.hotkey.register`（只写 manifest 不会自动注册）；用户可在「全局设置 → 插件热键」改绑/禁用。热键在至少一个 surface 存活时有效，关闭最后一个 surface（或登出/切号）后释放；与语音 PTT 键冲突会返回 `HOTKEY_CONFLICT`（`details.reason: "PTT_CONFLICT"`）。
- **账号数据**：声明 3 个只读 scope 中实际需要的项，通过 `host.platform.request` 读取；宿主和平台都会按当前用户真实权限鉴权，可能返回 403。
详见[权限模型](permissions-and-security.md#permission-model)与 [Host Bridge API](../reference/host-bridge.md)。

### 置顶浮层可以透明吗？会抢焦点吗？

可以透明，但要显式声明。`overlay` 默认是不透明窗口；在 `surfaces.overlay[]` 加 `"transparent": true`（需支持该字段的客户端），并把页面 `html, body` 背景设为透明，就能透出桌面/游戏画面；卡片圆角、背景与可读性由页面自己绘制。旧客户端会忽略该字段，仍渲染为不透明窗口。

`overlay` 始终置顶、不占任务栏/Alt-Tab、打开/聚焦时**不抢键盘焦点**。`interaction.default` 决定交互：`click-through`（默认，鼠标穿透、不可聚焦）或 `interactive`（可点击，但只有用户点击后才获得焦点）。声明 `userSwitchable: true` 时，用户可在「插件 → 已安装 → 该插件 → **窗口与浮层**」控制区随时切换「鼠标穿透 / 可交互」，也可在该控制区打开/隐藏/销毁浮层、切换置顶与重置位置；只声明 `overlay` 没有 `sidebar` 的旧插件也能从这里手动打开。透明不改变这两套语义；`transparent` 只支持 `overlay`，且不保证覆盖独占全屏/系统安全桌面。详见[界面与驻留区 § 置顶浮层](surfaces-and-ui.md#overlay)。

### 平台只读接口有哪些？能写数据吗？

共 9 条允许的只读目标、3 个 scope：`platform.me.read`（`/me`、`/me/permissions`）、`platform.characters.read`（`/characters/reports/me`、`/characters/reports`、`POST /characters/enrich`）、`platform.esi.read`（`/esi/characters/{id}`、`/esi/corporations/{id}`、`/esi/alliances/{id}`、`/esi/universe/names`）。不能写平台数据；`/characters/reports` 需管理权限、仅橙/黄马可读，其他账号 403；`POST /characters/enrich` 只做只读补全。完整参数、响应与限额见[平台只读 API](../reference/platform-api.md)。

### 数据存哪？能读写任意本地文件吗？

不能读写任意本地文件。插件有两条宿主提供的持久化通道：

- **`host.kv`**：键值 JSON 存储，按「插件 + 当前平台账号」隔离（未登录为 guest）；适合偏好、收藏、轻量状态。
- **`host.fs`**：插件专属数据目录内的文件读写，仅相对 POSIX 路径、单次 ≤ 64 MiB、默认原子写、拒绝符号链接逃逸；适合文件类数据。

侧栏 iframe 运行在 `sandbox="allow-scripts"` 的 **opaque origin** 下，浏览器 `localStorage` / `sessionStorage` / `IndexedDB` **在侧栏内不可用**（访问会抛 `SecurityError`）；请把持久化数据放进宿主 `host.kv.*`。详见[存储与数据生命周期](permissions-and-security.md#storage)。

### 可以用 localStorage 存偏好或账号数据吗？

**不能。** 侧栏是 `sandbox="allow-scripts"`（不含 `allow-same-origin`）的 opaque origin 沙箱，`localStorage` / `sessionStorage` / IndexedDB 都被浏览器禁用，读写会抛 `SecurityError`；不同插件 iframe 的 DOM 与存储也互相隔离，无法互读。原生 `window`/`overlay` 也是插件隔离上下文，为保持跨驻留区行为一致同样不要用浏览器存储。持久化一律使用宿主 `host.kv.get/set/delete/list/clear/onChange`（按「插件 + 当前账号」隔离，切换账号后命名空间随之切换）。官方样例完全不用 localStorage。见[存储与数据生命周期](permissions-and-security.md#storage)。

### 卸载或停用后数据还在吗？怎么清空？

- **停用**：释放热键、音频、驻留区等运行资源，调用被拒绝；数据保留。
- **卸载**：默认**保留**插件数据（KV 与专属目录），重新安装同一插件后可恢复；卸载确认框可勾选「同时清除插件数据（清除后无法恢复）」，才会清空。
- 清空可在卸载时勾选「同时清除插件数据」，或在插件自己的 UI 里调用 `host.kv.clear()` / `host.fs.delete(...)`；若当前客户端详情提供「清除本地数据」操作，宿主会先真销毁该插件的原生 window/overlay 并关闭侧栏再清理数据，防止后台脚本写回。
- 覆盖安装/更新默认保留数据。见[安装授权、停用与卸载](permissions-and-security.md#install-auth)。

### 为什么客户端不显示最近活动、版本固定/回滚？怎么检查更新和管理浮层？

「最近活动」面板、版本固定/回滚、存储占用/开发者元数据等仍不在普通用户界面，也不是插件 API。但常用的浮层恢复与更新入口已经提供：

- **窗口与浮层**：在「插件 → 已安装 → 该插件」详情的 **「窗口与浮层」** 控制区（不是旧的顶层管理标签页，也不要找独立的 `SurfaceManagerPanel` 页面），可打开/显示聚焦、隐藏、销毁 window/overlay，切换 Overlay 鼠标穿透 ↔ 可交互、置顶与重置位置。
- **检查更新**：「已安装」页已恢复 **「检查更新」** 按钮；客户端登录成功后也会自动检查更新，并订阅更新事件自动刷新报告与列表。

通知与热键设置位于插件页「全局设置」；全局插件总开关位于全局「设置 → 启用插件功能」。见[文档变更记录](../changelog.md)与[数据问题](troubleshooting.md#data)。

### 支持哪些客户端版本？旧 v1 插件还能用吗？

当前插件 API 为 **1.0**（`apiVersion: "1.0"`、`schemaVersion: "1.0"`）；其他 `apiVersion` 会被拒绝。可在 manifest 用 `minClientVersion`（可选，SemVer）声明最低客户端版本：**安装与更新时会做 SemVer 强制比较，低于 `minClientVersion` 的客户端将拒绝安装/更新**（预览与错误提示会显示所需版本），请声明准确版本并让用户升级客户端。旧 v1 插件体系已退役，不兼容；请按当前文档与样例重新开发。见[manifest.json 参考](manifest.md)与[文档变更记录](../changelog.md)。

### 改完代码或权限后怎么生效？为什么重新打开还是旧的？

- **本地开发**：重新运行 `python tools/build_zip.py`，再在客户端「安装本地插件」选择新 ZIP（或切到「远端 URL」填写新包地址）覆盖安装；保留现有数据，按新 manifest 重新确认权限。只改源文件、不重新构建/安装，客户端运行的是旧包。
- **官方市场**：必须由官方团队上传新的版本（更高 SemVer）；同版本不可覆盖；客户端只安装/更新到市场最新版本。
- 如果改的是 `manifest` 的驻留区/热键/权限声明，确认新版本已实际安装并启用；旧页面可能仍在使用旧 manifest，重新打开驻留区或重启客户端后再试。见[本地开发与安装](local-development.md)与[发布与上下架](publishing.md)。

## 兼容、排障与反馈

### 为什么在浏览器里能看，在客户端里却空白？

浏览器静态预览没有 `window.ybbubbleHost`，样例只会显示「未检测到插件宿主」；它不能验证真实能力/平台调用。客户端空白通常是：entry 路径错误、资源路径异常、内联脚本/远程资源被 CSP 拦截、JS 运行时异常（含在侧栏调用 `localStorage` 抛 `SecurityError`）、插件或插件总开关未启用、或 overlay 处于点击穿透导致无法点击（可到详情「窗口与浮层」切换可交互模式，前提 `userSwitchable: true`）。按[运行异常](troubleshooting.md#runtime)与[宿主未注入](troubleshooting.md#host-missing)逐步排查。

### 遇到 bug 或安全漏洞怎么报告？

- **运行/安装/市场问题**：附客户端版本、插件名称/ID/版本、来源、复现步骤、可读的错误码/提示（如宿主桥的 `code`、平台上游的 `status`）与**脱敏**日志/截图；不要粘贴 token、Cookie、`Authorization`、密码、完整平台数据或未脱敏日志。详见[如何报告问题](troubleshooting.md#report)。
- **安全漏洞**：不要在公开 Issue 披露细节，直接私下联系 YBBubble 官方团队，说明影响范围与复现条件。
- **文档/样例勘误**：可在文档仓库提 Issue / PR（同样不要包含敏感信息）。

### 文档和样例在哪？样例能直接抄吗？

文档就是本仓库；5 个官方样例位于公开的 [`3v-tech/ybbubble-plugin-sample`](https://github.com/3v-tech/ybbubble-plugin-sample) 仓库根目录：`sample-capabilities`、`sample-sidebar-api`、`sample-overlay-voice`、`sample-data-panel`、`sample-react-sidebar`。样例是**官方维护的参考实现，不是 SDK 依赖**，可以直接复制、裁剪、改造；但请改掉 `official.*` ID 与官方署名，删掉不用的权限/代码，不要把 `tools/`、README、演示文案或 mock 数据带进你的插件或发布材料。阅读路线与逐样例说明见[官方样例导览](samples.md)；用 React/Vite 开发见[React/Vite 开发指南](react-vite.md)。

## 延伸阅读

- [发布与上下架](publishing.md)：两条路径、官方市场上架、整插件上下架、版本与来源认证规则。
- [权限、安全与沙箱](permissions-and-security.md)：权限模型、用户可见标签、CSP、存储与隐私。
- [错误码与排障](troubleshooting.md)：安装自检、宿主桥与平台错误、通知/热键/平台权限/数据问题定位。
- [官方样例导览](samples.md) 与 [文档变更记录](../changelog.md)。
