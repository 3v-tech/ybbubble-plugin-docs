# 平台只读 API（`host.platform.request`）

> 适用版本：插件 API 1.0（`apiVersion: "1.0"`）· 平台 OpenAPI 1.49.0 · 最后核对 2027-01-02。

插件不直接访问平台 API，也不持有平台凭据，而是通过 `window.ybbubbleHost.platform.request(...)` 让宿主以**当前登录用户**的身份代发只读请求。本页列出允许调用的 9 条平台端点、参数与返回、权限与错误、限流和超时，以及隐私与 CSP 约束。宿主桥的通用约定（Promise、错误对象、能力检测）见 [Host Bridge API](host-bridge.md)；manifest 中的 `platformScopes` 与 `origins` 见 [manifest.json 参考](../guide/manifest.md) 与 [权限、安全与沙箱](../guide/permissions-and-security.md)。

## 调用模型

```js
const res = await window.ybbubbleHost.platform.request({
  method: "GET",              // 仅 "GET" 或 "POST"（大小写不敏感，建议大写）
  path: "/me",                // 相对 /api/v1 的路径；不要带 /api/v1 前缀或绝对 URL
  // query: { limit: 20 },    // 可选；值只能是字符串或整数
  // body: { character_ids: [211400001] }, // 仅 POST /characters/enrich
});
// 成功：res = { status: <上游 HTTP 状态码>, data: <解析后的响应体> }
```

- **插件不接触 token/cookie**：宿主使用当前用户的现有平台凭据代发请求，并附带插件标识供平台限流与调用归属识别；**不新增 plugin token**。插件拿不到、也不需要 `Authorization`。
- **平台仍按当前用户真实权限鉴权**：宿主只做插件侧的声明/授权/限流门禁，代理不会提权。用户没有的权限，插件同样没有；角色报告聚合仍仅橙/黄马可读（需管理权限）。
- **只读、固定范围**：只允许下表的 9 条端点（8 条 `GET` + 1 条只读补全语义的 `POST /characters/enrich`）。其它任何 `method + path`（含 `/api/v1` 前缀、绝对 URL、路径穿越/编码绕过、写操作、管理/认证/语音/名册/市场等接口）一律拒绝；不转发 `headers`、`If-None-Match` 或任何条件请求头。
- **每次调用前**：宿主会检查插件已启用、宿主侧 60 次/分钟/插件限流、目标在允许清单内且参数合法、manifest `platformScopes` 已声明且安装时已授权、当前用户会话代次有效且有可用凭据，然后才代发。任何一步失败都在触达上游前拒绝。请求走宿主**统一认证通道**：普通上游业务非 2xx（403/404/429/5xx 等）透传为 `{ status, data }`；普通过期 401 由宿主自动刷新重试；吊销/强更/强制下线控制信号由宿主接管，不透传为普通 401 body。

### 允许的 9 条端点

路径均相对平台根路径 `/api/v1`；宿主自动拼接前缀。

| # | 方法 | 路径 | 宿主 `platformScopes` | 平台权限（当前用户） |
|---|---|---|---|---|
| 1 | `GET` | `/me` | `platform.me.read` | 已登录；`identity:read` |
| 2 | `GET` | `/me/permissions` | `platform.me.read` | 已登录；`identity:read` |
| 3 | `GET` | `/characters/reports` | `platform.characters.read` | 已登录 + EVE 角色身份；**仅橙马/黄马** |
| 4 | `GET` | `/characters/reports/me` | `platform.characters.read` | 已登录 + EVE 角色身份；任意马甲，仅本人数据 |
| 5 | `POST` | `/characters/enrich` | `platform.characters.read` | 已登录 + EVE 角色身份；任意马甲 |
| 6 | `GET` | `/esi/characters/{id}` | `platform.esi.read` | 已登录 + EVE 角色身份；`esi:read` |
| 7 | `GET` | `/esi/corporations/{id}` | `platform.esi.read` | 已登录 + EVE 角色身份；`esi:read` |
| 8 | `GET` | `/esi/alliances/{id}` | `platform.esi.read` | 已登录 + EVE 角色身份；`esi:read` |
| 9 | `GET` | `/esi/universe/names` | `platform.esi.read` | 已登录 + EVE 角色身份；`esi:read` |

> 表中“宿主 `platformScopes`”是 manifest 中要声明的插件只读范围；“平台权限”是平台对你的当前用户凭据和角色的真实校验。两者是**两层独立的门**，都要通过：例如插件声明了 `platform.esi.read` 且安装时已授权，但当前用户的平台凭据没有 `esi:read`（或用户是绿马），平台仍会返回 403。

## 请求与返回约定

### 请求对象

`platform.request(params)` 的 `params` 必须是 JSON 对象，且**只允许** `method`、`path`、`query`、`body` 四个字段；出现 `headers` 等任何额外字段 → `INVALID_ARGUMENT`。

| 字段 | 规则 |
|---|---|
| `method` | `"GET"` 或 `"POST"`（ASCII 大小写不敏感，宿主规范化为大写）；其它值或带空白/符号 → `PERMISSION_DENIED`（`details.reason: "PLATFORM_TARGET_NOT_ALLOWED"`） |
| `path` | 相对 `/api/v1` 的精确路径（如 `/me`）；必须以单个 `/` 开头，只允许 ASCII 字母/数字/`/`/`_`/`-`，长度 ≤ 256；不得含 `?`、`#`、`//`、`.`/`..` 段、`%`、反斜杠、空白、控制字符、非 ASCII；不得是绝对 URL。**任何不符合（含 `/api/v1/me`、`/esi/characters/abc`、`/esi/characters/0`、`/esi/characters/01`）→ `PERMISSION_DENIED`（`PLATFORM_TARGET_NOT_ALLOWED`）** |
| `query` | 可选对象；键必须属于该端点允许的参数（未知键 → `INVALID_ARGUMENT`）；值只能是**字符串或整数**（小数、布尔、数组、对象、`null` 均拒绝）。同一次请求最多 8 个参数；编码后总长度 ≤ 4096 字节；宿主按 key 排序并做百分号编码后发送 |
| `body` | 仅 `POST /characters/enrich` 允许；该端点**必须**带 `{ "character_ids": [...] }`，只允许这一个字段。其它端点带非 `null` body → `INVALID_ARGUMENT` |

- 路径中的 `{id}` 必须是不带前导零的十进制正整数（`1..=i64::MAX`，最多 19 位）；不合法视作“目标不在允许清单内”（`PLATFORM_TARGET_NOT_ALLOWED`），**不是** `INVALID_ARGUMENT`。错误排查时请注意区分这两类。
- `query` 中的 `limit`、`account`、`character` 必须是十进制正整数（不带前导零、符号、空白或小数点）；范围见各端点。推荐传数字（如 `{ limit: 20 }`），宿主也会接受等价的字符串形式。
- `from`/`to` 为 RFC 3339 时间（如 `2026-12-24T00:00:00Z` 或 `2026-12-24T08:00:00+08:00`，可带小数秒），长度 ≤ 64 字符；宿主只做结构与基本范围校验，真实日期合法性由平台判断。
- 请求对象不支持超时、重试、自定义 header 等字段；这些都会被当作“额外字段”拒绝。

### 返回对象与错误分层

成功 resolve 为 `{ status, data }`：

- `status`：上游 HTTP 状态码（数字）。上游普通业务非 2xx（403、404、429、5xx 等）原样透传为成功 resolve，而不是 reject。例外：**普通过期 401** 由宿主自动刷新令牌并重试（插件通常无感）；未登录/凭证失效直接 reject `TOKEN_EXPIRED`（`details.reason: "NOT_AUTHENTICATED"`）；账号被吊销（`AUTH_TOKEN_REVOKED`）、强制下线或客户端需强制升级等控制信号由宿主接管（触发客户端自身的控制回调），桥 reject 结构化错误 **`code: "UPSTREAM_ERROR"`**、`details.reason` 为对应控制信号标识（如 `"AUTH_TOKEN_REVOKED"`），message 说明「平台安全控制信号已终止本次请求」，而不是普通 401 body。
- `data`：上游响应体解析结果。JSON 会被解析为对象/数组；空响应体为 `null`；非 JSON 文本为字符串。不要假设 2xx 时 `data` 一定符合预期结构，仍要做字段校验。

宿主本地拒绝才 reject `{ code, message, details?, retryAfter? }`（形状见 [Host Bridge API](host-bridge.md)）。两类情况分开处理：

```js
try {
  const { status, data } = await window.ybbubbleHost.platform.request({ method: "GET", path: "/me" });
  // ① 上游状态：401/403/404/429/5xx 走这里
  if (status === 200) { /* 校验 data 形状 */ }
  else { /* 按 status + data.code 分支 */ }
} catch (err) {
  // ② 宿主拒绝：未登录、未授权、限流、超时、目标不允许、参数错误……
  // err = { code, message, details?, retryAfter? }
}
```

### 上游错误响应体

上游 4xx/5xx 响应体（只要内容是 JSON）为统一错误对象（OpenAPI `Error`）：

```json
{
  "code": "AUTH_FORBIDDEN",
  "message": "面向用户/排障的中文说明",
  "request_id": "用于串联日志与排障的请求 ID",
  "details": { "fields": [] }
}
```

- `code` 是稳定错误码（`ErrorCode`），按它分支；`message` 仅展示；`request_id` 可显示给用户便于排障；`details` 可省略。
- 400 `VALIDATION_ERROR` 时 `details.fields[]` 提供字段级错误：`[{ "field": "query.limit", "message": "…", "type": "…" }]`（最多 20 条）。
- 插件一般不需要理解全部错误码；下面各端点列出该端点会出现的常见值。

### 上游状态与常见 `code`

| `status` | 常见 `code` | 含义 / 插件处理 |
|---|---|---|
| 200 | — | 成功；按端点校验 `data`；ESI 端点注意 `stale` |
| 400 | `VALIDATION_ERROR` | 参数/业务校验失败（如 `ids` 非法、`enrich` 请求结构非法）；通常是调用方 bug，修正请求，不要盲目重试 |
| 401 | `AUTH_REQUIRED` 等普通未认证错误 | 普通过期 401 宿主已自动刷新并重试；若仍拿到普通 401（非控制信号透传）再引导重新登录。注意：`AUTH_TOKEN_REVOKED` / 强更 / 强制下线等**控制信号**由宿主接管，不透传为这里的普通 `{status:401}` body（见下文说明） |
| 403 | `AUTH_FORBIDDEN` | 当前用户角色/scope 不足（如非橙/黄马读角色报告聚合、缺少 `esi:read`） |
| 403 | `GREEN_IDENTITY_NOT_APPLICABLE` | 当前用户是绿马（无 EVE 角色身份），该端点不适用；不要重试或绕过，提示用户换用已绑定 EVE 角色的账号 |
| 404 | `NOT_FOUND` | 资源不存在（如 ESI 角色/军团/联盟 ID 未收录）；不要盲目重试，保留重试按钮供用户修改 ID |
| 429 | `RATE_LIMITED` | 上游/平台限流；**`Retry-After` 响应头不会传给插件**，请按固定/指数退避（官方样例兜底 30 秒），不要立即自动重试 |
| 500 | `INTERNAL_ERROR` | 平台异常；可稍后重试，带 `request_id` 反馈 |
| 503 | `SERVICE_UNAVAILABLE`、`UPSTREAM_UNAVAILABLE` | 依赖不可用：平台自身未就绪，或 ESI 上游不可用且无缓存；可稍后重试（`Retry-After` 头同样不转发）。ESI 端点在有旧缓存时会改为 200 + `stale: true`，而不是 503 |

!!! note "响应头不可见"
    宿主只把 `{ status, data }` 交给插件，**不转发任何上游响应头**（`ETag`、`Retry-After`、`X-RateLimit-*`、`X-ESI-Stale` 等都不行）。因此：
    - `/me/permissions` 不支持条件请求：即使传了 `If-None-Match` 也不会被转发；经代理调用**不会得到 304**，始终按普通 200 处理；
    - 不能从响应头读取限流剩余额度或重试秒数；上游 429 的等待时间请用保守兜底（样例为 30 秒）；
    - `stale` 以响应体字段为准，不要依赖 `X-ESI-Stale` 头。

### 宿主的平台错误码

以下为 `platform.request` 本地 reject 时可能出现的 `code`（`message` 为固定脱敏文案；`details` 只含安全元数据）：

| `code` | 触发 | `details` / 恢复建议 |
|---|---|---|
| `PERMISSION_DENIED` | `PLATFORM_TARGET_NOT_ALLOWED`：method/path 不在允许清单或路径语法非法；`PLUGIN_DISABLED`：插件未启用/未安装；`PLUGINS_DISABLED`：客户端插件功能未启用；`UNKNOWN_SURFACE`：调用方不是已登记插件界面；`INVALID_CALLER`：插件身份非法 | 修正请求或提示用户启用/重装插件；不要重试非法目标 |
| `SCOPE_NOT_GRANTED` | `SCOPE_NOT_DECLARED`：manifest `platformScopes` 未声明该 scope；`SCOPE_NOT_GRANTED`：安装时未授权 | 含 `details.scope`（`platform.me.read` / `platform.characters.read` / `platform.esi.read`）；提示重新安装并授权，不要绕过；其它 scope 的功能照常 |
| `RATE_LIMITED` | 超过宿主 **60 次/分钟/插件** | 顶层 `retryAfter` 与 `details.retryAfter`（1–60 秒）；`details.limitPerMinute`；用 `retryAfter` 倒计时并延后自动刷新，本次请求未触达上游 |
| `TOKEN_EXPIRED` | 当前用户未登录/登录失效，宿主取不到可用凭据 | `details.reason: "NOT_AUTHENTICATED"`；显示“需要登录”，暂停自动刷新，等待用户重新登录 |
| `SESSION_CHANGED` | 调用期间会话代次变更（登出/切号/会话被替换或强制下线） | `details.reason: "SESSION_CHANGED"`；当前页面属于旧会话：停止定时器与自动刷新，提示重新打开面板，不要重试 |
| `UPSTREAM_ERROR` | 代发过程中的传输/凭据换取/配置异常，或平台安全控制信号终止请求 | 见下；按 `details.reason` 分类，不要当作业务空数据 |
| `INVALID_ARGUMENT` | 请求对象形状、query、body 校验失败（含额外字段、query 未知 key/值越界、body 结构/大小超限） | 修正调用；不会触达上游。`message` 会说明具体字段/原因 |
| `INTERNAL_ERROR` | 宿主内部异常（罕见） | 可稍后重试；持续出现时提示用户反馈 |
| `NOT_IMPLEMENTED` | 当前客户端版本未实现平台代理 | 降级并提示升级客户端 |

`UPSTREAM_ERROR` 的 `details.reason`：

| `reason` | 含义 | 补充字段 / 建议 |
|---|---|---|
| `TIMEOUT` | 上游请求超时（默认 5 秒，可由客户端配置） | `details.timeoutMs`；稍后重试 |
| `NETWORK` | 网络连接/TLS/协议失败 | 网络恢复后重试 |
| `RESPONSE_TOO_LARGE` | 上游响应体超过上限（默认 8 MiB） | `details.limitBytes`；缩小查询范围（如降低 `limit`） |
| `TRANSPORT_UNAVAILABLE` | 上游传输层不可用 | 稍后重试 |
| `TOKEN_UNAVAILABLE` | 平台换票服务临时故障（如换票接口临时 5xx / 不可用），无法换取当前用户的平台访问令牌 | **临时性换票失败**：插件应指数退避稍后重试，**不要直接判定用户已退出登录**（只有 `TOKEN_EXPIRED` / `NOT_AUTHENTICATED` 才是未登录语义） |
| `TOKEN_NETWORK` | 换取/刷新平台令牌时网络失败 | 网络恢复后指数退避重试；不要直接判定退出登录 |
| `TOKEN_INVALID` | 取到的令牌格式非法，宿主拒绝代发 | 提示重新登录；不要重试风暴 |
| `PLATFORM_NOT_CONFIGURED` | 平台地址未配置 | 客户端环境问题；提示用户检查配置/反馈 |
| `PLATFORM_PROXY_UNAVAILABLE` | 平台代理尚未初始化（平台客户端不可用） | 稍后重试；持续则提示重启客户端 |
| 平台安全控制信号标识（如 `"AUTH_TOKEN_REVOKED"`） | 账号/令牌被吊销、强制下线、客户端强制升级等控制信号终止了本次请求（message 形如「平台安全控制信号已终止本次请求（…）」） | 宿主已同步接管控制流程（下线/升级提示等）；桥收到该结构化错误后停止自动刷新、不要重试或按普通 401 body 解析 |

## 限流、超时与上限

| 项目 | 当前值（默认） | 说明 |
|---|---|---|
| 宿主限流 | **60 次/分钟/插件**，固定窗口（60 秒） | 同一插件的所有驻留区共用同一个计数桶；不是按用户、按驻留区或按端点分别计数。到达平台代理的每次调用都会占用额度（包括随后被参数校验或上游拒绝的调用）；**超限后的拒绝不消耗额度、不触达上游**。返回 `RATE_LIMITED`，`retryAfter` ∈ 1–60 秒 |
| 上游单次请求超时 | **5 秒**（与客户端平台客户端一致；客户端可配置，上限 60 秒） | 超时 → `UPSTREAM_ERROR`（`TIMEOUT`，`details.timeoutMs`）。官方样例在页面侧另设 **25 秒**兜底计时防止 UI 永久等待，**不是**宿主/平台的超时约定 |
| 响应体上限 | **8 MiB** | 超过即中止读取 → `UPSTREAM_ERROR`（`RESPONSE_TOO_LARGE`，`details.limitBytes`）；正常分页/限量调用远低于此值 |
| `POST /characters/enrich` 请求体 | **16 KiB**（紧凑 JSON） | 超过 → `INVALID_ARGUMENT`（不触达上游）。100 个 `int64` 约 2 KiB，正常不会触发 |
| query 编码后大小 | ≤ 4096 字节；参数个数 ≤ 8 | 超过 → `INVALID_ARGUMENT` |
| 路径长度 | ≤ 256 字节 | 超过 → `PERMISSION_DENIED`（`PLATFORM_TARGET_NOT_ALLOWED`） |
| `/me/permissions` 条件请求 | 不支持 | 宿主不转发 `If-None-Match`；不会返回 304 |

**预算规划建议**：一次完整刷新通常是 3 次基础调用（`/me`、`/me/permissions`、`/characters/reports/me`）+ 每个角色 1 次 ESI（`/esi/characters/{id}`）+ 1 次 enrich；官方样例默认自动刷新 60 秒（约 5 次/分钟）、最快 15 秒（约 20 次/分钟），均低于 60 次/分钟。请避免在 `onChange`/事件回调里无节流地反复调用平台 API。

## 端点详解

以下返回字段以 OpenAPI 1.49.0 为准；这里列出插件最常用的字段，完整 schema（及未来新增的可选字段）以平台契约为准。**对未知字段请忽略，对必需字段请先校验再渲染。**

### `GET /me` — 当前身份摘要

- **宿主 scope**：`platform.me.read`；**平台**：已登录 + `identity:read`。
- **参数**：无（传 `query` 或 `body` 会被宿主拒绝）。
- **成功返回 `Me`**：

| 字段 | 类型 | 说明 |
|---|---|---|
| `user_id` | integer（≥1） | 平台账号 ID（不是 EVE 角色 ID；绿马使用独立身份空间） |
| `character_id` | integer 或 `null` | 可选的 EVE 角色快照；不保证存在，不作为身份键 |
| `character_name` | string 或 `null` | 角色名快照；绿马、缺失或旧凭据为 `null`；展示时回退 `voice_name` |
| `voice_name` | string | 语音昵称（Mumble 用户名） |
| `tier` | object | `{ global, channel?, channel_id? }`；`global` 为 `orange` / `yellow` / `blue` / `green`（橙/黄/蓝/绿马）；本端点 `channel` 恒为 `null` 且 `channel_id` 为 `null`（无频道上下文；频道内马甲以语音频道成员快照为准） |
| `roles` | string[] | 平台角色。当前取值：`admin`（橙马）、`leader`（黄马）、`member`（蓝马/绿马）；不要依赖未列出的值 |
| `scopes` | string[] | 当前平台凭据的 scope，如 `identity:read`、`voice:read`、`esi:read` 等；**这是用户的凭据范围，不等于插件可调用的范围** |
| `tag` | string 或 `null` | 展示标签快照（仅展示，不参与权限判断） |
| `tag_type` | string 或 `null` | 标签展示类型（如 `alliance-1`、`alliance-2`、`corp` 或未知值）；仅决定展示样式；与 `tag` 同时有值或同时为 `null`（旧凭据可能缺省） |

```json
{
  "user_id": 10001,
  "character_id": 211400001,
  "character_name": "示例角色",
  "voice_name": "语音昵称",
  "tier": { "global": "blue", "channel": null, "channel_id": null },
  "roles": ["member"],
  "scopes": ["identity:read", "voice:read", "esi:read"],
  "tag": null,
  "tag_type": null
}
```

- **常见错误**：未登录时宿主直接 reject `TOKEN_EXPIRED`（`NOT_AUTHENTICATED`）；普通过期 401 由宿主自动刷新重试；`AUTH_TOKEN_REVOKED` 吊销信号由宿主控制流接管并返回结构化错误（不透传为普通 401 body）；其余如 429 `RATE_LIMITED`、5xx 仍按 `{status, data}` 返回。
- **用途**：账号卡片、展示名（`character_name || voice_name`）、角色/马甲徽标；不要用它判断“插件能调用哪些接口”。

### `GET /me/permissions` — 权限快照

- **宿主 scope**：`platform.me.read`；**平台**：已登录 + `identity:read`。
- **参数**：无。**不支持条件请求**：插件无法发送 `If-None-Match`，经代理调用始终为普通 200（不会 304）。
- **成功返回 `PermissionsSnapshot`**：

| 字段 | 类型 | 说明 |
|---|---|---|
| `user_id` | integer | 平台账号 ID |
| `character_id` | integer 或 `null` | 可选 EVE 角色快照 |
| `roles` | string[] | 平台角色（含义同 `/me`） |
| `scopes` | string[] | 当前凭据 scope |
| `tier` | object | `{ global, channel?, channel_id? }` |
| `channel_tiers` | array | `[{ channel_id, tier }]` 结构；**当前平台版本恒返回 `[]`**（频道 ACL 快照尚未接入，以 OpenAPI 描述与实际返回为准）。不要用它判断频道内马甲 |
| `fetched_at` | string（date-time） | 快照生成时间 |
| `etag` | string | 快照版本标识（与响应头 `ETag` 同值）；可用于页面内比较，但无法用它发条件请求 |

- **语义提醒**：这是**当前用户的平台权限快照**，不是插件可用范围。用户可能是橙马，但插件仍只能调用自己声明并获得授权的 scope / 端点。`scopes` 里出现 `roster:write` 之类，不代表插件可以调用名册写入接口。
- **常见错误**：同 `/me`。响应体较大时注意只渲染需要的字段。

### `GET /characters/reports/me` — 本人最近的扫描记录

- **宿主 scope**：`platform.characters.read`；**平台**：已登录 + EVE 角色身份；任意马甲可读**本人**记录；绿马 → 403 `GREEN_IDENTITY_NOT_APPLICABLE`。
- **用途**：读取由客户端扫描并上传的本人角色清单扫描历史（最新快照 + 历史摘要），据此了解当前登录账号关联的角色，再按需查询 ESI。
- **查询参数**：

| 参数 | 类型 | 约束 |
|---|---|---|
| `limit` | 整数/数字字符串 | 1–100，平台默认 20；宿主拒绝 0、负数、前导零、小数等 |

- **成功返回**：`CharacterReportSummary[]`，按 `scanned_at` 倒序。**第一条是最新快照**（`characters` 为完整角色清单），其余为历史摘要（`characters` 为 `null`，只有计数）。无记录时返回 `[]`。

| `CharacterReportSummary` 字段 | 类型 | 说明 |
|---|---|---|
| `report_id` | string（uuid） | 报表 ID |
| `account_character_id` | integer | 上传者（EVE 角色 ID） |
| `source` | string | 当前仅 `"client_scan"` |
| `scanned_at` | string（date-time） | 客户端扫描时间（UTC） |
| `received_count` | integer（0–200） | 提交条目数 |
| `rejected_count` | integer（0–200） | 逐条校验拒绝数 |
| `character_count` | integer（0–200） | 快照中的角色数 |
| `characters` | 数组或 `null` | 角色清单；仅最新快照填充，历史摘要为 `null` |
| `characters[]` 元素 | object | `{ character_id, name, corporation_id?, server: "tranquility" / "serenity", modified_at? }` |

- **说明**：扫描历史保留 **90 天**。只返回当前登录用户自己的上报；看不到其他上传者的记录（那属于角色报告聚合，需要相应管理权限）。
- **常见错误**：400 `VALIDATION_ERROR`（`limit` 非法；宿主通常先拦截）；401；403 `GREEN_IDENTITY_NOT_APPLICABLE`；429；500。

```json
[
  {
    "report_id": "0b7a2f3e-6a7a-4c2e-9e0e-8f7d1a2b3c4d",
    "account_character_id": 211400001,
    "source": "client_scan",
    "scanned_at": "2026-12-26T12:00:00Z",
    "received_count": 2,
    "rejected_count": 0,
    "character_count": 2,
    "characters": [
      { "character_id": 211400001, "name": "示例角色", "corporation_id": 98000001, "server": "tranquility" },
      { "character_id": 211400002, "name": "示例小号", "corporation_id": null, "server": "tranquility" }
    ]
  },
  {
    "report_id": "a3c9d1e2-1111-4222-8333-444455556666",
    "account_character_id": 211400001,
    "source": "client_scan",
    "scanned_at": "2026-12-25T08:30:00Z",
    "received_count": 1,
    "rejected_count": 0,
    "character_count": 1,
    "characters": null
  }
]
```

### `GET /characters/reports` — 角色报告聚合视图（需管理权限）

- **宿主 scope**：`platform.characters.read`；**平台**：已登录 + EVE 角色身份 + **仅橙马/黄马**可读。蓝马 → 403 `AUTH_FORBIDDEN`；绿马 → 403 `GREEN_IDENTITY_NOT_APPLICABLE`。
- **用途**：查看所有上传者的角色清单聚合（每个上传者只返回最新快照 + 角色数），支持按上传者、角色、扫描时间过滤与游标分页。仅具备管理权限的账号（橙马/黄马）可读。
- **查询参数**（全部可选；宿主按允许清单校验）：

| 参数 | 类型 | 约束 / 含义 |
|---|---|---|
| `account` | 正整数 | 按上传者（EVE 角色 ID）过滤，≥1 |
| `character` | 正整数 | 按角色 ID 过滤：只返回最新快照中包含该角色的上传者 |
| `from` | RFC 3339 字符串 | 扫描时间下界（含），≤ 64 字符 |
| `to` | RFC 3339 字符串 | 扫描时间上界（含），≤ 64 字符 |
| `limit` | 整数 | 1–200，平台默认 50 |
| `cursor` | 字符串 | 上一页返回的 `next_cursor`；1–512 字符，仅 `[A-Za-z0-9_-]` |

- **成功返回** `{ items: CharacterReportSummary[], next_cursor: string | null }`：
    - `items` 按扫描时间倒序、上传者角色 ID 升序；每个上传者只返回**最新快照**，`characters` 为完整角色清单（不是 `null`），`character_count` 为角色数；
    - `next_cursor` 为 `null` 表示末页；否则把该值原样传给下一次请求的 `cursor`；
    - `items` 可能是 `[]`（无匹配）。
- **权限错误**：403 时原样展示平台 `code`/`message`/`request_id`；不要伪装成空列表，也不要自动降级到其他接口“补齐”数据。
- **常见错误**：400 `VALIDATION_ERROR`；401；403 `AUTH_FORBIDDEN` / `GREEN_IDENTITY_NOT_APPLICABLE`；429；500。

```js
// 需要当前用户是橙马/黄马
const res = await host.platform.request({
  method: "GET",
  path: "/characters/reports",
  query: { limit: 10 }, // 可按需加 account / character / from / to / cursor
});
if (res.status === 200 && Array.isArray(res.data?.items)) {
  // 每个 item 的 characters 为完整清单；next_cursor 非 null 时表示还有下一页
  renderReportSummary(res.data.items, res.data.next_cursor);
}
```

### `POST /characters/enrich` — 批量补全角色档案

- **宿主 scope**：`platform.characters.read`；**平台**：已登录 + EVE 角色身份；任意马甲；绿马 → 403 `GREEN_IDENTITY_NOT_APPLICABLE`。
- **用途**：用 1–100 个角色 ID 批量补全角色名、军团/联盟 ID 与名称（角色/军团/联盟名称走平台统一 ESI 代理的缓存与降级）；语义是只读补全，虽然 HTTP 方法是 `POST`。
- **请求体**（必须是 JSON 对象，只允许 `character_ids`）：

```json
{ "character_ids": [211400001, 211400002, 211400003] }
```

| 规则 | 说明 |
|---|---|
| 数量 | 原始元素个数 1–100（重复值也计入原始个数；宿主校验） |
| 元素 | JSON 正整数（`> 0`、`i64` 范围；拒绝字符串、浮点、布尔、`null`、`0`、负数）；宿主与平台都会按首次出现去重保序 |
| 额外字段 | 不允许（如 `names`、`headers` 等 → `INVALID_ARGUMENT`） |
| 大小 | 紧凑序列化后 ≤ 16 KiB（宿主）；不会触达上游的失败 |

- **成功返回**：`{ characters: CharacterEnrichItem[], stale: boolean }`；`characters` 按请求 ID 顺序去重后的结果：

| 字段 | 类型 | 说明 |
|---|---|---|
| `character_id` | integer | EVE 角色 ID |
| `name` | string 或 `null` | 角色名；ESI 不可用时为 `null` |
| `corporation_id` | integer 或 `null` | 军团 ID |
| `corporation_name` | string 或 `null` | 军团名（经批量名称解析补全） |
| `alliance_id` | integer 或 `null` | 联盟 ID |
| `alliance_name` | string 或 `null` | 联盟名（经批量名称解析补全） |
| `stale` | boolean | 本条为降级/不完整结果（ESI 故障/限流/名称缺失） |
| `error_code` | string 或 `null` | 本条失败的细分原因，如 `NOT_FOUND`、`RATE_LIMITED`、`UPSTREAM_UNAVAILABLE` |

- **语义**：**不阻塞**——ESI 限流/上游不可用时仍可能返回 200，能查到的角色正常返回，查不到的条目 `stale: true` + `error_code`；角色在 ESI 中不存在时该条目为空档案 + `error_code: "NOT_FOUND"`（`stale: false`）；名称解析失败只影响名称字段、角色 ID/名仍返回且条目 `stale: true`。顶层 `stale: true` 表示存在任一降级/不完整条目。请按 `character_id` 匹配，不要依赖数组顺序之外的字段；没有名字时回退显示角色 ID。
- **常见错误**：400 `VALIDATION_ERROR`（平台结构校验；宿主会先拦截大多数）；401；403（绿马）；429；500。

### `GET /esi/characters/{id}` — 角色公开档案

- **宿主 scope**：`platform.esi.read`；**平台**：已登录 + EVE 角色身份 + `esi:read` 平台 scope。
- **路径参数**：`{id}` 为 EVE 角色 ID 的正整数（`1..=i64::MAX`，不带前导零，≤ 19 位）；宿主把不合法的 ID 当作目标不允许（`PLATFORM_TARGET_NOT_ALLOWED`）。无 query/body。
- **成功返回**：`{ data: EsiCharacter, stale: boolean, fetched_at: string }`：

| 字段 | 类型 | 说明 |
|---|---|---|
| `data` | object | `EsiCharacter`（ESI 公开角色档案；**`name` 必填**，其余字段可能缺失；ESI 新增字段会一并透传，请忽略未知字段） |
| `data.name` | string | 角色名 |
| `data.description` | string | 角色描述（玩家自填，可空） |
| `data.birthday` | string | 创建时间 |
| `data.bloodline_id` / `ancestry_id` / `race_id` / `faction_id` | integer | 血脉 / 祖先 / 种族 / 势力 ID |
| `data.corporation_id` / `alliance_id` | integer | 当前军团 / 联盟 ID（不在联盟时可能缺省） |
| `data.gender` | `"male"` / `"female"` | 性别 |
| `data.security_status` | number | 安等 |
| `data.title` | string | 军团头衔（可能为空） |
| `stale` | boolean | `true`：ESI 故障时返回的过期缓存（降级数据） |
| `fetched_at` | string（date-time） | 数据实际获取时间；`stale: true` 时是旧缓存的获取时间，不是响应时间 |

- **说明**：平台统一代理带缓存/限流/降级；`data` 中**没有** `character_id`（用你请求的 ID 回填）。`stale: true` 时在 UI 上明确标注“降级缓存/取数时间”，不要冒充实时数据。响应中没有 `ETag`/`X-ESI-Stale` 头可用。
- **常见错误**：
    - 401（登录失效）；
    - 403 `GREEN_IDENTITY_NOT_APPLICABLE`（绿马）或 `AUTH_FORBIDDEN`（缺少 `esi:read`）；
    - 404 `NOT_FOUND`（ESI 中的权威结论：角色不存在/未收录；**不会**用旧缓存降级，不要重试）；
    - 429 `RATE_LIMITED`（平台/上游限流；`Retry-After` 头不转发）；
    - 500；503 `UPSTREAM_UNAVAILABLE`（ESI 不可用且无本地缓存；有旧缓存时改为 200 + `stale: true`）。
- 返回值中 `data` 仅保证 `name`；其它字段请按可选处理。

```js
async function loadCharacter(characterId) {
  const res = await host.platform.request({
    method: "GET",
    path: `/esi/characters/${characterId}`, // characterId 必须是你校验过的正整数
  });
  if (res.status === 200 && res.data && res.data.data && typeof res.data.data.name === "string") {
    const profile = res.data.data;
    renderCharacter({
      characterId, // data 中没有 character_id，用请求 ID 回填
      name: profile.name,
      corporationId: profile.corporation_id ?? null,
      allianceId: profile.alliance_id ?? null,
      stale: res.data.stale === true,
      fetchedAt: res.data.fetched_at,
    });
  } else if (res.status === 404) {
    showEmpty("未找到该角色的 ESI 档案");
  } else {
    showPlatformError(res.status, res.data);
  }
}
```

### `GET /esi/corporations/{id}` — 军团公开档案

- **宿主 scope**：`platform.esi.read`；**平台**：已登录 + EVE 角色身份 + `esi:read`。`{id}` 为军团 ID（正整数，同上规则）；无 query/body。
- **成功返回**：`{ data: EsiCorporation, stale, fetched_at }`：

| 字段 | 类型 | 说明 |
|---|---|---|
| `data.name` | string（必填） | 军团名 |
| `data.ticker` | string（必填） | 军团简称 |
| `data.member_count` | integer | 成员数 |
| `data.ceo_id` / `creator_id` | integer | CEO / 创建者角色 ID |
| `data.alliance_id` | integer | 所属联盟 ID |
| `data.faction_id` | integer | 势力 ID（NPC 军团） |
| `data.date_founded` | string（date-time） | 成立时间 |
| `data.description` | string | 军团描述 |
| `data.home_station_id` | integer | 总部空间站 ID |
| `data.shares` | integer | 已弃用字段，仅为兼容透传 |
| `data.tax_rate` | number | 税率 |
| `data.url` | string | 军团主页 |
| `data.war_eligible` | boolean | 是否可宣战 |
| `stale`、`fetched_at` | boolean、string | 同角色档案的降级语义 |

- **说明与错误**：缓存、ETag 重验证、限流、降级语义与 `/esi/characters/{id}` 一致；`data` 可含 ESI 新增字段，忽略未知字段。401、403、404 `NOT_FOUND`（权威结论，不降级）、429、500、503（无缓存时）/200 `stale: true`（有旧缓存时）。

### `GET /esi/alliances/{id}` — 联盟公开档案

- **宿主 scope**：`platform.esi.read`；**平台**：已登录 + EVE 角色身份 + `esi:read`。`{id}` 为联盟 ID（正整数，同上规则）；无 query/body。
- **成功返回**：`{ data: EsiAlliance, stale, fetched_at }`：

| 字段 | 类型 | 说明 |
|---|---|---|
| `data.name` | string（必填） | 联盟名 |
| `data.ticker` | string（必填） | 联盟简称 |
| `data.creator_id` | integer | 创建者角色 ID |
| `data.creator_corporation_id` | integer | 创建者军团 ID |
| `data.executor_corporation_id` | integer | 执行军团 ID |
| `data.faction_id` | integer | 势力 ID |
| `data.date_founded` | string（date-time） | 成立时间 |
| `stale`、`fetched_at` | boolean、string | 同角色档案的降级语义 |

- **说明与错误**：与 `/esi/characters/{id}` 相同（401、403、404、429、500、503；有旧缓存时 200 + `stale: true`）。`data` 可含 ESI 新增字段。

### `GET /esi/universe/names` — 批量 ID → 名称

- **宿主 scope**：`platform.esi.read`；**平台**：已登录 + EVE 角色身份 + `esi:read`。
- **用途**：把 EVE ID（角色、军团、联盟、星系、空间站、物品类型等）批量解析为名称与类别；适合在补全角色档案之外单独解析 ID。
- **查询参数**：

| 参数 | 类型 | 约束 |
|---|---|---|
| `ids` | 字符串（必填） | 逗号分隔的正整数列表，如 `"211400001,211400002"`；原始字符串 ≤ 2048 字符；原始项数 ≤ 100（重复项也计入原始项数）；各项两侧允许 ASCII 空格；宿主去重保序并规范化为 `1,2,3` 后发送；空项、符号、小数、非 ASCII、0、负数、超范围均拒绝 |

- **成功返回**：`{ data: [{ id, name, category }], stale, fetched_at }`：
    - `data` 顺序不保证，**按 `id` 匹配**；请求中无法解析/未收录的 ID 可能不会出现在 `data` 里，请把未返回的 ID 单独列出或回退显示 ID；
    - `id`：EVE ID（整数）；`name`：名称；`category`：`alliance`、`character`、`constellation`、`corporation`、`faction`、`inventory_type`、`region`、`solar_system`、`station` 之一；
    - `stale: true` 表示降级缓存；`fetched_at` 同其它 ESI 端点。
- **常见错误**：400 `VALIDATION_ERROR`（`ids` 非法；宿主会先拦截空/超长/超数量/非正整数，平台仍做权威校验）；401；403（绿马 / 缺少 `esi:read`）；429；500；503（ESI 不可用且无缓存；有缓存时 200 + `stale: true`）。

```js
const ids = [211400001, 211400002];
const res = await host.platform.request({
  method: "GET",
  path: "/esi/universe/names",
  query: { ids: ids.join(",") },
});
if (res.status === 200 && Array.isArray(res.data?.data)) {
  const byId = new Map(res.data.data.map((item) => [item.id, item]));
  for (const id of ids) {
    const item = byId.get(id);
    renderName(id, item ? `${item.name}（${item.category}）` : "未返回名称");
  }
}
```

## 权限与角色规则速查

- **`/me`、`/me/permissions`**：任何已登录用户（含绿马）都可读自己的身份/权限快照；平台需要 `identity:read`。
- **`/characters/*`**：需要 EVE 角色身份；绿马 → 403 `GREEN_IDENTITY_NOT_APPLICABLE`。
    - `/characters/reports/me`：任意马甲，仅返回本人上传记录；
    - `/characters/enrich`：任意马甲（需 EVE 身份）；
    - `/characters/reports`：仅橙马/黄马；蓝马 → 403 `AUTH_FORBIDDEN`；绿马 → 403 `GREEN_IDENTITY_NOT_APPLICABLE`。
- **`/esi/*`**：需要 EVE 角色身份（绿马 403 `GREEN_IDENTITY_NOT_APPLICABLE`）且平台凭据含 `esi:read`（否则 403 `AUTH_FORBIDDEN`）。
- **403 不等于空数据**：不要用空列表/默认值伪装无权限，不要换端点重试或绕过。把平台 `code` 与 `message` 展示出来，按 `code` 给出“仅橙/黄马可读”“绿马不适用”“当前账号无权限”等说明，保留用户手动重试入口。
- **scope 授权**：在 manifest `platformScopes` 中声明实际使用的范围，安装时由用户整体授权；scope 不可单独撤回；升级新增 scope 时遵循安装/更新提示。停用或卸载插件即停止平台调用。
- **角色层级只影响平台**：插件不需要在客户端实现权限判断来“保护”数据——任何客户端判断都可以被绕过；真正权威的是平台对当前用户角色的校验。插件只应据返回结果做展示与错误提示。

## 数据最小化、隐私与 CSP

- **平台数据只经宿主代理**：不要直接 `fetch`/XHR/WebSocket 访问平台 API，也不要尝试读取 token、Cookie、localStorage 中的会话信息。插件页面运行在沙箱中，拿不到这些凭据；宿主只代发固定 9 条端点。
- **CSP 与 `origins`**：插件页面的 CSP `connect-src` 由 manifest 的 `origins` 决定（未声明任何 origin 时为 `'none'`），不允许页面直连平台或其它未声明站点。`origins` 只影响页面**直接网络访问**（如加载你自己的 API），与 `platform.request` 无关；平台 API 不通过 `origins` 直连。
    - 如确需页面直连外部服务：`origins` 最多 8 个，每项必须是**小写、精确的 `https://<host>`**（默认 443，不写端口），不能含路径/查询/fragment/userinfo/通配符/端口；host 不能是 IP 字面量（含私网/环回）、`localhost`、`*.localhost`、`*.local`、`*.localdomain`、`*.internal`、`*.home.arpa` 或单标签主机名；host 至少两级 DNS 域名、标签 ≤ 63 字符，IDN 用 punycode；每项 ≤ 200 字符，不可重复。完整规则见 [权限、安全与沙箱](../guide/permissions-and-security.md)。
    - **不要**为了“直连平台更快”而把平台地址放进 `origins`：平台仅支持通过 `platform.request` 访问；直连平台 API 不属于插件支持范围，也拿不到宿主代发的用户凭据。
- **最小化收集**：只请求当前界面需要的端点与字段；不要把整份 `/me/permissions`、角色清单、ESI 档案原样展示或长期缓存。角色名、用户 ID、军团/联盟信息、扫描记录等都属于个人数据，只在内存中保存渲染所需部分；不要写入 KV/文件，也不要写入日志或 URL。
- **不要外传**：不要把平台返回的数据发送到第三方、拼进外链 URL/查询参数、或放入通知正文。`host.log` 只记计数、状态码、错误码，不记角色名、用户 ID、角色 ID、token、query 值或响应体。
- **本地存储**：`host.kv` 与 `host.fs` 默认明文保存；不要存 token/凭据或敏感平台数据。`meta.lastRefreshAt` 这类仅记录刷新时间的辅助信息可以存 KV；角色/ESI/权限数据只放内存（官方样例如此）。
- **错误与提示**：不要回显上游 `message` 里可能出现的敏感内容；`request_id` 可展示用于排障。不要把 token/凭据放进任何错误文案。
- **外链**：`openExternal` 只打开 `https://` 链接且无需 `origins`；不要把平台数据或凭据拼进外链的 query/fragment。

## 错误处理建议

1. **两层错误分开**：`try/catch` 捕获宿主 reject（`{ code, message, details?, retryAfter? }`）；`res.status` 处理上游状态（`{ status, data }`）。不要把 401/403/429 的 `{status,data}` 当成宿主错误，也不要把宿主 `INVALID_ARGUMENT` 当成业务空态。
2. **先校验形状再渲染**：200 时校验 `data` 的类型/必需字段（例如 `/me` 的 `user_id` 为正整数、`/esi/characters/{id}` 的 `data.name` 为字符串、`/characters/reports/me` 是数组）；不符合时保留旧数据并提示“响应格式与预期不符”，不把异常数据当正常数据渲染。
3. **按 `code` 分支**（上游）与 `err.code`（宿主）：`401` → 需要登录，暂停自动刷新；`403 AUTH_FORBIDDEN` / `GREEN_IDENTITY_NOT_APPLICABLE` → 无权限/不适用，不重试；`404` → 未找到；`429` → 退避倒计时；`5xx` → 可重试错误。`SCOPE_NOT_GRANTED` 检查 `details.scope`，只影响对应 scope 的面板。
4. **失败请求不要立即自动重试**：避免放大 429。等待 `retryAfter`（宿主限流）或固定退避（样例对上游 429 兜底 30 秒），或等下一次定时/手动刷新。
5. **部分失败不拖垮整页**：多个面板（账号/角色/ESI/权限）可分别失败、分别展示错误与重试；`/me` 失败不必阻止展示角色列表，ESI 失败不必阻止角色行回退显示 ID。
6. **页面侧兜底超时**：宿主默认 5 秒上游超时会先返回 `UPSTREAM_ERROR/TIMEOUT`；若页面还需要防呆，可加更长的页面计时（样例 25 秒）仅用于停止等待与提示，不要当成平台超时。
7. **自动刷新**：页面隐藏时暂停计时、恢复可见后按需刷新；刷新进行中不重入；未登录/全部失败时不要排程；手动刷新保留。

### 典型示例：读取当前账号并加载第一个角色

```js
const host = window.ybbubbleHost;

function isPositiveInt(value) {
  return typeof value === "number" && Number.isInteger(value) && value > 0;
}

async function loadAccountDashboard() {
  if (!host || typeof host.platform?.request !== "function") {
    return showState("no-host"); // 浏览器静态预览，不伪造数据
  }

  // 1) 当前身份摘要
  let meRes;
  try {
    meRes = await host.platform.request({ method: "GET", path: "/me" });
  } catch (err) {
    if (err && err.code === "TOKEN_EXPIRED") return showState("login-required");
    if (err && err.code === "SCOPE_NOT_GRANTED") return showState("scope-required", err.details?.scope);
    if (err && err.code === "RATE_LIMITED") return showRateLimited(err.retryAfter);
    return showHostError(err);
  }
  if (meRes.status === 401) return showState("login-required");
  if (meRes.status === 403) return showForbidden(meRes.data);
  if (meRes.status !== 200 || !meRes.data || !isPositiveInt(meRes.data.user_id)) {
    return showPlatformError(meRes.status, meRes.data); // 含形状不符
  }
  const me = meRes.data;
  renderIdentity({
    displayName: me.character_name || me.voice_name || `用户 #${me.user_id}`,
    tier: me.tier?.global ?? null,
    roles: Array.isArray(me.roles) ? me.roles : [],
  });

  // 2) 本人最新角色清单（无角色时直接结束，不请求 ESI）
  let reportsRes;
  try {
    reportsRes = await host.platform.request({
      method: "GET",
      path: "/characters/reports/me",
      query: { limit: 10 },
    });
  } catch (err) {
    return showPanelError("reports", err); // 失败不拖垮账号卡
  }
  if (reportsRes.status !== 200 || !Array.isArray(reportsRes.data)) {
    return showPanelError("reports", reportsRes.status, reportsRes.data);
  }
  const latest = reportsRes.data[0];
  const characters = Array.isArray(latest?.characters) ? latest.characters : [];
  if (characters.length === 0) return renderCharacters([]); // 空态，不调用 ESI

  // 3) 为选中的角色加载 ESI 档案（示例取第一个角色的正整数 ID）
  const selectedId = characters[0].character_id;
  if (!isPositiveInt(selectedId)) return renderCharacters(characters);

  try {
    const esiRes = await host.platform.request({
      method: "GET",
      path: `/esi/characters/${selectedId}`,
    });
    if (esiRes.status === 200 && esiRes.data?.data && typeof esiRes.data.data.name === "string") {
      renderProfile(selectedId, esiRes.data.data, esiRes.data.stale === true, esiRes.data.fetched_at);
    } else if (esiRes.status === 404) {
      showProfileEmpty("未找到该角色的 ESI 档案");
    } else {
      showProfileError(esiRes.status, esiRes.data);
    }
  } catch (err) {
    showProfileError("host", err);
  }
}
```

!!! warning "常见错误用法"
    - 写 `path: "/api/v1/me"`、`path: "https://…/api/v1/me"`、`path: "/me?x=1"` → 全部被拒（`PLATFORM_TARGET_NOT_ALLOWED`）。`query` 必须放在 `query` 对象里。
    - 传 `headers: { "If-None-Match": "…" }` → `INVALID_ARGUMENT`。宿主不转发任何自定义头。
    - 对 `/characters/reports` 未检查用户角色，蓝马/绿马收到 403 却显示“暂无数据” → 误导；应原样展示 403 并说明权限要求。
    - 把 `res.data` 当成功数据而不检查 `res.status`：上游 403/429 的 `data` 是错误对象（`{ code, message, request_id }`），不是业务数据。
    - 自动刷新遇 429 立刻重试 → 放大限流；应等待/退避。
    - 把 `/me` 返回的 `scopes` 当成插件可调用范围，或用它推断插件权限 → 两层权限是独立的。

## 已知限制与差异

- **上游 `Retry-After` 不可见**：上游 429/503 的 `Retry-After`、`ETag`、`X-RateLimit-*`、`X-ESI-Stale` 响应头都不会交给插件；只有 `{ status, data }`。上游 429 的响应体不含 `retryAfter` 字段（中间件限流体为 `{ code: "RATE_LIMITED", message, request_id }`；ESI 相关 429 的 `details.endpoint` 可能可见）。请用保守退避；只有宿主限流 reject 的 `retryAfter` 是精确的。
- **`/me/permissions` 条件请求不可用**：`If-None-Match` 不转发，不会得到 304，无法复用 ETag 做平台缓存。`etag` 字段仅可用于页面内比较。
- **`/esi/*` 的 `data` 不保证字段齐全**：OpenAPI 仅强制少数必需字段（角色 `name`；军团/联盟 `name`、`ticker`），并且允许 ESI 新增字段透传；请按可选字段防御读取，不依赖未列出的字段。
- **404 与降级**：ESI 资源不存在返回 404（权威结论，不用旧缓存降级）；ESI 故障时若有旧缓存返回 200 + `stale: true`，无缓存则 503 `UPSTREAM_UNAVAILABLE`。`stale: true` 不是错误，但展示时应明确标注；`stale: true` 且 `fetched_at` 很旧时不要当作实时数据。
- **绿马与角色相关端点不适用**：`/characters/*` 与 `/esi/*` 对绿马返回 403 `GREEN_IDENTITY_NOT_APPLICABLE`；`/me` 可正常返回（`character_name` 为 `null`），但不要用绿马账号调用角色/ESI 功能。
- **角色报告聚合需管理权限**：`/characters/reports` 是角色报告聚合视图，仅橙/黄马可读；普通成员无法读取（403），这不是插件 bug，也不能通过声明 scope 绕过。
- **超时/大小/限流为宿主默认值**：宿主侧默认 5 秒超时、8 MiB 响应上限、60 次/分钟/插件限流；客户端配置或平台策略可能调整，以上限与当前客户端实际行为为准。页面侧 25 秒/30 秒兜底是官方样例的实践建议，不是平台承诺。
- **平台接口会演进**：本页以 OpenAPI 1.49.0 与 2027-01-02 的当前正式客户端/平台的公开行为为准；新增字段向后兼容时请忽略未知字段；如发现实际行为与文档不一致，以当前正式客户端/平台为准并欢迎反馈（不要公开粘贴 token、Cookie 或未脱敏的个人数据）。

## 平台其它公开 HTTP 契约（不属于插件桥允许清单）

平台 OpenAPI **1.49.0** 还声明了客户端市场与签名信任相关的 HTTP 接口（需登录 Bearer 的目录/详情/公钥查询，以及公开诊断的 `/api/v1/plugins/health`）：

- 目录/详情返回平台签名公钥 `signing_key` 与 keyring 数组 `signing_keys`，客户端按版本 `platform_key_id` 选公钥验签并支持轮换后回退 `GET /api/v1/plugins/signing-keys/{key_id}` 查询；
- `GET /api/v1/plugins/signing-key` 返回当前活跃公钥；`GET /api/v1/plugins/health` 返回 `enabled`、`signing_key_ready`、`using_default_signing_key` 等状态布尔字段（不含密钥材料）。

**边界提醒**：上述端点是客户端与平台之间的市场/运维 HTTP 契约，**不在** `host.platform.request` 的 9 条只读允许路径内——插件页面通过桥调用 `/plugins/...` 会被拒绝为 `PERMISSION_DENIED`（`PLATFORM_TARGET_NOT_ALLOWED`）。字段级说明与验签信任规则见[发布与上下架 · 平台签名公钥 keyring 与健康端点](../guide/publishing.md#signing-keyring)。

## 核对来源

- 平台接口契约：YBBubble 平台 OpenAPI **1.49.0**（上述 9 条只读端点 `/me`、`/me/permissions`、`/characters/reports`、`/characters/reports/me`、`/characters/enrich`、`/esi/characters/{character_id}`、`/esi/corporations/{corporation_id}`、`/esi/alliances/{alliance_id}`、`/esi/universe/names` 的路径、参数、响应 schema、错误响应与权限说明，以及市场 keyring / 健康端点契约）。
- 宿主对平台只读代理的公开契约：允许清单与请求校验、错误模型与 `details.reason`、限流（60 次/分钟/插件）、超时（默认 5 秒）与响应上限（8 MiB）、enrich 请求体上限（16 KiB）及响应透传方式；以当前正式客户端实际行为为准。
- 官方样例：`sample-sidebar-api`、`sample-data-panel` 的 README 与 `ui/core.js`（实际调用时机、预算、429 退避、错误映射与形状防御）；详见 [官方样例导览](../guide/samples.md)。
- 如实际表现与文档不一致，以当前正式客户端/平台为准并欢迎反馈。
