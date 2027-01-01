# Host Bridge API（`window.ybbubbleHost`）

> 适用版本：插件 API 1.0（`apiVersion: "1.0"`）· 平台 OpenAPI 1.49.0 · YBBubble 桌面客户端当前正式版 · 最后核对 2027-01-02。

本页是插件界面里 `window.ybbubbleHost` 的完整参考：宿主在什么时机注入、通用调用约定、每个方法与参数/返回/错误，以及能力声明、降级与兼容性建议。平台账号数据接口见 [平台只读 API](platform-api.md)；清单里的 `capabilities`、`platformScopes`、`events`、`hotkeys` 声明见 [manifest.json 参考](../guide/manifest.md) 与 [权限、安全与沙箱](../guide/permissions-and-security.md)。

## 注入与可用性

- **注入时机**：宿主在创建插件界面的同时注入 `window.ybbubbleHost`，早于你页面里的脚本执行。`sidebar`（右侧栏，主窗口内的同层沙箱 iframe）与 `window`、`overlay`（独立 WebView）使用同一套 Host API、同一套权限门。
- **侧栏 iframe 无需特殊处理**：在侧栏里仍然直接写 `window.ybbubbleHost.*`。宿主注入的桥脚本会把调用透明代理到主窗口与宿主侧；你不需要、也不应该自己写 `postMessage`、`fetch` 或访问宿主内部对象。`getContext().surface` 会返回 `"sidebar"`。
- **只读对象**：`window.ybbubbleHost` 是冻结的只读对象，页面不能修改、替换或伪造它；身份（插件 ID、版本、驻留区、实例）完全由宿主按当前界面决定，调用参数里传 `pluginId` 之类字段没有作用。
- **普通浏览器没有宿主**：直接用浏览器打开 `ui/index.html`、或用静态服务器预览时，`window.ybbubbleHost` 不存在，页面也拿不到宿主能力（通知、热键、文件、音频、平台数据等）。此时应展示降级/空态，**不要伪造数据**，也不要误以为安装后的客户端里同样不可用。
- **回调不走参数**：`kv.onChange`、`events.subscribe`、`hotkey.register` 的回调函数由桥脚本在本地登记，不会随 RPC 发送给宿主。宿主通过内部的推送机制把事件送进页面；该机制**不是插件 API**，请不要调用、覆写或依赖它来模拟事件。
- **旧宿主降级**：不同客户端版本可能缺少较新的方法（例如 `surface.*`、`kv.onChange`、`events.*`）。调用前用 `typeof` 判断；如果宿主返回 `NOT_IMPLEMENTED`，按“当前客户端不支持”处理并降级，不要崩溃或反复重试。

```js
// 推荐：先做宿主检测，再逐项探测要用到的方法。
function detectHost() {
  const host = typeof window !== "undefined" ? window.ybbubbleHost : undefined;
  if (!host || typeof host !== "object") {
    return { ok: false, reason: "NO_HOST" }; // 浏览器静态预览
  }
  const missing = [];
  if (typeof host.platform?.request !== "function") missing.push("platform.request");
  if (typeof host.kv?.get !== "function" || typeof host.kv?.set !== "function") missing.push("kv");
  if (missing.length > 0) {
    return { ok: false, reason: "INCOMPLETE_HOST", missing };
  }
  return { ok: true, host };
}

const detected = detectHost();
if (!detected.ok) {
  // 在页面里显示“请在 YBBubble 客户端中打开”；禁用依赖宿主能力的按钮
} else {
  const ctx = await detected.host.getContext(); // { pluginId, version, surface, instanceId, surfaceId? }
  console.log("running in", ctx.surface, ctx.instanceId);
}
```

!!! warning "不要绕过宿主"
    插件页面运行在沙箱中，CSP 只允许加载包内资源；没有宿主时不要尝试直连平台、读取本地文件或用其他对象调用宿主能力。所有受支持的系统能力与平台数据都必须经过 `window.ybbubbleHost`。

## 通用约定

### 返回值与 Promise

所有方法都返回 `Promise`。成功时 resolve 为对应结果（对象、数组、字符串或 `null`，见各方法）；失败时 **reject 一个普通对象**（不是 `Error` 实例）：

```js
{
  code: "RATE_LIMITED",      // 机器可读错误码，大写下划线；按它分支
  message: "……",             // 面向用户/排障的中文说明，不要用来做逻辑判断
  details: {                 // 可选对象；无细节时省略
    reason: "RATE_LIMITED",  // 稳定细分原因（各方法小节列出常见值）
    // ……方法相关的安全元数据（scope、limitPerMinute、timeoutMs 等）
  },
  retryAfter: 12             // 可选：仅限流类错误，建议等待秒数；与 details.retryAfter 同值
}
```

- `details` 可能是 `undefined`，读取时用 `err.details?.reason`。
- 建议把任何非结构的 rejection 归一化成 `{ code: "UNKNOWN", message: String(err) }` 再展示，避免页面脚本因未捕获异常中断。
- **只有平台只读代理会把上游普通 HTTP 业务状态作为正常结果返回**（`{ status, data }`，如 403/404/429/5xx）。注意例外：未登录/凭证失效 reject `TOKEN_EXPIRED`；普通过期 401 由宿主自动刷新重试；账号吊销、强制下线、强制升级等平台控制信号由宿主接管并返回结构化错误，而不是普通 401 body。其它方法在业务失败时一律 reject。详见 [平台只读 API](platform-api.md)。

### 参数与身份

- 参数必须能 `JSON.stringify`（不要传函数、循环引用、`BigInt` 等）。`undefined` 字段会被序列化丢弃：要表达“空值”请显式传 `null`（特别是 `kv.set(key, null)`）；`kv.set(key, undefined)` 会因缺少 `value` 字段而得到 `INVALID_ARGUMENT`。
- 调用者身份由宿主按当前界面解析；你不需要、也无法在参数里声明插件 ID 或版本。每个插件只能读写自己的 KV/数据目录、自己的驻留区实例。
- 只传本页列出的字段。`platform.request` 明确拒绝额外字段（如 `headers`）；其它方法对未知字段通常忽略，但不要依赖这一点。
- 字符串长度限制中，`notify.send` 的 100/500 与 `openExternal` 的 2048 按 **Unicode 码点**计数（`Array.from(text).length` / `[...text].length`）；用 `String.length`（UTF-16 码元）会把 emoji 等算多。文件与 KV key 的长度按字节/ASCII 字符计。

### 关键限制速查

| 项目 | 限制 |
|---|---|
| `notify.send` | `title` ≤ 100 个 Unicode 码点；`body` ≤ 500 个；没有频率限制，但受用户通知偏好约束 |
| `openExternal` | 仅 `https://`；URL ≤ 2048 个 Unicode 码点；不能含空白、控制字符、反斜杠或 userinfo |
| `dialog.openFiles` | 最多 4 个文件；单文件 ≤ 16 MiB；`multiple` 默认 `false`；只读、返回 base64 |
| `fs.*` | 仅插件专属数据目录内的相对 POSIX 路径；单次读/写 ≤ 64 MiB（传输上限，不是总配额） |
| `audio.play` | 仅本地 WAV/MP3/OGG；来源只能是 `plugin-data` 或 `plugin-asset`；每插件同时一个播放实例 |
| `kv.*` | key `[A-Za-z0-9._-]{1,128}`；值为任意 JSON；无配额、明文存储 |
| `platform.request` | 一次调用计 1 次额度；宿主按 60 次/分钟/插件限流；只允许 9 条只读端点；单次上游超时默认 5 秒、响应 ≤ 8 MiB |
| `surface.open` | 只能打开本插件 manifest 已声明的驻留区；单插件 16 个实例、全应用 48 个实例上限 |
| `surface.setUnread` | `count` 为 0–9999 的整数；只能设置调用方当前驻留区自身 |
| `events.subscribe` | 只能订阅 manifest `events` 中声明的 4 个本地事件主题之一；语音频道/成员事件有约 250 ms 节流合并 |
| `hotkey.register` | `id` 为 1–64 位 `[A-Za-z0-9._-]`；`purpose` ≤ 200 字符；chord 至少一个修饰键；冲突由宿主统一仲裁 |
| `log` | `message` 超过 512 字符会被截断；`fields` 必须是对象且内容不会记录 |

### 常见错误码

| `code` | 含义 | 常见 `details.reason` |
|---|---|---|
| `INVALID_ARGUMENT` | 参数类型、结构或取值非法 | `TITLE_TOO_LONG`、`BODY_TOO_LONG`、`MISSING_TITLE`、`INVALID_KEY`、`INVALID_PREFIX`、`EMPTY_PATH`、`INVALID_ENCODING`、`INVALID_UTF8`、`INVALID_BASE64`、`INVALID_ACCEPT`、`INVALID_UNREAD_COUNT`、`UNSUPPORTED_AUDIO_OPTION` 等 |
| `CAPABILITY_NOT_DECLARED` | manifest 未声明该能力或事件主题 | `CAPABILITY_NOT_DECLARED`（附 `details.capability`）；事件为 `EVENT_NOT_DECLARED`（附 `details.topic`） |
| `SCOPE_NOT_GRANTED` | 平台只读范围未声明或安装时未授权 | `SCOPE_NOT_DECLARED`、`SCOPE_NOT_GRANTED`（附 `details.scope`） |
| `PERMISSION_DENIED` | 宿主拒绝：功能未启用、调用方不是已登记界面、目标不在允许范围、插件被停用、驻留区未声明等 | `PLUGINS_DISABLED`、`PLUGIN_DISABLED`、`UNKNOWN_SURFACE`、`PLATFORM_TARGET_NOT_ALLOWED`、`SURFACE_NOT_DECLARED`、`SURFACE_LIMIT_REACHED`、`PLUGIN_VERSION_CHANGED`、`METHOD_NOT_ALLOWED`、`INVALID_CALLER` |
| `RATE_LIMITED` | 平台调用超过宿主 **60 次/分钟/插件** | `RATE_LIMITED`；`details.limitPerMinute` 与 `retryAfter` 秒 |
| `TOKEN_EXPIRED` | 当前用户未登录或登录已失效，宿主无法代发平台请求 | `NOT_AUTHENTICATED`（`details.reason`） |
| `SESSION_CHANGED` | 会话代次已变更：发生登出、切换账号、会话被替换/撤销或强制下线，当前页面属于旧会话代次 | `details.reason` 同为 `"SESSION_CHANGED"`；停止所有操作、定时器与自动刷新，提示「会话已结束或切换，请重新打开面板」；不要重试或试图复用旧状态 |
| `UPSTREAM_ERROR` | 平台代理的上游传输、凭据换取或配置异常（换票临时故障属可重试的上游问题，不等于退出登录） | `TIMEOUT`、`NETWORK`、`RESPONSE_TOO_LARGE`、`TRANSPORT_UNAVAILABLE`、`TOKEN_UNAVAILABLE`（换票临时故障，指数退避重试）、`TOKEN_NETWORK`（换票网络失败，退避重试）、`TOKEN_INVALID`、`PLATFORM_NOT_CONFIGURED`、`PLATFORM_PROXY_UNAVAILABLE`（`details.reason`） |
| `NOT_FOUND` | 资源不存在：文件、热键对应实例、驻留区实例等 | `SURFACE_NOT_FOUND`、`SURFACE_WINDOW_MISSING`、`PLUGIN_NOT_INSTALLED`、`PLUGIN_PACKAGE_MISSING`、`FILE_UNAVAILABLE` 等 |
| `PATH_OUT_OF_SCOPE` | `fs.*` 路径越界/非法，或 `audio.play` 路径越界 | `PARENT_TRAVERSAL`、`ABSOLUTE_PATH`、`SYMLINK`、`AUDIO_PATH_*` 等（见对应小节） |
| `FILE_TOO_LARGE` | 文件选择或文件读写超过上限 | `READ_TOO_LARGE`、`WRITE_TOO_LARGE` 等，附 `details.limitBytes` |
| `TOO_MANY_FILES` | 文件选择数量超过上限 | 附 `details.selected`、`details.max` |
| `HOTKEY_CONFLICT` | 热键被占用、属于保留组合，或与客户端语音 PTT 冲突 | `details.source` 为 `plugin`、`system`、`reserved`（附 `details.chord` 等）；与语音 PTT 键冲突时 `details.reason` 为 `"PTT_CONFLICT"` |
| `INVALID_URL` | `openExternal` 的 URL 不合规 | `EMPTY_URL`、`URL_TOO_LONG`、`INVALID_CHARACTER`、`NON_HTTPS_SCHEME`、`MISSING_AUTHORITY`、`USERINFO_NOT_ALLOWED`、`INVALID_HOST`、`INVALID_PORT`、`MISSING_URL` |
| `STORAGE_ERROR` | 本地 KV 读写失败或数据损坏 | `CORRUPT_KV`、`IO` 等 |
| `INTERNAL_ERROR` | 宿主内部或系统后端失败（存储服务未就绪、通知/外链/音频/文件选择后端失败等） | `NOTIFICATION_BACKEND_FAILED`、`OPEN_EXTERNAL_FAILED`、`AUDIO_*`、`FILE_*`、`HOTKEY_BACKEND_*` 等 |
| `NOT_IMPLEMENTED` | 方法已定义，但当前宿主/版本未实现 | 附 `details.method` |
| `BRIDGE_ERROR` | 页面侧兜底：桥返回值无法解析、桥调用函数异常等 | — |

!!! tip "先看 `code`，再看 `details.reason`"
    同一 `code` 下不同 `reason` 的恢复方式不同。例如 `TOKEN_EXPIRED` 与 `UPSTREAM_ERROR/TOKEN_UNAVAILABLE` 都意味着暂时拿不到平台凭据，但前者应引导重新登录；`INVALID_ARGUMENT/TITLE_TOO_LONG` 应让用户改短标题，而 `INVALID_ARGUMENT/MISSING_TITLE` 是调用方漏传字段。`message` 只用于展示。

## 生命周期与上下文

| 方法 | 参数 | 成功返回 |
|---|---|---|
| `host.ready()` | 无 | `{ pluginId, version, surface, instanceId, surfaceId }` |
| `host.getContext()` | 无 | 同上；两者等价，任选其一（推荐 `getContext()`） |

返回字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `pluginId` | string | 当前插件 manifest 的 `id` |
| `version` | string | 当前生效版本（SemVer） |
| `surface` | string | `"sidebar"`、`"window"` 或 `"overlay"` |
| `instanceId` | string | 当前实例 ID：侧栏恒为 `"default"`；`window`/`overlay` 单开时通常为 `"default"`，`multiOpen: true` 时通常为 `"1"`、`"2"`……，或打开时显式传入的 `instanceId` |
| `surfaceId` | string \| null（可选） | 当前 surface 在 manifest 中声明的 `id`：sidebar 填对应 sidebar 声明 id（如 `"main"`、`"control"`），原生 window/overlay 填其声明 `id`，未知时为 `null`；旧客户端可能不含此字段（按可选处理） |

- `surface` + `surfaceId` 共同定位「当前是哪一个声明项」：同一插件声明多个 sidebar（都加载同一个 `entry`）时，用 `surfaceId` 区分并渲染对应侧栏视图。
- `getContext()` 只提供宿主上下文，**不返回**当前登录用户、角色、token 或其他账号信息。需要账号摘要时调用平台只读接口 `GET /me`（见 [平台只读 API](platform-api.md)）；未登录时该调用会失败，请按未登录处理。
- `ready()` / `getContext()` 不需要声明任何能力，也不受 `capabilities` 约束；会话代次失效（如登出后旧页面未销毁）时同样可能返回 `SESSION_CHANGED`。

```js
const context = await window.ybbubbleHost.getContext();
// 例：{ pluginId: "official.sample-sidebar-api", version: "1.0.0", surface: "sidebar", instanceId: "default", surfaceId: "main" }
```

## 日志：`host.log(level, message, fields?)`

| 参数 | 类型 | 说明 |
|---|---|---|
| `level` | string | `"debug"`、`"info"`、`"warn"`、`"error"` 之一 |
| `message` | string | 必填；超过 512 个字符的部分会被截断 |
| `fields` | object（可选） | 必须是对象；记录时只标记“存在对象”，**内容不会输出** |

- 成功 resolve `null`；`level` 非法、缺少 `message`、`fields` 不是对象 → `INVALID_ARGUMENT`。
- 日志写入客户端本地运行日志，用于排查问题；不上传到平台，也不会出现在用户界面里，**不保证持久保留**，当前没有日志查询 API。
- 只把日志当作调试辅助：不要依赖它落盘或向用户传达必要信息；`fields` 的内容不会被记录，关键上下文请写进 `message` 或自行展示。
- **脱敏**：不要记录 token、Cookie、账号凭据、完整 URL 查询串、文件内容、base64、角色名、用户 ID 等敏感/个人数据。参考官方样例的做法：只记状态码、错误码、计数与阶段名。

```js
await host.log("info", "refresh done", { calls: 4, surface: context.surface });
// 出错时也不要影响主流程（日志失败不应打断业务）
try { await host.log("warn", "notify skipped", { reason: "DND" }); } catch (_) {}
```

## KV 存储：`host.kv.*`

KV 是宿主提供的插件主存储，用于保存偏好、轻量状态等。它按 **`pluginId` + 当前用户**隔离：同一个插件的所有驻留区（侧栏、窗口、浮层）在同一用户下共享同一命名空间；不同插件、不同用户互不可见；未登录时使用 guest 命名空间。切换账号后命名空间随之切换（旧页面本身也因会话代次变更收到 `SESSION_CHANGED`，不应继续跨账号写入）。

侧栏 iframe 运行在 `sandbox="allow-scripts"` 的 **opaque origin** 下，`localStorage`/`sessionStorage`/IndexedDB 均不可用（访问抛 `SecurityError`）；所有驻留区持久化与跨实例共享请统一使用本节的 `host.kv.*`（方法：`get` / `set` / `delete` / `list` / `clear` / `onChange`），不要依赖浏览器 Web Storage。

| 方法 | 参数 | 成功返回 | 说明 |
|---|---|---|---|
| `host.kv.get(key)` | `key`：string | 任意 JSON 值，或 `null` | key 不存在与值为 `null` 都返回 `null` |
| `host.kv.set(key, value)` | `key`：string；`value`：任意 JSON（含 `null`） | `null` | 新增或覆盖；`value` 字段不能缺省（`undefined` 不会被发送） |
| `host.kv.delete(key)` | `key`：string | `null` | 不存在也成功 |
| `host.kv.list(prefix?)` | `prefix`：string（可选，空字符串等同省略） | `string[]` | 返回匹配前缀的 key，按字典序 |
| `host.kv.clear()` | 无 | `null` | 清空当前插件 + 当前用户的全部 key（不动其他用户/插件） |
| `host.kv.onChange(cb)` | `cb`：`(payload) => void` | `null` | 订阅同插件其他驻留区的变更；每个驻留区调用一次即可 |

- **key 规则**：`[A-Za-z0-9._-]{1,128}`；`prefix` 为空或最多 128 位同字符集。非法 → `INVALID_ARGUMENT`（`details.reason` 为 `INVALID_KEY` 或 `INVALID_PREFIX`）。
- **值规则**：任意 JSON 值——字符串、数字、布尔、对象、数组、`null`。不支持 `undefined`、函数、`Date` 等非 JSON 值（请先转成 ISO 字符串/时间戳）。
- **持久化**：写入是原子的（临时文件 + 替换），重启客户端后保留；宿主串行处理同一命名空间的读写。**无配额、默认明文**保存于插件私有目录；不做跨设备同步。**不要存 token、密码等敏感凭据**——插件没有 secrets API；KV 也可能被用户在客户端清除。
- **`kv.clear()` 与损坏恢复**：命名空间文件损坏时读写返回 `STORAGE_ERROR`（`details.reason: "CORRUPT_KV"`）。此时可提示用户清除插件数据，或由插件在确认后调用 `kv.clear()` 删除损坏的命名空间文件以恢复可用（该命名空间内已有数据会丢失；清空损坏文件不会触发变更事件）。
- 停用/卸载插件即无法再调用；卸载时默认保留插件数据，卸载确认框可勾选「同时清除插件数据」；当前客户端没有单独的存储占用查看/清理入口（清除数据只能在卸载时勾选，或由插件调用 `host.kv.clear()` / `host.fs.delete(...)`）。详见 [权限、安全与沙箱](../guide/permissions-and-security.md#storage)。

### `kv.onChange` 的推送语义

回调参数 `payload` 形状：`{ key, oldValue?, newValue?, kind }`。

| 操作 | `kind` | `oldValue` | `newValue` |
|---|---|---|---|
| `set` 新 key | `"created"` | 省略 | 新值（若值为 `null`，字段为 `null`） |
| `set` 已有 key 且值不同 | `"updated"` | 旧值 | 新值 |
| `set` 已有 key 且值相同 | 不产生事件 | — | — |
| `delete` 已有 key | `"deleted"` | 旧值 | 省略 |
| `delete` 不存在的 key | 不产生事件 | — | — |
| `clear()` 含有 N 个 key | 每个 key 一条 `"deleted"`（按 key 字典序） | 各 key 旧值 | 省略 |
| `clear()` 空命名空间 | 不产生事件 | — | — |
| 宿主清除该插件数据 | 各 key 一条 `"deleted"` | 旧值 | 省略 |

- **自身写入不回推**：当前驻留区调用 `set`/`delete`/`clear` 触发的变化不会推回当前页面；同插件的其他驻留区（同用户）会收到。官方样例因此在写成功后自行更新本地状态，不要等 `onChange` 再刷新自己。
- `oldValue` / `newValue` 可能本身就是 `null`；判断“有没有这个字段”请用 `"newValue" in payload`，不要用真假值。
- 事件不跨插件、不跨用户；不保证网络/进程重启期间的离线补发。启动时先 `kv.get` 读初始值，再订阅 `onChange`（顺序也可以反过来，但要有去重/幂等处理）。
- 每个驻留区在宿主侧只保留一个订阅；在页面里重复调用 `onChange(cb)` 会重复登记页面回调。请在启动时调用一次，回调里自行 `try/catch`（回调抛出的异常会被桥吞掉，不影响宿主）。
- 事件异步送达；页面隐藏/窗口最小化时 WebView 仍存活，订阅继续生效；驻留区关闭或页面卸载后订阅随之结束，重新打开后需要重新订阅。

```js
const host = window.ybbubbleHost;
const PREF_KEY = "prefs.v1";

async function loadPrefs() {
  const stored = await host.kv.get(PREF_KEY);          // 缺失 / null → null
  const prefs = stored && typeof stored === "object" ? stored : { compact: false };
  return prefs;
}

async function savePrefs(next) {
  await host.kv.set(PREF_KEY, next);                   // 写入当前用户命名空间
}

await host.kv.onChange((payload) => {
  try {
    if (payload.key !== PREF_KEY) return;
    if (payload.kind === "deleted" || !("newValue" in payload)) {
      // 重置为默认值；不要自动覆盖用户正在编辑的表单
      return;
    }
    // 同插件另一个驻留区更新了偏好：同步到当前页面
    applyPrefs(payload.newValue);
  } catch (err) {
    host.log("warn", "kv change handler failed", { reason: String(err && err.code || err) });
  }
});
```

## 插件专属数据目录：`host.fs.*`

`host.fs.*` 是插件自己的文件存储，根目录是当前插件在本机的数据目录（Windows 下为 `%APPDATA%\YBBubble\plugins\<插件ID>\data`，其它平台为对应的 YBBubble 应用数据目录）。**只能传相对 POSIX 路径**，宿主负责解析根目录；页面不能拼绝对路径，也不能访问其他插件或系统文件。

| 方法 | 参数 | 成功返回 |
|---|---|---|
| `host.fs.readFile(path, options?)` | `path`：string；`options.encoding`：`"utf8"`（默认）或 `"base64"` | `{ data, encoding, size }`；`data` 为文本或带填充的标准 Base64，`size` 为原始字节数 |
| `host.fs.writeFile(path, data, options?)` | `path`：string；`data`：string；`options.encoding`：`"utf8"`（默认）或 `"base64"` | `{ bytesWritten, atomic }`；`bytesWritten` 为解码后的字节数；`atomic` 当前恒为 `true` |
| `host.fs.list(path?)` | `path`：string（省略或空字符串 = 数据根） | `[{ name, type, size }]`；`type` 为 `"file"` 或 `"dir"`，`size` 对目录为 `0`；按名称字典序 |
| `host.fs.mkdir(path)` | `path`：string | `null`；递归创建、已存在时幂等 |
| `host.fs.delete(path)` | `path`：string | `{ deleted: boolean }`；文件、目录（递归）均可删；不存在返回 `{ deleted: false }` |

- **读/写上限**：单次读取或写入 ≤ **64 MiB**（默认；传输上限，不是总配额，宿主不提供插件侧配额查询）。读取超限返回 `FILE_TOO_LARGE`（`details.reason: "READ_TOO_LARGE"`、`limitBytes`、`actualBytes`）；写入超限同理（`WRITE_TOO_LARGE`）。`writeFile` 会自动递归创建根目录内的父目录。
- **编码**：`utf8` 是严格 UTF-8；读取非 UTF-8 的二进制文件会得到 `INVALID_ARGUMENT`（`INVALID_UTF8`），请改用 `base64` 读取。`base64` 使用标准带 `=` 填充的 Base64；非法编码 → `INVALID_ARGUMENT`（`INVALID_BASE64`）；`encoding` 只能是 `utf8` 或 `base64`（`INVALID_ENCODING`）。
- **路径规则**（违规通常返回 `PATH_OUT_OF_SCOPE`，`details.reason` 给出细分）：
    - 必须是相对 POSIX 路径：不能以 `/` 开头，不能含 `\`、盘符（`C:`）或任意 `:`；
    - 不能含 `.`、`..`、空组件（`a//b`、尾随 `/`）、尾部点或空格、NUL/控制字符、`< > " | ? *`、Windows 保留设备名；
    - 单组件 ≤ 255 个 UTF-16 码元，路径 ≤ 1024 字节、≤ 64 层；
    - 不能删除数据根（`delete("")` → `PATH_OUT_OF_SCOPE` / `ROOT_PROTECTED`）；空路径传给读/写/列/建目录 → `INVALID_ARGUMENT` / `EMPTY_PATH`；
    - 宿主**不跟随符号链接/junction**：路径中任一段是链接 → `PATH_OUT_OF_SCOPE`（`SYMLINK`）；`list` 遇到链接子项会整体拒绝；`delete` 对链接只解除链接本身，不删目标。
- **常见业务错误**：读取/列出不存在的路径 → `NOT_FOUND`；`list` 目标是文件、`readFile` 目标是目录、`mkdir` 目标是文件 → `INVALID_ARGUMENT`（`NOT_A_DIRECTORY` / `IS_DIRECTORY`）；I/O 失败 → `STORAGE_ERROR`（`details.reason: "IO"`）。
- 路径违规的 `details.reason` 常见取值：`ABSOLUTE_PATH`、`BACKSLASH`、`DRIVE_PREFIX`、`COLON`、`DOT_COMPONENT`、`PARENT_TRAVERSAL`、`EMPTY_COMPONENT`、`TRAILING_DOT_OR_SPACE`、`NUL_BYTE`、`CONTROL_CHARACTER`、`INVALID_CHARACTER`、`RESERVED_NAME`、`COMPONENT_TOO_LONG`、`PATH_TOO_LONG`、`TOO_MANY_COMPONENTS`、`ROOT_PROTECTED`、`SYMLINK`、`OUTSIDE_ROOT`。官方样例**不会**在 UI 侧自行判断越界后拼路径，而是把路径原样交给宿主、按返回的 `reason` 展示。
- 没有 `rename`、`copy`、`stat`、`exists` 等接口；需要时用 `readFile` / `list` / `delete` 组合。数据目录中的文件在卸载时默认保留；卸载确认框勾选「同时清除插件数据」才会清除，当前客户端没有单独的存储清理入口。

```js
const notesPath = "notes/demo.txt";

// 文本写入（自动创建 notes/ 父目录；原子替换）
const written = await host.fs.writeFile(notesPath, "hello", { encoding: "utf8" });
// → { bytesWritten: 5, atomic: true }

// 读取为文本
const file = await host.fs.readFile(notesPath, { encoding: "utf8" });
// → { data: "hello", encoding: "utf8", size: 5 }

// 二进制（例如音频文件）用 base64
const b64 = await host.fs.readFile("audio/demo.wav", { encoding: "base64" });
await host.fs.writeFile("audio/copy.wav", b64.data, { encoding: "base64" });

const entries = await host.fs.list("notes"); // [{ name: "demo.txt", type: "file", size: 5 }]
await host.fs.mkdir("notes/archive");        // null（幂等）
const deleted = await host.fs.delete(notesPath); // { deleted: true }
```

## 用户选择文件：`host.dialog.openFiles(options?)`

调用系统文件对话框，由用户主动选择文件，宿主**只读**返回内容；不写回、不保存路径、不上传。

| 参数 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `multiple` | boolean | `false` | 是否允许多选；`false` 时最多 1 个 |
| `accept` | string[] | 无 | 扩展名过滤，如 `["txt", "md", "json"]`；支持 `"wav"`、`".wav"`、`"*.wav"` 写法（大小写不敏感、去重）；最多 16 项、每项 ≤ 16 字符。只是系统对话框的过滤器，**不是安全边界** |

成功返回 `[{ name, size, mime?, dataBase64 }]`：

- `name`：文件名（basename，不含真实路径）；`size`：字节数；`mime`：按扩展名推断，未知时省略；`dataBase64`：文件内容的带填充标准 Base64。
- 用户取消 → 返回 `[]`（正常结果，不是错误）。
- 上限：默认最多 **4** 个文件、单文件 ≤ **16 MiB**；超限在读取前直接拒绝，不返回部分内容。

| 错误 | 说明 |
|---|---|
| `TOO_MANY_FILES` | 选择的文件数超过上限；`details` 含 `selected`、`max`、`multiple` |
| `FILE_TOO_LARGE` | 单文件超过上限；`details` 含 `index`、`name`、`sizeBytes`、`maxBytes`（不含路径） |
| `NOT_FOUND` | 选中的文件在读取前消失/不可访问（`details.reason: "FILE_UNAVAILABLE"`） |
| `INVALID_ARGUMENT` | `multiple` 非布尔、`accept` 非法（`INVALID_ACCEPT` / `ACCEPT_TOO_MANY`）、所选路径不是普通文件（`NOT_A_FILE`） |
| `INTERNAL_ERROR` | 读取失败（`FILE_READ_FAILED`）或对话框任务失败（`FILE_DIALOG_TASK_FAILED`） |
| `CAPABILITY_NOT_DECLARED` | manifest 未声明 `file.pickRead` 能力 |

- 需要 `capabilities` 声明 `file.pickRead`。
- 请在用户点击按钮时调用（不要页面加载即弹窗），并给按钮加防重入。文件内容可能较大（最大 16 MiB，base64 更大），拿到后优先做前缀预览/解析，不要整段渲染；用完及时释放引用。
- 结果不含真实路径，也不能写回原文件；如果需要保存副本，请写入 `host.fs.*` 或 `host.kv`（只保存必要数据）。

```js
// manifest.capabilities 需声明 "file.pickRead"
const files = await host.dialog.openFiles({ multiple: true, accept: ["txt", "json"] });
if (files.length === 0) {
  showStatus("已取消选择");
} else {
  for (const file of files) {
    // 只读预览；不要整段渲染超大文本
    preview(file.name, file.size, file.mime, file.dataBase64.slice(0, 512));
  }
}
```

## 系统通知：`host.notify.send({ title, body })`

发送一条系统通知。

- 参数：`title`、`body` 都必须为字符串；`title` ≤ **100** 个 Unicode 码点，`body` ≤ **500** 个 Unicode 码点（`Array.from(text).length` 计数）。宿主只校验类型和长度，不强制非空；建议在 UI 层要求非空。`icon`、`actions`、`onClick` 等字段不会生效。
- 成功返回 `{ id, skipped: false }`（`id` 形如 `notify-1`，是宿主进程内自增标识，仅用于日志/排障，不要持久化或跨重启比较）；被用户通知偏好跳过时返回 `{ skipped: true, reason }`，其中 `reason` 为 `"MASTER_DISABLED"`（总开关关闭）、`"DND"`（勿扰模式开启）或 `"PLUGIN_DISABLED"`（该插件的通知被关闭），优先级依次为 `MASTER_DISABLED` → `DND` → `PLUGIN_DISABLED`。
- **`skipped: true` 是正常结果，不是错误**：不要当失败处理、不要重试、不要回滚已经完成的保存操作；可以提示“通知已被系统/用户偏好跳过”。
- **不限频**：宿主不对通知做频率限制；但实际是否展示由用户的总开关、勿扰模式、单插件通知开关决定，插件无法绕过。当前通知没有图标、没有点击回调，也不能感知用户是否点击。
- 能力：`capabilities` 需声明 `notify.send`。建议同时在 manifest 的 `notifications` 中填写 `{ "enabled": true, "purpose": "……" }` 说明用途（仅用于安装/详情展示，不决定是否允许发送）。
- 错误：`CAPABILITY_NOT_DECLARED`；`INVALID_ARGUMENT` 且 `details.reason` 为 `TITLE_TOO_LONG` / `BODY_TOO_LONG` / `MISSING_TITLE` / `MISSING_BODY` / `INVALID_TITLE` / `INVALID_BODY`；系统通知后端失败 → `INTERNAL_ERROR`（`details.reason: "NOTIFICATION_BACKEND_FAILED"`）。通知失败不影响已保存的设置，不要因通知失败回滚业务状态。
- 隐私：通知会显示在操作系统通知中心，可能出现在锁屏/共享屏幕上，**不要放入 token、敏感个人信息或完整账号数据**。

```js
// manifest.capabilities 需声明 "notify.send"
try {
  const result = await host.notify.send({ title: "设置已保存", body: "新的偏好已生效。" });
  if (result && result.skipped) {
    // 正常跳过：MASTER_DISABLED / DND / PLUGIN_DISABLED
    showHint("通知已跳过：" + result.reason);
  } else if (result && result.id) {
    showHint("已发送：" + result.id);
  } else {
    showHint("宿主未返回通知 id，按已发送处理");
  }
} catch (err) {
  // 通知失败不回滚已保存的设置
  showHint("通知发送失败：" + (err && err.code || "UNKNOWN"));
}
```

## 全局热键：`host.hotkey.*`

宿主提供全局热键注册、统一冲突仲裁、用户改绑/禁用与触发推送。**manifest 中的 `hotkeys` 只是声明与默认键来源，宿主不会自动注册**；插件必须在运行时显式调用 `hotkey.register`（见官方 `sample-capabilities` 的做法）。

| 方法 | 参数 | 成功返回 |
|---|---|---|
| `host.hotkey.register(options)` | `{ id, default?, purpose?, handler? }` | 热键视图（见下表） |
| `host.hotkey.unregister(id)` | 热键声明 `id` | `{ id, removed, released }`；`removed`/`released` 为布尔（幂等：不存在 → `removed: false`） |
| `host.hotkey.list()` | 无 | 当前插件全部热键视图数组（含 `registered`、`disabled`、`conflict` 状态） |

**`register` 参数与返回**

- `id`：必填，1–64 位 `[A-Za-z0-9._-]`，对应 manifest `hotkeys[].id`；`default`：可选，默认组合键（如 `"Ctrl+Shift+F10"`）；`purpose`：可选，用途说明，≤ 200 字符/码点。`handler`：可选函数，**只在页面本地登记**，不会发给宿主；成功注册后宿主触发该热键时调用 `handler(payload)`。
- 返回的热键视图字段：`pluginId`、`id`、`binding`（当前生效的规范 chord；禁用或冲突时为 `null`）、`default`（manifest/注册默认值或 `null`）、`override`（用户改绑后的值或 `null`）、`enabled`（用户是否启用）、`state`（`"registered"` / `"disabled"` / `"conflict"`）、`purpose`（可选）、`conflict`（仅冲突时，含 `chord`、`source` 等）。
- **用户禁用**不是错误：`register` 仍 resolve，返回 `{ enabled: false, state: "disabled", binding: null }`，此时不会生效、也不会收到触发；UI 可显示“已被用户禁用”。
- **用户改绑**：`binding` 可能是用户覆盖后的组合键；不要拿 `default` 或固定 chord 判断是否可用，也不要假设 `binding` 等于 manifest 默认值。
- 已注册且生效绑定不同却用同一个 `id` 再次注册 → `INVALID_ARGUMENT`（`details.reason: "HOTKEY_ALREADY_REGISTERED"`，附 `binding`、`requested`）；请先 `unregister`，或让用户在宿主设置中改绑。相同绑定重复注册是幂等的。
- **触发**：注册成功后，宿主在该热键被按下时把 `{ pluginId, hotkeyId, chord }` 推给 **该插件所有已登记、且本地登记了该 `id` handler 的驻留区**。请用 `payload.hotkeyId` 匹配热键（`chord` 会因用户改绑变化）；只有按下事件，没有抬起事件。页面隐藏（窗口关闭只是隐藏，WebView 仍存活）时仍可收到触发。
- **多开去重**：`window`/`overlay` 若声明 `multiOpen: true`，不要在多个实例中各注册同一个热键——一次按键会触发所有登记了 handler 的实例，造成重复通知/重复播放。官方样例只在单实例侧栏注册热键，多开窗口只调用 `list()` 展示状态，并通过 `surface.open({ type: "sidebar", id: "main" })` 请求打开侧栏。若用户只打开独立窗口而侧栏从未加载，热键尚未注册，UI 应给出说明与“启用热键”入口。
- **冲突**：`register` reject `HOTKEY_CONFLICT`，`details` 通常含 `chord`、`source`（`"plugin"` 被其他插件/热键占用、`"system"` 被系统或其他应用占用、`"reserved"` 属于保留组合）、`pluginId`、`hotkeyId`；`plugin` 来源还含 `ownerPluginId`、`ownerHotkeyId`，`reserved` 来源含 `reservedReason`。**与客户端语音发言快捷键（PTT）冲突**：当组合键与当前语音 PTT 绑定相同时，`hotkey.register`（以及用户在宿主改绑插件热键）会被拒绝，错误码同为 `HOTKEY_CONFLICT`，`details.reason` 为 `"PTT_CONFLICT"`（message 明确提示与 PTT 冲突）；反向地，用户修改 PTT 绑定若撞上插件已注册热键也会被宿主拒绝。被拒条目会保留为 `state: "conflict"` 出现在 `hotkey.list()` 中；提示用户换组合键或到设置页调整。插件不能自行改绑或禁用热键。
- **chord 语法**：`Ctrl` / `Alt` / `Shift` / `Win` 至少一个修饰键 + 一个主键；主键支持 `F1`–`F12`、`A`–`Z`、`0`–`9`、`Space`、`Tab`、`Enter`、`Esc`、`Insert`、`Delete`、`Home`、`End`、`PageUp`、`PageDown`、`Up`、`Down`、`Left`、`Right`；大小写不敏感，修饰键顺序任意，规范化输出为 `Ctrl+Alt+Shift+Win+Key` 顺序。常见系统保留组合（如 `Alt+F4`、`Alt+Tab`、`Ctrl+Alt+Delete`、`Ctrl+Shift+Esc`、多数 `Win+*` 组合以及常用编辑快捷键）会以 `source: "reserved"` 被拒。
- 其它错误：`INVALID_ARGUMENT`（`INVALID_HOTKEY_CHORD`、`INVALID_DEFAULT`、`INVALID_HOTKEY_ID`、`INVALID_PURPOSE`、`MISSING_HOTKEY_ID`、`HOTKEY_CHORD_REQUIRED` 等）；`INTERNAL_ERROR`（`HOTKEY_BACKEND_UNAVAILABLE` / `HOTKEY_BACKEND_FAILED`）；`CAPABILITY_NOT_DECLARED`（未声明 `hotkey.global`）。
- **生效条件与释放**：插件全局热键在其**至少有一个存活 surface**（侧栏 tab 未关闭、window 或 overlay 存活）时有效；切到聊天/设置或折叠右栏只是隐藏侧栏 slot（不销毁 iframe），热键继续有效。当关闭最后一个侧栏 iframe 或释放某 surface 后，若该插件已无任何存活的 Bridge label / surface，宿主会**自动注销该插件全部全局热键并停止其音频**（不删除持久 KV 数据）。插件停用、卸载、更新、登出/切号/会话强制下线或关闭全局插件开关时同样释放全部热键。页面也可以主动 `unregister(id)`。建议在侧栏/主实例正常存活时保留注册，由宿主统一释放。

```json
// manifest.json（节选）：声明默认键与用途；仍需运行时 register
{
  "capabilities": ["hotkey.global"],
  "hotkeys": [
    { "id": "toggle-panel", "default": "Ctrl+Shift+F10", "purpose": "切换面板紧凑/展开" }
  ]
}
```

```js
// manifest.capabilities 需声明 "hotkey.global"
let hotkeyReady = false;

async function registerToggleHotkey() {
  try {
    const view = await host.hotkey.register({
      id: "toggle-panel",
      default: "Ctrl+Shift+F10",
      purpose: "切换面板紧凑/展开",
      handler: async (payload) => {
        // 以 hotkeyId 匹配；chord 可能是用户改绑后的值
        if (payload.hotkeyId !== "toggle-panel") return;
        await togglePanel();
      },
    });
    hotkeyReady = true;
    if (view.state === "disabled") showHint("热键已被用户禁用，可用按钮操作");
    else showHint("热键已生效：" + view.binding);
  } catch (err) {
    hotkeyReady = false;
    if (err && err.code === "HOTKEY_CONFLICT") {
      // 与语音 PTT 冲突时 err.details.reason === "PTT_CONFLICT"；其它冲突看 err.details.source
      var why = err.details && (err.details.reason === "PTT_CONFLICT" ? "与语音 PTT 冲突" : err.details.source);
      showHint("热键冲突（" + (why || "冲突") + "），可用按钮操作或到设置页改绑");
    } else {
      showHint("热键不可用，可用按钮操作");
    }
    // 不要阻塞主功能；可提供“重试注册”按钮
  }
}

async function unregisterToggleHotkey() {
  if (!hotkeyReady) return;
  await host.hotkey.unregister("toggle-panel"); // → { id, removed, released }
  hotkeyReady = false;
}
```

## 打开外链：`host.openExternal(url)`

把一条 `https://` 链接交给系统默认浏览器打开；插件页面本身不导航。

- 成功 resolve `null`；失败 reject。当前版本**不会**弹出二次确认或要求用户手势；只要参数合法，宿主就会调用系统浏览器。请只在用户主动点击时调用，并确认链接来源可信、目标正确。
- URL 规则（宿主权威校验；官方样例在页面侧也做了同规则预校验）：
    - 仅 `https://`（scheme 大小写不敏感）；`http:`、`file:`、`javascript:`、`data:`、自定义协议、`//host`、`https:/host` 一律拒绝；
    - 长度 ≤ **2048** 个 Unicode 码点，不能为空；
    - 不允许任何空白（包括首尾、内部空格、NBSP、全角空格）、控制字符、反斜杠；宿主**不会**自动 trim，请先自行 `url.trim()`；
    - authority 不能为空，不允许 `@`（userinfo，如 `https://user@host` 或 `https://user:pass@host`）；
    - host 仅 DNS 标签（1–63 字符、不以 `-` 开头/结尾、总长 ≤ 253，允许末尾单点 FQDN）或方括号 IPv6 字面量；端口可选，必须是 1–65535 的十进制数；
    - path/query/fragment 原样保留，不做解码或重写；允许百分号编码、`&`、`=`、`?`、`#`、`@` 与非 ASCII 路径。
- 错误：`INVALID_URL` 且 `details.reason` 为 `EMPTY_URL` / `URL_TOO_LONG` / `INVALID_CHARACTER` / `NON_HTTPS_SCHEME` / `MISSING_AUTHORITY` / `USERINFO_NOT_ALLOWED` / `INVALID_HOST` / `INVALID_PORT`（缺 `url` 字符串为 `MISSING_URL`）；系统浏览器调用失败 → `INTERNAL_ERROR`（`details.reason: "OPEN_EXTERNAL_FAILED"`）；未声明 `external.open` → `CAPABILITY_NOT_DECLARED`。
- **隐私**：不要把 token、账号凭据或敏感查询参数拼进外链；官方样例在日志/提示中只展示去掉 query 与 fragment 的地址摘要，`openExternal` 本身仍收到完整 URL。
- `external.open` 能力需在 manifest `capabilities` 中声明；打开外链**不需要**在 `origins` 中声明目标站点（`origins` 只影响页面内的网络直连，见 [平台只读 API](platform-api.md) 的 CSP 说明）。

```js
// manifest.capabilities 需声明 "external.open"
function openDocs() {
  const url = "https://www.eveonline.com"; // 由你信任的固定地址或用户输入构造
  let parsed;
  try {
    parsed = new URL(url.trim());
    if (parsed.protocol !== "https:") throw new Error("仅支持 https");
  } catch (_) {
    showHint("链接无效：仅支持 https:// 地址");
    return;
  }
  host.openExternal(parsed.href)
    .then(() => showHint("已交给系统浏览器打开"))
    .catch((err) => showHint("打开失败：" + (err && err.code || "UNKNOWN")));
}
```

## 本地音频：`host.audio.play` / `host.audio.stop`

仅播放**本地**音频：WAV、MP3、OGG。不支持远程 URL、音量、设备选择或音频采集。

| 方法 | 参数 | 成功返回 |
|---|---|---|
| `host.audio.play(options)` | `{ source, path }`；`source` 为 `"plugin-data"` 或 `"plugin-asset"`；`path` 为相对 POSIX 路径（≤ 1024 字符） | `{ id }`（形如 `audio-1`，传给 `stop(id)`；进程内标识） |
| `host.audio.stop(id?)` | 可选 `id`；不传则停止当前实例 | `{ stopped: boolean, id? }`；无播放或 `id` 已过期时 `stopped: false`（正常结果，不是错误） |

- `source: "plugin-data"`：路径相对插件专属数据目录（如 `audio/demo.wav`，需先用 `host.fs.writeFile` 写好）；`source: "plugin-asset"`：路径相对当前安装版本包的 `ui/` 目录（如 `assets/chime.wav`，随包分发）。不能指向其他插件、任意磁盘路径或 `logic/**`。
- **格式校验**：宿主同时检查扩展名（`.wav` / `.mp3` / `.ogg`）与文件头（WAV 的 `RIFF....WAVE`、OGG 的 `OggS`、MP3 的 `ID3` 或帧同步）；不支持的扩展名 → `INVALID_ARGUMENT`（`details.reason: "UNSUPPORTED_AUDIO_FORMAT"`），内容与扩展名不符 → `INVALID_ARGUMENT`（`details.reason: "AUDIO_FORMAT_MISMATCH"`）。
- **路径安全**：仅相对路径，不能以 `/` 开头、不能含 `\`、盘符、`:`、`.` 或 `..` 组件或符号链接；违规返回 `PATH_OUT_OF_SCOPE` 或 `INVALID_ARGUMENT`（`AUDIO_PATH_*`、`AUDIO_SYMLINK_NOT_ALLOWED`、`AUDIO_PATH_OUT_OF_SCOPE`、`INVALID_AUDIO_PATH`）。
- **单实例**：每插件同时只播放一个音频。新的 `play` 会先完整校验新文件，再停止旧实例并启动新实例；旧 `id` 随之失效。`stop()` 不带参停止当前实例；`stop(id)` 只在 `id` 恰为当前实例时停止（过期/不匹配返回 `{ stopped: false }`）。
- **没有播放结束事件**：宿主不会在音频自然播完时通知页面。需要恢复 UI 状态时，按已知时长估算，或把 `stop()` 的 `{ stopped: false }` 当作“已结束/未播放”。
- **不支持的参数**：`url`、`volume`、`device` 会被显式拒绝（`INVALID_ARGUMENT`，`details.reason: "UNSUPPORTED_AUDIO_OPTION"`）。`source` 非法 → `INVALID_AUDIO_SOURCE`；`path` 缺失 → `INVALID_AUDIO_PATH`；`id` 非字符串 → `INVALID_AUDIO_ID`。
- 其它错误：`AUDIO_FILE_NOT_FOUND`（`NOT_FOUND`）、`AUDIO_ROOT_UNAVAILABLE` / `PLUGIN_ASSET_ROOT_UNAVAILABLE`（`NOT_FOUND`）、`AUDIO_NOT_A_FILE`、`AUDIO_FORMAT_MISMATCH`、`AUDIO_DECODE_FAILED`（`INVALID_ARGUMENT`）；无输出设备 → `INTERNAL_ERROR`（`AUDIO_DEVICE_UNAVAILABLE`）、后端失败 → `INTERNAL_ERROR`（`AUDIO_BACKEND_FAILED`）、文件不可读 → `INTERNAL_ERROR`（`AUDIO_FILE_UNREADABLE`）。
- 能力：`capabilities` 需声明 `audio.play`（`play` 与 `stop` 共用）。
- 提示：真实设备是否出声受用户系统音量/输出设备影响；自动化测试环境可能没有音频设备，插件应把播放失败当作非致命错误处理。播放优先级低于语音通话时，请给用户提供静音/关闭选项。

```js
// manifest.capabilities 需声明 "audio.play"；音频文件需随包放在 ui/assets/ 下
let currentAudioId = null;

async function playChime() {
  try {
    const { id } = await host.audio.play({ source: "plugin-asset", path: "assets/chime.wav" });
    currentAudioId = id;
    showHint("播放中：" + id);
  } catch (err) {
    showHint("播放失败：" + (err && err.code || "UNKNOWN"));
  }
}

async function stopAudio() {
  try {
    const result = await host.audio.stop();       // 停当前实例
    currentAudioId = null;
    if (!result.stopped) showHint("当前没有正在播放的音频");
  } catch (err) {
    showHint("停止失败：" + (err && err.code || "UNKNOWN"));
  }
}
```

## 本地事件与上下文：`host.events.*`

订阅客户端本地事件（语音与登录生命周期）并读取当前语音上下文。事件是**进程内推送**，不含历史回放；新打开的驻留区应先 `getContext()` 取快照、再按推送更新。

| 方法 | 参数 | 成功返回 |
|---|---|---|
| `host.events.subscribe(topics, handler)` | `topics`：非空字符串数组，每项必须是下列 4 个主题之一且在 manifest `events` 中声明；`handler`：`(payload, meta) => void`，`meta.topic` 为本次主题 | `{ topics: string[] }`：当前驻留区生效的订阅主题（固定顺序） |
| `host.events.unsubscribe(topics?)` | `topics`：字符串数组；省略/`null` = 退订全部；`[]` = 无操作 | `{ topics: string[] }`：剩余订阅主题 |
| `host.events.getContext()` | 无 | 当前快照（见下）；**不需要**声明/订阅 `events` |

**主题与 payload**（字段均为 camelCase）：

| topic | payload |
|---|---|
| `voice.connection.changed` | `{ connected: boolean, serverName?: string }`；`serverName` 仅在已连接且已知时出现 |
| `voice.channel.changed` | `{ channelId: number \| null, channelName: string \| null }`；未进入频道时两者均为 `null` |
| `voice.members.changed` | `{ channelId, channelMemberCount, onlineMemberCount, members: [{ userId, displayName, isSelf, selfMute, selfDeaf, serverMute, serverDeaf }] }` |
| `client.lifecycle` | `{ event: "login" \| "logout" \| "account_switch" \| "session_replaced" \| "session_revoked" \| "forced_offline" \| "disconnect" }` |

- `members` 只包含**当前语音频道**的成员（含自己，若有），字段为最小展示集合：`userId`、`displayName`、`isSelf`、`selfMute`、`selfDeaf`、`serverMute`、`serverDeaf`（`events.getContext()` 快照里的 `voice.members` 也是同一投影结构）。
  - **`userId` 字段语义（极易误用）**：它是**语音协议层的 Mumble `user_id`**（Mumble 注册用户的数字 ID 转成的十进制字符串；未注册/临时用户为 `null`），**不是**平台账号 `user_id`（`/me` 里的 `user_id`），也**不是 EVE `character_id`**。
  - **不要拿成员 `userId` 去拼 `/esi/characters/{userId}` 查 ESI 角色**——ID 空间不同，只会查错人或 404。需要查「我自己」的账号/角色信息时，用 `platform.request` 调 `GET /me` 或 `GET /characters/reports/me`（分别需声明 `platform.me.read` / `platform.characters.read` 并受用户真实权限约束）；成员列表展示名直接使用成员项的 **`displayName`**。
  - **`tier` / `own_tier` 不在成员事件里推送**：契约刻意只投影最小展示字段，成员项**没有** `tier` 字段，不要假设能据此判断成员频道马甲。`channelMemberCount` = 当前频道人数；`onlineMemberCount` = 全服在线人数（跨频道、含自己）。旁听频道不参与频道归属与计数。
- `client.lifecycle` 的 `disconnect` 表示语音连接断开（`loggedIn` 不变）；`logout`、`account_switch`、`session_replaced`、`session_revoked`、`forced_offline` 表示会话结束/切换。`login` 表示登录成功。会话结束/切换后宿主还会清理插件 surface 与桥上下文（见[权限、安全与沙箱](../guide/permissions-and-security.md#storage)的会话代次说明）。

**`events.getContext()` 快照**：

```json
{
  "voice": {
    "connected": false,
    "channelId": null,
    "channelName": null,
    "channelMemberCount": 0,
    "onlineMemberCount": 0,
    "members": []
  },
  "client": { "loggedIn": false, "lastLifecycleEvent": null }
}
```

- `voice.serverName` 仅在已连接且已知时出现（未连接/未知时省略）；`voice.channelId`、`voice.channelName` 在未进入频道时为 `null`。`client.loggedIn` 为布尔；`lastLifecycleEvent` 为最近一次已发出的 lifecycle 字符串，尚未发出过为 `null`。快照始终是**当前最新状态**，不是事件队列。
- 事件 handler 由桥脚本在本地登记；`handler(payload, { topic })`。同一页面可对多个主题共用一个 handler，也可分别订阅。每个驻留区独立订阅、独立接收；同一插件的多个已开实例都会收到同一份事件。被 `surface.close` 隐藏的 `window`/`overlay` 实例 WebView 仍存活，订阅继续生效；侧栏由宿主 UI 管理，关闭后 iframe 可能被卸载，重新打开时需要重新订阅。
- **节流与合并**：`voice.channel.changed` 与 `voice.members.changed` 有约 250 ms 的最小投递间隔，窗口内的多次变化合并为最新值；`voice.connection.changed` 与 `client.lifecycle` 立即投递，不合并。因此**不要假设每个中间状态都会到达**：只按最新值渲染；频道与成员可能短暂不一致，必要时显示“同步中”。
- **清理顺序**：登出、切号、会话被替换/撤销、强制下线时，宿主先强制投递清理后的语音空状态（`connected: false`、频道与成员清空），再投递 lifecycle；`disconnect` 同样先清空语音状态再投递。登出/切号不会额外发 `disconnect`。UI 应在收到清理/`disconnect` 时清空旧频道、成员与服务器名。
- **订阅权限**：`events.subscribe` 的每个 topic 都必须在 manifest `events` 中声明，否则 `CAPABILITY_NOT_DECLARED`（`details.reason: "EVENT_NOT_DECLARED"`，附 `topic`）。未知主题 → `INVALID_ARGUMENT`（`UNKNOWN_EVENT_TOPIC`）；`topics` 为空数组 → `INVALID_ARGUMENT`（`EMPTY_TOPICS`）。`events.getContext()` 不需要声明，未订阅也能调用。
- 建议顺序：先 `getContext()` 渲染当前状态，再 `subscribe` 接管更新；如果先订阅再取快照，要处理“快照可能比已收到的推送旧”的竞态（记录取快照期间是否又收到推送；若是，则在收到推送后重新取一次快照并以最新结果为准）。
- 事件只包含上述最小字段，不含 token、账号、角色身份或马甲信息；不要推测未返回的字段。

```js
// manifest.events 需声明要订阅的 topic；这里示例声明全部 4 个
const TOPICS = [
  "voice.connection.changed",
  "voice.channel.changed",
  "voice.members.changed",
  "client.lifecycle",
];

function renderSnapshot(snapshot) {
  // 校验形状后再渲染（缺字段/类型不符时保留旧状态并提示）
  if (!snapshot || typeof snapshot.voice?.connected !== "boolean") return;
  renderVoice(snapshot.voice);
  renderLogin(snapshot.client.loggedIn);
}

await host.events.subscribe(TOPICS, (payload, meta) => {
  try {
    switch (meta.topic) {
      case "voice.connection.changed":
        if (!payload.connected) clearVoiceUi();
        else updateConnection(payload.serverName);
        break;
      case "voice.channel.changed":
        updateChannel(payload.channelId, payload.channelName);
        break;
      case "voice.members.changed":
        updateMembers(payload.members, payload.channelMemberCount, payload.onlineMemberCount);
        break;
      case "client.lifecycle":
        handleLifecycle(payload.event); // login / logout / account_switch / ... / disconnect
        break;
    }
  } catch (err) {
    host.log("warn", "event handler failed", { reason: String(err && err.code || err) });
  }
});

renderSnapshot(await host.events.getContext());

// 页面卸载/不再需要时（可选；驻留区关闭时宿主也会清理）
// await host.events.unsubscribe();
```

## 驻留区控制：`host.surface.*`

`host.surface.*` 用于在插件自己的界面之间跳转、显示/隐藏实例、设置未读计数。方法只有 4 个：`surface.open`、`surface.focus`、`surface.close`、`surface.setUnread`。**不能操作其他插件的驻留区**，也不能通过桥设置窗口位置/大小/置顶/交互模式或真销毁窗口。用户侧的完整恢复与控制在客户端「插件 → 已安装 → 该插件 → **窗口与浮层**」控制区：可打开/显示/隐藏/**销毁** window/overlay、切换置顶与重置位置，并在 `userSwitchable: true` 时切换 Overlay「鼠标穿透 / 可交互」（旧的独立 `SurfaceManagerPanel` 页面不在主界面挂载，但详情里的控制区已提供官方入口）。使用前需在 manifest `surfaces` 中声明对应驻留区；`surface.*` 不要求额外能力。

当前形态：

- `sidebar`：由宿主管理的右侧栏，主窗口内的同层沙箱 iframe，**单实例**（`instanceId` 恒为 `"default"`）；用户在宿主 UI 的 rail/菜单中打开、切换、关闭。调用 `surface.open({ type: "sidebar", ... })` 是**请求宿主 UI 显示侧栏**，而不是由插件创建窗口；`focus`/`close` 对 sidebar 同样是请求宿主 UI 操作。
- `window`：独立原生窗口，声明 `multiOpen: true` 时可多开；打开时显示并聚焦。
- `overlay`：置顶浮层，声明 `multiOpen: true` 时可多开；**打开/聚焦永远不抢键盘焦点**；默认交互模式按 manifest `interaction.default` 生效。声明 `userSwitchable: true` 时，用户可在详情「窗口与浮层」控制区切换「鼠标穿透 ↔ 可交互」（`false` 时锁定为默认值）；页面与桥仍不能读取或修改当前交互模式。用户也可在详情「窗口与浮层」直接手动打开 `overlay`，同时建议插件提供 `sidebar` 控制入口（如 `sample-overlay-voice` v1.1.0 起内置的控制侧栏）调用 `surface.open` 一键打开，并保证点击穿透模式下仍可操作（如全局热键）。

### `surface.open({ type, id?, instanceId? })`

- 参数键名是 **`type`**（**不是 `kind`**；`kind` 只是返回对象 `SurfaceView` 里的字段名）。`type` 必填：`"sidebar"`、`"window"` 或 `"overlay"`（大小写敏感），漏传或传 `kind` 会得到 `INVALID_ARGUMENT`（`MISSING_SURFACE_TYPE`）。
- `id` 可选：省略时取该类型在 manifest 中声明的第一个驻留区；显式给出则必须是本插件已声明的对应 `id`，否则 `PERMISSION_DENIED`（`details.reason: "SURFACE_NOT_DECLARED"`）。`instanceId` 可选，为 1–32 位 `[A-Za-z0-9._-]` 且不含 `..`。
- `sidebar`：始终是单实例；宿主 UI 显示侧栏。成功返回一个 `SurfaceView`（`kind: "sidebar"`、`instanceId: "default"`、`visible: true`）；实际侧栏 iframe 的加载/聚焦由宿主 UI 完成。
- `window` / `overlay`：
    - `multiOpen: false`（默认）：若该驻留区已有实例，则复用并显示（`window` 聚焦，`overlay` 不抢焦点）；此时再传不同的 `instanceId` 会得到 `INVALID_ARGUMENT`（`details.reason: "MULTI_OPEN_DISABLED"`）。
    - `multiOpen: true`：显式 `instanceId` 已存在则复用，否则新建；省略时自动取最小未占用的正整数（`"1"`、`"2"`……）。新 `window` 默认 560×720 逻辑像素并聚焦；新 `overlay` 默认 320×180 逻辑像素、不抢焦点。
- 成功返回 `SurfaceView`（见下）。新建/复用 `window`/`overlay` 实例会更新宿主状态并显示对应界面；`sidebar` 返回的是宿主侧视图，实际显示由宿主 UI 完成。**错误不会留下半开实例**。
- 上限：单插件最多 16 个存活实例、全应用最多 48 个 → `PERMISSION_DENIED`（`details.reason: "SURFACE_LIMIT_REACHED"`）。
- 其它错误：`INVALID_ARGUMENT`（`INVALID_SURFACE_OPEN`、`MISSING_SURFACE_TYPE`、`INVALID_SURFACE_TYPE`、`INVALID_SURFACE_ID`、`INVALID_INSTANCE_ID`、`MULTI_OPEN_DISABLED`）；`PERMISSION_DENIED`（`PLUGIN_DISABLED`、`PLUGIN_VERSION_CHANGED`、`SURFACE_NOT_DECLARED`、`SURFACE_LIMIT_REACHED`）；`NOT_FOUND`（`PLUGIN_NOT_INSTALLED`、`PLUGIN_PACKAGE_MISSING`）；宿主运行态未就绪 → `INTERNAL_ERROR`。

### `surface.focus({ type?, id?, instanceId? })` 与 `surface.close({ type?, id?, instanceId? })`

- 选择器是对象，`type` / `id` / `instanceId` 至少给一项，否则 `INVALID_ARGUMENT`（`EMPTY_SURFACE_SELECTOR`）；只在本插件当前版本存活的实例中匹配。
- 选择器指向 `sidebar` 的判定：显式 `type: "sidebar"`；或未给 `type` 但 `id` 命中本插件声明的某个 `sidebar` id；或调用方本身是侧栏且未给 `type`/`id`。此时 `focus`/`close` 是请求宿主 UI 显示/隐藏侧栏，返回对应 `SurfaceView`。
- 其它情况按 `type`、`id`、`instanceId` 组合匹配本插件 `window`/`overlay` 的存活实例；无匹配 → `NOT_FOUND`（`details.reason: "SURFACE_NOT_FOUND"`）；匹配到多个 → `INVALID_ARGUMENT`（`details.reason: "SURFACE_SELECTOR_AMBIGUOUS"`）；实例记录存在但窗口已丢失 → `NOT_FOUND`（`SURFACE_WINDOW_MISSING`）。当前安装版本与调用方登记的版本不一致 → `PERMISSION_DENIED`（`PLUGIN_VERSION_CHANGED`）。
- `focus`：`window` 会取消最小化、显示并聚焦；`overlay` 只显示、不抢焦点；`sidebar` 请求宿主 UI 激活侧栏。成功返回 `SurfaceView`。
- `close`：对原生 `window`/`overlay` 是**只隐藏**（`window.hide()`、持久化 `visible=false`），**不销毁 WebView**、不停止插件、不删除数据；隐藏期间实例 WebView 仍存活（脚本、订阅与已注册的热键 handler 保留；若该插件侧栏随后也关闭且无任何其它存活 surface，宿主会按热键生命周期规则释放全局热键与音频）。再次 `open`/`focus` 会复用原实例与页面状态。成功返回 `SurfaceView`，其中 `visible: false`。要真正销毁 WebView（释放资源并确保重启不自动恢复）请引导用户在详情「窗口与浮层」控制区点「销毁」（宿主命令 `plugins_surface_destroy`）。`sidebar` 的 `close` 是请求宿主 UI 关闭侧栏，不要假设关闭后页面脚本还继续运行。
- 同名 `id` 同时用于 `sidebar` 与 `window`/`overlay` 时，`focus`/`close` **务必显式带上 `type`**：仅给 `id` 会优先按 `sidebar` 解释（例如 `host.surface.close({ type: "window", id: "main", instanceId: "1" })`）。

### `surface.setUnread(count)`

- 参数 `count`：0–9999 的整数（数字，不能是字符串）；否则 `INVALID_ARGUMENT`（`details.reason: "INVALID_UNREAD_COUNT"`）。
- 只设置**调用方当前驻留区自身**的未读计数，不能指定其他实例/插件；在侧栏里调用会更新侧栏的未读角标，在窗口/浮层里调用更新该实例自身计数。
- 成功返回 `{ label, unread }`；`label` 是宿主分配的实例标签，仅供调试/日志，不要解析或持久化。调用方实例不存在或版本不匹配 → `NOT_FOUND`（`SURFACE_NOT_FOUND`）。

### `SurfaceView` 字段

`surface.open` / `focus` / `close` 成功时返回：

| 字段 | 说明 |
|---|---|
| `label` | 宿主侧实例标识，用于宿主 UI/排障；插件通常不需要解析 |
| `pluginId`、`pluginName`、`version` | 所属插件与版本 |
| `kind`、`surfaceId`、`instanceId` | 驻留区类型（`sidebar`/`window`/`overlay`）、manifest 中的 `id`、实例 ID |
| `title` | 当前窗口/面板标题（manifest `title` 或插件名） |
| `visible` | 当前是否可见；`close` 后为 `false` |
| `bounds` | `{ x, y, width, height, monitor?, scaleFactor? }`（物理像素；`x/y` 为外框位置，`width/height` 为内容区） |
| `alwaysOnTop`、`pinned` | 是否置顶；`window` 可被用户固定，`overlay` 恒为置顶 |
| `transparent` | 仅 `overlay`：是否启用透明窗口/透明 WebView 背景（来自 manifest `surfaces.overlay[].transparent`）；`window`/`sidebar` 恒为 `false` |
| `interaction`、`defaultInteraction`、`userSwitchable` | 仅 `overlay` 有意义：当前生效的交互模式（`"click-through"` 或 `"interactive"`）、默认模式、是否允许用户切换；其它类型为 `null`/`false`。**页面无法读取或设置该模式**，只能按输入事件做近似判断 |
| `unread` | 当前未读计数（0–9999） |
| `entryUrl` | 页面入口地址（只读展示用） |

```js
// manifest.surfaces 需声明 window/main（multiOpen: true 时才能多开）
const host = window.ybbubbleHost;

async function openDataWindow() {
  try {
    const view = await host.surface.open({ type: "window", id: "main" });
    // view.instanceId：multiOpen 时通常为 "1"、"2"……
    return view;
  } catch (err) {
    if (err && err.code === "PERMISSION_DENIED" && err.details?.reason === "SURFACE_NOT_DECLARED") {
      showHint("当前插件未声明该窗口");
    } else {
      showHint("打开失败：" + (err && err.code || "UNKNOWN"));
    }
  }
}

// 再次打开已存在的窗口（复用并聚焦），或在侧栏打开：
// await host.surface.open({ type: "sidebar", id: "main" });
// await host.surface.focus({ type: "window", id: "main", instanceId: "1" });
// await host.surface.close({ type: "window", id: "main", instanceId: "1" }); // 只隐藏
// await host.surface.setUnread(3); // 更新当前驻留区的未读计数
```

!!! note "不要承诺的能力"
    `host.surface.*` **没有** `setBounds`、`setPinned`、`setMode`、`setAlwaysOnTop`、列出其他插件实例等接口；页面也不能关闭整个插件或切换侧栏的显示位置。侧栏的宽度/停靠由宿主 UI 管理；`window`/`overlay` 的尺寸与位置由宿主/用户管理。`overlay` 的当前交互模式无法从桥读取，官方 `sample-overlay-voice` 通过 `pointermove` 等输入事件做近似判断并始终保留热键/按钮路径。

## 平台只读代理：`host.platform.request(request)`

通过宿主以**当前登录用户**身份调用平台只读接口；插件不接触 token/cookie。完整端点、参数、返回与错误见 [平台只读 API](platform-api.md)。

- 请求：`{ method: "GET" 或 "POST", path, query?, body? }`。`path` 相对平台 API 前缀 `/api/v1`（如 `/me`，**不要**写 `/api/v1/me` 或绝对 URL）；只允许固定 9 条端点；不能传 `headers`（额外字段 → `INVALID_ARGUMENT`）；`query` 值只能是字符串或整数；`body` 仅 `POST /characters/enrich` 允许。
- **统一认证与令牌续期**：宿主走统一认证通道代发请求。上游普通非控制信号的非 2xx（如 403/404/429/5xx 等业务错误）成功 resolve `{ status, data }`（`status` 为上游状态码，`data` 为解析后的 JSON、空响应 `null` 或非 JSON 字符串）。**普通过期 401** 由宿主自动刷新/续期令牌并重试（包括滑动续期响应头处理），插件无感；**`AUTH_TOKEN_REVOKED`（账号/令牌被吊销）、客户端强制升级、强制下线**等平台控制信号由宿主控制流接管，**不会**伪装成普通 `{ status: 401, data }` 透传给插件：宿主触发对应控制回调，同时桥调用 reject **`code: "UPSTREAM_ERROR"`**、`details.reason` 为控制信号标识（如 `"AUTH_TOKEN_REVOKED"`）的结构化错误。插件收到后应停止自动刷新并展示 `message`（不要当业务数据解析或盲目重试）。
- 典型宿主错误：`PERMISSION_DENIED`（`PLATFORM_TARGET_NOT_ALLOWED`、`PLUGIN_DISABLED`、`PLUGINS_DISABLED`）、`SCOPE_NOT_GRANTED`（`SCOPE_NOT_DECLARED` / `SCOPE_NOT_GRANTED`）、`RATE_LIMITED`（`retryAfter` 秒）、`TOKEN_EXPIRED`（`details.reason: "NOT_AUTHENTICATED"`，未登录/凭证失效）、`UPSTREAM_ERROR`（`TIMEOUT` / `NETWORK` / `RESPONSE_TOO_LARGE` / `TOKEN_UNAVAILABLE` / `TOKEN_NETWORK` 等）、`SESSION_CHANGED`（会话代次已变更）。其中 `TOKEN_UNAVAILABLE` / `TOKEN_NETWORK` 是平台换票服务临时故障/网络问题：**指数退避稍后重试，不要直接判定用户已退出登录**。
- 每次调用计入该插件 **60 次/分钟**预算；超限的调用不触达上游。每次调用前先确认 manifest `platformScopes` 已声明所需 scope 且安装时已授权；平台仍按当前用户真实权限鉴权。

```js
// manifest.platformScopes 需声明 ["platform.me.read"]
try {
  const { status, data } = await host.platform.request({ method: "GET", path: "/me" });
  if (status === 200 && data && typeof data.user_id === "number") {
    renderAccount(data);
  } else if (status === 401) {
    showLoginRequired();
  } else {
    showPlatformError(status, data);
  }
} catch (err) {
  // 宿主本地拒绝：未登录、未授权、限流、超时……
  showHostError(err.code, err.details && err.details.reason, err.retryAfter);
}
```

## 能力与权限门

宿主在每次调用时先做方法允许列表与权限检查；未通过时不会执行任何实际能力。声明写在 manifest 中，安装时由用户确认；**没有运行时的逐项授权/申请 API**。

| API | manifest 要求 | 安装授权 / 运行时约束 |
|---|---|---|
| `ready()`、`getContext()`、`log()` | 无 | 始终可用（需宿主注入成功） |
| `platform.request` | `platformScopes` 声明对应 scope | 安装时授予；`platform.me.read` / `platform.characters.read` / `platform.esi.read` 均不可单独撤回；停用/卸载插件即停止调用；平台仍按当前用户真实权限鉴权 |
| `notify.send` | `capabilities` 含 `notify.send` | 受用户通知总开关、勿扰、单插件开关约束；`notifications` 可填展示说明 |
| `hotkey.register` / `unregister` / `list` | `capabilities` 含 `hotkey.global`；建议同时声明 `hotkeys` | 安装授权；用户可在宿主设置中改绑/禁用/恢复默认；冲突由宿主仲裁（含 PTT `PTT_CONFLICT`）；至少一个 surface 存活时有效，关闭最后一个 surface 或停用/卸载/更新/登出时释放热键与音频 |
| `openExternal` | `capabilities` 含 `external.open` | 安装授权；仅 `https://` |
| `dialog.openFiles` | `capabilities` 含 `file.pickRead` | 安装授权；只读、用户主动选择 |
| `audio.play` / `audio.stop` | `capabilities` 含 `audio.play` | 安装授权；仅本地 WAV/MP3/OGG |
| `kv.*` | 无需 `capabilities` | 安装即具备；按插件 + 当前用户隔离 |
| `fs.*` | 无需 `capabilities` | 安装即具备；仅插件专属数据目录 |
| `events.subscribe` | `events` 声明每个要订阅的 topic | 未声明 → `CAPABILITY_NOT_DECLARED`（`EVENT_NOT_DECLARED`）；`events.getContext`、`events.unsubscribe` 无需声明 |
| `surface.*` | 只能操作本插件 manifest `surfaces` 中声明的驻留区；无需 `capabilities` | 未声明 → `SURFACE_NOT_DECLARED`；插件停用/卸载/版本变化后失效 |

- **未声明能力** → `CAPABILITY_NOT_DECLARED`，`details` 含 `capability`（如 `notify.send`）与 `method`。
- **manifest 声明了 scope 但安装时未授予** → `SCOPE_NOT_GRANTED`（`details.reason: "SCOPE_NOT_GRANTED"`，`details.scope`）；**manifest 未声明** → `SCOPE_NOT_GRANTED`（`details.reason: "SCOPE_NOT_DECLARED"`）。不要尝试绕过；提示用户重新安装并授权或联系插件作者。
- **插件功能未启用** → `PERMISSION_DENIED`（`details.reason: "PLUGINS_DISABLED"`）；**插件被停用/未安装** → `PERMISSION_DENIED`（`PLUGIN_DISABLED`）；调用方不是已登记插件界面 → `PERMISSION_DENIED`（`UNKNOWN_SURFACE`）。停用/卸载会立即拒绝后续调用并释放热键、驻留区等资源。

## 错误处理与降级建议

1. **先归一化错误**：把 rejection 统一转成 `{ code, message, details, retryAfter }`；`details.reason` 是细分依据，`message` 仅用于展示。
2. **区分“宿主拒绝”与“平台上游非 2xx”**：后者不会 reject，而是 `{ status, data }`。判断顺序：先处理 catch 的宿主错误，再按 `status` 分支，最后校验 `data` 形状。
3. **会话失效与登录态**：`SESSION_CHANGED` → 旧会话已结束/切换，立即停止定时器与自动刷新并提示重新打开面板。`TOKEN_EXPIRED`（`NOT_AUTHENTICATED`）→ 显示“需要登录”并暂停自动刷新，允许用户手动重试；普通过期 401 已由宿主自动刷新并重试，若仍无法恢复不要循环刷新。平台吊销/强更/强制下线控制信号会由宿主接管并返回结构化错误（不透传普通 401 body），按提示处理即可。
4. **scope 未授权**：`SCOPE_NOT_GRANTED` → 针对 `details.scope` 显示未授权说明，其它面板照常工作；不要伪造数据或改用其他途径绕过。
5. **限流**：宿主 `RATE_LIMITED` 用 `retryAfter`（秒）倒计时并延后自动刷新；上游 429 只拿到 `status: 429`，`Retry-After` 头不会透传，请采用固定/指数退避（官方样例兜底 30 秒），不要立即自动重试。任何失败请求都不要做“失败即立刻重试”的循环。
6. **可降级**：`UPSTREAM_ERROR`（`TIMEOUT`、`NETWORK`、`TOKEN_UNAVAILABLE`…）与上游 5xx 显示可重试错误；ESI 的 `stale: true` 是降级缓存，应明确标注“降级缓存/取数时间”，不要冒充实时数据。
7. **通知被跳过不是失败**：`{ skipped: true }` 不重试、不回滚；通知失败也不回滚设置保存。
8. **旧宿主**：先 `typeof` 检测；缺方法时禁用对应功能并提示升级客户端，或捕获 `NOT_IMPLEMENTED` 降级。不要把旧宿主当成浏览器预览而伪造能力。
9. **输入与输出都做防御**：对平台/事件数据校验字段类型与必需字段；形状不符时保留旧数据并提示，不把异常数据当正常数据渲染，不因单条坏数据让整页崩溃。
10. **页面级兜底超时**：宿主对本地能力调用不设统一次数限制；平台代理有上游超时（默认 5 秒）。若担心 UI 长时间等待，可在页面侧加一个更长的兜底计时（官方样例用 25 秒）仅用于停止等待并提示重试，不要把它当作宿主/平台的超时承诺。

```js
// 把任何 rejection 归一化，便于展示与分支
function normalizeBridgeError(err) {
  if (err && typeof err === "object" && typeof err.code === "string") {
    return {
      code: err.code,
      message: typeof err.message === "string" ? err.message : "",
      details: err.details && typeof err.details === "object" ? err.details : {},
      retryAfter: typeof err.retryAfter === "number" ? err.retryAfter : null,
    };
  }
  return { code: "UNKNOWN", message: String(err), details: {}, retryAfter: null };
}

function describeBridgeError(raw) {
  const e = normalizeBridgeError(raw);
  const reason = e.details.reason || "";
  switch (e.code) {
    case "CAPABILITY_NOT_DECLARED": return "当前插件未声明所需能力（" + (e.details.capability || reason) + "）";
    case "SCOPE_NOT_GRANTED": return "未授权平台范围：" + (e.details.scope || "未知");
    case "TOKEN_EXPIRED": return "需要登录";
    case "SESSION_CHANGED": return "会话已变更，请重新打开面板";
    case "RATE_LIMITED": return "调用过于频繁，请 " + (e.retryAfter || 1) + " 秒后重试";
    case "HOTKEY_CONFLICT": return reason === "PTT_CONFLICT" ? "与语音 PTT 快捷键冲突" : "热键冲突";
    case "PERMISSION_DENIED": return "宿主拒绝了本次调用（" + reason + "）";
    case "NOT_IMPLEMENTED": return "当前客户端版本不支持该能力";
    default: return (e.message || e.code) + (reason ? "（" + reason + "）" : "");
  }
}
```

## 已知限制与兼容性

- **纯 UI 插件**：`logic/**` 只预留、当前不执行；没有原生插件、后台进程或平台侧扩展 API。所有宿主能力调用都从当前页面发出，页面关闭后不再运行（`window`/`overlay` 被 `surface.close` 隐藏时除外，脚本仍存活；侧栏由宿主 UI 管理，关闭后 iframe 可能被卸载）。
- **没有通用网络代理**：`host.platform.request` 只覆盖 9 条平台只读端点；不提供任意 HTTP、WebSocket/SSE、音频 URL、系统信息、剪贴板、屏幕捕获、进程执行、托盘/开机自启等能力；未列出的能力当前不存在。
- **内部推送机制不是插件 API**：宿主用内部通道向页面分发事件/推送，插件不应直接调用或覆盖。唯一受支持的推送接收方式是 `kv.onChange`、`events.subscribe` 的 handler、`hotkey.register` 的 `handler`。
- **`hotkey`**：manifest `hotkeys` 不会自动注册；触发只发按下事件、没有抬起事件，payload 只有 `{ pluginId, hotkeyId, chord }`；多实例重复注册会重复触发；用户改绑/禁用/冲突只能由用户在宿主设置中处理；注册全局热键不保证按键不会被前台窗口同时收到，不要把它当作唯一的输入方式。
- **`notify`**：无图标、无点击回调、无发送结果回调（只知是否已交给系统后端）；用户关闭通知时静默跳过；实际展示依赖操作系统通知设置。
- **`events`**：只覆盖 4 个本地主题；频道/成员事件有约 250 ms 节流合并，可能跳过中间状态；不提供历史回放；`getContext()` 是唯一快照来源；无订阅状态查询接口（`subscribe`/`unsubscribe` 返回值给出当前主题列表）。
- **`surface`**：侧栏由宿主管理（`sandbox="allow-scripts"` opaque origin iframe，单实例），`surface.open/focus/close` 对侧栏只是向宿主 UI 发出显示/隐藏请求；`window`/`overlay` 才由插件控制显示。`close` 只隐藏（真销毁在客户端详情「窗口与浮层」控制区）；`overlay` 不抢焦点；不能从桥读取当前 overlay 交互模式（用户可在 `userSwitchable: true` 时于「窗口与浮层」切换）；没有设置 bounds/pinned/mode 或 destroy 的桥 API；不同版本或未声明驻留区会失败；单插件 16、全应用 48 实例上限。
- **`fs`/`kv`**：仅插件私有存储，无跨设备同步；KV 无配额、明文；`fs` 单次读写 64 MiB 是传输上限而非总配额；不跟随符号链接；没有 rename/copy/stat。侧栏沙箱不支持浏览器 Web Storage/IndexedDB。
- **`dialog`**：系统对话框需要用户操作；返回文件内容会占用内存；`accept` 只是过滤器；不返回路径；没有写回/保存对话框 API。
- **`audio`**：每插件单实例、仅本地 WAV/MP3/OGG、无结束事件、无音量/设备控制；播放失败需自行降级。
- **兼容性**：以当前正式客户端为准；旧客户端可能缺少 `kv.onChange`、`events.*`、`surface.*` 或部分能力。始终做 `typeof` 检测并处理 `NOT_IMPLEMENTED`；升级客户端后能力可能增加，但不要依赖未写入本页的字段/行为。文档最后核对日期为 2027-01-02；如实际表现与文档不一致，以实际客户端版本为准并欢迎反馈。

## 核对来源

- 本文档依据当前正式 YBBubble 客户端的公开行为与官方样例核对；官方样例（可运行参考）：`sample-sidebar-api`、`sample-capabilities`、`sample-overlay-voice`（v1.1.0 含侧栏控制面板）、`sample-data-panel` 的 README 与 `ui/core.js`（真实调用方式、错误映射、限额与降级）；样例导览见 [官方样例导览](../guide/samples.md)。预构建样例 ZIP 可在 [GitHub Releases](https://github.com/3v-tech/ybbubble-plugin-sample/releases) 下载。
- 平台只读接口以平台 OpenAPI **1.49.0** 为准，详见 [平台只读 API](platform-api.md)。
- 相关规则：`manifest.json` 中的 `capabilities`、`platformScopes`、`events`、`hotkeys`、`surfaces`、`origins` 与 CSP 见 [manifest.json 参考](../guide/manifest.md)、[权限、安全与沙箱](../guide/permissions-and-security.md)、[界面与驻留区](../guide/surfaces-and-ui.md)。
- 接口与行为会随客户端/平台版本演进；如实际表现与文档不一致，以当前正式客户端/平台为准并欢迎反馈。
