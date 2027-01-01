# 权限、安全与沙箱

> 本页说明 YBBubble 插件的权限模型：能做什么必须在 manifest 中声明、安装时向用户展示、运行时由宿主逐次校验；同时给出沙箱与 CSP 规则、数据存储边界和作者安全清单。
>
> **适用版本**：插件 API 1.0 · 2027-01-02 核对（平台 OpenAPI 1.49.0）

!!! info "一句话理解"
    插件是**纯 UI 的 HTML / CSS / JavaScript**，运行在宿主提供的沙箱环境中。它不能直接读文件系统、不能直接拿登录凭据、不能随意访问网络；一切宿主能力与平台数据都要经 `window.ybbubbleHost`。**声明得越少，用户看到的权限越少，插件也越容易被信任。**

## 权限模型 {: #permission-model }

### 需要声明的四类权限

| 声明字段 | 管什么 | 用户在哪里看到 | 主要运行时门禁 |
|---|---|---|---|
| `capabilities` | 5 项系统能力：通知、全局热键、外链、文件选择只读、本地音频 | 本地安装预览与已安装详情「权限」；市场详情与安装确认 | 未声明 → `CAPABILITY_NOT_DECLARED` |
| `platformScopes` | 3 个平台**只读**数据范围 | 同上（「账号数据」/「只读信息」） | 未声明或安装时未授权 → `SCOPE_NOT_GRANTED`；平台还会按当前用户真实权限鉴权，可能返回 403 |
| `origins` | 插件页面可**直连**的外部 HTTPS 来源 | 同上（「网站访问」/「外部连接」，并提示可能向该网站发送数据） | 页面的 `connect-src` 只放行这些来源；未声明的来源被 CSP 拦截 |
| `events` | 4 个本地事件 topic | 市场详情与安装确认的「会响应的事件」 | 订阅未在 manifest 声明的 topic → `CAPABILITY_NOT_DECLARED`（`details.reason=EVENT_NOT_DECLARED`） |

此外还有三类**声明性**字段，不是敏感权限，但会影响用户体验与可用入口：

| 字段 | 作用 | 是否由宿主强制执行 |
|---|---|---|
| `hotkeys` | 声明热键 `id`、默认按键、用途，供用户查看、改绑、启停 | 声明本身**不会**注册热键；还要 `hotkey.global` 能力，并在运行时调用 `host.hotkey.register` |
| `surfaces` | 声明插件可用的驻留区（`sidebar` / `window` / `overlay`） | 决定插件能出现在哪里，也是 `host.surface.*` 的声明依据 |
| `settings` / `notifications` | 描述偏好字段语义、通知用途 | `settings` 只是对象声明，宿主**不会**自动生成设置界面；`notifications` 只是用途说明，能否发送仍取决于 `notify.send` 与用户通知开关 |

### 默认可用、不需声明的接口

以下能力随插件安装即具备，不占 `capabilities`：

- `host.kv.*`：按「插件 + 当前账号」隔离的键值存储；`host.fs.*`：插件专属数据目录内的文件读写（见[存储与数据生命周期](#storage)）。
- `host.getContext()`、`host.log()`：读取当前插件/驻留区上下文、输出脱敏诊断日志。
- `host.events.getContext()`：读取本地事件初始快照（订阅 `events.subscribe` 仍须声明 topic）。
- `host.surface.*`：只对 manifest 已声明的驻留区生效。

### 判定顺序

1. 调用必须来自宿主登记的插件页面（普通网页、未启用的插件、已卸载的插件都无法调用）。
2. 方法必须在 Host Bridge 允许的方法清单内。
3. 检查能力 / 平台 scope / 事件 topic 是否在 manifest 声明；平台 scope 还要求安装时已授权。
4. 校验参数（路径、URL、query、body、长度等）。
5. 才真正执行；平台调用还会由平台按当前登录用户的真实权限再鉴权一次。

!!! note "声明 ≠ 授权"
    `capabilities`、`platformScopes`、`origins` 是「向用户申请的权限清单」，不是插件自己的开关。宿主不会因为页面里调用了某个方法就自动帮你补权限；也不会因为你声明了权限，就绕过平台的角色/权限校验。

## 系统能力（5 项） {: #capabilities }

| 能力 ID | 典型调用 | 实际约束（以当前客户端实际行为为准） | 用户看到的标签（已安装 / 本地预览） |
|---|---|---|---|
| `notify.send` | `host.notify.send({title, body})` | 标题 ≤ 100、正文 ≤ 500 字符；受通知总开关、勿扰、单插件开关约束，可能返回 `{skipped:true, reason}`；宿主不承诺限频，作者要自律 | 发送系统通知 |
| `hotkey.global` | `host.hotkey.register / unregister / list` | 至少一个修饰键；宿主统一做冲突仲裁；用户可改绑/禁用/恢复默认；至少一个 surface 存活时有效，关闭最后一个 surface 后释放热键与音频；与语音 PTT 键冲突返回 `HOTKEY_CONFLICT`（`details.reason="PTT_CONFLICT"`）；冲突时不得阻塞主功能 | 注册全局热键 |
| `external.open` | `host.openExternal(url)` | 仅 `https://`、≤ 2048 字符、拒绝 userinfo/空白/反斜杠；交给系统默认浏览器打开；不要求也不受 `origins` 限制 | 在默认浏览器打开外部链接 |
| `file.pickRead` | `host.dialog.openFiles({multiple?, accept?})` | 仅系统文件对话框、用户主动选择；**只读**、不返回真实路径；默认最多 4 个文件、单文件 ≤ 16 MiB；返回 `{name, size, mime?, dataBase64}` | 读取用户选择的文件（只读） |
| `audio.play` | `host.audio.play({source, path})` / `host.audio.stop(id?)` | 仅播放**本地**音频：`source` 为 `plugin-asset`（当前版本 `ui/` 内）或 `plugin-data`（`host.fs` 专属目录）；仅 WAV / MP3 / OGG 并校验内容头；每插件同时一个播放实例；不支持 URL、音量、设备参数 | 播放插件本地音频 |

补充说明：

- 市场详情 / 安装确认中的文案略有不同：`external.open` 显示「打开外部链接」，`file.pickRead` 显示「读取你选择的文件（只读）」，`audio.play` 显示「播放本地音频」；语义相同。
- `host.openExternal` 打开的是**系统默认浏览器**，不会在插件页面里内嵌网页；插件页面自身不随这次调用发起网络请求。
- 能力声明与实际调用不一致会被宿主拒绝：例如声明了 `notify.send` 但调用 `host.audio.play`，返回 `CAPABILITY_NOT_DECLARED`。
- 更细的参数、返回值和错误，见 [Host Bridge API](../reference/host-bridge.md)。

## 平台只读范围（3 个 scope）

平台数据**只能**通过 `host.platform.request({method, path, query?, body?})` 读取。宿主只代理以下 9 个允许的只读目标，不开放任何写接口；`POST /characters/enrich` 是语义上的只读补全，也计入 `platform.characters.read`。

| scope | 可调用目标（相对 `/api/v1`） | 已安装 / 本地预览标签 | 市场标签 |
|---|---|---|---|
| `platform.me.read` | `GET /me`、`GET /me/permissions` | 读取当前账号与权限信息（只读） | 读取本人账号与权限信息 |
| `platform.characters.read` | `GET /characters/reports/me`、`GET /characters/reports`、`POST /characters/enrich` | 读取角色报告与角色补全（只读） | 读取角色列表与角色报告 |
| `platform.esi.read` | `GET /esi/characters/{id}`、`GET /esi/corporations/{id}`、`GET /esi/alliances/{id}`、`GET /esi/universe/names?ids=...` | 读取 ESI 角色 / 公司 / 联盟 / 公开名称（只读） | 读取角色 / 公司 / 联盟的公开信息 |

要点：

- **双重门禁**：宿主先校验「manifest 已声明 + 安装时已授权」；平台再按**当前登录用户的真实权限**鉴权。用户授权了 scope，不代表能读到其无权查看的数据。
- `GET /characters/reports` 是角色报告聚合视图，**需管理权限、仅橙 / 黄马可读**；其他账号会收到上游 403。插件应原样展示权限不足，不要绕过、不要伪造数据。
- **统一认证通道**：`platform.request` 走宿主统一认证。普通过期 401 由宿主自动续期/刷新令牌并重试（插件无感，滑动续期由宿主处理）；未登录/凭证失效返回 `TOKEN_EXPIRED`（`details.reason: "NOT_AUTHENTICATED"`）；平台换票服务临时故障返回 `UPSTREAM_ERROR`（`details.reason` 为 `TOKEN_UNAVAILABLE` 或 `TOKEN_NETWORK`，插件应指数退避稍后重试，不要直接判定用户退出登录）；账号被吊销（`AUTH_TOKEN_REVOKED`）、强制下线或客户端需强制升级等控制信号由宿主接管，桥调用收到结构化错误而非普通 401 body。上游普通业务错误（403/404/429/5xx 等）仍按 `{status, data}` 返回。
- 调用方不能附带 `headers`、`Authorization`、Cookie 等字段；请求对象只接受 `method`、`path`、`query`、`body`。登录凭据由宿主注入，**插件永远接触不到 token**。
- 宿主侧默认按插件限流 **60 次/分钟**；平台自身也可能限流。不要用自动刷新轰炸接口。
- scope **不能单独撤回**：用户通过停用或卸载插件停止调用。

完整路径、query/body 约束与响应形状见 [平台只读 API](../reference/platform-api.md)。

## 本地事件（4 个 topic）

本地事件由客户端在语音与账号状态变化时推送，**不需要网络**，也不消耗平台调用配额。

| topic | 含义 | 市场确认页标签 |
|---|---|---|
| `voice.connection.changed` | 语音连接状态变化（连接 / 断开） | 语音连接状态变化 |
| `voice.channel.changed` | 当前语音频道变化 | 当前语音频道变化 |
| `voice.members.changed` | 当前频道成员变化（成员数、成员列表） | 当前频道成员变化 |
| `client.lifecycle` | 客户端登录 / 登出、账号切换、会话失效等生命周期 | 客户端登录 / 登出 |

- 订阅 `events.subscribe` 前，topic 必须已写入 manifest `events`；否则 `CAPABILITY_NOT_DECLARED`（`details.reason=EVENT_NOT_DECLARED`）。未知 topic 返回 `INVALID_ARGUMENT`（`details.reason=UNKNOWN_EVENT_TOPIC`）。
- `events.getContext()` 返回初始快照，不需要额外声明；推荐「先读快照，再订阅增量」。
- 事件载荷是**只读通知**，不是指令；收到后要按自己的状态机容错（缺字段、重复、乱序都不应让页面崩溃）。
- `client.lifecycle` 的登出 / 会话失效语义要处理干净：停止定时器、清理页面内临时状态，不要把上一账号的数据留在界面里。

事件 payload 与订阅/取消订阅细节见 [Host Bridge API](../reference/host-bridge.md)；`sample-overlay-voice` 给出了完整用法。

## 外部直连（origins） {: #origins }

如果插件确实需要从页面直接请求**非平台**的 HTTPS 服务，必须在 manifest 声明精确来源：

```json
{
  "origins": ["https://api.example.com", "https://data.example.org"]
}
```

规则（客户端安装校验与官方市场上架校验采用同一公开口径）：

- 最多 **8** 条，每条 ≤ **200** 字符，不得重复。
- 必须是精确的小写 `https://<host>`：**不能写端口、路径、查询、fragment、通配符、用户信息**。
- host 必须是至少两级的小写 ASCII DNS 域名（IDN 用 punycode）；禁止单标签主机名。
- 禁止 `localhost`、`*.localhost`、`*.local`、`*.localdomain`、`*.internal`、`*.home.arpa` 等本地/内部名称。
- 禁止 IP 字面量（IPv4、IPv6、纯数字点分形式）。
- 不符合以上规则的来源会被拒绝；自检脚本会给出对应的 origin 不合规提示。

运行时行为：

- 冻结 CSP 的 `connect-src` 只包含这些来源；`origins` 为空时是 `connect-src 'none'`。`origins` 只接受 `https://` 来源，`ws://` / `wss://` 等非 HTTPS 来源不在支持范围。
- `origins` **只放开 `connect-src`**（页面 `fetch` / XHR 等连接），不会放开远程脚本、样式、字体、图片或媒体；目标服务还必须允许跨源访问（CORS），`origins` 不会绕过 CORS。
- 平台只读数据一律走 `host.platform.request`：**不要把平台 API 域名写进 `origins` 去直接 `fetch` 平台**。直连既拿不到登录态，也不是受支持的接入方式。
- 如果不需要外部直连，就保持 `origins: []`。每多声明一个来源，用户就会在权限里多看到一条「网站访问 / 外部连接」提示，并被告知插件可能向该网站发送数据。

## 热键声明（hotkeys） {: #hotkeys }

`hotkeys` 声明插件想提供的全局快捷键，每个条目包含：

| 字段 | 说明 |
|---|---|
| `id` | 插件内唯一的热键 ID（安全标识符，最多 64 字符） |
| `default` | 可选，默认按键组合；非空、≤ 64 字符、无控制字符；建议总是提供，方便用户一眼看到默认键 |
| `purpose` | 面向用户的用途说明，显示在市场详情/安装确认和全局热键设置里 |

推荐做法（官方样例均如此）：

1. manifest `hotkeys` 声明该条目的 `id`、默认键与用途，供安装前展示与用户设置使用；`capabilities` 包含 `hotkey.global`（`hotkey.register` 的硬门禁是这项能力）。
2. 插件运行时在合适的驻留区调用 `host.hotkey.register({id, default, purpose, handler})`（宿主**不会**根据 manifest 自动注册；`hotkeys` 声明本身不会让按键生效）。
3. 用户没有在「插件页 → 全局设置 → 插件热键」禁用该热键，且按键未被其他插件、系统或其他程序占用。

注意事项：

- 按键语法为 `修饰键 + 主键`，至少一个修饰键（`Ctrl` / `Alt` / `Shift` / `Win`）；主键支持 `F1`–`F12`、`A`–`Z`、`0`–`9`、`Space`、`Tab`、`Enter`、`Esc`、`Insert`、`Delete`、`Home`、`End`、`PageUp`、`PageDown` 与方向键。
- 不要占用系统保留组合（如 `Alt+F4`、`Alt+Tab`、`Ctrl+Esc`、常见 `Win+*` 组合、`Ctrl+C/V/X/Z/A/S/P/F/N/O/W/T/R` 等）；这类默认键会被判为冲突（`HOTKEY_CONFLICT`，`details.source=reserved`）。
- 用户改绑后，以宿主返回的生效 `binding` 为准，而不是默认键；用户禁用时 `register` 可能成功返回但 `state` 为 `disabled`，此时热键不生效，插件不应反复重试或报错。
- **PTT 冲突仲裁**：插件热键 `register`（以及用户在客户端改绑插件热键）若组合键与当前语音发言快捷键（PTT）相同，会被宿主拒绝并返回 `HOTKEY_CONFLICT`（`details.reason: "PTT_CONFLICT"`，提示「与语音发言快捷键（PTT）冲突」）；反向地，用户修改语音 PTT 绑定与已注册插件热键冲突时也会被拒绝。插件遇到 `PTT_CONFLICT` 应提示用户改用其他组合或到设置页调整，不要循环重试。
- **热键与音频生命周期**：插件全局热键在其**至少有一个存活 surface**（侧栏标签未关闭、window 或 overlay 存活）时有效。切到聊天/设置或折叠右栏只是隐藏侧栏 iframe、不销毁，热键继续有效；显式关闭侧栏标签或切换到其它插件且**无其它存活 surface** 时，宿主会释放该插件的全部全局热键并停止其音频（不删除持久 KV）。登出、切换账号、会话被强制下线、插件停用/卸载/更新同样会释放热键与音频。热键仍需页面存活时调用 `hotkey.register` 注册，重启客户端不会在没有页面运行时凭空恢复插件 JS 回调。
- 宿主把热键触发推送给该插件的**所有**已登记驻留区；多开场景要么只在单实例驻留区（如侧栏）注册，要么保证每个实例的处理是幂等的（例如都写入同一个共享 KV 目标值）。
- 官方样例的默认键：`notify-demo` = `Ctrl+Shift+F10`、`toggle-play` = `Ctrl+Shift+F9`（`sample-capabilities`）；`toggle-compact` = `Ctrl+Alt+Shift+H`（`sample-overlay-voice`）。

排障见 [热键未注册 / 冲突 / 被禁用](troubleshooting.md#hotkey)。

## 用户看到什么

宿主面向普通用户只展示**实际声明**的权限，不展示能力 ID、scope 标识、事件 topic 原文或热键内部 ID，也不会为未声明的类别渲染占位。

### 本地安装预览 / 已安装详情

| 分组 | 何时出现 | 展示内容 |
|---|---|---|
| 功能 | `capabilities` 非空 | 5 项能力的中文标签（见上表「已安装 / 本地预览」列） |
| 账号数据 | `platformScopes` 非空 | 3 个 scope 的中文标签（见上表） |
| 网站访问 | `origins` 非空 | 逐条展示 origin 原文（如 `https://api.example.com`） |

- 本地安装预览还展示插件名称、版本、发布者（`manifest.author`，回退 `publisher.id`）、简介（只显示一行，超出用省略号，完整内容可悬停查看）；只有检测到已安装同 `id` 插件时，才显示带版本号的覆盖提示。
- 已安装详情展示「已认证 / 未认证」来源徽标；本地包（含远端 URL 下载的包）一律显示「未认证」（仍为未签名包）。
- 本地安装预览不单独列出事件与热键（它们不是本地安装风险确认的主体）；运行中的通知与热键仍受宿主门禁和用户设置约束。

### 市场详情 / 安装确认

| 分组 | 对应声明 | 展示内容 |
|---|---|---|
| 系统功能 | `capabilities` | 发送系统通知 / 注册全局热键 / 打开外部链接 / 读取你选择的文件（只读）/ 播放本地音频 |
| 只读信息 | `platformScopes` | 读取本人账号与权限信息 / 读取角色列表与角色报告 / 读取角色、公司、联盟的公开信息 |
| 外部连接 | `origins` | 逐条列出 origin，并提示「该插件可连接以上外部网站，可能向其发送数据；请确认你信任这些来源」 |
| 会响应的事件 | `events` | 4 个 topic 的中文标签（见上表） |
| 默认快捷键 | `hotkeys` | 每条热键的 `purpose` 与默认按键（未设置时显示「未设置」）；不展示内部 `id` |

!!! tip "面向用户写声明"
    `description`、热键 `purpose` 等会直接展示给普通用户，`notifications.purpose` 用于声明通知用途（展示方式以当前客户端为准）；请用「用户能看懂的话」说明用途，而不是开发者术语。权限声明和文案应当逐项对得上——声明了却不使用、用了却不声明，都会出问题。

## 安装授权、停用与卸载 {: #install-auth }

### 两条安装路径的确认方式不同

| 来源 | 安装确认 | 来源徽标 | 说明 |
|---|---|---|---|
| 本地安装（本地 ZIP / 远端 URL，未签名） | **强风险确认**：选择步骤展示「未认证」来源警告；确认步骤展示插件信息与实际权限（简介单行显示，悬停可查看全文），**不再重复显示来源警告或任何警告/alert 框**；如已安装同 `id` 插件，还显示带版本号的覆盖提示；必须勾选「我已知晓：该插件为未认证来源，安装或覆盖现有版本的风险由我自行承担。」后按钮才可用 | 未认证 | 每次安装/覆盖都要重新勾选，不可绕过；只装你信任的来源 |
| 官方市场（官方团队上传、平台统一托管） | **普通确认**：展示插件名、发布者、目标版本、大小、「官方插件 · 已认证」与实际权限；不需要风险勾选 | 已认证 | 只能安装/更新到市场最新版本 |

- 本地安装同一插件（相同 `manifest.id`）会**覆盖当前版本并保留现有数据**；不会保留旧版本回滚。
- 远端 URL 导入（`https://`；本机联调允许回环 `http://`）与本地 ZIP 同等对待：来源按本地包处理（`source=local`）、未签名、来源徽标「未认证」、必须勾选强风险确认、不进入官方市场。地址规则、下载限制（5 次重定向、60 秒、64 MiB）与预览后包变化处理见[从远端 URL 导入](local-development.md#remote-url)。
- 本地回环链接 `http://127.0.0.1:60731/plugins/install?url=...`：客户端运行即常驻监听 60731（无需先启用插件功能）；插件功能未启用时返回 503 提示页、不唤起窗口；启用时只发起安装请求，必须由用户在客户端「收到插件安装请求」弹窗点击「继续安装」后才会下载预览，并继续走未认证强风险确认；不会静默安装。见[用本地链接唤起安装确认](local-development.md#install-link)。
- 安装/更新后，插件声明的 `platformScopes` 即视为安装授权（本地未签名包的确认页会列出 `capabilities` / `platformScopes` 与风险说明供用户确认）；用户不能单独撤回某一个 scope。平台 API 仍按用户自身权限/scope 校验，无权限返回上游 403。
- **插件功能对全员默认开启**：用户可在客户端全局「设置 → 启用插件功能」开关（重启保持）；环境变量 `YBBUBBLE_PLUGINS_ENABLED` 若显式设置（`1/true/on/yes` 开、`0/false/off/no` 关，无法识别的值忽略）可强制覆盖持久化开关（覆盖存在时界面开关持久化偏好但返回/广播有效值）。关闭总开关会释放全部插件 window/overlay surface、注销 iframe/原生窗口 Bridge、释放全部热键/音频/事件订阅，后续桥调用以 `PERMISSION_DENIED`（`PLUGINS_DISABLED`）拒绝。
- 官方市场插件的新版本由 YBBubble 官方团队上传；是否自动上架、下架后如何恢复，见 [发布与上下架](publishing.md)。

### 升级与新增权限

- 无论本地覆盖安装还是市场更新，新版本 manifest 声明的权限都会重新展示在确认界面；**新增权限不会静默生效**。
- 修改 manifest 后，本地开发需要重新构建 ZIP 并在客户端重新安装（覆盖）才会生效；官方市场需要官方团队上传新版本。
- 如果新版本需要更多能力，先问自己是否真的必要；不要为了「以后可能用到」预先声明。

### 停用与卸载

- **停用**：宿主释放该插件的运行资源（全局热键、音频播放、驻留区等），调用被拒绝；重新启用后按当前安装版本重新加载。
- **卸载**：移除插件程序；**默认保留数据**（KV 与专属目录），重新安装同一插件后可恢复。卸载确认框可勾选「同时清除插件数据（清除后无法恢复）」，才会同时清除该插件在本机的 KV 与专属目录。
- 需要清空时，使用卸载（或卸载后重新安装）并勾选同时清除，或在插件自己的 UI 中调用 `host.kv.clear()` / `host.fs.delete(...)`；若客户端当前版本在详情中提供「清除本地数据」操作，宿主会先**真销毁**该插件原生 window/overlay 并关闭侧栏 iframe，再执行数据清理（避免后台脚本把旧数据写回）。
- 市场下架不影响已安装副本；已安装插件仍可继续使用（但不能从市场更新）。详见 [发布与上下架](publishing.md)。

## 沙箱与 CSP {: #sandbox-csp }

### 隔离模型

| 层面 | 实际行为 |
|---|---|
| 运行形态 | 纯 UI：静态 `ui/**`（HTML / CSS / JS / 图片 / 音频等）。没有 Node、没有原生插件、没有后台进程；`logic/**` 仅预留，当前不加载、不执行。 |
| 侧栏 | 以同层沙箱 `<iframe sandbox="allow-scripts">` 承载（**已去掉 `allow-same-origin`**），文档处于 **opaque origin**：插件 iframe 之间互不相同源，**无法互读 DOM、也无法调用对方页面里的桥**；与宿主主窗口也不同源，不能读取或操作宿主 DOM，`window.parent` / `window.top` 的 DOM 不可访问。页面照常调用 `window.ybbubbleHost` 即可，底层由宿主桥脚本经受校验的 `postMessage` 代理（按 `event.source` 窗口身份与每实例 token 绑定）；**不要自己写 `postMessage`**。侧栏沙箱内 Web Storage（`localStorage`/`sessionStorage`）与 IndexedDB 不可用。 |
| 窗口 / 置顶浮层 | 独立沙箱 WebView，加载插件自己的资源，是互相隔离的插件上下文；同样只暴露 `window.ybbubbleHost` 桥，不能访问宿主界面 DOM。为与侧栏行为一致，持久化存储同样推荐统一用 `host.kv.*`。 |
| 页面来源 | 由宿主通过专属资源来源提供，只服务当前插件当前版本的 `ui/**`；不能借 URL 读取其他插件或 `manifest.json`、`logic/`、越界路径。 |
| 注入桥 | `window.ybbubbleHost` 由宿主注入，不是页面脚本；普通浏览器打开静态文件时**没有**这个对象。 |
| 页面导航 | 仅允许插件自身资源；不能把页面导航到外部网站。打开外链只能通过 `host.openExternal` 交给系统浏览器。 |

### 冻结 CSP

宿主对插件页面响应下发以下 CSP（`origins` 为空时 `connect-src 'none'`；否则为声明的 `https://` 来源列表）：

```text
default-src 'none';
script-src 'self';
style-src 'self' 'unsafe-inline';
img-src 'self' data: blob:;
font-src 'self' data:;
media-src 'self' data: blob:;
connect-src <声明的 origins 或 'none'>;
object-src 'none';
base-uri 'none';
form-action 'none';
frame-src 'none';
worker-src 'none'
```

| 指令 | 允许 | 被拦截（常见） |
|---|---|---|
| `default-src 'none'` | 只有下方明确列出的资源类型 | 未列出的类型一律拒绝 |
| `script-src 'self'` | 随包提供的本地脚本（如 `./core.js`、`./app.js`） | 内联 `<script>`、`onclick` 等内联事件属性、`javascript:` URL、`eval` / `new Function`、远程 CDN 脚本、动态 `import()` 远程模块 |
| `style-src 'self' 'unsafe-inline'` | 本地 CSS 文件、`<style>`、元素 `style` 属性 | 远程样式表、`@import` 远程 CSS |
| `img-src 'self' data: blob:` | 包内图片、`data:`、`blob:` | 远程图片 URL |
| `font-src 'self' data:` | 包内字体、`data:` 字体 | 远程字体（Google Fonts 等） |
| `media-src 'self' data: blob:` | 包内音视频、`data:`、`blob:` | 远程音频 / 视频 URL |
| `connect-src` | 仅 `origins` 中声明的来源；为空则全部禁止 | 未声明的 `fetch` / XHR、平台 API、`ws://` / `wss://` 等 |
| `object-src` / `frame-src` / `worker-src` `'none'` | — | `<object>` / `<embed>`、`<iframe>`、Web Worker |
| `base-uri 'none'` / `form-action 'none'` | — | `<base>`、表单提交（含用 `<form>` + `type="submit"` 保存页面内设置） |

!!! warning "两个容易混淆的点"
    - `style-src` 允许 `'unsafe-inline'`，所以内联样式可以；但 `script-src` **没有** `'unsafe-inline'` 和 `'unsafe-eval'`，内联脚本、`eval` 一律不行。
    - `origins` 只影响 `connect-src`；声明了 `https://cdn.example.com` 并不会让远程图片、字体、脚本或样式变得可用。

官方样例在 `ui/index.html` 里也写了与冻结 CSP 一致的 `<meta http-equiv="Content-Security-Policy">`，便于在浏览器静态预览时提前暴露违规；真实客户端以响应头 CSP 为准。由于 opaque origin 下 `'self'` 可能无法匹配资源源，宿主在 serve 时会把 CSP 响应头以及 HTML 中 CSP `<meta>` 的 `'self'` 补全为 `'self' http://ybplugin.localhost`（`connect-src` 含 `'self'` 时同理），因此沿用官方样例的 CSP meta 写法即可，不需要自己改 meta。资产引用上，宿主还支持把 HTML 里的根相对 `src="/..."` / `href="/..."`（排除 `//`）与 CSS 常见 `url(/assets/...)` 重写为相对路径，所以打包工具默认的根相对 `/assets/...` 也能加载；但仍推荐配置 `base: './'`（相对路径最直接稳妥）。

!!! warning "`form-action 'none'` 也禁止靠表单提交保存"
    这条限制不只针对提交到外部地址：**页面内用 `<form>` + `type="submit"` 保存设置同样会被拦截**；侧栏 iframe 的 `sandbox` 也没有 `allow-forms`。表现为点击「保存」无反应、状态一直「未保存」、`host.kv` 没有写入。请改用 `<button type="button">` + `click` 监听，用 JS 读取输入框/下拉框/复选框的值；不要依赖 `submit` 事件或按 Enter 提交。`sample-sidebar-api` 的「保存设置」即此写法；排查步骤与最简示例见[保存/提交类交互](troubleshooting.md#form-submit)。

!!! warning "页面里的 CSP meta 要与 origins 同步"
    宿主响应头与页面 `<meta>` 同时生效时，浏览器取更严格的**交集**。如果你声明了 `origins`、页面里又写了 CSP `meta`，必须把 `meta` 的 `connect-src` 改成同样的来源列表；继续写死 `connect-src 'none'` 会让 `fetch` 仍被拦截。也可以省略页面里的 CSP `meta`，由宿主响应头兜底（但浏览器静态预览时就少了这层保护）。

### 不要尝试的「绕过」

- 不要内联脚本、`eval`、`new Function`、`document.write`、动态远程模块；不要用字符串拼接执行代码。
- 不要从 CDN 加载运行时脚本、样式、字体、图标；把需要的资源打进 `ui/`。
- 不要直接 `fetch` 平台 API 或带 `Authorization`；平台数据走 `host.platform.request`，由宿主代发。
- 不要用本地回环安装链接或远端 URL 绕过未认证风险确认、伪装成官方市场安装或静默安装；本地链接只发起请求，安装前必须由用户在客户端确认。
- 不要读写宿主页面 DOM、Cookie（跨源不可达，也不应依赖）；不要向 `parent` / `top` 自行发 `postMessage` 或期待父页面响应业务消息（桥脚本内部通信除外，插件不要碰）。
- 不要在 ZIP 里塞 `native/`、`server/`、可执行文件或 `signature.json`；它们会被包校验拒绝。
- 不要用 `innerHTML` / `outerHTML` / `insertAdjacentHTML` 渲染来自平台、事件或用户输入的字符串；用 `createElement` + `textContent`（官方样例全部如此）。

## 存储与数据生命周期 {: #storage }

| 存储 | 适合放什么 | 隔离与范围 | 主要限制 | 卸载默认 | 如何清除 |
|---|---|---|---|---|---|
| `host.kv` | 偏好、收藏、轻量状态、跨驻留区同步的 UI 状态 | 按「插件 ID + 当前平台账号」隔离；未登录时是 guest 命名空间；同一账号的多个驻留区共享、可 `onChange` 同步 | key 规则 `[A-Za-z0-9._-]{1,128}`；值为任意 JSON；无配额；不跨设备同步；本地明文保存 | 保留 | 卸载时勾选同时清除；或插件调用 `host.kv.clear()` / `delete(key)` |
| `host.fs` | 插件自己的文件（导出、缓存、音频素材等） | 插件专属数据目录；**按插件 ID 隔离，不区分平台账号**；只能访问该目录 | 仅相对 POSIX 路径；单次读/写 ≤ 64 MiB（传输上限，不是总配额）；默认原子写；拒绝绝对路径、`..`、符号链接逃逸；UTF-8 或 Base64 | 保留 | 卸载时勾选同时清除；或插件调用 `host.fs.delete(...)` |
| `localStorage` / `sessionStorage` / `IndexedDB` | **不用于插件存储**（侧栏沙箱内不可用） | 侧栏 iframe 是 opaque origin，浏览器禁用这些 Web Storage / IndexedDB 接口 | 在侧栏访问会抛 **`SecurityError`**（不是返回空值那么简单）；原生 window/overlay 也不应依赖浏览器存储，避免跨驻留区行为不一致 | 不属于插件数据 | 一律改用 `host.kv.*` |
| 内存（页面 JS 变量） | 当前页面的临时状态 | 每个驻留区实例独立；opaque origin 下不同 iframe 内存互不共享 | 关闭/销毁/刷新即丢失；切聊天只是隐藏侧栏时内存仍在，多开实例之间不同步（要同步用 KV） | — | — |

### 实用建议

- **默认用 `host.kv`** 存偏好与收藏；`onChange` 用于多驻留区/多开同步。注意：同一驻留区自己写入不会收到自己的 `onChange`，页面要自行更新本地状态。
- **KV 是「按账号」的**：未登录（guest）与登录后是两个命名空间，切换账号也会切换数据。不要把「跨账号通用的全局配置」存进 KV 后惊讶于它「消失」；guest 下写入的数据不会自动迁移到登录账号。
- **专属目录是「按插件」的**：同一系统用户登录不同平台账号时，会看到同一份插件专属目录。需要按账号隔离的敏感内容，优先最小化或不落盘，必要时放 KV；不要把 token、Cookie、登录凭据或整份平台数据写进 `host.fs`。
- **持久化一律用宿主 `kv.*` 与 `fs.*`**：侧栏内调用 `localStorage` / `sessionStorage` / IndexedDB 会因 opaque origin 抛 `SecurityError`；请捕获并避免调用。KV 键值由宿主按「插件 + 当前账号」隔离，登出/切换账号后命名空间随之切换，不同插件之间互不可见。官方样例完全不使用 `localStorage` / `sessionStorage` / `IndexedDB`。原生独立窗口也是插件隔离上下文，推荐同样统一用 `kv.*` 保持行为一致。
- `host.kv.*` 与 `host.fs.*` 不需要声明 `capabilities`；但数据隔离和路径安全由宿主强制执行，越界返回 `PATH_OUT_OF_SCOPE`，数据损坏可能返回 `STORAGE_ERROR`。
- 大文件读写注意 64 MiB 单次上限；二进制内容用 `encoding: "base64"`，不要按 UTF-8 读二进制（会 `INVALID_UTF8`）。
- 卸载/覆盖更新前，先想清楚数据保留策略：更新与本地覆盖默认保留；卸载默认保留；只有明确勾选/调用才清除。

### 会话代次与运行资源生命周期

- 客户端维护插件会话代次（generation）。**登出、切换账号、会话被替换/撤销或强制下线**时，宿主会递增代次并释放插件运行资源：销毁插件原生 window/overlay WebView 并注销 Bridge label（同时持久化 `visible=false`）、使侧栏 iframe 桥 token 失效、释放全部热键与音频、清理事件订阅。侧栏激活选择由主界面 UI 重置到聊天/默认面板。
- 旧页面若尚未完成销毁而继续发起桥请求、存储 RPC 或 `platform.request`，会因代次不匹配收到 **`SESSION_CHANGED`**。插件收到 `SESSION_CHANGED` 应**停止当前操作与自动刷新**，提示「会话已结束或切换，请重新打开面板」，**不要带着旧状态换重试循环**（也杜绝旧窗口拿新账号 token 或读写串号）。
- **重启恢复**：重启客户端后，宿主不会在登录页提前弹出插件浮层；而是在**完成已认证登录后**恢复此前可见的 window/overlay 实例（每次登录会话最多自动恢复一次）。侧栏由主界面 UI 状态恢复。注意：若是主动登出或切换账号，运行资源已在退出时清理并持久化为不可见，不会在下次登录自动弹出上一会话残留浮层。

## 隐私与敏感数据

### 不接触登录凭据

- 插件**拿不到**平台 token、Cookie、`Authorization` 头或登录密码；也没有任何 API 能读取它们。不要尝试从 `document.cookie`、浏览器存储、网络拦截或宿主 DOM 获取。
- 平台调用由宿主代发：插件只提供 `method`、`path`、`query`、`body`。附带 `headers`、`Authorization` 等额外字段会被拒绝（`INVALID_ARGUMENT`）。
- 不要硬编码任何密钥、令牌、个人账号或内部地址到 `ui/**`、manifest、注释或测试数据中；ZIP 是公开可分发的，里面的内容都可能被看到。
- 不要新增「登录页」收集用户平台账号密码；需要平台数据就调用 `host.platform.request`，让宿主处理登录态。

### 最小化收集与使用

- 只申请功能真正需要的 `capabilities`、`platformScopes`、`origins`、`events`、`hotkeys`；用不到的不要写。
- 只读取功能所需的字段；不要把 `/me`、角色报告、ESI 档案整份复制到日志、KV 或外部网站。缓存到 `host.kv` 的平台数据要尽量少、尽量短命，并在 `description` 中说明数据用途。
- 不要采集与功能无关的信息（设备指纹、其他账号、剪贴板、浏览历史、其他插件数据等）；Host Bridge 也没有提供这些接口，不要试图绕过。
- `host.log` 只用于诊断：记录错误码、阶段、数量等最小信息；**不要**记录 token、Cookie、完整 URL 查询串、文件内容、通知正文中的敏感信息或完整平台响应。`host.log` 的消息有长度上限（超出会被截断），但截断不等于脱敏。
- 声明了 `origins` 就意味着插件可能向该网站发送数据，用户会在安装前看到提示；只连接你实际使用且信任的 HTTPS 来源，并在插件说明里如实告知发送了什么数据、用于什么目的。

### 敏感操作的风险提示

| 操作 | 风险 | 作者应做 |
|---|---|---|
| 打开外链（`external.open`） | 任意 HTTPS 地址都可能被打开；当前宿主不会二次确认 | 由用户点击/快捷键**主动触发**；按钮文案写清目标；不要在加载时自动打开；日志中去掉 query / fragment；不要把 token 拼进 URL |
| 选择文件（`file.pickRead`） | 用户可能选中含隐私或机密内容的文件 | 仅在用户操作后调用；只读取展示所需部分；不写回、不上传、不长期保留全文；`accept` 只是过滤器，不是安全边界 |
| 发送通知（`notify.send`） | 通知可能出现在锁屏/桌面，内容会被旁人看到 | 不发送敏感信息；尊重 `skipped`（总开关、勿扰、单插件开关）；用户主动启用后才发送；不要循环/批量轰炸 |
| 全局热键（`hotkey.global`） | 会抢占系统/其他程序的按键 | 选不常用的默认键，不占用系统保留组合；说明用途；尊重用户禁用/改绑；只在确实需要时注册 |
| 外部直连（`origins`） | 数据可能离开本机到第三方 | 能走 `host.platform.request` 就不要直连；只声明必要来源；优先 HTTPS 且最小化上送字段 |
| 读取平台数据（`platformScopes`） | 涉及账号、角色、军团等个人信息 | 只展示用户需要的内容；不导出、不转发到外部站点；403/401 如实提示，不绕过 |
| 本地安装 / 远端 URL / 本地安装链接 | 用户可能被诱导安装未认证插件；安装链接的完整 URL 会显示在客户端弹窗，可能暴露临时签名 token | 只从可信来源安装并核对 SHA-256；不要在链接中放 token/密钥；本地链接触发安装时说明仍需用户在客户端弹窗确认；不得宣称「静默安装」或绕过风险确认 |

### 身份与数据真实性

- 本地包（含远端 URL 下载的包）一律显示「未认证」；`author`、`publisher` 只是包内自述，**不能**让你变成官方或已认证。不要使用官方样例 ID、他人插件 ID，或自称「YBBubble 官方 / 管理员 / 已认证」来误导用户。
- 不要伪造登录态、权限、角色/军团数据、通知或平台响应；宿主缺失或平台失败时，明确显示错误或空态（样例的「未检测到插件宿主」提示可以借鉴）。
- 不要篡改、隐藏或伪造宿主展示的权限与来源信息；不要尝试覆盖宿主 UI 或注入宿主页面。

## 安全清单

| 主题 | 作者必做 | 作者禁止 |
|---|---|---|
| 权限 | 逐项核对每个 `capabilities` / `platformScopes` / `origins` / `events` / `hotkeys` 都有实际用途；删除不用的声明 | 为「以后可能用」预声明；照抄样例的全量能力；声明了却不用 |
| 脚本与资源 | 脚本、样式、字体、图片、音频全部随包放在 `ui/`；用外部本地文件 + `addEventListener` | 内联脚本、内联事件属性、`javascript:`、`eval` / `new Function`、远程 CDN、远程字体/图片 |
| 网络 | 平台数据走 `host.platform.request`；外部 HTTPS 才用 `fetch` 并声明精确 `origins` | 直接 fetch 平台 API；把平台域名加进 `origins`；请求未声明的来源；使用 `http://`、IP、localhost、通配 |
| 凭据 | 让宿主代发；页面从不接触 token / Cookie / `Authorization` | 读取、记录、硬编码凭据；添加 `headers`；做「登录页」收集密码 |
| 存储 | 偏好与状态用 `host.kv`（`get/set/delete/list/clear/onChange`）；文件用 `host.fs`；只存最小必要数据 | 调用侧栏不可用的 `localStorage`/`sessionStorage`/IndexedDB；自认为 `host.fs` 按账号隔离；把 token / 完整平台数据落盘 |
| 渲染 | 用 `createElement` + `textContent`；对事件/平台/用户输入做防御式校验 | 用 `innerHTML` 拼接不可信字符串；把 base64 全文或整份敏感响应渲染出来 |
| 敏感操作 | 文件选择、外链、通知由用户主动触发；写清用途与目标；尊重跳过/禁用/改绑 | 加载即弹通知/开浏览器；自动循环发通知；抢占保留热键；忽略用户偏好 |
| 隐私 | 最小化收集；日志脱敏；在 `description` 中说明数据用途 | 记录完整 URL query、文件内容、token、账号敏感信息；把平台数据发往未说明的第三方 |
| 身份 | 如实标注作者与用途；本地包显示「未认证」时接受这一事实 | 冒充官方/管理员/已认证；使用他人插件 ID；伪造数据、权限或错误状态 |
| 安装分发 | 本地 ZIP 与远端 URL 同等视为未认证本地包，提醒用户核对来源与 SHA-256；本地链接只用于本机唤起确认 | 用本地链接宣称静默安装或绕过风险确认；在链接中嵌入 token/密钥；把未认证包宣传成官方或已认证 |
| 包与发布 | 只打包 `manifest.json` + `ui/**`；用 `check_static.py` 自检；本地分发附来源说明与 SHA-256 | 在 ZIP 中放 `README.md`、`tests/`、`tools/`、`signature.json`、`native/`、`server/`、可执行文件或符号链接 |

### 提交 / 分发前自检

- 在真实客户端中完整走一遍：安装 → 启用 → 打开每个声明的驻留区 → 各项能力/平台调用 → 通知跳过 → 停用 → 卸载（保留数据）→ 重装恢复。
- 断网、未登录、无权限、平台 403/429/5xx、用户关闭通知/禁用热键等异常路径都有可读的 UI 反馈，不白屏、不崩溃、不伪造成功。
- 用浏览器静态预览确认「没有宿主」时的诚实降级提示；不要把 mock 数据带进真实包。
- 构建后检查 ZIP 根目录只有 `manifest.json` 和 `ui/`；确认没有把 `.git`、`node_modules`、截图、日志或本机路径打进包。

## 常见误用与修复

| 误用 | 会发生什么 | 正确做法 |
|---|---|---|
| 在 `index.html` 写内联 `<script>` 或 `onclick="..."` | 被 CSP `script-src 'self'` 拦截，按钮无反应/页面空白 | 逻辑放进 `ui/*.js` 外部文件，用 `addEventListener` 绑定 |
| 用 `eval` / `new Function` / 字符串 `setTimeout` | 被 CSP（无 `'unsafe-eval'`）拦截，运行时异常 | 改为普通函数与数据驱动逻辑 |
| 从 CDN 引 Vue/React/图标/字体/样式 | 远程脚本/样式/字体被 CSP 拦截，界面缺样式或空白 | 构建时打包进 `ui/`；字体用系统字体或本地 `woff2` |
| `<img src="https://...">`、远程字体 | `img-src` / `font-src` 不含 https，加载失败（声明 `origins` 也无效） | 图片随包；确需远程图片可 `fetch` 后转 `blob:` URL（受 `origins`/CORS 限制） |
| 直接 `fetch("/api/v1/me")` 或带 token 调平台 | CSP/来源/CORS 失败；平台 API 也不支持插件页面直连 | 用 `host.platform.request({method, path, ...})`；见平台只读 API |
| `platform.request` 带 `headers` | `INVALID_ARGUMENT` | 请求只带 `method`/`path`/`query`/`body`；凭据由宿主注入 |
| 为省事声明全部 5 项能力 + 3 个 scope | 用户看到一堆用不到的权限，信任下降；与「最小权限」相悖 | 只声明实际调用的能力/scope；在说明中解释每一项用途 |
| 读取 `localStorage` / `sessionStorage` / IndexedDB | 侧栏为 opaque origin，浏览器禁用这些存储，访问抛 `SecurityError` 导致脚本报错中断 | 侧栏持久化与临时跨页共享一律用 `host.kv`；原生窗口也统一用 `kv.*` |
| 在侧栏 iframe 里访问 `window.parent.document` 或宿主 DOM | 跨源被浏览器拦截；页面报错 | 只用 `window.ybbubbleHost`；不能读取宿主 DOM |
| 用 `innerHTML` 渲染平台返回的名称/描述 | 可能注入脚本或破坏 DOM；官方样例均禁用 | `createElement` + `textContent`；对字段做类型/长度校验 |
| 用 `<form>` + `type="submit"` / `submit` 监听保存页面内设置 | 提交被 `form-action 'none'`（侧栏 iframe 还无 `allow-forms`）拦截：点击无反应、一直「未保存」、KV 不写入 | 改用 `<button type="button">` + `click`，输入值由 JS 读取；不要依赖 Enter 提交；见[保存/提交类交互](troubleshooting.md#form-submit) |
| 用 `<form action="https://...">` 提交或 `window.open` / 改 `location` 打开外链 | `form-action 'none'`、页面导航限制拦截；体验不一致 | 外链统一用 `host.openExternal(url)`；页面内导航自管（如 `hash`） |
| 本地包写 `"signature.json"` 或自签文件 | 包规则拒绝（顶层不在允许清单内） | 不需要自签；官方市场由平台统一托管与签名；ZIP 只放 `manifest.json` + `ui/**` |
| 只写 `hotkeys` 不调用 `register` | 用户能看到默认键，但按下无反应 | 声明 `hotkey.global`，运行时 `host.hotkey.register(...)`；见 [热键](#hotkeys) 与排障 |
| 收到 `skipped:true` 当失败重试 | 用户已关闭通知，重试也不会发；还可能造成循环 | 把 `skipped` 当正常结果展示；尊重 `MASTER_DISABLED` / `DND` / `PLUGIN_DISABLED` |
| 每秒轮询平台接口 | 很快触发宿主 60 次/分钟限流，甚至上游 429 | 合理刷新间隔（样例非零最小 15 秒）；收到 `RATE_LIMITED` 按 `retryAfter` 退避 |
| 本地包用 `official.*` 或官方样例的 ID / 名称 | 与官方插件混淆，属于误导用户 | 使用你自己的插件 ID 与名称；本地包始终标注「未认证」 |
| 认为远端 URL / 本地链接安装可以绕过风险确认或进入官方市场 | 远端下载的包按未签名本地包处理（`source=local`），仍需强风险确认且不进入市场；本地链接只发起请求，用户确认前不下载/安装 | 在分发/调试说明中如实告知；详见[从远端 URL 导入](local-development.md#remote-url)与[用本地链接唤起安装确认](local-development.md#install-link) |

## 延伸阅读

- [Host Bridge API](../reference/host-bridge.md)：`window.ybbubbleHost` 的方法、返回值与错误码。
- [平台只读 API](../reference/platform-api.md)：9 个允许的只读目标、参数与当前用户权限。
- [发布与上下架](publishing.md)：本地分发与官方市场的政策、来源认证与整插件上下架。
- [manifest.json 参考](manifest.md)：`capabilities`、`platformScopes`、`origins`、`events`、`hotkeys` 的完整字段规则。
- [错误码与排障](troubleshooting.md)：`CAPABILITY_NOT_DECLARED`、`SCOPE_NOT_GRANTED`、`RATE_LIMITED` 等如何定位。
