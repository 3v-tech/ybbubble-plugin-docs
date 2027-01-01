# manifest.json 参考

> 插件包根目录 `manifest.json` 的完整字段参考：必填项、可选元数据、驻留区、能力与平台范围、事件、热键、外部 origin，以及枚举表与常见校验问题。
>
> **适用版本**：插件 API 1.0（`apiVersion: "1.0"`）· **最后核对**：2027-01-02

`manifest.json` 是插件唯一的声明文件，放在 ZIP 根目录。它告诉宿主：这个插件是谁、入口在哪、界面出现在哪些驻留区、需要哪些能力与平台只读范围、会订阅哪些事件、要注册哪些热键。**只声明你实际使用的东西**：所有非空的能力、平台范围与 origin 都会出现在安装预览的「权限」中，展示给用户确认。

相关页面：[插件包结构](package-format.md)（ZIP 布局与大小限制）· [界面与驻留区](surfaces-and-ui.md)（各驻留区的行为与尺寸）· [Host Bridge API](../reference/host-bridge.md)（API 的参数与错误）· [权限、安全与沙箱](permissions-and-security.md)。

## 速览

- **必填**：`id`、`name`、`version`、`apiVersion`（仅 `"1.0"`）、`entry`。
- **可选**：其余全部。省略的数组字段等价于空数组 `[]`；`icon` 缺省/`null` = 无自定义图标；`logic` 缺省/`null` = 纯 UI 插件。
- 文件必须是严格 UTF-8（无 BOM）的合法 JSON、顶层为对象、无重复键、**不允许浮点数**（包括 `settings.schema` 里的数值）、整数在 ±(2^53−1) 内、无禁止的控制字符。可以带缩进；「严格」指的是解析规则，不是要求写成一行。
- 未知字段：顶层与嵌套对象里的未知键会被忽略（不报错）；不要依赖未知字段，也不要塞入敏感数据。
- 完整运行时门禁发生在**客户端安装时**（包校验 + manifest 语义校验）；平台服务端上传门禁也已对 manifest 深层字段（`surfaces` / `hotkeys` / `settings` / `notifications` / `logic` 等）与 ZIP 包结构（禁止顶层 `README.md` 等）做校验。**仍建议在提交上传前，先用正式客户端「本地安装」同一 ZIP 预验一次**，确保与目标客户端版本完全一致。

一个能安装、但没有界面入口的最小 manifest（`entry` 指向的文件必须在包内）：

```json
{
  "apiVersion": "1.0",
  "id": "com.example.minimal",
  "name": "最小插件",
  "version": "1.0.0",
  "entry": "ui/index.html"
}
```

要在当前客户端让用户看得到，至少再声明一个 `sidebar` 驻留区（见下文与 [界面与驻留区](surfaces-and-ui.md)）。

## 字段参考

### 必填字段

| 字段 | 必填 | 类型 | 默认 | 约束 | 说明 |
|---|---|---|---|---|---|
| `id` | 是 | string | — | 1–128 位 ASCII `[A-Za-z0-9._-]`，首字符为字母或数字，不含 `..`，不以 `.` 结尾；安装时还要求不是 Windows 保留设备名（如 `CON`、`com1`） | 插件唯一标识；也是「同 ID 覆盖安装并保留数据」的键。请用反向域名风格的自有 ID，不要用 `official.` 开头冒充官方 |
| `name` | 是 | string | — | 去首尾空白后非空，≤ 128 字符 | 展示名称；出现在已安装列表、rail 提示、窗口标题回退等位置 |
| `version` | 是 | string | — | SemVer 2.0.0，≤ 64 字符，例如 `1.0.0`、`1.2.3-beta.1+build.5`；必须是字符串，不能写数字 | 当前安装的版本。本地覆盖安装可用同版本或新版本重装；官方市场同一插件同一版本不能重复上传（需新版本号） |
| `apiVersion` | 是 | string | — | 仅 `"1.0"` | 插件 API 版本；其他值会被拒绝 |
| `entry` | 是 | string | — | 规范化相对 POSIX 路径，必须位于 `ui/` 下且指向包内真实存在的普通文件；不得含 `?`、`#`、反斜杠、冒号、空段、`.`、`..` | 唯一页面入口，例如 `ui/index.html`。所有驻留区（sidebar/window/overlay）都加载同一个 `entry` |

### 元数据与版本兼容

| 字段 | 必填 | 类型 | 默认 | 约束 | 说明 |
|---|---|---|---|---|---|
| `schemaVersion` | 否 | string | 按当前 schema 解析 | 若提供必须为 `"1.0"` | manifest 结构版本标记；旧草案里的其他取值已作废 |
| `minClientVersion` | 否 | string | 未声明 | SemVer 2.0.0，≤ 128 字符 | 声明最低客户端版本。**安装与更新时会做 SemVer 强制比较**：当前客户端版本低于 `minClientVersion` 将拒绝安装/更新（预发布版本按 SemVer 优先级规则比较）；安装预览与错误提示会显示所需版本（形如「插件要求客户端版本 ≥ X，当前为 Y」） |
| `description` | 否 | string | 未声明 | 字符串 | 简介；显示在本地安装预览与已安装详情中。建议简洁说明用途与数据范围 |
| `author` | 否 | string | 未声明 | 字符串 | 作者展示名，**仅元数据**。本地安装预览/已安装详情在 `author` 为空时回退显示 `publisher.id`，否则显示「未声明」；**不作为官方市场发布者展示** |
| `publisher` | 否 | object | 未声明 | 必须为对象 `{ "id": "非空字符串" }`；不支持字符串简写；未知键忽略 | 发布者标识，**仅元数据**，不代表认证。官方市场的发布者展示由 YBBubble 官方团队管理（默认「官方」，可按规则设置展示名）。不要用 `"official"` 暗示官方身份 |
| `license` | 否 | string | 未声明 | 字符串，例如 `"MIT"`、`"Proprietary"` | 许可证标识，仅元数据 |

!!! warning "`author` / `publisher` 不是认证"
    本地包来源徽标永远是「未认证」（仍为未签名包）；官方市场的「已认证」来自官方团队上传与平台统一托管，而不是 manifest 里的 `author` 或 `publisher.id`。市场卡片的发布者由官方团队管理，不读取这两个字段。

### 界面与资源

| 字段 | 必填 | 类型 | 默认 | 约束 | 说明 |
|---|---|---|---|---|---|
| `icon` | 否 | string \| null | `null`（无自定义图标） | 若为字符串：位于 `ui/` 下的规范化相对 POSIX 路径，≤ 256 UTF-8 字节，如 `ui/icon.svg`；扩展名仅 `.svg` / `.png` / `.webp` / `.ico`（ASCII 大小写不敏感）；包内必须存在且为普通文件；解压后与压缩后都 ≤ 256 KiB | 自定义图标，用于 rail、已安装列表与详情。缺省/`null` 或图标不可读时回退插件名首字符（头像占位）。SVG 以 `<img>` 静态图渲染，不执行脚本；不继承 `currentColor` |
| `ui` | 否 | object | 省略 | 若存在必须是对象；`ui.dir` 若存在只能是 `"ui"` 或 `"ui/"` | 界面资源配置；当前资源目录固定为 `ui/`，`ui.dir` 主要用于显式声明。其他键忽略 |
| `logic` | 否 | null \| object | `null`（纯 UI） | `null` / 缺省 = 纯 UI；若为对象，只保留 `wasm`、`sdk`、`sha256` 三个可选 string 字段（未知键忽略）；其他类型报错 | **预留字段，当前不加载、不执行**。`logic/**` 文件同样不执行、不提供后台能力。新插件请保持 `null` 或省略；不能靠它扩展功能 |
| `surfaces` | 否 | object | `{}`（无驻留区） | `sidebar` / `window` / `overlay` 各为可选的对象数组；每项含 `id`（必填）与 `title`（可选）等，详见下表 | 声明界面出现在哪里。一个驻留区都不声明时插件仍可安装，但用户没有可见入口；当前客户端只有声明 `sidebar` 的已启用插件才会出现在 rail |

#### `surfaces.sidebar[]`（右侧栏）

| 字段 | 必填 | 类型 | 默认 | 约束 | 说明 |
|---|---|---|---|---|---|
| `id` | 是 | string | — | 1–64 位安全标识符 `[A-Za-z0-9._-]`，首字符字母/数字，不含 `..`，不以 `.` 结尾；同一 `sidebar` 内唯一 | 驻留区 ID，例如 `main`；插件内不同 kind 可以同名 |
| `title` | 否 | string | `""` | 字符串 | 驻留区标题（如 `账号与角色`）；缺省时宿主按插件 `name` 回退展示 |

- **支持多 sidebar**：`surfaces.sidebar` 是数组，同一插件可声明多个不同 `id` 的 `sidebar` 项（同一 `sidebar` kind 内 `id` 不得重复；不同 kind 之间仍允许同名）。
- **入口与区分方式**：`sidebar` 项本身**只有 `id` 与 `title` 两个声明字段**，没有独立的 `entry`、尺寸或 `multiOpen` 字段（写了按未知字段忽略）。所有 sidebar 实例与 window/overlay 一样加载顶层 `manifest.entry`（侧栏 `instanceId` 恒为 `"default"`）。页面通过 `await host.getContext()` 返回的 `surfaceId`（当前 surface 的声明 id）配合 `surface === "sidebar"` 区分并渲染不同侧栏面板。
- 请求打开指定侧栏时可调用 `host.surface.open({ type: "sidebar", id: "<已声明 sidebar id>" })`，宿主会把对应 `surfaceId` 传给侧栏打开请求；未指定 `id` 或回退时取第一个 `sidebar` 声明。
- 当前客户端只有声明了 `sidebar` 的已启用插件才会在右侧 rail 出现图标（默认入口对应第一个 `sidebar` 声明）。

#### `surfaces.window[]`（独立窗口）

| 字段 | 必填 | 类型 | 默认 | 约束 | 说明 |
|---|---|---|---|---|---|
| `id` | 是 | string | — | 同上的安全标识符，同一 `window` 内唯一 | 驻留区 ID，例如 `main` |
| `title` | 否 | string | `""` | 字符串 | 窗口标题；缺省/空串时回退插件 `name` |
| `multiOpen` | 否 | boolean | `false` | 布尔值 | `true` 时允许同一声明多开；`false` 时单实例，第二次打开复用已有实例 |

窗口由宿主创建为带系统标题栏/任务栏的正常可缩放窗口，默认 **560×720** 逻辑像素，最小 **320×240**；`window` **没有** `alwaysOnTop`、`defaultMonitor` 等字段（写了会被忽略）。关闭窗口只是隐藏，实例与页面状态保留。

#### `surfaces.overlay[]`（置顶浮层）

| 字段 | 必填 | 类型 | 默认 | 约束 | 说明 |
|---|---|---|---|---|---|
| `id` | 是 | string | — | 同上的安全标识符，同一 `overlay` 内唯一 | 驻留区 ID，例如 `hud` |
| `title` | 否 | string | `""` | 字符串 | 标题；缺省回退插件 `name` |
| `multiOpen` | 否 | boolean | `false` | 布尔值 | `true` 时允许同一声明多开 |
| `alwaysOnTop` | 否 | boolean | `false` | 布尔值 | **声明/预留**。overlay 运行时**始终置顶**，写 `false` 不会让它不再置顶，也不报错 |
| `transparent` | 否 | boolean | `false` | 布尔值 | `true` 时启用透明窗口与透明 WebView 背景：页面可把 `html, body` 背景设为透明，让桌面/游戏画面透出；**仅 `overlay` 支持**（`window`/`sidebar` 上写按未知字段忽略）；不影响置顶、焦点与点击穿透。不透明窗口下写 `transparent: false`/省略行为不变。旧客户端会忽略该字段并保持不透明 |
| `defaultMonitor` | 否 | string | 未声明（主显示器） | 字符串，例如 `"primary"` 或宿主的显示器 key | 首选显示器；`"primary"` 或无法匹配时回退主显示器 |
| `interaction` | 否 | object | 见下 | 若存在必须是对象 | overlay 交互模式声明 |
| `interaction.default` | 否 | string | `"click-through"` | 仅 `"click-through"` 或 `"interactive"`；其他值会被拒绝 | 开发者默认交互模式。`click-through`：锁定 + 鼠标穿透（点击不到浮层）；`interactive`：可点击，但**仍不会主动抢键盘焦点**，由用户点击后获得焦点 |
| `interaction.userSwitchable` | 否 | boolean | `false` | 布尔值 | 是否允许用户在客户端插件详情的「窗口与浮层」控制区切换 Overlay「鼠标穿透 / 可交互」模式。设为 `true` 时用户可切换（宿主后端同样按此字段放行切换）；`false` 时模式锁定为 `interaction.default`，请把 `default` 设成你真正需要的默认模式 |

overlay 默认 **320×180** 逻辑像素，最小 **120×64**；无边框、无阴影、不占任务栏/Alt-Tab、始终置顶；页面无法从桥读取当前交互模式。窗口**默认不透明**；声明 `transparent: true` 后窗口与 WebView 背景透明，效果取决于页面背景（见 [界面与驻留区 § 置顶浮层](surfaces-and-ui.md#overlay) 与 [FAQ](faq.md)）。`transparent` 只影响视觉合成，不改变点击穿透/焦点策略。详见 [界面与驻留区](surfaces-and-ui.md)。

#### `surfaces` 常见校验问题

- 缺少必填 `id`，或 `surfaces` 中某 kind 不是数组、数组项不是对象。
- `title` 不是字符串、`multiOpen` / `alwaysOnTop` / `userSwitchable` 不是布尔值、`defaultMonitor` 不是字符串、`interaction` 不是对象等。
- 驻留区 `id` 不是安全标识符，或同一 kind 内重复（不同 kind 可同名，例如 `sidebar/main` 与 `window/main`）。
- `interaction.default` 不是 `click-through` / `interactive`。

### 能力、数据与事件

| 字段 | 必填 | 类型 | 默认 | 约束 | 说明 |
|---|---|---|---|---|---|
| `capabilities` | 否 | string[] | `[]` | 取值见枚举表；不得重复；未知值或重复项会被拒绝 | 系统能力声明；调用未声明的能力会被宿主以 `CAPABILITY_NOT_DECLARED` 拒绝。`kv.*`、`fs.*`、`surface.*`、`getContext`、`log` 不需要能力声明 |
| `platformScopes` | 否 | string[] | `[]` | 取值见枚举表；不得重复；未知值或重复项会被拒绝 | 平台只读范围；经 `host.platform.request` 调用平台只读接口。安装时由用户授权，不可单独撤回；平台仍按当前用户真实权限鉴权 |
| `events` | 否 | string[] | `[]` | 取值见枚举表；不得重复；未知值或重复项会被拒绝 | 要订阅的本地事件主题；`events.subscribe` 只能订阅这里声明过的 topic（未声明 → `CAPABILITY_NOT_DECLARED`，`details.reason: "EVENT_NOT_DECLARED"`） |
| `origins` | 否 | string[] | `[]` | 最多 8 条；单条 ≤ 200 字符；必须是精确、小写、无端口的 `https://<host>` origin；不得重复；详见下文 | 允许页面 `fetch`/XHR/WebSocket/EventSource 直连的外部 HTTPS origin 列表；**只影响 CSP 的 `connect-src`**，不放行远程脚本/样式/图片/字体。不声明时 `connect-src 'none'` |
| `hotkeys` | 否 | object[] | `[]` | 每项 `{ id, default?, purpose? }`；`id` 安全标识符 1–64 且唯一；`default` 非空 ≤ 64 字符无控制字符；`purpose` string | 全局热键声明（默认键与用途）。**不会自动注册**：需要在运行时调用 `host.hotkey.register({ id, default, purpose, handler })`，且 `capabilities` 含 `hotkey.global`。热键在至少一个 surface 存活时有效；与客户端语音 PTT 键冲突会被拒绝（`HOTKEY_CONFLICT`，`details.reason: "PTT_CONFLICT"`） |
| `notifications` | 否 | object | 未声明 | `enabled` 可选 boolean（默认 `false`）；`purpose` 可选 string | 通知使用说明（展示/声明用途）。是否真的能发还取决于 `capabilities` 含 `notify.send` 以及用户通知总开关、勿扰模式与单插件开关 |
| `settings` | 否 | object | 未声明 | 任意 JSON 对象；内部不校验、不解释 | 插件自管设置的 schema 声明约定放在 `settings.schema`。**宿主不会自动渲染设置表单**；实际读写由插件经 `host.kv` 完成。`schema` 里的数值同样受「禁止浮点数」约束 |

#### `origins` 的精确规则

`origins` 的每一项必须形如 `https://<host>`，用于扩展页面的 `connect-src`：

- 只允许 `https://`；**不允许端口**（`https://api.example.com:443` 非法）、路径、查询、fragment、userinfo（`user@host`）、通配符（`*`）。
- host 必须全小写、ASCII（国际化域名请用 punycode）；每段 1–63 字符，只含 `a-z0-9-`，不以 `-` 开头或结尾；至少两段；总长 ≤ 253；顶级域不能是纯数字。
- 禁止 IP 字面量（含 IPv6 方括号）、`localhost` / `localdomain`，以及 `.localhost`、`.local`、`.localdomain`、`.internal`、`.home.arpa` 后缀。
- 单条 origin ≤ 200 字符；最多 8 条；不得重复；不符合以上规则的来源会被拒绝。

!!! tip "声明了 origins，HTML 里的 CSP meta 也要同步"
    宿主响应的 CSP 头会把 `connect-src` 设为你声明的 origins（没有声明时是 `'none'`）。如果你在 `ui/index.html` 里也写了 CSP `meta`，请把其中的 `connect-src` 改成同样的 origin 列表；继续写死 `'none'` 会与响应头取交集，导致 `fetch` 仍被拦截。也可以省略页面里的 CSP `meta`，由宿主响应头兜底（浏览器静态预览时则没有这层保护）。

## 枚举表

### `capabilities`：系统能力（5 项）

| 取值 | 安装预览/详情中的普通用户文案 | 解锁的 Host API |
|---|---|---|
| `notify.send` | 发送系统通知 | `host.notify.send({ title, body })`；受用户通知偏好约束，可能被跳过 |
| `hotkey.global` | 注册全局热键 | `host.hotkey.register` / `unregister` / `list`；用户可在「全局设置 → 插件热键」改绑/禁用 |
| `external.open` | 在默认浏览器打开外部链接 | `host.openExternal(url)`；仅 `https://`，≤ 2048 字符 |
| `file.pickRead` | 读取用户选择的文件（只读） | `host.dialog.openFiles(options?)`；只读、由用户主动选择 |
| `audio.play` | 播放插件本地音频 | `host.audio.play(options)` / `host.audio.stop(id)`；仅包内或插件数据目录的本地 WAV/MP3/OGG |

调用未声明的能力 → `CAPABILITY_NOT_DECLARED`（`details.capability` 指出缺哪项）。声明了但当前用户关闭了对应开关（例如通知总开关/勿扰/单插件开关）时，通知会被跳过而不是报错。详见 [Host Bridge API](../reference/host-bridge.md) 与 [权限、安全与沙箱](permissions-and-security.md)。

### `platformScopes`：平台只读范围（3 项）

| 取值 | 安装预览/详情中的普通用户文案 | 覆盖的数据（只读） |
|---|---|---|
| `platform.me.read` | 读取当前账号与权限信息（只读） | 当前账号、角色、权限等只读信息 |
| `platform.characters.read` | 读取角色报告与角色补全（只读） | 当前用户的角色报告、角色补全等只读数据 |
| `platform.esi.read` | 读取 ESI 角色 / 公司 / 联盟 / 公开名称（只读） | ESI 只读档案、公司/联盟、公开名称等 |

范围只用于宿主侧的 `host.platform.request` 门禁；具体端点、参数与返回见 [平台只读 API](../reference/platform-api.md)。未声明或未授权 → `SCOPE_NOT_GRANTED`；平台仍会按当前用户的真实权限鉴权，权限不足时上游返回 401/403。

### `events`：本地事件主题（4 项）

| 取值 | 含义 |
|---|---|
| `voice.connection.changed` | 语音连接状态变化（`{ connected, serverName? }`） |
| `voice.channel.changed` | 当前语音频道变化（`{ channelId, channelName }`，未进入频道时为 `null`） |
| `voice.members.changed` | 当前频道成员变化（含频道人数、在线人数与成员最小投影） |
| `client.lifecycle` | 客户端生命周期（`{ event }`，如登录/登出/切号/会话失效/强制下线/语音断开） |

订阅前必须在这里声明对应 topic；payload 字段、订阅/退订与 `events.getContext()` 的完整说明见 [Host Bridge API](../reference/host-bridge.md)。语音频道/成员事件有节流合并，可能跳过中间状态。

### overlay `interaction.default`（2 项）

| 取值 | 行为 |
|---|---|
| `click-through`（默认） | 锁定 + 鼠标穿透、不可聚焦；鼠标事件不会送到页面，按钮「存在但点不到」 |
| `interactive` | 可交互：不穿透、可聚焦；**不会主动抢焦点**，由用户点击后获得焦点 |

`userSwitchable: true` 时，用户可在客户端「插件 → 已安装 → 该插件 → **窗口与浮层**」控制区切换「鼠标穿透 / 可交互」模式（`userSwitchable` 为 `false` 时锁定为默认值）；插件**页面与桥仍然无法读取或设置当前交互模式**（`getContext()` 不返回它，`surface.*` 也没有切换模式的方法）。要给用户可靠的操作入口，请把默认值选对，并保留不依赖点击的路径（例如从侧栏发起打开/隐藏、用 KV 同步状态）。`overlay` 的 `multiOpen: true` 下若希望多次打开复用同一窗口，可显式传固定的 `instanceId`（如 `"1"`），否则每次省略 `instanceId` 会分配新实例。

## 完整合法示例

下面是**字段大全**：覆盖所有当前字段与嵌套形态，可以直接作为写法参考。它同时声明了全部能力、范围、事件与三个驻留区，**仅用于展示写法**——实际项目请删掉未使用的字段，不要为了「看起来完整」而申请用不到的能力。

包内需要同时存在 `ui/index.html` 与 `ui/icon.svg`（`entry` 与 `icon` 指向的文件），其余 `ui/**` 资源按需添加。

```json
{
  "schemaVersion": "1.0",
  "apiVersion": "1.0",
  "id": "com.example.full-manifest-demo",
  "name": "全字段参考示例",
  "version": "1.2.0",
  "minClientVersion": "1.0.0",
  "description": "只用于演示 manifest 全部字段的合法写法；实际项目请按需声明并删除未使用的字段。",
  "author": "示例作者",
  "publisher": {
    "id": "example"
  },
  "license": "MIT",
  "entry": "ui/index.html",
  "icon": "ui/icon.svg",
  "ui": {
    "dir": "ui/"
  },
  "logic": null,
  "surfaces": {
    "sidebar": [
      {
        "id": "main",
        "title": "全字段示例"
      }
    ],
    "window": [
      {
        "id": "main",
        "title": "全字段示例窗口",
        "multiOpen": true
      }
    ],
    "overlay": [
      {
      "id": "hud",
      "title": "全字段示例浮层",
      "multiOpen": true,
      "alwaysOnTop": true,
      "transparent": true,
      "defaultMonitor": "primary",
        "interaction": {
          "default": "click-through",
          "userSwitchable": true
        }
      }
    ]
  },
  "platformScopes": [
    "platform.me.read",
    "platform.characters.read",
    "platform.esi.read"
  ],
  "capabilities": [
    "notify.send",
    "hotkey.global",
    "external.open",
    "file.pickRead",
    "audio.play"
  ],
  "origins": [
    "https://esi.evetech.net"
  ],
  "hotkeys": [
    {
      "id": "toggle-compact",
      "default": "Ctrl+Alt+Shift+H",
      "purpose": "切换紧凑/展开视图"
    }
  ],
  "events": [
    "voice.connection.changed",
    "voice.channel.changed",
    "voice.members.changed",
    "client.lifecycle"
  ],
  "notifications": {
    "enabled": true,
    "purpose": "在用户开启通知时发送设置保存或断开提醒"
  },
  "settings": {
    "schema": {
      "type": "object",
      "description": "插件自管设置（仅声明语义；宿主不会自动渲染，真实读写由插件通过 host.kv 完成）。",
      "properties": {
        "theme": {
          "type": "string",
          "enum": [
            "auto",
            "light",
            "dark"
          ],
          "default": "auto",
          "description": "auto 跟随 prefers-color-scheme；也可强制 light 或 dark"
        },
        "compact": {
          "type": "boolean",
          "default": false,
          "description": "紧凑模式"
        },
        "refreshSeconds": {
          "type": "integer",
          "default": 60,
          "minimum": 0,
          "maximum": 3600,
          "description": "自动刷新间隔（秒）；0 表示关闭"
        }
      }
    }
  }
}
```

说明：

- `sidebar.main` 与 `window.main` 同名是允许的：`id` 只要求在同一驻留区类型内唯一。用 `host.surface.*` 操作它们时显式带上 `type`（如 `{ type: "window", id: "main" }`），避免仅凭 `id` 被优先解释成 `sidebar`。
- `origins` 里的 `https://esi.evetech.net` 只是合法示例；只有当你确实需要从页面直连该 origin 时才声明，并确保页面 CSP 的 `connect-src` 与之一致。多数插件通过 `host.platform.request` 读平台数据，不需要 `origins`。
- `hotkeys[].id` 建议与运行时 `host.hotkey.register` 的 `id` 保持一致；`hotkeys` 本身不会注册热键。
- `settings.schema` 是给人看与插件自用的约定，宿主不渲染；真正保存位置是 `host.kv`（按插件 + 当前用户隔离）。避免在 schema 里写 `0.5` 这样的浮点数（会被严格 JSON 校验拒绝）。
- 声明了 `window`/`overlay` 却只想要其中一部分时，删掉未用项；没有 `sidebar` 的插件不会出现在 rail，用户无法从主界面直接点开它（见 [界面与驻留区](surfaces-and-ui.md)）。

## 常见校验问题与修复

客户端安装时会先做严格 JSON 解析，再做字段语义校验；出错时界面通常只显示通用失败提示。作者可用 [构建、校验与测试](testing.md) 的 `tools/check_plugin.py` 按公开规则自检。下表按「现象 → 常见原因 → 修复」列出常见项。

### 严格 JSON

| 现象 | 常见原因 | 修复 |
|---|---|---|
| 提示 manifest 编码或 BOM 问题 | 文件开头带 UTF-8 BOM（常见于 Windows 记事本/部分编辑器），或不是合法 UTF-8 | 另存为「UTF-8（无 BOM）」；用 UTF-8 重新保存 |
| 提示 manifest 语法错误 | JSON 语法错误、注释、尾随逗号、尾随内容、`NaN`/`Infinity` | 用 JSON 校验器检查；不能有注释与尾随逗号 |
| 提示顶层必须是对象 | 顶层是数组/字符串/数字 | 顶层必须是 `{ ... }` |
| 提示存在重复键 | 同一对象里键重复（任意嵌套层） | 删除重复键；JSON 不会「后者覆盖」 |
| 提示不允许浮点数 | 出现浮点数：`30.0`、`1e3`、`0.5`、版本号写成数字 `1.0` 等 | 版本号写字符串；数值改整数；需要小数就改用字符串/整数单位（如毫秒） |
| 提示整数超出范围 | 整数绝对值超过 `2^53−1` | 改用字符串或其他表示 |
| 提示字符串含控制字符或非法 Unicode | 含禁止的控制字符（含 `\u0001` 形式），或含孤立代理项（非法 `\uD800` 之类） | 删除控制字符或改成普通文本；修正为合法 Unicode 文本 |
| 提示 manifest 过大 | manifest 原始字节 > 1 MiB | 精简 `settings.schema` 等大块内容 |

### 字段语义

| 现象 | 常见原因 | 修复 |
|---|---|---|
| 提示缺少必填字段 | 缺少 `id`、`name`、`version`、`apiVersion`、`entry`；或 `surfaces.*[i]`、`hotkeys[i]`、`publisher` 缺少 `id` | 补齐 `id` / `name` / `version` / `apiVersion` / `entry` 等 |
| 提示字段类型不对 | `version` 写成数字、`name` 写成数组、`capabilities` 不是字符串数组、`surfaces.window` 不是数组等 | 按字段表改为正确类型 |
| 提示名称或元数据不合法 | `name` 为空/仅空白或超过 128 字符；`description`/`author`/`license` 非字符串 | 给 `name` 一个 ≤128 字符的非空值；元数据字段写字符串 |
| 提示插件 `id` 不合法 | `id` 含空格、中文或 `[A-Za-z0-9._-]` 以外的字符，首字符不是字母/数字，含 `..`，以 `.` 结尾，超过 128 字符，或是 Windows 保留设备名 | 使用 `[A-Za-z0-9._-]`、首字符为字母/数字的 1–128 位标识符，如 `com.yourname.plugin` |
| 提示版本号不合法 | 不是合法 SemVer 2.0.0 或超过 64 字符（常见：`1.0`、`v1.0.0`、`1.0.0.0`） | 改为 `MAJOR.MINOR.PATCH`，如 `1.0.0`；预发布/构建元数据用 `-`/`+` |
| 提示 `apiVersion` 不支持 | `apiVersion` 不是 `"1.0"` | 改为字符串 `"1.0"` |
| 提示 `schemaVersion` 不支持 | `schemaVersion` 存在但不是 `"1.0"` | 删除或改为 `"1.0"` |
| 提示 `minClientVersion` 不合法 | 不是合法 SemVer 或过长 | 改为 SemVer 字符串，如 `"1.0.0"` |
| 提示客户端版本过低 / 不满足最低客户端版本 | 当前客户端版本低于 manifest 的 `minClientVersion`（SemVer 强制比较） | 升级 YBBubble 客户端到 ≥ `minClientVersion` 后再安装/更新；或按兼容性下调该字段 |
| 提示 `publisher` 不合法 | `publisher` 写成字符串 `"official"`、缺 `id`、`id` 为空/仅空白 | 改为对象 `{ "id": "example" }`，`id` 非空；不要把 `publisher` 当认证 |
| 提示 `entry` 不合法 | `entry` 为空、含反斜杠/冒号/`?`/`#`/控制字符、以 `/` 开头或结尾、含空段/`.`/`..` | 写成 `ui/index.html` 这样的规范化相对路径 |
| 提示入口不在 `ui/` 下 | `entry` 不在 `ui/` 下（如 `index.html`、`app/index.html`、`ui`） | 放到 `ui/` 下并写成 `ui/...` |
| 提示 `ui.dir` 不合法 | `ui.dir` 不是 `"ui"` / `"ui/"` | 改为 `"ui/"` 或删除 `ui` 字段 |
| 提示 `icon` 不合法 | `icon` 不是 string/null、为空、路径非法（绝对路径、`..`、反斜杠、`?`/`#`、不在 `ui/` 下、含保留名等） | 写成 `ui/icon.svg` 这样的合法路径，或删除 `icon` |
| 提示图标格式不支持 | `icon` 扩展名不在 `.svg/.png/.webp/.ico` | 换格式或改回受支持扩展名 |
| 提示图标缺失或过大 | 声明了 `icon` 但包内没有该文件；或解压后/压缩后 > 256 KiB | 放入图标文件并压缩到 256 KiB 以内；或删除 `icon` 使用插件名首字符回退 |
| 提示能力列表不合法 | `capabilities` 有未知项或重复项 | 只使用 5 个枚举值且不重复 |
| 提示平台范围列表不合法 | `platformScopes` 有未知项或重复项 | 只使用 3 个枚举值且不重复 |
| 提示事件列表不合法 | `events` 有未知 topic 或重复项 | 只使用 4 个枚举值且不重复 |
| 提示 origin 不合法 | origin 不是精确小写 `https://host`，或含端口/路径/通配/IP/本地主机；单条过长；超过 8 条；重复 | 按「`origins` 的精确规则」修正；不需要直连就留空数组 |
| 提示热键声明不合法 | 热键 `id` 不是安全标识符或重复；`hotkeys[].default` 为空、超过 64 字符或含控制字符 | `id` 用 `[A-Za-z0-9._-]`、1–64 位且唯一；`default` 写成如 `"Ctrl+Alt+Shift+H"` 的非空短字符串 |
| 提示驻留区声明不合法 | 驻留区 `id` 非法或同一 kind 内重复；overlay `interaction.default` 取值非法 | 改为安全标识符并去重；不同 kind 可同名；`interaction.default` 只使用 `click-through` / `interactive` |
| 提示入口文件不存在 | `entry` 指向的文件不在包内（或只有同名目录、大小写不一致） | 确保 ZIP 内存在完全一致的路径；大小写敏感 |
| 提示缺少 `manifest.json` | ZIP 根没有 `manifest.json` | 把 `manifest.json` 放到 ZIP 根，文件名全小写 |

!!! note "去哪里看具体原因"
    客户端「安装本地插件」对话框只向普通用户展示普通文案（例如「插件包校验失败，请确认文件完整后重试」），不会直接列出具体分类。定位具体原因请用 [构建、校验与测试](testing.md) 的 `tools/check_plugin.py`，它按公开规则给出便于定位的分类标签；包布局、路径、大小、可执行扩展名等问题见 [插件包结构](package-format.md)。

## 三个容易误解的点

1. **`author` / `publisher` 只是元数据，不是认证。** 官方市场的发布者展示由 YBBubble 官方团队管理（默认「官方」，可按规则设置展示名）；「已认证」来自官方团队上传与平台统一托管。本地安装包始终显示「未认证」。不要用 `"official"` 或「官方」字样暗示身份。
2. **平台签名不在 ZIP 里。** 不要放 `signature.json`，也不要尝试自签或走任何「签名上架」流程——这些入口不存在。官方市场由官方团队上传最终 ZIP，由平台统一托管与签名；作者只需提交原始 ZIP。详见 [发布与上下架](publishing.md)。
3. **`logic` 与 `logic/**` 是预留，不执行。** 当前只有纯 UI 插件：页面关闭后就没有代码在运行（`window`/`overlay` 隐藏时页面仍存活，但也不是后台服务）。没有原生插件、后台进程或平台侧扩展 API。

相关页面：[插件包结构](package-format.md) · [界面与驻留区](surfaces-and-ui.md) · [权限、安全与沙箱](permissions-and-security.md) · [Host Bridge API](../reference/host-bridge.md) · [平台只读 API](../reference/platform-api.md) · [构建、校验与测试](testing.md) · [发布与上下架](publishing.md)
