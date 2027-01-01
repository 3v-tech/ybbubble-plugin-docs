# 界面与驻留区

> 插件界面出现在哪里、怎么被打开、每个驻留区多大、如何随主题与尺寸自适应，以及侧栏 iframe / 独立窗口 / 置顶浮层的生命周期与常见坑。
>
> **适用版本**：插件 API 1.0（`apiVersion: "1.0"`）· **最后核对**：2027-01-02

一个插件**只有一个顶层页面入口** `manifest.entry`（例如 `ui/index.html`），但可以在 manifest 的 `surfaces` 里声明多个驻留区：`sidebar`（右侧栏，支持多个不同 `id`）、`window`（独立窗口）、`overlay`（置顶浮层）。宿主把**同一个 `entry`** 加载到每个驻留区实例里；页面通过 `await host.getContext()` 返回的 `surface` / `instanceId` / `surfaceId`（当前 surface 在 manifest 中的声明 `id`）判断自己当前在哪里，再渲染对应视图。

另有「**插件页**」：它是宿主自己的管理页面（已安装 / 插件市场 / 全局设置），**不是**插件驻留区，也不由 manifest 声明。两者不要混淆。

相关页面：[manifest.json 参考](manifest.md)（`surfaces` 字段与枚举）· [Host Bridge API](../reference/host-bridge.md)（`host.surface.*`、`getContext`、KV、事件）· [权限、安全与沙箱](permissions-and-security.md)（CSP 与隔离）· [本地开发与安装](local-development.md)（调试与覆盖安装）。

## 四种入口一览

| 入口 | 是否 manifest 声明 | 怎么打开（当前客户端） | 尺寸与形态 | 实例 |
|---|---|---|---|---|
| **右侧栏 `sidebar`** | `surfaces.sidebar[]`；至少声明一项 | 点击右侧 rail 中的插件图标（只有已启用且声明了 `sidebar` 的插件才会出现）；右键/`Shift+F10` 菜单还有「固定到顶部 / 取消固定」「弹出独立窗口」「在插件页查看」「关闭标签页（已打开时）」 | 主窗口右侧内容列内的同层沙箱 iframe，宽度随窗口变化、高度撑满右栏；页面内部纵向滚动 | 单实例，`instanceId` 恒为 `"default"` |
| **独立窗口 `window`** | `surfaces.window[]` | ① rail 图标右键菜单「弹出独立窗口」（打开 `window[0]`）；② 插件自己的界面调用 `host.surface.open({ type: "window", id: "..." })` | 系统窗口（标题栏、任务栏、可缩放、最小化）；默认 **560×720**，最小 **320×240**；位置/尺寸持久化 | `multiOpen: true` 可多开；实例 ID 为 `"1"`、`"2"`… 或显式传入 |
| **置顶浮层 `overlay`** | `surfaces.overlay[]` | ① 插件页面调用 `host.surface.open({ type: "overlay", id: "..." })`（如插件侧栏控制面板的按钮）；② 客户端「插件 → 已安装 → 该插件 → **窗口与浮层**」控制区手动打开 | 无边框、无阴影、不占任务栏/Alt-Tab、始终置顶、不抢焦点；默认 **320×180**，最小 **120×64**，不可缩放 | `multiOpen: true` 可多开；实例 ID 同上 |
| **插件页** | ❌ 不是 surface | 点击右侧 rail 底部的拼图图标「插件」 | 宿主的右栏页面（占据右侧内容列）；顶级标签「已安装 / 插件市场 / 全局设置」；用于安装、启用/停用、卸载、安装本地插件、管理通知与热键 | 不属于插件 |

几个直接结论：

- **`entry` 是唯一顶层页面入口**：`SidebarSurface` 只有 `id`/`title`（没有 `entry` 字段），`window`/`overlay` 也没有独立 `entry` 字段，不能直接在 manifest 给不同驻留区指定不同 HTML 文件。要按驻留区呈现不同界面，可在页面里读 `getContext().surface` 与 `getContext().surfaceId` 切换视图/CSS 类，或在入口用外部同步脚本在侧栏 iframe（`window.self !== window.top`）下跳转到同包 `ui/` 内的另一个 HTML（官方新版 `sample-overlay-voice` 即此做法：`ui/entry.js` 把侧栏分流到 `ui/control.html`，原生浮层留在 `ui/index.html`）。
- **只有声明了 `sidebar` 的已启用插件才出现在 rail**。只声明 `window` 或 `overlay` 的插件，用户现在还可以通过「插件 → 已安装 → 该插件 → **窗口与浮层**」控制区手动打开/恢复实例；同时**仍推荐**声明一个 `sidebar` 作为日常入口，在侧栏放「打开窗口 / 打开浮层」按钮（`window` 也可借助 rail 右键菜单打开第一个声明）。
- **「窗口与浮层」官方控制入口在插件详情里**：旧的顶层「窗口与浮层」标签与大型 `SurfaceManagerPanel` 页面不挂载，但当前客户端在**插件详情/已安装详情**中提供精简的 **「窗口与浮层」控制区**：列出该插件声明的 `window`/`overlay` 与存活实例（即使实例还没创建也可点「打开」），支持打开/显示聚焦（`open`/`focus`）、隐藏（`close`）、**销毁**（`plugins_surface_destroy`，真销毁 WebView 并持久化 `visible=false`，区别于只隐藏的 `close`）、置顶开关、重置位置，以及 Overlay **鼠标穿透 ↔ 可交互**模式切换（需 manifest 声明 `userSwitchable: true`；`false` 时锁定为 `interaction.default`）。插件桥 `surface.*` 本身仍只有 `open / focus / close / setUnread`，不能在插件 JS 里调切换模式、置顶或重置位置的方法。
- **插件页不是给插件注入用的**：你不能在插件页里渲染自定义内容，也不能在 manifest 里声明「插件页」；它只展示宿主管理的安装/市场/设置内容。

### 当前客户端从哪里操作

```text
右侧 rail（48px 竖栏）
├── 聊天 / 设置 等宿主入口
├── 插件图标 × N（按顺序排列，可固定到顶部）── 点击 → 右侧内容区显示该插件的 sidebar iframe
│     └── 右键 / Shift+F10：固定到顶部 / 取消固定
│                          弹出独立窗口（打开 window[0] 声明；未声明时点它会提示无法弹出）
│                          在插件页查看
│                          关闭标签页（已打开时）
└── 底部拼图图标「插件」── 点击 → 右侧内容区显示插件页（已安装 / 插件市场 / 全局设置）
```

- 「弹出独立窗口」只打开 manifest 中**第一个** `window` 声明；其它 window 声明需要插件在页面里用 `host.surface.open({ type: "window", id: "..." })` 打开。
- sidebar 支持声明多个不同 `id` 的项（同一 `sidebar` kind 内 `id` 唯一）。rail 默认入口对应第一个 `sidebar` 声明；通过 `host.surface.open({ type: "sidebar", id: "<声明 id>" })` 或带 `surfaceId` 的宿主侧栏打开请求打开时，客户端会按指定 `surfaceId` 渲染对应侧栏（未指定时回退第一个）。由于都加载同一个 `entry`，页面需按 `getContext().surfaceId` 渲染对应面板。
- 插件被停用/卸载/覆盖安装后，它的窗口与浮层会被关闭、实例被释放；重新启用后需要用户重新打开（或再次由页面调用 `surface.open`）。

## 侧栏 `sidebar`：同层沙箱 iframe

### 布局与宽度

侧栏不是独立窗口，而是主窗口 DOM 里的同层沙箱 iframe，占据**右侧内容列**。按当前布局：

| 部分 | 宽度 |
|---|---|
| 左侧频道区 | 约 `316px`（仅当插件页打开且窗口 `< 1000px` 时会收窄到约 `220px`，与你的插件无关） |
| 分隔线 | `2px` |
| 右侧内容列（你的侧栏 + rail） | 最小约 `511px + 48px`，随窗口变宽 |
| 右侧 rail | `48px` |
| **插件侧栏 iframe 实际宽度** | 右侧内容列 − rail ≈ **窗口宽度 − 366px**：约 900px 宽窗口下 ≈ 534px；约 1100px 宽窗口下 ≈ 734px；继续放大窗口会更宽 |

- 高度 = 主窗口内容区高度，随窗口高度变化。
- **不要把宽度写死**（例如固定 `width: 380px` 或假设只有 300px）。用 `width: 100%`、`max-width: 100%`、`min-width: 0` 的流式布局；内容建议按「约 320px 起仍可用、宽到 800px+ 自然伸展」设计。如果你同时声明 `window`，同一份页面还要能在窗口最小宽度 `320px` 下工作。
- 宿主 rail / 频道区 / 插件页都不会覆盖你的 iframe；侧栏页面顶部不需要模拟宿主标题栏，直接从自己的内容开始即可。
- 页面内容超出时由 **iframe 内部滚动**（`body` 或你指定的滚动容器）。不要依赖宿主外层替你滚动，也不要让 `html, body` 固定高度把内容裁掉。常见做法：`html, body { margin: 0; }` + `min-height: 100vh`；或 `height: 100%` 的 flex 布局 + 中间区域 `overflow-y: auto`。

### 同源、沙箱与隔离

侧栏页面由宿主从已安装插件包内的 `ui/**` 加载，资源地址由宿主内部生成、随当前驻留区实例生命周期有效；不要缓存、拼装或依赖具体地址。关键事实：

- `<iframe sandbox="allow-scripts">`（**不含 `allow-same-origin`**）：允许脚本执行，文档处于 **opaque origin**。相对路径的 CSS/JS/图片/音频等通过 `<link>`/`<script src>`/标签加载的静态资源正常（宿主已把 CSP 响应头与 HTML CSP meta 中的 `'self'` 补全为 `'self' http://ybplugin.localhost`）。`fetch`/XHR 受 `connect-src` 限制：默认 `'none'` 时**连包内相对路径的 `./data.json` 也会被 CSP 拦截**；声明了 `origins` 时也只放行那些 HTTPS origin。静态数据请用 JS 模块/脚本变量提供，平台数据走 `host.platform.request`。另外，该 sandbox 不含 `allow-forms` 和 `allow-modals`，`<form>` 提交与 `alert/confirm/prompt` 不可用；保存请用普通按钮 `click`（见[保存/提交类交互](troubleshooting.md#form-submit)）。
- **与宿主主窗口及其它插件 iframe 都互相隔离**：opaque origin 下不能读取 `window.parent` / `window.top` 的 DOM，也不能读取其他插件 iframe 的 DOM 或调用对方的 `window.ybbubbleHost`；`parent.document` 之类访问会抛跨域错误。每个 iframe 的桥调用由 `event.source` 窗口身份与当前实例 token 校验。
- **只通过注入的 `window.ybbubbleHost` 调用宿主能力**。侧栏里不需要、也不应该自己写 `postMessage` 或 `fetch` 到宿主；桥脚本已经处理好与主窗口的通信（`targetOrigin` 由宿主桥按 opaque origin 处理，插件不要干预）。
- **不能嵌套页面**：`frame-src 'none'` 禁止 `<iframe>`/`<frame>`；不能 `window.open`/`target="_blank"`（沙箱与导航允许列表都会阻止）；外链用 `host.openExternal`（需 `external.open`）。
- **不要导航走**：将 `location.href` 指向外部页面不会得到宿主桥，也不是受支持的用法（包内页面跳转如入口分流到 `./control.html` 则会重新加载桥脚本）。
- **页面由宿主专属的插件资源来源提供**，只服务当前插件当前版本的 `ui/**`；不能借 URL 读取其他插件或 `manifest.json`、`logic/`、越界路径。
- **浏览器 Web Storage / IndexedDB 在侧栏不可用**：opaque origin 下 `localStorage`、`sessionStorage` 与 IndexedDB 被浏览器禁用，访问会抛 `SecurityError`，`document.cookie` 也不可用。**偏好与私有数据一律走 `host.kv` / `host.fs`**（`kv` 按「插件 + 当前用户」隔离、原子写、重启保留，`onChange` 可跨实例同步；原生 window/overlay 也建议统一用 `kv.*` 保持一致）。
- **切聊天/折叠右栏只隐藏，关标签/切插件才释放**：点击「文字聊天」、设置、插件主页或折叠右栏（极简模式）时，宿主用 CSS 隐藏当前侧栏 iframe，**不销毁、不重载**：页面 JS 内存状态、定时器与订阅保持存活，切回来立即恢复。显式「关闭标签页」或切换为另一个插件 tab 时才会卸载关闭侧栏；若卸载后该插件**无其它存活 surface**，宿主同时释放其热键与音频。`window`/`overlay` 的关闭同样只是隐藏（见下文）。

### 侧栏里可以做什么

- 读 `host.getContext()` 显示当前上下文（`surface: "sidebar"`、`instanceId: "default"`、`surfaceId` 为当前 sidebar 声明 `id`）。
- 用 `host.platform.request` 读平台只读数据；用 `host.kv`/`host.fs` 存偏好；用 `host.notify.send` 发通知等（都需要对应声明与授权）。
- 调用 `host.surface.open({ type: "window", id: "..." })` 打开自己声明的独立窗口，或 `host.surface.open({ type: "overlay", id: "..." })` 打开浮层；`host.surface.close({ type: "sidebar" })` 请求宿主 UI 关闭侧栏。
- 用 `host.surface.setUnread(count)`（0–9999 的整数）设置**当前驻留区自身**的未读计数：在侧栏里调用会更新 rail 图标上的未读角标（0 不显示，>99 显示 `99+`）。只能设自己的，不能设别的插件或别的实例。
- 监听 `host.kv.onChange` 与 `host.events.subscribe`，与同插件的窗口/浮层同步（写入方自身不会收到回推，见 [Host Bridge API](../reference/host-bridge.md)）。

## 独立窗口 `window`

- **形态**：由宿主创建的系统窗口——有标题栏、出现在任务栏与 Alt-Tab、可缩放、可最小化；`title` 来自 manifest 的 `surfaces.window[].title`（缺省回退插件 `name`）。默认 560×720 逻辑像素，最小 320×240；首次打开在主屏工作区居中；位置/尺寸由宿主持久化；重启后于**登录认证完成后**恢复此前可见实例（登录页不提前弹出）。
- **打开**：
    - rail 图标右键菜单「弹出独立窗口」→ 打开 `surfaces.window[0]`；
    - 插件页面调用 `host.surface.open({ type: "window", id: "main" })`；
    - 显式传 `instanceId` 可复用已有实例或指定新 ID（1–32 位 `[A-Za-z0-9._-]`，不含 `..`）。
- **多开**：`multiOpen: true` 时，省略 `instanceId` 会依次分配最小未占用的正整数（`"1"`、`"2"`…）；显式传入已存在的 `instanceId` 会复用并聚焦，不存在的则新建。`multiOpen: false`（默认）时只有一个实例；已有实例时再传不同的 `instanceId` 会得到 `INVALID_ARGUMENT`（`details.reason: "MULTI_OPEN_DISABLED"`），不传则复用原实例。`multiOpen: false` 首次打开且未传 `instanceId` 时实例 ID 是 `"default"`。
- **打开 = 显示并聚焦**：`surface.open` / `surface.focus` 对 `window` 会取消最小化、显示并聚焦；`window` 默认不置顶（置顶是宿主持久化状态，不是 manifest 字段；用户可在详情「窗口与浮层」控制区切换置顶与重置位置，也可手动打开未创建的实例）。`multiOpen=false` 时重复「打开」优先复用并聚焦已有实例；「窗口与浮层」控制区的「销毁」会真正销毁 WebView 并注销桥，与「隐藏」区分。
- **关闭 = 隐藏，不是销毁**：点窗口的 × / Alt+F4 只是隐藏实例；窗口不销毁、插件不停、页面脚本继续存活（内存状态、定时器、KV 订阅、事件订阅、热键 handler 都还在）。再次 `surface.open`（同一 `instanceId`）或 `surface.focus` 会复用原实例与原页面状态。
- **重启与登出恢复**：重启客户端后，宿主等收到已认证登录事件后才恢复上次可见的 window 实例（隐藏或已销毁的实例不自动恢复，KV 已持久化状态会保留）。登出、切换账号、会话被强制下线时，宿主立即销毁原生 window WebView、持久化 `visible=false` 并清理热键/音频与桥上下文，不会在下一个账号登录后自动弹出旧账号浮层。
- **多实例数据**：每个实例独立加载同一 `entry`、各自有 DOM 与内存状态；同一插件、同一用户共享 KV 命名空间，因此通过 `host.kv` + `kv.onChange` 同步（写入方自身不收到 `onChange`，要自己更新 UI）。`getContext().surface === "window"`，`instanceId` 用来区分实例。
- **滚动**：与侧栏一样，页面自己纵向滚动；内容超出窗口时不要让底部操作栏被裁掉。
- **失败场景**：未声明该 surface → `PERMISSION_DENIED` / `details.reason: "SURFACE_NOT_DECLARED"`；插件已停用 → `PLUGIN_DISABLED`；版本已变化 → `PLUGIN_VERSION_CHANGED`（需重新打开界面）；实例达到上限（单插件 16、全应用 48）→ `SURFACE_LIMIT_REACHED`。

## 置顶浮层 `overlay` {: #overlay }

- **形态**：无边框、无阴影、不可缩放、不占任务栏/Alt-Tab、**始终置顶**、**不主动抢键盘焦点**；默认 320×180，最小 120×64；首次打开在 `defaultMonitor` 指定屏（缺省/`primary` = 主显示器，无法匹配时回退主显示器）的工作区居中；位置/尺寸持久化；重启恢复可见实例。窗口**默认不透明**——请给整页设置自己的背景色/卡片；如需透出桌面/游戏画面，声明 `transparent: true`（见下）。
- **透明背景（`transparent: true`）**：
    - 在 manifest 的 `surfaces.overlay[]` 声明 `"transparent": true`（缺省 `false`）后，宿主创建**透明窗口 + 透明 WebView 背景**；页面把 `html, body` 背景设为 `transparent`，内容卡片/圆角/阴影由页面自行绘制，透明区域就能透出桌面。
    - 需要支持该字段的客户端版本。旧客户端会忽略该字段，仍按不透明窗口渲染；页面里的透明背景会露出 WebView 默认底色，因此如要兼容旧客户端请自行保证不透明底下的可读性（当前没有读取"是否透明"的桥 API）。
    - 透明只改变视觉合成：仍无边框、无系统阴影、始终置顶、不抢焦点；`interaction.default` 的 `click-through`（鼠标穿透、不可聚焦）与 `interactive`（点击后可聚焦）语义不变。透明不等于“可点击”，可点击也不等于“打开时抢焦点”。
    - 仅 `overlay` 支持；写在 `window`/`sidebar` 上按未知字段忽略。不能把 `alwaysOnTop` / `transparent` 当安全边界；独占全屏程序、系统安全桌面等特殊层级不在保证范围内；`visible_on_all_workspaces(false)`（当前虚拟桌面可见）。
- **打开（三种公开途径）**：① 插件页面调用 `host.surface.open({ type: "overlay", id: "hud" })`（参数键必须是 `type`，不是 `kind`）；② 用户在客户端「插件 → 已安装 → 该插件 → **窗口与浮层**」控制区点击「打开」（即使还没创建实例也可打开）；③ 插件自带的侧栏控制面板按钮（如新版 `sample-overlay-voice` 的「打开 / 显示语音浮层」）。因此即使只声明 `overlay` 的旧插件，用户现在也能从详情「窗口与浮层」手动打开；仍推荐同时声明一个 `sidebar` 控制入口，在穿透模式下也能一键显示/隐藏。
- **关闭**：`host.surface.close({ type: "overlay", id: "hud", instanceId: context.instanceId })` 只隐藏当前实例，不销毁页面、不停止插件、不删数据。因为 overlay 没有系统标题栏，若默认 `interactive`，你需要在浮层里放一个「关闭」按钮；若默认 `click-through`，鼠标点不到浮层，关闭只能从侧栏/窗口入口触发，或由入口页面里的热键 handler 调用 `host.surface.close({ type: "overlay", id: "hud" })` 把浮层隐藏（入口页面与浮层属于同一插件，可以操作本插件自己的实例）。
- **多开**：`multiOpen: true` 时实例分配规则与 `window` 相同；每个实例独立页面、共享 KV。`multiOpen: false` 时再次 `open` 复用已有实例。
- **交互模式**：
    - `interaction.default = "click-through"`（缺省）：锁定 + 鼠标穿透 + 不可聚焦。鼠标事件根本不会到达页面，页面里的按钮/表单「存在但点不到」。适合纯展示 HUD。
    - `interaction.default = "interactive"`：可交互、可聚焦，但**不主动抢焦点**（用户点击后才获得焦点）。适合需要点击按钮、滚动成员列表或输入设置的浮层。
    - 页面**无法读取当前交互模式**（`getContext()` 不返回它，桥也没有读取/设置它的 API）。只能根据 `pointermove`/`pointerdown` 等输入事件做近似判断，且要默认按不可交互也能工作。`userSwitchable: true` 时，用户可在详情「窗口与浮层」控制区切换「鼠标穿透 ↔ 可交互」（`userSwitchable: false` 时模式锁定为 `default`）。核心操作若依赖点击，可把 `default` 设为 `interactive`，或声明 `userSwitchable: true` 并引导用户在「窗口与浮层」切换；若追求纯展示，用 `click-through` 并通过侧栏、热键或 KV 控制。
- **「窗口与浮层」控制区能做什么**：在插件详情中，用户可对该 overlay 执行打开/显示聚焦（`open`/`focus`）、隐藏（`close`）、销毁（真销毁 WebView、注销 Bridge 并持久化 `visible=false`，重启不再自动弹出）、置顶开关、重置位置与（`userSwitchable: true` 时）交互模式切换。`multiOpen=false` 时重复「打开」复用并聚焦已有实例；插件桥内没有对应的 `destroy`/`setMode`/`setPinned`/`setBounds` 方法。
- **置顶**：`alwaysOnTop` 字段是声明/预留，overlay 运行时恒为置顶；写 `false` 不会改变默认置顶行为，也不报错（用户侧置顶控制见详情「窗口与浮层」面板实际开关）。
- **焦点**：`surface.open` / `surface.focus` 对 overlay 只显示、不抢焦点；浮层不会从用户正在输入的地方抢走键盘。也正因如此，浮层内的 `keydown` 只有在用户点击（可交互模式）后才可靠；全局快捷键请用 `hotkey.global`。
- **尺寸**：浮层默认较小（320×180）。把核心信息放在最上面；次要说明可省略/折叠；不要依赖悬停；`120×64` 时至少保留最关键的一行状态。不要设置固定高度大于视口；用紧凑的 CSS（见下文）。

## `host.surface.*` 速查

完整参数、返回（`SurfaceView` 字段）与错误见 [Host Bridge API](../reference/host-bridge.md)，这里只列最常用的：

```js
const host = window.ybbubbleHost;
const ctx = await host.getContext(); // { pluginId, version, surface, instanceId, surfaceId? }

// 打开本插件已声明的驻留区；id 省略时取该类型第一个声明
const overlayView = await host.surface.open({ type: "overlay", id: "hud" });
const windowView = await host.surface.open({ type: "window", id: "main" });

// 多开（需要 multiOpen: true）：省略 instanceId 自动取 1、2…；显式 instanceId 可复用/指定
await host.surface.open({ type: "window", id: "main", instanceId: "2" });

// 显示/聚焦已有实例（window 会取消最小化并聚焦；overlay 只显示不抢焦点）
await host.surface.focus({ type: "window", id: "main", instanceId: "1" });

// 关闭/隐藏本插件自己的实例；sidebar 的 close 是请求宿主 UI 关闭侧栏
await host.surface.close({ type: "overlay", id: "hud", instanceId: ctx.instanceId });

// 设置当前驻留区自身的未读计数（0–9999）；侧栏会在 rail 图标上显示角标
await host.surface.setUnread(3);
```

- `surface.*` 不需要 `capabilities` 声明；只能操作**本插件 manifest 已声明**的驻留区与当前版本的存活实例，不能操作其它插件，也不能通过桥设置 bounds/置顶/交互模式/真销毁（这些交给用户在详情「窗口与浮层」控制区操作）。
- `focus`/`close` 的选择器匹配到多个实例时会返回 `INVALID_ARGUMENT`（`SURFACE_SELECTOR_AMBIGUOUS`）：`multiOpen: true` 下建议显式带上 `instanceId`（或固定操作 `"1"`）以便准确定位单个实例。
- 同名 `id` 同时用于 `sidebar` 与 `window` 时，`focus`/`close` 要显式带 `type`，否则仅给 `id` 会优先按 `sidebar` 解释。
- 单插件最多 16 个存活实例、全应用最多 48 个 → `PERMISSION_DENIED` / `SURFACE_LIMIT_REACHED`。`multiOpen: false` 的二次不同实例 → `INVALID_ARGUMENT` / `MULTI_OPEN_DISABLED`。未声明 → `PERMISSION_DENIED` / `SURFACE_NOT_DECLARED`。找不到实例 → `NOT_FOUND` / `SURFACE_NOT_FOUND`。

## 最小示例：同一页面服务侧栏与置顶浮层

下面的插件声明 `sidebar`（入口）与 `overlay`（浮层）：侧栏里点按钮打开浮层，浮层里点按钮关闭自己。它演示了 `getContext().surface` 分流、`surface.open/close`、相对资源、CSP 合法（无内联脚本）以及 `html[data-surface="overlay"]` 的紧凑样式。

### `manifest.json`

```json
{
  "schemaVersion": "1.0",
  "apiVersion": "1.0",
  "id": "com.example.hud-toggle",
  "name": "浮层开关示例",
  "version": "1.0.0",
  "description": "同一页面同时服务侧栏与置顶浮层：侧栏负责打开浮层，浮层可关闭自身。",
  "author": "示例作者",
  "entry": "ui/index.html",
  "surfaces": {
    "sidebar": [
      {
        "id": "main",
        "title": "浮层开关"
      }
    ],
    "overlay": [
      {
        "id": "hud",
        "title": "我的 HUD",
        "multiOpen": false,
        "alwaysOnTop": true,
        "defaultMonitor": "primary",
        "interaction": {
          "default": "interactive",
          "userSwitchable": false
        }
      }
    ]
  },
  "capabilities": [],
  "platformScopes": [],
  "origins": [],
  "hotkeys": [],
  "events": []
}
```

### `ui/index.html`

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="color-scheme" content="dark light" />
    <!-- 无 origins：connect-src 'none'。声明了 origins 时，这里应改成同样的 https origin 列表（或去掉本 meta，由宿主响应头下发）。 -->
    <meta
      http-equiv="Content-Security-Policy"
      content="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' data: blob:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'; worker-src 'none'"
    />
    <title>浮层开关示例</title>
    <link rel="stylesheet" href="./styles.css" />
    <script src="./app.js" defer></script>
  </head>
  <body>
    <main class="page">
      <header class="bar">
        <h1 id="title">加载中…</h1>
        <span id="badge" class="badge">—</span>
      </header>
      <p id="host-state" class="state" role="status">正在连接宿主…</p>

      <section id="sidebar-view" class="card" hidden>
        <p class="copy">
          这个页面同时声明了 <code>sidebar</code> 与 <code>overlay</code>。点击按钮由宿主打开一个置顶浮层；
          浮层始终置顶、不占任务栏、不抢键盘焦点。
        </p>
        <button id="open-overlay" class="button" type="button">打开置顶浮层</button>
        <p id="sidebar-status" class="message" role="status" aria-live="polite"></p>
      </section>

      <section id="overlay-view" class="card" hidden>
        <p class="copy">
          这是浮层实例 <span id="instance" class="mono">—</span>。本示例的
          <code>interaction.default</code> 是 <code>interactive</code>，所以按钮可以点击；
          <code>close</code> 只是隐藏实例，不会销毁插件或删除数据。
        </p>
        <button id="close-overlay" class="button button--ghost" type="button">关闭浮层</button>
        <p id="overlay-status" class="message" role="status" aria-live="polite"></p>
      </section>
    </main>
  </body>
</html>
```

### `ui/app.js`

```javascript
/*
 * 浮层开关示例 · app.js
 * 同一份页面同时运行在 sidebar 与 overlay 中；用 getContext().surface 决定当前视图。
 * 只通过 window.ybbubbleHost 调用宿主；不访问 parent/top，不直连网络。
 */
(function () {
  "use strict";

  var host = typeof window !== "undefined" ? window.ybbubbleHost : undefined;

  function byId(id) {
    return document.getElementById(id);
  }

  function setText(id, text) {
    var el = byId(id);
    if (el) el.textContent = text;
  }

  function describeError(error) {
    if (error && typeof error === "object") {
      var code = typeof error.code === "string" ? error.code : "";
      var message = typeof error.message === "string" ? error.message : "";
      if (code && message) return code + "：" + message;
      if (code) return code;
      if (message) return message;
    }
    return String(error || "未知错误");
  }

  function hasSurfaceApi() {
    return Boolean(
      host &&
        typeof host === "object" &&
        typeof host.getContext === "function" &&
        host.surface &&
        typeof host.surface.open === "function" &&
        typeof host.surface.close === "function"
    );
  }

  async function boot() {
    var sidebarView = byId("sidebar-view");
    var overlayView = byId("overlay-view");

    if (!hasSurfaceApi()) {
      setText(
        "host-state",
        "未检测到插件宿主：请在 YBBubble 客户端中打开本插件（浏览器预览不会连接宿主）。"
      );
      return;
    }

    var context;
    try {
      context = await host.getContext();
    } catch (error) {
      setText("host-state", "读取宿主上下文失败：" + describeError(error));
      return;
    }

    var surface = context.surface;
    document.documentElement.dataset.surface = surface;
    setText("host-state", "已连接宿主");
    setText("badge", surface + ":" + (context.instanceId || "—"));
    setText("instance", context.instanceId || "—");
    sidebarView.hidden = surface !== "sidebar";
    overlayView.hidden = surface !== "overlay";

    if (surface === "sidebar") {
      setText("title", "浮层开关示例");
      byId("open-overlay").addEventListener("click", async function () {
        try {
          var view = await host.surface.open({ type: "overlay", id: "hud" });
          setText(
            "sidebar-status",
            "已请求打开浮层（实例 " + (view && view.instanceId ? view.instanceId : "—") + "）。"
          );
        } catch (error) {
          setText("sidebar-status", "打开浮层失败：" + describeError(error));
        }
      });
      return;
    }

    if (surface === "overlay") {
      setText("title", "我的 HUD");
      byId("close-overlay").addEventListener("click", async function () {
        try {
          await host.surface.close({
            type: "overlay",
            id: "hud",
            instanceId: context.instanceId
          });
          setText("overlay-status", "已请求关闭当前浮层（实例只是隐藏）。");
        } catch (error) {
          setText("overlay-status", "关闭浮层失败：" + describeError(error));
        }
      });
      return;
    }

    setText("title", "浮层开关示例");
    setText("host-state", "当前驻留区为 " + surface + "；本示例只处理 sidebar 与 overlay。");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
```

### `ui/styles.css`

```css
/*
 * 浮层开关示例 · styles.css
 * 同一份样式服务 sidebar 与 overlay；用 html[data-surface="overlay"] 收紧浮层密度。
 * 无远程字体/样式；默认深色，prefers-color-scheme: light 时切换浅色。
 */
:root {
  color-scheme: dark;
  --bg: #1c1c1c;
  --surface: #2c2c2c;
  --surface-muted: #272727;
  --border: #3d3d3d;
  --text: #f3f3f3;
  --text-muted: #c1c6d4;
  --text-subtle: #8b919d;
  --accent: #60cdff;
  --accent-contrast: #003060;
  --accent-soft: rgba(96, 205, 255, 0.13);
  --font-sans: "Segoe UI Variable Text", "Segoe UI", "Microsoft YaHei UI",
    "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
  --font-mono: "Cascadia Mono", Consolas, "SFMono-Regular", ui-monospace, Menlo, monospace;
}

@media (prefers-color-scheme: light) {
  :root {
    color-scheme: light;
    --bg: #f5f6f8;
    --surface: #ffffff;
    --surface-muted: #f2f4f7;
    --border: #d7dce3;
    --text: #1c2330;
    --text-muted: #4a5568;
    --text-subtle: #697586;
    --accent: #0f6cbd;
    --accent-contrast: #ffffff;
    --accent-soft: rgba(15, 108, 189, 0.1);
  }
}

* {
  box-sizing: border-box;
}

html,
body {
  margin: 0;
  padding: 0;
}

body {
  min-height: 100vh;
  background: var(--bg);
  color: var(--text);
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.55;
}

.page {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 18px 16px 24px;
}

.bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

h1 {
  margin: 0;
  font-size: 20px;
  line-height: 1.3;
}

.badge {
  padding: 2px 8px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--surface-muted);
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 11px;
  white-space: nowrap;
}

.state,
.message {
  margin: 0;
  color: var(--text-muted);
  font-size: 12px;
  line-height: 1.6;
  overflow-wrap: anywhere;
}

.message {
  min-height: 20px;
}

.card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
}

.copy {
  margin: 0;
  color: var(--text-muted);
  font-size: 13px;
  line-height: 1.65;
  overflow-wrap: anywhere;
}

code,
.mono {
  font-family: var(--font-mono);
  font-size: 12px;
}

code {
  padding: 1px 4px;
  border-radius: 4px;
  background: var(--surface-muted);
  color: var(--text-muted);
}

.button {
  align-self: flex-start;
  min-height: 34px;
  padding: 6px 14px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: var(--accent);
  color: var(--accent-contrast);
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.button:hover {
  filter: brightness(1.06);
}

.button--ghost {
  border-color: var(--border);
  background: transparent;
  color: var(--text);
}

.button--ghost:hover {
  background: var(--accent-soft);
  filter: none;
}

.button:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

/* 浮层默认 320×180、最小 120×64：收紧间距与字号，保证核心内容在小尺寸下仍可读。 */
html[data-surface="overlay"] .page {
  gap: 8px;
  padding: 10px 12px;
}

html[data-surface="overlay"] h1 {
  font-size: 15px;
}

html[data-surface="overlay"] .card {
  gap: 8px;
  padding: 10px;
}

html[data-surface="overlay"] .copy {
  font-size: 12px;
  line-height: 1.5;
}

html[data-surface="overlay"] .button {
  min-height: 30px;
  padding: 4px 12px;
  font-size: 12px;
}

@media (max-width: 360px) {
  .page {
    padding: 14px 10px 20px;
  }

  .card {
    padding: 12px;
  }
}
```

### 试一下

1. 把上面的文件放进项目，用 `tools/build_zip.py` 打包，`tools/check_plugin.py` 自检通过后，在客户端「安装本地插件」安装并确认风险。
2. 点 rail 图标打开侧栏：应显示「浮层开关示例」、徽标 `sidebar:default`；点「打开置顶浮层」。
3. 应出现一个约 320×180 的浮层（`overlay:hud`，若 `multiOpen: false` 首次为 `default` 实例），内容为浮层视图；它会置顶、不占任务栏、不抢焦点。点「关闭浮层」后隐藏；再次从侧栏点按钮会复用原实例并恢复页面状态（如果只是隐藏）。
4. 把 `interaction.default` 改成 `click-through` 重新安装：浮层按钮将点不到（鼠标穿透），此时只能从侧栏发起打开/关闭——这就是为什么纯展示与可交互的浮层要选不同的默认模式。

!!! tip "同一个页面、不同布局"
    用 `document.documentElement.dataset.surface = context.surface`（或给 `<body>` 加 class）作为 CSS 钩子：`html[data-surface="overlay"] .page { padding: 10px 12px; }` 收紧浮层密度；`sidebar` 下可以更宽松。不要把「当前是 sidebar 还是 overlay」写死，也不要依赖 URL 路径判断（所有驻留区都加载同一个 `entry`）。

## 主题、颜色与紧凑样式建议

- **深/浅两套**：在 `:root` 定义语义 token（背景、表面、边框、文字、主色、危险/警告/成功色），默认深色，`@media (prefers-color-scheme: light)` 覆盖浅色；也可以自行提供 `auto / light / dark` 偏好（存 `host.kv`）并切换 `html[data-theme]`。宿主不通过 `getContext()` 暴露当前应用内主题，`prefers-color-scheme` 通常反映系统/WebView 的配色；不要假设它一定与宿主应用内主题一致。
- **对比度**：正文与背景至少 4.5:1；次要文字也不要低到看不清；不要用纯黑 `#000`/纯白 `#fff` 大面积对撞；用轻微层级的表面色（背景 → 卡片 → 输入框/悬停）区分层次。
- **不要只靠颜色**：状态用「文字 + 图标/色块」一起表达；错误/成功提示有 `role="status"` 或 `role="alert"` 配合文本。
- **紧凑但不拥挤**：侧栏/浮层空间有限——正文 12–14px、行高 1.5–1.65、间距 8–14px；标题层级只保留 2–3 级；把次要说明放进 `title` 或折叠区；长文本 `overflow-wrap: anywhere`；数字/ID 用等宽字体；按钮高度至少 30–34px（侧栏/窗口），浮层可略小但别小于 28px。
- **浮层密度**：用 `html[data-surface="overlay"]` 收紧 padding/标题字号/间距；默认 320×180 下核心信息与主操作应一屏可见；不要出现大面积空白或必须滚动才能看到的关键按钮。
- **动效克制**：短过渡（≤ 150ms）即可；尊重 `prefers-reduced-motion: reduce`（关闭非必要动画）；不要自动播放声音；通知要可由用户关闭。
- **无远程资源**：系统字体栈（`"Segoe UI Variable Text", "Segoe UI", "Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif`）或包内字体；不要 `@import` 远程 CSS/字体、不要外链图片/图标 CDN。图标优先内联 SVG（`document.createElementNS` 构造）或 `./assets/*.svg`。

## 自定义图标（`manifest.icon`）

- 图标文件位于 `ui/` 下（如 `ui/icon.svg`），由 `manifest.icon` 指向；缺省、`null` 或图标不可读时回退为插件名首字符（头像占位）。
- 仅支持 `.svg`、`.png`、`.webp`、`.ico`（ASCII 大小写不敏感）；路径 ≤ 256 字节；文件**解压后与压缩后都 ≤ 256 KiB**；必须存在且是普通文件。
- 宿主以 `<img>` 静态图（data URL）使用 SVG：**不执行 SVG 里的脚本**，不要放 `<script>`、事件属性或外部引用；`currentColor` 不会继承宿主文字色，请用固定配色或中性色，确保在深/浅背景与小尺寸（rail 约 36px、已安装列表约 32px）下都清晰。
- 设计建议：方形 `viewBox`（如 `0 0 64 64`），主体占画布约 80%，避免细线和小字；深色底与浅色底都试一下；不要在图标里写版本号或长文字。
- 图标声明或文件不合规（路径非法、格式不支持、文件缺失或超过 256 KiB）会导致安装校验失败；如果只是暂时没有图标，删掉 `icon` 字段即可回退插件名首字符。

## 可访问性、中文文案与键盘焦点

- `<html lang="zh-CN">`；语义化结构（`main`、`header`、`section`、`h1`–`h3`、`button`、`label`）；标题层级连续，不要用 `div` 模拟按钮。
- **所有交互必须是真正的控件**：`<button type="button">`、`<input>` + `<label for>`；自定义控件要有 `role`、`aria-*` 与键盘操作（Enter/Space/方向键）。禁用状态用 `disabled` 而不是仅灰掉样式。
- **焦点可见**：`:focus-visible` 给清晰轮廓（如 `outline: 2px solid var(--accent); outline-offset: 2px;`）；不要全局 `outline: none`；模态类浮层打开时把焦点移入并做焦点陷阱、关闭时归还（如果自己实现弹层）。不要在侧栏里做整页级焦点陷阱。
- **状态播报**：异步结果/错误放进 `role="status"` 或 `aria-live="polite"` 的区域（`aria-live="assertive"` 仅用于紧急错误）；加载中按钮保留可读文本或 `aria-busy`；图标按钮必须有 `aria-label`；装饰性图标 `aria-hidden="true"`。
- **键盘可达**：Tab 顺序与视觉顺序一致；滚动区域可用键盘/滚轮/触控板滚动；不要把关键操作做成悬停才出现；浮层若为 `click-through`，键盘/点击都不可用，必须保留替代路径（侧栏、全局热键或 KV 同步）。
- **全局热键不要用 `keydown` 模拟**：页面的 `keydown` 只在焦点位于该 WebView 时才生效；需要全局生效时声明 `capabilities: ["hotkey.global"]` 并用 `host.hotkey.register`。页面内快捷键也要避开宿主保留组合，且不要拦截用户复制/粘贴等系统行为。
- **中文文案**：简洁、面向普通用户、避免内部缩写与实现术语；按钮用动词短语（「保存到宿主 KV」→ 面向用户可写「保存」；面向开发者的示例可保留技术说明）；错误提示说清「发生了什么 + 可以怎么办」；省略号统一 `…`；数字/时间/角色名等混排时加空格更易读；不要中英混杂堆砌。
- **减弱动态效果**：`@media (prefers-reduced-motion: reduce)` 下关闭过渡/动画。

## 调试与常见错误

| 现象 | 可能原因 | 排查 / 修复 |
|---|---|---|
| 侧栏/窗口/浮层一片空白或黑屏 | `entry` 与包内文件不一致；HTML 引用的 `./app.js` / `./styles.css` 不存在或路径写错（`/app.js`、`../app.js`）；JS 在渲染前抛错；页面从未设置背景色 | 看 DevTools Console/Network 的 404 与异常；确认资源都是 `./` 相对路径；给 `body` 设背景色与文字色；先用静态预览确认 HTML 本身能渲染 |
| 样式丢失 / 字体不对 | 加载了远程 CSS/字体（被 `style-src`/`font-src` 拦截）；`<link>` 路径错；CSP 阻止了内联样式（本 CSP 允许 `'unsafe-inline'`，通常不是它） | 所有样式放 `./styles.css` 或本地字体；不要用 Google Fonts/CDN；看 Console 的 CSP violation |
| 内联脚本不执行 / 按钮点击无反应（客户端里） | 写了 `<script>...</script>` 或 `onclick="..."`；被 CSP `script-src 'self'` 拦截 | 全部脚本移到本地 `.js` 文件，用 `addEventListener` 绑定；检查 Console 是否有「Refused to execute inline script」 |
| 点击「保存」无反应、一直未保存 / KV 不写入 | 用 `<form>` + `<button type="submit">` 或 `submit` 监听保存；CSP `form-action 'none'`（侧栏 iframe 还无 `allow-forms`）会拦截提交 | 改用 `<button type="button">` + `click`，输入值由 JS 读取；不要依赖 Enter 提交；见[保存/提交类交互](troubleshooting.md#form-submit) |
| 页面显示「未检测到插件宿主」 | 在普通浏览器里直接打开 `ui/index.html`；或客户端里访问的不是插件界面；或桥没注入（极少见） | 浏览器里是预期降级；在客户端里从 rail/窗口入口打开；不要绕过客户端直接访问内部资源地址 |
| 侧栏里访问 `window.parent` 报错 / `parent.document` 为 null | 侧栏与宿主不同源，不能读取父页面 DOM | 不要访问 `parent`/`top`；所有宿主能力走 `window.ybbubbleHost` |
| 点击 rail 图标没反应/没有图标 | 插件未启用；manifest 没声明 `sidebar`；插件只在 `window`/`overlay` 中声明；安装失败 | 到插件页确认状态与 `surfaces`；只有声明 `sidebar` 的已启用插件才进 rail；给浮层/窗口插件加一个 `sidebar` 入口 |
| 浮层按钮点不到 / 页面收不到鼠标事件 | `interaction.default` 是 `click-through`（默认），鼠标穿透 | 若声明了 `userSwitchable: true`，引导用户到详情「窗口与浮层」切换为「可交互」，或临时由插件控制页操作；也可把 `default` 改为 `interactive` 重新安装；否则把控制放到侧栏/热键/KV |
| 浮层误打开后找不到了 / 想彻底关掉浮层 | overlay 无边框、穿透时无法点内部按钮 | 到「插件 → 已安装 → 该插件 → 窗口与浮层」执行显示/隐藏、销毁或重置位置；或在插件侧栏控制面板提供 `surface.open`/`close` 按钮 |
| 浮层抢了焦点 / 浮层不在最上层 | 实现与预期不符 | overlay 运行时恒置顶且不主动抢焦点（`surface.focus` 对 overlay 也只是显示置前）；如果用户点击了 `interactive` 浮层，它获得焦点是正常行为；不要试图用页面脚本强行 `focus()` 抢焦点 |
| 浮层/窗口关闭后状态丢了 | 关闭只是隐藏，页面应存活；但**销毁**、覆盖安装、停用、卸载或登出/切号会释放实例；侧栏关标签/切插件也会卸载 | 关键状态存 `host.kv`，启动时恢复；不要只依赖内存（登出/切号后旧页面桥调用报 `SESSION_CHANGED`） |
| 两个窗口数据不同步 | 在侧栏调了 `localStorage`（抛 `SecurityError`）；或没订阅 `kv.onChange`；或期望写入方也收到回推 | 用 `host.kv`；每个实例调用 `onChange`；写入方自己更新本地 UI；检查 `payload.key` 与 `kind` |
| 在侧栏与窗口之间读到的「偏好」不同 | 可能存到了不同 key/命名空间，或把 `surface` 当成用户；KV 按「插件 + 当前用户」隔离，同用户跨驻留区共享 | 统一 key；不要在 key 里拼 surface/instance；跨用户不共享是预期 |
| 访问外部图片/接口失败 | `img-src`/`font-src`/`script-src` 不放行远程；`origins` 只影响 `connect-src` | 图片/字体/脚本随包本地提供；需要直连的 HTTPS 接口才声明 `origins`，并同步页面 CSP `meta` 的 `connect-src` |
| 用 `fetch` 请求自己包内的 JSON 也失败 | CSP `connect-src 'none'` 同样限制 `fetch`（包括 `./data.json`）；`connect-src` 只接受 https origin 允许列表，不能放行自身源 | 把静态数据写成 `.js` 模块/`<script src>` 引入，或在构建时内联为 JS；不要依赖运行时 `fetch` 包内文件 |
| 浮层/窗口没打开，控制台报 `SURFACE_NOT_DECLARED` | 调用了未在 manifest `surfaces` 声明的 kind/id | 在 `surfaces.overlay` / `surfaces.window` 中声明；`type` 与 `id` 要与 manifest 一致；显式 `id` 必须存在 |
| 打开多个实例时报错 | `multiOpen` 为 `false` 且传了不同的 `instanceId`；或达到 16/48 上限 | 把 `multiOpen` 设为 `true`；或复用已有实例（不传 `instanceId`） |
| 静态预览一切正常，装进客户端就白屏 | 静态预览走的是浏览器默认策略；客户端 CSP/iframe 限制更严，或用了 `fetch` 相对资源、内联脚本、远程字体 | 如客户端提供调试工具，看 Console 的 CSP/404；否则用静态预览与自建 mock 逐项排查；按本页与 [权限、安全与沙箱](permissions-and-security.md) 修正 |

更多按错误码排查见 [错误码与排障](troubleshooting.md)。

会话隔离与恢复补充：登出、切换账号或会话被强制下线时，宿主会销毁插件 window/overlay、使侧栏 iframe 桥失效并释放热键/音频；未及时销毁的旧页面再调桥会收到 `SESSION_CHANGED`（桥错误 `code`，停止操作并提示重新打开面板即可）。重启客户端后，window/overlay 在登录认证完成后恢复此前可见实例，侧栏由主界面 UI 状态恢复。

相关页面：[manifest.json 参考](manifest.md) · [Host Bridge API](../reference/host-bridge.md) · [权限、安全与沙箱](permissions-and-security.md) · [本地开发与安装](local-development.md) · [构建、校验与测试](testing.md) · [5 分钟写出第一个插件](getting-started.md) · [官方样例导览](samples.md)
