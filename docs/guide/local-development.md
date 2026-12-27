# 本地开发与安装

> 在真实客户端里迭代插件：改 `ui/` → 打包 → 「安装本地插件」/覆盖 → 调试 → 再打包。也说明本地安装的强风险确认、覆盖语义与安全边界。
>
> **适用版本**：插件 API 1.0（`apiVersion: "1.0"`）· **最后核对**：2026-12-27

本页假设你已经有一个能打包的插件项目（没有的话先做 [5 分钟写出第一个插件](getting-started.md)）。包结构规则见 [插件包结构](package-format.md)，字段见 [manifest.json 参考](manifest.md)，自测方法见 [构建、校验与测试](testing.md)。

## 本地开发循环

```text
编辑 ui/**（以及 manifest.json）
        │
        ▼
运行打包脚本（只收 manifest.json + ui/**）──▶ dist/my-plugin.zip
        │
        ▼
客户端「插件页 → 已安装 → 安装本地插件」
        │  ① 预览（先校验、不写盘）
        │  ② 勾选「未认证」风险确认
        │  ③ 安装 / 覆盖
        ▼
在 rail 点开插件 → 调试（DevTools / console / host.log）→ 修改 → 回到第一步
```

几个关键事实：

- **没有热更新**：本地插件不会自动重新加载。覆盖安装后旧的插件界面会被释放，需要重新点开 rail 图标 / 重新打开窗口或浮层来加载新版本。
- **没有开发服务器直连**：插件页面由宿主从已安装的包内 `ui/**` 提供，不是从 `localhost` 加载。浏览器静态预览只用于看样式与无宿主降级，见下文。
- **没有开发者自助上架**：本地安装只在当前客户端生效。官方市场只由 YBBubble 官方团队（管理员）在内部管理后台上传与管理；没有开发者中心、个人上传、自签上架。详见 [发布与上下架](publishing.md)。

## 准备环境

| 工具 | 用途 | 是否必需 |
|---|---|---|
| YBBubble 桌面客户端（已启用插件功能） | 真实安装、运行、调试插件 | 必需 |
| Python 3 | 打包（`tools/build_zip.py`）与自检（`tools/check_plugin.py`） | 必需（或用任何能生成正确 ZIP 根结构的工具） |
| 文本编辑器 | 编写 `manifest.json`、HTML/CSS/JS | 必需 |
| 现代浏览器（Chrome/Edge 等） | 静态预览无宿主降级；无头浏览器 UI 测试 | 可选 |
| Node.js（建议 ≥ 22） | 用内置 `node:test` 跑纯逻辑单测；无头浏览器脚本需要 `WebSocket`/`fetch` | 可选 |

不需要安装任何 npm 包即可完成本文的全部步骤：打包与自检只用 Python 标准库，单测只用 Node 内置模块。

### 建议的项目布局

```text
my-plugin/
├── manifest.json          # 进入 ZIP
├── ui/                    # 进入 ZIP（所有界面资源）
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── core.js            # 纯逻辑（可选；方便 Node 单测）
│   └── icon.svg           # 可选：自定义图标
├── tools/                 # 不进 ZIP
│   ├── build_zip.py
│   └── check_plugin.py
├── tests/                 # 不进 ZIP（单测 / 无头 UI / mock 宿主）
│   ├── core.test.mjs
│   └── support/
│       ├── mock-host.mjs
│       └── browser-mock-host.js
└── dist/                  # 不进 ZIP（打包输出）
```

只有根 `manifest.json` 与 `ui/**` 进入 ZIP。`tools/`、`tests/`、`dist/`、README 留在项目里即可——不要把它们压进包。

### 从官方样例起步

官方样例位于公开仓库 [`3v-tech/ybbubble-plugin-sample`](https://github.com/3v-tech/ybbubble-plugin-sample)，仓库根目录即 4 个样例目录，都是可运行、可读源码的完整插件，建议直接对照：

| 样例 | 形态 | 值得参考的模式 |
|---|---|---|
| `sample-sidebar-api` | 仅右侧栏 | 平台只读调用与错误归一化、KV 偏好、通知、主题/紧凑、自动刷新与请求预算 |
| `sample-overlay-voice` | 仅置顶浮层 | 语音本地事件、KV 多实例同步、全局热键切换、可选通知、点击穿透下的输入降级 |
| `sample-data-panel` | 侧栏 + 独立窗口 | 同一份页面服务多个驻留区、ESI 档案补全、收藏/偏好、窗口多开与跨驻留区同步 |
| `sample-capabilities` | 侧栏 + 窗口 | 5 项系统能力：通知、全局热键、外链、文件选择读取、本地音频 |

每个样例自带 `README.md`、`tools/build_zip.py`、`tools/check_static.py`（`sample-capabilities` 另带 `tools/gen_audio.py`），用于构建与静态自检；它们不附带自动化测试。它们展示的是一种可靠做法，**不是发布所必需**：你可以只借用 `build_zip.py` 与自检脚本，也可以按自己的项目组织测试。样例导览见 [官方样例导览](samples.md)。

!!! note "样例 README 与文档不一致时"
    样例 README 按公开口径维护；如个别处与当前客户端行为不一致，**以当前客户端实际行为与本文档为准**：入口是「安装本地插件」，没有「签名上传」，当前主界面也没有窗口/浮层管理面板。权威说明以本文档与 [Host Bridge API](../reference/host-bridge.md) 为准。

## 本地安装：完整流程与强风险确认

本地安装是当前开发者把插件装进自己客户端的唯一入口。位于「插件页 → 已安装」：工具栏右侧的「安装本地插件」，或空态里的同名按钮。

### 步骤

1. 点击「安装本地插件」；选择步骤提示「本地插件为未认证来源」，在文件选择框中选择一个 `.zip`。
2. 点击「下一步」。此步只做校验与预览，**不写盘、不安装**；失败时显示普通用户错误文案（不展示细分错误码）。
3. 进入「确认安装未认证插件」页面，看到：
    - 风险提示：「该插件为**未认证**来源，无法确认来源与安全性，请仅安装你信任的来源。继续安装风险自负。」
    - 预览：`name`、`version`、发布者（优先 `author`，否则 `publisher.id`，否则「未声明」）、`description`（如有），以及**实际声明的权限**（`capabilities` → 「功能」、`platformScopes` → 「账号数据」、`origins` → 「网站访问」；只显示非空项）。
    - 如果已安装同 `id` 插件，还会提示当前版本，并说明将继续覆盖、保留现有数据。
4. 勾选「我已知晓：该插件为未认证来源，安装或覆盖现有版本的风险由我自行承担。」未勾选时「我已知晓风险，继续安装」按钮不可用。
5. 点击「我已知晓风险，继续安装」。成功后对话框关闭、已安装列表刷新，插件默认处于启用状态（若覆盖已有插件，保留原来的启用/禁用状态）。

!!! warning "强风险确认不可绕过"
    - 本地包**一律**按未签名处理，界面来源徽标是「未认证」；不会读取或接受任何包内签名文件，也没有「签名」上传入口；ZIP 内出现 `signature.json` 会被顶层规则拒绝。
    - 未确认时不会写任何文件、不改变任何已安装状态，客户端提示「该插件为未认证来源，请确认风险后再安装。」；每次打开对话框都必须重新勾选。
    - 不要试图通过脚本、改包、伪造确认参数或修改客户端来跳过确认；也不要建议用户这么做。只安装你信任的来源。

### 覆盖安装的语义

再次安装**相同 `id`** 的 ZIP 时：

| 项目 | 行为 |
|---|---|
| 包与版本 | 直接覆盖当前版本，只保留当前版本；**不留回滚** |
| 同版本重装 | 允许；替换包文件，视为「重装」 |
| 升级版本 | 允许（`version` 变大或只是变化）；同样只保留当前版本 |
| 用户数据 | 保留；覆盖前已有的偏好、收藏等仍在 |
| 启用状态 | 保留（禁用状态不会被覆盖安装自动改成启用） |
| 来源标识 | 始终是未签名本地包 → 来源徽标「未认证」 |
| 正在运行的界面 | 覆盖后旧版本的 surface 被注销/释放；重新点开 rail 图标或重新打开窗口/浮层加载新版本 |

因此开发时可以一直用同一个 `id` 与任意 `version`（甚至保持 `1.0.0`）反复覆盖安装，数据不会丢；**只有 `id` 变了才会被当作另一个插件**（旧插件的数据不会迁移）。

### 停用、卸载与数据

- **停用**：已安装列表卡片上的开关。停用会关闭该插件的界面、释放热键/音频、停止事件与 KV 订阅；插件包与数据保留。重新启用后需重新打开界面，插件页面重新加载时会重新注册热键、重新订阅。
- **卸载**：点「卸载」→ 确认框默认**保留插件数据**，说明为「卸载后将移除插件程序；默认保留插件数据，重新安装后可恢复」。只有勾选「同时清除插件数据（清除后无法恢复）」才会一并删除 KV 与文件数据。
- 卸载后重新安装同一个 `id`：若之前保留数据，偏好会恢复；若勾选过清除，则回到默认值。
- 本地来源的插件不参与市场自动更新/目录检查；要更新就再次「安装本地插件」覆盖。

### 官方市场的边界

- 官方市场只由 YBBubble 官方团队（管理员）在内部管理后台上传与管理。**没有开发者中心、个人上传、自签上架**；你无法从客户端把本地插件「提交」到市场。
- 官方团队上传的包由平台统一托管与签名，客户端界面显示「已认证」；普通市场安装没有风险勾选确认。
- 上架/下架是**整插件级**：下架后全部版本从市场隐藏；重新上架后全部版本恢复；新插件/已上架插件的新版本自动上架；已下架插件上传新版本保持下架。
- 想了解如何联系官方团队上架、发布前需要准备什么，见 [发布与上下架](publishing.md)。

## 调试

### DevTools 与 console

- 如果当前客户端版本提供 DevTools 或调试入口（以实际客户端为准），可用它查看未捕获异常、CSP violation（如内联脚本、远程资源、未授权的 `fetch`）、资源 404、`console.*` 输出。
- **正式发布版通常不开放 DevTools 与控制台**。普通用户环境不要依赖控制台输出；面向用户的错误要渲染在页面里。
- 侧栏是宿主界面内的同层沙箱 iframe：调试工具可用时，在 Elements 面板里找到该 iframe、在 Console 上下文里切到它，或直接看顶层 console 的报错/网络请求；`window`/`overlay` 是独立渲染容器，各自查看。
- 发布前把 Console 过一遍，确保没有报错；无法开启调试工具时，用浏览器静态预览 + 自建 mock 排查静态问题，真实宿主行为以客户端为准。

### `host.log`

`host.log(level, message, fields?)` 是宿主提供的轻量日志入口：

- `level` 只能是 `"debug"`、`"info"`、`"warn"`、`"error"`；`message` 必填，超过 512 字符会被截断；`fields` 必须是对象，且**内容不会输出**（只记录「有一个对象」）。
- 日志进入客户端本地运行日志（用于排障），不上传到平台、不出现在用户界面、当前没有查询 API、不保证持久保留。
- 用法建议：只记阶段名、计数、状态码、错误码；例如 `host.log("warn", "refresh failed", { code: "RATE_LIMITED" })`。**不要记** token、Cookie、账号凭据、文件内容、base64、角色名、用户 ID 等敏感/个人数据。
- 日志失败不应影响业务流程（用 `try/catch` 包住，或忽略返回的 Promise 拒绝）。

### 错误处理：按 `code` / `details.reason` 分支

桥调用失败时 reject 一个普通对象（不是 `Error` 实例）：`{ code, message, details?, retryAfter? }`。`message` 只用于展示，不要用它做逻辑判断。常见分支：

| 场景 | 表现 / 处理 |
|---|---|
| 能力未声明 | `CAPABILITY_NOT_DECLARED`，`details.capability` 指出缺哪项 → 检查 manifest 的 `capabilities` |
| 事件未声明 | `CAPABILITY_NOT_DECLARED`，`details.reason: "EVENT_NOT_DECLARED"` → 检查 `events` |
| 平台范围未声明/未授权 | `SCOPE_NOT_GRANTED`，`details.scope` → 针对该范围提示，其它面板照常工作 |
| 未登录 / 登录过期 | `TOKEN_EXPIRED`（`details.reason: "NOT_AUTHENTICATED"`）→ 提示重新登录并暂停自动刷新，提供手动重试 |
| 平台调用限流 | `RATE_LIMITED`，带 `retryAfter` 秒 → 倒计时并延后自动刷新，不要立即重试 |
| 上游 HTTP 错误 | `platform.request` **不 reject**，而是 resolve `{ status, data }`：按 401/403/429/5xx 分支展示 |
| 旧宿主无此方法 | `NOT_IMPLEMENTED` 或 `typeof` 检测缺失 → 禁用对应功能并提示升级，不崩溃 |
| 通知被跳过 | `notify.send` resolve `{ skipped: true, reason }` → 属正常，不重试、不回滚保存 |

完整的错误码表、参数限制与降级建议见 [Host Bridge API](../reference/host-bridge.md)；平台只读端点的请求/响应见 [平台只读 API](../reference/platform-api.md)。

### 浏览器静态预览（不装客户端）

在插件项目里：

```powershell
python -m http.server 8765 --directory ui
```

浏览器打开 `http://127.0.0.1:8765/index.html`。这时 `window.ybbubbleHost` 不存在，页面应显示「未检测到插件宿主」的诚实降级态：不报错、不加载远程资源、不显示伪造数据。它适合检查：

- 纯静态布局、主题（可用 DevTools 切换 `prefers-color-scheme: light/dark`）、窄宽度下的换行；
- 无宿主降级文案、按钮禁用状态；
- 有没有意外的外部请求（Network 面板应为空，只有本地资源）。

CSP `meta` 在静态预览时也会生效：内联脚本、远程资源同样会被拦，能提前发现问题。但浏览器预览**覆盖不到** `window.ybbubbleHost` 的能力——要在本地或真实客户端里用 mock 宿主/真实宿主验证，见 [构建、校验与测试](testing.md)。

### 改代码后看不到变化？

按顺序检查：

1. 重新运行了打包脚本吗？ZIP 的修改时间与大小是否变了？
2. 客户端里重新「安装本地插件」并勾选确认了吗？覆盖安装后重新点开插件了吗？
3. 是否改了 `manifest.id`？改了就是另一个插件，不会覆盖旧插件；旧插件界面当然不会变。
4. 改动的是 `ui/` 里的文件，还是项目根目录的 README/测试？只有 `ui/**` 会进包。
5. 是否浏览器/DevTools 缓存了？宿主对插件资产使用 `no-store`，一般不会缓存；确认你打开的是新版本（页面里可以用 `getContext().version` 显示当前版本号）。

## CSP、资源与界面约定

这些规则在开发时最容易被踩到；完整说明见 [权限、安全与沙箱](permissions-and-security.md) 与 [界面与驻留区](surfaces-and-ui.md)。

- **冻结 CSP**：宿主对每个插件页面下发同一套策略（`connect-src` 由 `origins` 决定）：

  ```text
  default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline';
  img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' data: blob:;
  connect-src 'none'（或你声明的 https origins）; object-src 'none'; base-uri 'none';
  form-action 'none'; frame-src 'none'; worker-src 'none'
  ```

- **没有内联脚本**：`<script>...</script>` 里的代码、`onclick="..."`、`javascript:` URL、`eval`、`new Function` 都不会执行/被拦截。脚本写成 `./app.js` 等本地文件，用 `<script src="./app.js" defer>` 或 `type="module"` 引入。
- **保存/提交类交互**：冻结 CSP 含 `form-action 'none'`，侧栏 iframe 的 `sandbox` 也没有 `allow-forms`，所以不要用 `<form>` 提交、`type="submit"` 或 `submit` 事件监听做「保存」。改用 `<button type="button">` + `click` 监听，用 JS 读取输入框/下拉框/复选框的值；不要依赖 Enter 提交。详见[保存/提交类交互](troubleshooting.md#form-submit)。
- **样式**：`style-src` 允许 `'unsafe-inline'`，所以内联 `<style>` 与 `style="..."` 可用；但不要加载远程 CSS、远程字体或 `@import` 远程地址。字体用系统字体栈或本地字体文件（`font-src 'self' data:`）。
- **资源用相对路径**：`./styles.css`、`./app.js`、`./assets/chime.wav`。不要用 `/app.js`（会指向插件源根而非 `ui/`）、不要用 `../`（越界）、不要加载远程图片/字体/脚本（`img-src`/`font-src`/`script-src` 都不放行远程）。
- **网络**：默认 `connect-src 'none'`，页面不能 `fetch`/XHR/WebSocket/EventSource。平台数据走 `host.platform.request`；确实要直连的外部服务才声明 `origins`，并保持页面 `meta` CSP 的 `connect-src` 与之一致（或省略 `meta`）。`origins` 只放行 `connect-src`，不会放行远程脚本/图片/样式/字体。
- **不要用 `innerHTML` 拼接数据**：来自平台、事件、文件的数据一律用 `textContent` / DOM API 渲染；不要 `document.write`、`window.open`、`postMessage`、`localStorage`（见下）。
- **外部链接**：不要用 `<a href="https://...">` 打开外链——在 `window`/`overlay` 会被导航允许列表拦截；在侧栏 iframe 里可能把插件页面本身导航走，从而失去宿主桥。声明 `external.open` 能力后调用 `host.openExternal("https://...")`，由宿主校验并用默认浏览器打开。
- **存储**：所有插件的界面都由宿主从同一个插件资源来源加载，`localStorage`、`sessionStorage`、IndexedDB 在**不同插件之间共享**，且不保证持久。把它们仅当临时 UI 缓存并给 key 加插件前缀；偏好与私有数据一律走 `host.kv` / `host.fs`（按插件 + 当前用户隔离）。**不要用 `document.cookie`**。
- **主题**：宿主不会通过 `getContext()` 告诉插件当前应用内主题。`prefers-color-scheme` 反映系统/WebView 配色；可以提供自己的主题偏好（存 `host.kv`），例如 `auto / light / dark`，并在 `html[data-theme]` 上切换自己的 token。深色与浅色都要保证可读性。
- **响应式**：侧栏视口宽度随主窗口变化，`window` 默认 560×720（最小 320×240），`overlay` 默认 320×180（最小 120×64）。不要写死宽度或依赖固定视口高度；用流式布局、`overflow-wrap:anywhere` 处理长文本、页面内部纵向滚动。详见 [界面与驻留区](surfaces-and-ui.md)。

### 关于开发期使用 `localStorage`

`localStorage` 不是持久化 API：它和其他插件共享源、可能被用户清理、在重装/换机后不保证存在。对于「问候语」这类用户数据请用 `host.kv`；对于确实只用于当前页面 UI 的草稿缓存（如未保存的表单草稿），可以用 `sessionStorage` 或带前缀的 `localStorage`，但必须允许它丢失，并在启动时用 KV 中的值覆盖/校验。

## 版本号与重装

- **开发期**：可以一直用 `1.0.0` 反复覆盖安装；同版本重装会替换包文件并保留数据与启用状态。
- **发布前**：每次分发或发布递增 `version`（SemVer 2.0.0，如 `1.0.0` → `1.0.1` / `1.1.0`），方便用户与日志区分；官方市场要求同一插件的新提交使用**新版本号**（已存在的版本不能覆盖上传）。
- **不要改 `id`**：`id` 是身份也是数据键；改了等于换了一个插件，旧数据不会迁移。
- **本地覆盖**只保留当前版本、没有回滚；覆盖后旧界面被释放，需重新打开。
- **官方市场提交**：提交的是**最终的 ZIP**。上架后不要重新打包或改动已提交的包；需要改动请递增版本、重新构建并重新提交。见 [发布与上下架](publishing.md)。

## 安全注意事项

- **只安装可信来源的本地插件**。本地安装没有平台审核、没有平台签名、没有开发者认证；界面上的「未认证」就是字面意思（本地包仍为未签名包）。不要安装来源不明的 ZIP，也不要把「本地可装」当作「安全」。
- **不要绕过或建议绕过风险确认**：不伪造确认参数、不修改客户端、不提供「跳过确认」的脚本；每个本地包都必须经过勾选确认。
- **不要在插件里存放秘密**：ZIP 可被任何人解包查看，`host.kv` 是明文存储且无配额；不要把 API key、token、密码、密钥写进代码、manifest、KV、localStorage 或日志。插件本来也拿不到登录 token——平台调用由宿主代发。
- **最小权限**：只声明实际用到的 `capabilities`、`platformScopes`、`origins`；用不到就留空。能力、范围越少，用户越容易信任，出问题的面也越小。
- **不要执行远程代码**：CSP 不允许远程脚本，也不允许 `eval`/`new Function`；不要试图通过 `origins` 拉远程 JS。所有逻辑随包分发。
- **防御不可信数据**：平台数据、事件 payload、用户选择的文件、KV 中读出的旧值都可能异常或被篡改。校验形状、用 `textContent` 渲染、对异常做降级；不要把数据拼进 HTML/URL/命令。
- **日志与隐私**：`host.log` 只记计数/状态码/错误码；不要记录角色名、用户 ID、文件内容或 token。`dialog.openFiles` 返回的文件内容属于用户数据，只在内存中按需处理，不要外传或落盘到不必要的位置。
- **卸载默认保留数据**：这是为了重装恢复；向用户说明如何彻底清除（卸载时勾选「同时清除插件数据」）。KV 不做跨设备同步，也不会随市场更新迁移到别的账号。
- **官方市场 ≠ 本地分发**：不要把本地分发的 ZIP 称为「官方」「已认证」；官方市场由 YBBubble 官方团队评估并上传，见 [发布与上下架](publishing.md)。

## 常见本地开发问题

| 现象 | 排查方向 |
|---|---|
| 点开侧栏是空白/黑屏 | DevTools Console 是否有报错？`entry` 是否与 ZIP 内文件完全一致？资源是否用了 `/` 或 `../`？是否依赖了内联脚本？ |
| 页面显示「未检测到插件宿主」 | 你是否在普通浏览器里打开的？如果是在客户端里，确认打开的是 rail 中的插件界面，而不是把 `ui/index.html` 拖进浏览器；必要时用 `getContext` 的返回值确认。 |
| 按钮/输入框全部禁用 | 检查 `hasRequiredHost` 之类的探测逻辑：宿主存在时才会启用；或旧宿主缺少方法（`NOT_IMPLEMENTED`）时禁用并提示升级。 |
| 覆盖安装后还是旧界面 | 确认重新打包并选择了新 ZIP；覆盖后需重新点开 rail 图标/重开窗口。刷新 DevTools 不一定有效——重新打开界面才会重新加载。 |
| 数据没保存 / 多窗口不同步 | 是否用了 `localStorage` 而不是 `host.kv`？写 KV 成功后当前页面不会收到自己的 `kv.onChange`，要自己更新 UI；其它窗口/侧栏才需要监听 `onChange`。 |
| 点击保存没反应 / 状态一直「未保存」/ KV 没写入 | 是否用了 `<form>` 提交、`type="submit"` 或 `submit` 监听？CSP `form-action 'none'` 与侧栏无 `allow-forms` 会拦截；改用 `<button type="button">` + `click`，见[保存/提交类交互](troubleshooting.md#form-submit)。 |
| 通知没弹出来 | 是否声明了 `notify.send` 能力？是否被用户总开关/勿扰/单插件开关跳过（`{skipped:true}` 是正常的）？详见 [Host Bridge API](../reference/host-bridge.md)。 |
| 外链点不开 | 是否用了 `<a href>`？改用 `host.openExternal` 并声明 `external.open`。 |
| 平台调用 403/429 | 先看 `status`（上游）还是 `code`（宿主）：`SCOPE_NOT_GRANTED`/`RATE_LIMITED` 是宿主拒绝；上游 403 是当前用户真实权限不足。见 [平台只读 API](../reference/platform-api.md)。 |
| 覆盖安装时提示校验失败 | 运行 `tools/check_plugin.py dist/xxx.zip` 查看自检分类；对照 [插件包结构](package-format.md) 与 [manifest.json 参考](manifest.md)。 |
| 想彻底重来 | 卸载时勾选「同时清除插件数据」，或换一个 `id` 重新安装；仅覆盖安装不会清除 KV。 |

更多错误码与症状对照见 [错误码与排障](troubleshooting.md)。

相关页面：[5 分钟写出第一个插件](getting-started.md) · [插件包结构](package-format.md) · [manifest.json 参考](manifest.md) · [界面与驻留区](surfaces-and-ui.md) · [构建、校验与测试](testing.md) · [权限、安全与沙箱](permissions-and-security.md) · [发布与上下架](publishing.md) · [官方样例导览](samples.md)
