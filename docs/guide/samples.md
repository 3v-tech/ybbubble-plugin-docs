# 官方样例导览

> YBBubble 官方维护了 5 个可运行的插件样例，覆盖侧栏、独立窗口、置顶浮层、主要宿主能力，以及用 React + Vite + TypeScript 构建插件的完整工程。本页帮你选对阅读顺序、看懂每个样例的 manifest 与代码入口，并把它们构建、自检、安装到客户端里跑起来。
>
> **适用版本**：插件 API 1.0 · 2027-01-02 核对

!!! info "样例是什么、不是什么"
    - 样例是**官方维护的参考实现**，公开在 [`3v-tech/ybbubble-plugin-sample`](https://github.com/3v-tech/ybbubble-plugin-sample)，仓库根目录即 5 个样例目录。可以直接复制、裁剪、改造后作为你自己的插件起点。
    - 样例**不是 SDK 或运行时依赖**：你不需要安装某个 npm 包，也不需要让插件引用样例代码；它们只是当前契约的「活文档」。
    - 以仓库中的**实际源码**与当前文档为准。样例 README 按公开口径维护；如发现与当前客户端行为不一致，以当前文档与客户端实际表现为准。

## 样例一览

按推荐学习顺序排列：

| 样例（目录） | 插件 ID | 用途 | 驻留区 | 声明的权限 | 最适合学什么 |
|---|---|---|---|---|---|
| [`sample-capabilities`](https://github.com/3v-tech/ybbubble-plugin-sample/tree/main/sample-capabilities) | `official.sample-capabilities` | 系统能力演示：通知、热键、外链、文件读取、专属目录、音频 | `sidebar`（能力演示）+ `window`（可多开） | 全部 5 项系统能力；无平台 scope / 事件 / origins | 5 项 `host.*` 能力的调用与错误映射、热键归属、专属目录与本地音频 |
| [`sample-sidebar-api`](https://github.com/3v-tech/ybbubble-plugin-sample/tree/main/sample-sidebar-api) | `official.sample-sidebar-api` | 侧栏·账号与角色：账号、权限、角色报告、ESI 档案 | `sidebar` | 3 个平台只读 scope + `notify.send` | 平台只读调用、错误/限流/无权限处理、KV 偏好、主题/紧凑、自动刷新 |
| [`sample-overlay-voice`](https://github.com/3v-tech/ybbubble-plugin-sample/tree/main/sample-overlay-voice) | `official.sample-overlay-voice` | 侧栏控制面板 + 置顶 Overlay 语音 HUD：**透明窗口圆角卡片**、连接/频道/成员、紧凑/展开、多开同步、一键打开/聚焦/隐藏浮层 | `sidebar`（id `control` 控制面板）+ `overlay`（id `hud`，`multiOpen`、置顶、默认点击穿透、`transparent:true`） | `notify.send` + `hotkey.global`；4 个事件 topic；无平台 scope / origins | 事件驱动 UI、`events.getContext` + 订阅、KV 多实例同步、热键、`surface.open/focus/close` 控制、入口分流、透明窗口与卡片背景 |
| [`sample-data-panel`](https://github.com/3v-tech/ybbubble-plugin-sample/tree/main/sample-data-panel) | `official.sample-data-panel` | 角色数据面板：账号、角色、ESI 档案补全、名称速查、收藏 | `sidebar` + `window`（可多开） | 3 个平台只读 scope + `notify.send` | 同一份代码适配多驻留区、`surface.open`、多接口数据编排、收藏/偏好与未保存保护 |
| [`sample-react-sidebar`](https://github.com/3v-tech/ybbubble-plugin-sample/tree/main/sample-react-sidebar) | `official.sample-react-sidebar` | React 侧栏便签：读取上下文、`host.kv` 保存便签与紧凑偏好、无宿主降级 | `sidebar` | 无（仅默认 `getContext` / `kv`） | React + Vite + TypeScript 工程结构、`base: './'` 相对资源、CSP 友好构建、受控输入与按钮保存、构建/打包/静态自检 |

五个样例的 `origins` 都是 `[]`、都不直连网络、都不接触 token；`platformScopes` 非空的样例只通过 `host.platform.request` 读平台。它们也都不使用 `localStorage` / `sessionStorage` / `IndexedDB`。`sample-react-sidebar` 是框架构建类样例：React/Vite/TypeScript 只在构建期使用，运行时仍是静态 `ui/**`，只调用 `host.getContext` 与 `host.kv`。

## 推荐阅读路线

```text
入门：先跟着「5 分钟写出第一个插件」做出可安装的最小插件
  │
  ▼
第 1 站  sample-capabilities  —— 学会用宿主能力（不依赖平台登录）
  │        5 项 capabilities、dialog 只读选文件、fs 专属目录、audio 本地播放、
  │        KV 小状态、热键注册与「多开时谁来注册」、宿主缺失的诚实降级
  ▼
第 2 站  sample-sidebar-api   —— 学会读平台数据 + 用 KV 存偏好
  │        platform.request、3 个 scope、401/403/429/超时/无权限的处理、
  │        KV 偏好与自动刷新、紧凑/主题
  ▼
第 3 站  sample-overlay-voice —— 学会事件驱动、热键与透明 overlay
  │        4 个事件 topic + 初始快照、KV 多实例同步、热键切换紧凑/展开、
  │        click-through 下如何设计交互、transparent 窗口与圆角卡片、可选通知
  ▼
第 4 站  sample-data-panel    —— 学会多驻留区与复杂数据编排
           sidebar/window 自适应、surface.open、/me + 角色报告 + ESI 补全 +
           /characters/enrich + /esi/universe/names + 角色报告聚合（需管理权限，403 如实展示）、收藏
  │
  ▼
第 5 站  sample-react-sidebar —— 学会用 React + Vite + TypeScript 构建插件（框架路线）
           Vite 配置（base './'、outDir 'dist/ui'、无 sourcemap）、Host 最小类型、
           受控输入 + host.kv 保存、无宿主降级、CSP 友好产物、npm 构建 + 打包自检
```

- **时间紧、只想看平台只读**：可以从第 2 站 `sample-sidebar-api` 开始，再按需回看第 1 站的通知/错误处理。
- **想做浮层或事件驱动界面**：先看第 3 站，再参考第 1 站的热键与能力封装。
- **想理解完整的数据面板**：按顺序读完前 3 站再读第 4 站；它把多驻留区、多接口、KV、通知与权限错误处理都汇在一起。
- **想用 React / Vue 等框架**：直接看第 5 站 `sample-react-sidebar` 与 [React/Vite 开发指南](react-vite.md)；先把最小工程跑通，再按需要接入平台只读/通知/事件等能力。
- 每站读完，建议在自己的插件目录里「照着改一个字段/一个调用」并本地安装验证，而不是只读代码。

## 公共目录结构

五个样例遵循同一套 ZIP/清单/静态规则；前四个是手写静态页面，第 5 个（React）多了一层 Vite 构建（以仓库中的实际目录为准）：

```text
ybbubble-plugin-sample/
├─ README.md                   # 公开样例说明与构建/安装步骤
├─ sample-sidebar-api/
│  ├─ manifest.json            # 进入 ZIP；字符串/枚举/surfaces 等声明
│  ├─ ui/                      # 进入 ZIP；纯静态、无构建步骤、无第三方运行时依赖
│  │  ├─ index.html            # 入口；含与冻结 CSP 一致的 meta；只引本地脚本/样式
│  │  ├─ core.js               # 纯逻辑层（无 DOM）：宿主探测、校验、调用编排、错误归一化
│  │  ├─ app.js                # DOM/交互层：只通过 core.js 访问宿主；textContent 渲染
│  │  ├─ styles.css            # 自包含样式与主题（不依赖宿主 CSS 变量）
│  │  └─ icon.svg              # 纯静态 SVG 图标（无脚本/外链/事件属性）
│  ├─ tools/                   # 不进入 ZIP；仅 Python 3 标准库
│  │  ├─ build_zip.py          # 只打包 manifest.json + ui/**；输出 dist/<样例>.zip 与 SHA-256
│  │  └─ check_static.py       # 源码/包静态自检：manifest、CSP、无内联/远程、桥使用面、ZIP 结构
│  └─ README.md                # 仅仓库内参考；不进入 ZIP
├─ sample-capabilities/        # 同类结构；额外带 tools/gen_audio.py 与 ui/assets/*.wav
├─ sample-overlay-voice/       # 同类结构
├─ sample-data-panel/          # 同类结构
└─ sample-react-sidebar/       # React + Vite + TypeScript 构建类样例（结构不同，见下）
   ├─ manifest.json            # 进入 ZIP
   ├─ index.html               # Vite 入口（构建为 ui/index.html）
   ├─ src/**                   # React/TS 源码（不进入 ZIP）
   ├─ public/icon.svg          # 构建复制到 ui/icon.svg
   ├─ package.json / package-lock.json / tsconfig.json / vite.config.ts
   ├─ tools/{build_zip.py, check_static.py}
   └─ README.md
```

| 文件 | 职责 | 你改造时要注意 |
|---|---|---|
| `manifest.json` | 声明驻留区、能力、scope、事件、热键、origins、设置字段语义 | 只保留真正用到的；改 ID/名称/版本；保持严格 JSON |
| `ui/index.html` | 入口页面与 CSP meta；以 `defer` 加载 `core.js`、`app.js` | 不写内联脚本/内联事件；资源用 `./` 相对路径 |
| `ui/core.js` | 纯函数 + 宿主调用编排 + 错误归一化；浏览器挂全局、Node 里 `module.exports` | 无 DOM API；平台/能力调用集中在这里，便于自己写测试 |
| `ui/app.js` | DOM 事件绑定、状态、渲染（`createElement` / `textContent`） | 不拼 HTML、不直连网络；宿主缺失要诚实降级 |
| `ui/styles.css` | 自包含视觉与深/浅色、紧凑、响应式 | 不依赖宿主主题变量；不 `@import` 远程 CSS；字体自备或系统字体 |
| `ui/icon.svg` | 插件图标；由宿主作为静态 `<img>` 展示 | 纯静态 SVG；不放脚本、外链、事件属性；≤ 256 KiB |
| `tools/build_zip.py` | 只打包 `manifest.json` + `ui/**`，固定时间戳/权限位，输出 `dist/<样例>.zip` 与 SHA-256 | 保持「只打 manifest + ui」；不要把 README/tools 加进去 |
| `tools/check_static.py` | 静态自检：CSP、无内联/远程、桥使用面、manifest/ZIP 结构、与源逐字节一致 | 改完代码/权限后先跑；带 `--zip` 才校验构建产物 |
| `tools/gen_audio.py` | 仅 `sample-capabilities`：重建/校验内置 WAV | 可选；仓库已带生成结果 |
| `src/**`、`index.html`、`vite.config.ts`、`package.json` | 仅 `sample-react-sidebar`：React + Vite + TypeScript 源码与构建配置 | 不进入 ZIP；`npm run build` 输出到 `dist/ui/**`，再由 `build_zip.py` 映射为 `ui/**` |
| `dist/ui/**` | 仅 `sample-react-sidebar`：Vite 构建产物（`index.html` + `assets/**` + `icon.svg`） | 不进入仓库；`build_zip.py` 只从这里与 `manifest.json` 取材 |

## 构建、自检与本地安装

### 环境

- **Python 3**（`build_zip.py` / `check_static.py` / `gen_audio.py` 只用标准库，无需 `pip install`）。
- **Node.js ≥ 22.12 + npm**：仅 `sample-react-sidebar` 构建时需要（`npm ci` / `npm run build`）；其余 4 个样例不需要 Node。
- **YBBubble 桌面客户端**：用于真实安装与运行。
- 浏览器（Chrome/Edge 等）仅用于可选的静态预览；样例本身不附带自动化测试脚本。

### 命令（在样例目录执行）

以下命令以 `sample-sidebar-api` 为例；替换为你要构建的样例目录与输出文件名即可：

```powershell
cd sample-sidebar-api

# 1) 构建 ZIP → dist/sample-sidebar-api.zip（只含 manifest.json + ui/**；打印 SHA-256）
python tools/build_zip.py

# 2) 静态检查：源码 + 构建出的 ZIP（不传 --zip 时只做源码检查）
python tools/check_static.py --zip dist/sample-sidebar-api.zip
```

各样例的默认构建产物：

| 样例目录 | 构建命令 | 默认产物 |
|---|---|---|
| `sample-capabilities` | `python tools/build_zip.py` | `dist/sample-capabilities.zip` |
| `sample-sidebar-api` | `python tools/build_zip.py` | `dist/sample-sidebar-api.zip` |
| `sample-overlay-voice` | `python tools/build_zip.py` | `dist/sample-overlay-voice.zip` |
| `sample-data-panel` | `python tools/build_zip.py` | `dist/sample-data-panel.zip` |
| `sample-react-sidebar` | `npm ci && npm run typecheck && npm run build && python tools/build_zip.py` | `dist/sample-react-sidebar.zip`（静态检查同样带 `--zip`） |

`build_zip.py` 支持 `--out <路径>` 自定义输出，`--quiet` 只写文件不打印条目。`dist/` 不会进入 ZIP。

`sample-react-sidebar` 构建与自检完整命令：

```powershell
cd sample-react-sidebar
npm ci
npm run typecheck
npm run build
python tools/build_zip.py
python tools/check_static.py --zip dist/sample-react-sidebar.zip
```

它的 `check_static.py` 会同时检查源码、`dist/ui/**` 与 ZIP（因此必须先 `npm run build`）；其余 4 个样例的检查对象是源码与 ZIP。

可选补充（仅 `sample-capabilities`）：

```powershell
# 重建 / 校验内置 WAV（确定性合成；仓库已带生成结果）
python tools/gen_audio.py
python tools/gen_audio.py --check
```

### 自检能证明什么、不能证明什么

- `check_static.py` 面向源码与包结构：CSP meta 与内联/远程资源、表单提交依赖（`type="submit"` / `submit` 监听等）与按钮 `type`、桥使用面、manifest 与 ZIP 只含允许条目、与源文件一致等。`sample-react-sidebar` 的检查还会验证 Vite 配置（`base: './'` 等）、构建产物 HTML 的相对资源与 CSP meta、JS/CSS 高危调用，以及 ZIP 与 `dist/ui/**` 逐字节一致。
- 它**不能替代真实客户端验收**：真实宿主的能力门禁、平台登录与权限、热键/通知、窗口/浮层、安装与更新，需要在正式客户端中验证。建议流程见[构建、校验与测试](testing.md)与[本地开发与安装](local-development.md)。

### 安装到客户端

> **想直接下载现成 ZIP？** 样例仓库的 [GitHub Releases](https://github.com/3v-tech/ybbubble-plugin-sample/releases) 页提供预构建的 5 个样例 ZIP 与 `sha256sums.txt` 校验清单，下载后可跳过第 1 步直接安装（仍按本地未签名包走风险确认；导入前可按需核对 sha256）。

1. 先完成构建，得到 `dist/<样例>.zip`（`sample-react-sidebar` 请先执行 `npm ci && npm run build`）；或从上述 GitHub Releases 下载预构建 ZIP。
2. 打开 YBBubble 客户端 → **插件页 → 已安装 → 安装本地插件**。弹窗默认「本地 ZIP」；选择该 ZIP 后点「下一步」（本页以本地 ZIP 为例；弹窗顶部也可切换「远端 URL」）。
3. 选择步骤警告标题为「本地插件为未认证来源」，正文为「无法确认来源与安全性，请仅安装你信任的来源。」。校验后进入确认步骤，标题为「确认安装未认证插件」：**不重复显示未认证警告**，会展示名称、版本、发布者、简介（只显示一行，超出用省略号，完整内容可悬停查看）与实际权限；首次安装不显示覆盖提示，已安装同 ID 时显示「已安装 vX；继续将覆盖为 vY，并保留现有数据。」。勾选「我已知晓：该插件为未认证来源，安装或覆盖现有版本的风险由我自行承担。」后点击「我已知晓风险，继续安装」确认安装（按钮还有「取消」/「返回重新选择」）。
4. 样例是本地未签名包，来源徽标显示「未认证」是正常现象；它不会出现在市场，也不经过平台签名。
5. 修改代码后重新 `build_zip.py`，再次「安装本地插件」覆盖即可（保留现有数据）；权限或驻留区声明变化后，以新 manifest 为准重新确认。
6. 也支持从远端 URL 导入（弹窗顶部切到「远端 URL」，填写 HTTPS 地址；本机联调可用回环 http）或用本地回环链接 `http://127.0.0.1:60731/plugins/install?url=...` 唤起客户端确认；两者仍需勾选未认证风险确认，不会静默安装。详见[从远端 URL 导入](local-development.md#remote-url)与[用本地链接唤起安装确认](local-development.md#install-link)。

!!! note "关于打开驻留区与浮层控制"
    侧栏类样例启用后会出现在右侧栏。`window` 可由 rail 右键菜单打开第一个声明、由插件调用 `host.surface.open` 打开（`sample-data-panel`、`sample-capabilities` 在界面内提供按钮），或由详情控制区打开；`overlay` 可由插件调用 `host.surface.open` 打开，也可由用户在 **「插件 → 已安装 → 该插件 → 窗口与浮层」** 控制区手动打开/显示/隐藏/销毁、切换置顶、重置位置，并在 `userSwitchable: true` 时切换「鼠标穿透 ↔ 可交互」。`sample-overlay-voice`（v1.1.0 起）自带侧栏控制面板，点「打开 / 显示语音浮层」即可一键显示 HUD；其浮层默认是**点击穿透**（鼠标点击穿过浮层），穿透/可交互切换请到「窗口与浮层」面板操作，样例全局热键 `Ctrl+Alt+Shift+H` 在至少一个 surface 存活时可切换紧凑/展开。

### 浏览器静态预览

可以用 `python -m http.server 8765 --directory ui` 后打开 `index.html` 做静态预览。浏览器里**没有** `window.ybbubbleHost`：样例只会显示「未检测到插件宿主」之类的诚实提示，不展示假数据，也不能验证能力/平台调用。真实行为以客户端为准。

## sample-capabilities · 系统能力演示 {: #capabilities }

**用途**：在一个插件里演示 5 项系统能力，以及默认可用的专属目录读写、KV 小状态与多开时的热键归属。不调用平台 API、不直连网络、不接触 token；适合作为「要用到某个宿主能力」时的查词典样例。

### manifest 要点

| 字段 | 值 / 说明 |
|---|---|
| `id` / `name` / `version` | `official.sample-capabilities` / 系统能力演示 / `1.0.0` |
| `surfaces` | `sidebar: [{id:"main", title:"能力演示"}]`；`window: [{id:"main", title:"系统能力演示", multiOpen:true}]`；无 overlay |
| `capabilities` | 全部 5 项：`notify.send`、`hotkey.global`、`external.open`、`file.pickRead`、`audio.play` |
| `platformScopes` / `events` / `origins` | 均为 `[]`（不调用平台、不订阅事件、CSP `connect-src 'none'`） |
| `hotkeys` | `notify-demo`（默认 `Ctrl+Shift+F10`）：发送演示通知；`toggle-play`（默认 `Ctrl+Shift+F9`）：播放/停止内置演示音频 |
| `notifications` | `enabled: true`，`purpose` 说明通知受总开关/勿扰/单插件开关约束 |
| `settings.schema` | 声明 `theme`（auto/light/dark）、`sound`（chime/beep）；实际存于 KV `prefs.v1`，宿主不自动渲染 |

### 适合读的代码点

- `ui/core.js`：
  - `validateExternalUrl` / `validateNotifyDraft` / `describeHotkeyConflict`：在页面侧做与宿主一致的预校验和错误映射（最终仍以宿主返回为准）。
  - `buildFilePreview` / `base64PrefixBytes`：文件选择只读后的**前缀预览**（文本只解前几 KiB、二进制只做头部分类与摘要），不整段展示 base64。
  - `buildWavBase64`、`audioSharedFromPlay`、`sanitizePrefs`：运行时合成 WAV、播放状态与 KV 偏好的归一化。
- `ui/app.js`：
  - 5 项能力各自的 UI 与结果处理：通知 `sent` / `skipped` / 失败；热键成功 / 冲突 / 被禁用 / 后端不可用；外链非法 URL 与打开失败；文件取消 / 过多 / 过大；音频单实例与停止。
  - **热键归属**：侧栏（单实例）在加载时注册两个热键并承载回调；`window` 可多开所以只展示共享状态、不重复注册，需要时通过 `surface.open("sidebar", ...)` 打开侧栏。宿主把 `hotkey.trigger` 推给该插件所有驻留区，这样可避免多次执行。
  - 宿主缺失时禁用能力按钮并显示说明，不伪造成功。
- `ui/index.html` 的 CSP meta 与 `./core.js` → `./app.js` 的 `defer` 顺序；`ui/assets/chime.wav`、`beep.wav` 作为 `plugin-asset` 本地音频；`ui/icon.svg` 纯静态图标。
- `tools/check_static.py`：如何在不装客户端的情况下验证静态资源、CSP 与桥使用面。

### 改造建议

- 这是最好的「只加一个系统能力」起点：保留 `core.js` 的 `{ok, kind, title, detail, code, reason, hint}` 归一化思路，删掉不需要的能力与声明（只留你用到的 `capabilities`、`hotkeys`、`surfaces`）。
- 需要多开窗口且用热键时，沿用「只让单实例驻留区注册热键」的约定；如果坚持多实例注册，让每个实例的处理幂等（例如都写同一个 KV 目标值）。
- 音频素材可换成你自己的本地 WAV/MP3/OGG（放 `ui/assets/` 用 `plugin-asset`，或写入专属目录用 `plugin-data`）；注意 `audio.play` 不接收远程 URL。
- 不要照抄样例的 `official.*` ID、名称或「YBBubble 官方」署名；不要把样例里的演示文案搬进你的插件说明。

## sample-sidebar-api · 侧栏·账号与角色 {: #sidebar-api }

**用途**：一个右侧栏插件，展示当前登录账号、只读权限、角色扫描清单与 ESI 角色档案；用 KV 记住显示偏好；所有平台数据经 `host.platform.request` 读取；可选演示 `notify.send`。不接触 token、不直连网络。

### manifest 要点

| 字段 | 值 / 说明 |
|---|---|
| `id` / `name` / `version` | `official.sample-sidebar-api` / 侧栏样例 · 账号与角色 / `1.0.0` |
| `surfaces` | 仅 `sidebar: [{id:"main", title:"账号与角色"}]` |
| `platformScopes` | `platform.me.read`、`platform.characters.read`、`platform.esi.read`（全部实际使用） |
| `capabilities` | 仅 `notify.send`（可选演示；不声明 hotkey/audio/file/external） |
| `events` / `hotkeys` / `origins` | 均为 `[]`（无事件/热键/外部直连；CSP `connect-src 'none'`） |
| `notifications` | `enabled: true`，`purpose` 说明保存设置后的可选提醒与手动测试通知 |
| `settings.schema` | `compact`、`refreshSeconds`（0 或 15–3600 秒，0 为关闭）、`theme`、`notifyOnSave`；实际 KV：`prefs.v1`、`meta.lastRefreshAt` |

### 适合读的代码点

- `ui/core.js`：
  - `PLATFORM_SCOPES` / `PLATFORM_ENDPOINTS`：把 scope 与**实际调用的 5 个只读目标**对应起来：`/me`、`/me/permissions`、`/characters/reports/me`、`/esi/characters/{id}`、手动触发的角色报告聚合（`/characters/reports`，需管理权限）。没有超出允许清单的端点、没有 headers/Authorization。
  - `requestPlatform`：统一处理宿主本地门禁错误（`CAPABILITY_NOT_DECLARED`、`SCOPE_NOT_GRANTED`、`TOKEN_EXPIRED`、`RATE_LIMITED`、`UPSTREAM_ERROR` 等）与上游 `{status, data}`；`classifyHostError` / `classifyPlatformResponse` 区分「未登录 401」「无权限 403」「限流 429」「超时/网络」「scope 未授权」。
  - `normalizeMe` / `normalizePermissions` / `normalizeReports` / `normalizeEsiResponse` / 报告汇总的归一化：对响应做防御式归一化，不假定字段一定存在。
  - `sanitizePrefs` / `validatePrefsDraft` / `normalizeRefreshSeconds` / `normalizeKvChange`：偏好校验、刷新间隔夹值、KV 变更归一化。
  - `notifySkipLabel`：把 `MASTER_DISABLED` / `DND` / `PLUGIN_DISABLED` 当正常结果展示。
- `ui/app.js`：自动刷新与手动刷新、登录失效暂停刷新、429 倒计时/顺延、空态、错误态、`kv.onChange` 同步其他驻留区；演示手动查询角色报告聚合时对 403 如实提示（不自动调用、不翻页、不绕过）。
- **保存设置**：`ui/index.html` 的按钮是 `<button id="btn-save-prefs" type="button">`，`ui/app.js` 用 `btnSavePrefs.addEventListener("click", onSavePrefs)` 监听点击，`onSavePrefs` 通过 `readFormDraft()` 读取 `select` / `checkbox` 的值并经 `host.kv.set` 写入；即保存设置使用 `<button type="button">` + `click` 写入 KV，**不使用表单提交**（CSP `form-action 'none'`，侧栏 iframe 也无 `allow-forms`）。不要改成 `<form>` 提交、`type="submit"` 或 `submit` 监听；详见[保存/提交类交互](troubleshooting.md#form-submit)。

### 改造建议

- 替换数据展示时，**只从 9 个允许的只读目标里选**；需要额外平台数据时，说明需求向官方反馈，不要改 URL 直连。平台 scope 必须与实际调用一一对应。
- 保留「宿主错误 reject」与「上游非 2xx resolve `{status, data}`」两条错误路径的区分；不要把 403 当空列表，不要把 401 当网络错误重试。
- 403 可能来自用户真实权限不足（例如角色报告聚合需管理权限、仅橙/黄马可读），即使 scope 已授权也会发生；UI 要如实展示权限不足。
- 请求预算：自动刷新间隔别太小（样例非零最小 15 秒）；尊重 `RATE_LIMITED` 的 `retryAfter`；上游 429 也要退避。
- 偏好继续放 `host.kv`（并保留 `kv.onChange` 自己的写入不回推的处理）；不要改成 `localStorage`。保存交互保持 `<button type="button">` + `click`，不要改成表单提交。

## sample-overlay-voice · 置顶语音 HUD（含控制侧栏） {: #overlay-voice }

**用途**：一个侧栏控制面板 + 置顶、默认点击穿透、**透明窗口**语音 HUD 的组合样例（v1.1.0 起开箱可用）：浮层订阅本地语音与客户端生命周期事件，显示连接状态、当前频道与成员；用 KV 保存偏好并在多个 HUD 实例间同步；一个全局热键切换紧凑/展开；侧栏控制面板一键打开/聚焦/隐藏浮层；可选的断开通知。不调用平台 API、不直连网络、不接触 token。

### manifest 要点

| 字段 | 值 / 说明 |
|---|---|
| `id` / `name` / `version` | `official.sample-overlay-voice` / 语音 HUD / `1.1.0` |
| `surfaces` | `sidebar: [{id:"control", title:"语音 HUD 控制"}]` + `overlay: [{id:"hud", title:"语音 HUD", multiOpen:true, alwaysOnTop:true, transparent:true, defaultMonitor:"primary", interaction:{default:"click-through", userSwitchable:true}}]` |
| `capabilities` | `notify.send`、`hotkey.global`（均实际使用） |
| `events` | 全部 4 个 topic：`voice.connection.changed`、`voice.channel.changed`、`voice.members.changed`、`client.lifecycle` |
| `hotkeys` | `toggle-compact`，默认 `Ctrl+Alt+Shift+H`，用途：切换紧凑/展开（写入共享 KV，多开同步） |
| `platformScopes` / `origins` | 均为 `[]`（不调用平台、不直连；CSP `connect-src 'none'`） |
| `notifications` | `enabled: true`，`purpose`：断开提醒（默认关闭，可在 HUD 设置开启）与手动测试通知 |
| `settings.schema` | `compact`、`maxMembers`（3–20，默认 6）、`opacityPercent`（60–100 整数，默认 90）、`theme`、`notifyOnDisconnect`；实际 KV：`prefs.v1` |

### 适合读的代码点

- `ui/core.js`：
  - `EVENT_TOPICS` 与四个 topic 的状态归约：连接状态、频道、成员、`client.lifecycle` 的清理语义；展示模型（状态/频道/成员/空态/错误态）由状态派生。
  - `loadPrefs` / `savePrefs` / `subscribeKvChanges` / `applyKvChange` / `isDraftDirty`：偏好校验、KV 变更跨实例同步、未保存表单保护（别人改了偏好时不要覆盖正在编辑的草稿）。
  - `buildDisconnectNotification` / `sendNotification` / `notifySkipLabel`：可选断开提醒与测试通知，`skipped` 按正常结果处理。
  - `registerToggleHotkey` / `classifyHotkeyError` / `hotkeyHint`：热键注册、冲突/禁用/不可用时的降级（不阻塞 HUD，按钮仍可切换）。
- `ui/app.js`：
  - 启动顺序：`getContext()` 拿实例号 → 并行读 KV 偏好、订阅 `kv.onChange`、注册热键、订阅事件并读 `events.getContext()` 初始快照；之后由推送驱动刷新。
  - **交互模式**：overlay 默认 `click-through`，页面收不到鼠标/键盘；页面**无法读取**当前交互模式，样例只根据最近是否收到过指针事件提示「可交互」。紧凑/展开靠热键，设置面板打开时不响应热键以免覆盖未保存表单。
  - 多开：`multiOpen:true` 时每个实例都有自己的 `instanceId`；KV 变更与热键推送让所有实例对齐到同一目标值（自写不回推，其他实例收 `kv.onChange` 幂等对齐）。
- `ui/entry.js` + `ui/control.html` / `ui/control.js` / `ui/control.css`：
  - 因为 `SidebarSurface` 只有 `id`/`title`、侧栏与 overlay 共用顶层 `entry`（`ui/index.html`），同步外部脚本 `entry.js` 检测 `window.self !== window.top`（在 iframe 里）时执行 `location.replace('./control.html')` 跳到侧栏控制页；原生 overlay WebView 顶层打开留在 HUD 页（`app.js` 同时有非顶层直接 return 守卫）。`control.html` 同样由宿主 token 资产路由服务并注入桥脚本，CSP meta 与 `index.html` 完全一致。
  - `control.js` 调 `host.surface.open({ type: "overlay", id: "hud", instanceId: "1" })`、`surface.focus(...)`、`surface.close(...)`：参数用 `type` 不用 `kind`；固定 `instanceId: "1"` 复用实例避免 `multiOpen: true` 重复点击堆叠，也避免选择器多匹配报 `SURFACE_SELECTOR_AMBIGUOUS`；`close` 对 overlay 仅隐藏不销毁。状态区展示桥返回/错误 message 与 code，处理 `SESSION_CHANGED`（提示重新打开面板）。
- `ui/index.html`（按 overlay 默认 320×180 尺寸设计的 HUD 布局，可随实际窗口缩放）与 `ui/styles.css`：`html, body { background: transparent }` + 6px 透明边距 + 半透明 `rgba(...)` 圆角卡片（`--hud-alpha` 由「不透明度」设置 60–100 控制），演示 `transparent: true` 下桌面透出；同时保持紧凑视图、深/浅色。旧客户端忽略 `transparent` 时窗口不透明，但卡片仍可读。

### 改造建议

- 只有确实需要「始终置顶 + 桌面浮层」才用 `overlay`；声明 `userSwitchable: true` 可让用户在详情「窗口与浮层」切换「鼠标穿透 ↔ 可交互」，同时推荐保持核心展示逻辑不依赖鼠标（配合侧栏控制入口与全局热键），保证 `click-through` 下也正常工作。注意桥本身没有切换交互模式的接口。
- 页面读不到交互模式，所以不要显示「当前可交互/已锁定」这类无法验证的硬状态；用「最近是否收到指针事件」之类的诚实提示。
- 事件处理要防御式：字段缺失、重复事件、乱序、登出/切换账号时清掉上一账号的显示状态；事件只是通知，不是指令。
- 多开时注意热键回调幂等：样例让每个实例都切到同一个共享目标值（最终一致）；如果你的逻辑不幂等，就只在单实例注册。
- 不要默认开启断开通知；通知由用户可选启用，且尊重总开关/勿扰/单插件开关。
- 需要透明 HUD 时，在 `overlay` 声明 `transparent: true`，页面不要铺整屏不透明背景；用半透明/圆角卡片承载内容并自行保证对比度。透明不改变点击穿透/焦点策略；如需兼容旧客户端，避免让透明背景成为唯一可读性来源（旧客户端忽略该字段，窗口仍不透明）。

## sample-data-panel · 角色数据面板 {: #data-panel }

**用途**：同一份页面同时适配右侧栏与独立窗口，展示账号、权限快照、角色报告、ESI 档案、批量名称补全、ID→名称速查、收藏与显示偏好；演示多驻留区、多接口编排、只读权限边界与 KV 收藏同步。

### manifest 要点

| 字段 | 值 / 说明 |
|---|---|
| `id` / `name` / `version` | `official.sample-data-panel` / 角色数据面板 / `1.0.0` |
| `surfaces` | `sidebar: [{id:"main", title:"角色数据"}]`；`window: [{id:"main", title:"角色数据面板", multiOpen:true}]` |
| `platformScopes` | `platform.me.read`、`platform.characters.read`、`platform.esi.read`（全部实际使用） |
| `capabilities` | 仅 `notify.send`；`events` / `hotkeys` / `origins` 均为 `[]` |
| `notifications` | `enabled: true`，保存设置后的可选提醒与手动测试通知 |
| `settings.schema` | `theme`、`compact`、`hideEmpty`、`refreshSeconds`、`notifyOnSave`、`favoriteCharacterIds`（≤ 100）；实际 KV：`prefs.v1`、`favorites.v1`、`meta.lastRefreshAt`；不保存 token/凭据/平台数据 |

### 适合读的代码点

- `ui/core.js`：
  - `PLATFORM_ENDPOINTS` / `PLATFORM_CALLS`：明确列出 7 个只读目标与调用参数：`GET /me`、`GET /me/permissions`、`GET /characters/reports/me`、`GET /characters/reports`（仅手动按钮触发）、`GET /esi/characters/{id}`、`POST /characters/enrich`（body 仅 `{character_ids:[…]}`，最多 100）、`GET /esi/universe/names?ids=…`。
  - `loadDashboard` / `loadEsiProfile` / `loadEnrichProfiles` / `loadUniverseNames` / `buildEnrichIds`：首屏快照与补全、档案读取、名称速查、角色报告聚合（需管理权限）的编排与降级。
  - `normalizeMe` / `normalizePermissions` / `normalizeReports` / `normalizeEsiCharacter` / `normalizeEnrich` / `normalizeUniverseNames` 与报告汇总的归一化：对每个接口的响应做形状校验与归一化，缺字段/降级（如 `stale`）有明确处理。
  - `sanitizePrefs` / `validatePrefsDraft` / 收藏归一化：KV 偏好与 `favorites.v1` 的读写、去重、最多 100、跨驻留区 `onChange` 同步。
- `ui/app.js`：
  - `host.getContext()` 识别当前是 `sidebar` 还是 `window`（实例号不同），同一页面自适应窄/宽布局与顶栏「在独立窗口打开 / 再开一个窗口 / 在侧栏打开」的显隐。`surface.open` 只打开 manifest 声明的驻留区。
  - 「报告汇总」是**手动**按钮（对应 `GET /characters/reports`）：仅橙/黄马可读，其他账号 403 时如实提示；不自动调用、不翻页、不绕过。
  - `POST /characters/enrich` 是语义只读的批量补全（最多 100 个 ID），失败时名称回退 ID 并提示重试；`/esi/universe/names` 非法输入在页面预校验、不发请求。
  - 收藏星标即时写入 `favorites.v1`，设置区可移除/清空；`kv.onChange` 同步其他驻留区；失败回滚。

### 改造建议

- 多驻留区复用同一页面时，不要假设自己在 `sidebar` 或 `window`；用 `getContext().surface` / `instanceId` 决定布局与行为；`surface.open` 的类型与 id 必须已在 `surfaces` 声明。
- 角色报告聚合、`enrich`、`universe/names` 都是可选的加分功能：先保证 `/me` + 角色列表 + 偏好/收藏可用，再逐项接入；每接一个接口都确认 scope 已声明且用户确实有权限。
- 严格区分「用户无权限（403）」「未登录（401）」「限流（429）」「网络/超时」；403 不应触发重试循环或空数据伪装。
- 平台数据不要整份落到 KV 或 `localStorage`；样例只存偏好/收藏/刷新时间。收藏与偏好用 KV 并处理 `kv.onChange` 的自写不回推。
- 这是前四个纯静态样例里最复杂的一个；建议先读完前三个，再按「`core.js` 数据层 → `app.js` 渲染 → 客户端验收」的顺序拆解。如果你想用 React 等框架，直接看下一站的 `sample-react-sidebar` 与 [React/Vite 开发指南](react-vite.md)。

## sample-react-sidebar · React 侧栏便签 {: #react-sidebar }

**用途**：一个用 **React 19 + Vite 7 + TypeScript** 构建的右侧栏便签：展示当前驻留区与实例上下文，把便签文本与「紧凑模式」偏好保存到 `host.kv`，重新打开后自动回填；演示框架类插件如何把运行期打进 `ui/**`、满足静态包规则与冻结 CSP。不调用平台数据、不直连网络、不接触 token。

### manifest 要点

| 字段 | 值 / 说明 |
|---|---|
| `id` / `name` / `version` | `official.sample-react-sidebar` / React 样例 · 侧栏便签 / `1.0.0` |
| `surfaces` | 仅 `sidebar: [{id:"main", title:"侧栏便签"}]` |
| `platformScopes` / `capabilities` / `events` / `hotkeys` / `origins` | 均为 `[]`（只用默认的 `host.getContext` 与 `host.kv`；CSP `connect-src 'none'`） |
| `settings.schema` | 仅声明语义：`note`（string，≤ 500 字）、`compact`（boolean）；实际 KV 键：`note.state.v1` |

### 适合读的代码点

- `vite.config.ts`：`base: "./"`（显式相对路径最稳；宿主现也已支持重写常见根相对 `/assets/...`，`base: './'` 作为双保险推荐保留）、`build.outDir: "dist/ui"`、`sourcemap: false`、`modulePreload: { polyfill: false }`（WebView2 原生支持 modulepreload，关闭旧回退逻辑以免它用 `fetch` 触碰 `connect-src 'none'`）。
- `index.html`：CSP meta 与冻结 CSP（无 `origins`）逐项一致；只有 `<script type="module" src="./src/main.tsx">`，无内联脚本/事件、无远程资源。构建后由 Vite 变为外链 `./assets/index-*.js` 与 `./assets/index-*.css`（实测无内联脚本）。
- `src/host.ts`：按 [Host Bridge API](../reference/host-bridge.md) 手写的最小 TypeScript 类型（平台当前不提供 npm 类型包），`getHost()` 在普通浏览器中返回 `undefined`。
- `src/state.ts`：纯函数——`normalizeNoteState` 防御式归一化 KV 数据、`isDirty` 判断未保存修改、`describeError` 把宿主错误码转成受控短文案。
- `src/App.tsx`：
  - 启动时 `getContext()` + `kv.get("note.state.v1")`，处理加载中 / 已就绪 / 无宿主 / 读取失败（可重试）四种状态；
  - 受控 `<textarea>` 与 `<input type="checkbox">`；**保存/清空都是普通 `<button type="button">` + `onClick`**，保存经 `kv.set` 写入并更新「已保存 / 未保存 / 保存中 / 保存失败」状态；不使用 `<form>`、`type="submit"` 或 `onSubmit`；
  - 无宿主时显示「未检测到插件宿主」并禁用保存；普通浏览器仍可看布局与样式；不调用 `alert` / `confirm`（侧栏 sandbox 无 `allow-modals`）。
- `src/styles.css`：深/浅色（`prefers-color-scheme`）、流式宽度（约 320px 起可用）、紧凑模式；不加载远程字体或样式。
- `tools/build_zip.py`：只收 `manifest.json` + `dist/ui/**`（映射为 ZIP 内 `ui/**`），固定时间戳/权限位，打印 SHA-256；不把 `src/`、`node_modules/`、`package.json`、`vite.config.ts`、`tools/` 带入 ZIP。
- `tools/check_static.py`：源码（Vite 配置、禁止写法、按钮 `type`）+ 构建产物 `dist/ui/**`（CSP meta、相对资源、JS/CSS 高危调用）+ ZIP（顶层仅 `manifest.json` + `ui/**`、与 `dist/ui/**` 逐字节一致）。

### 构建与自检

需要 **Node.js ≥ 22.12 + npm**（仅构建期；运行期仍是静态 `ui/**`）与 Python 3：

```powershell
cd sample-react-sidebar
npm ci
npm run typecheck
npm run build
python tools/build_zip.py
python tools/check_static.py --zip dist/sample-react-sidebar.zip
```

浏览器静态预览（无宿主降级）：`python -m http.server 8765 --directory dist/ui` 后打开 `http://127.0.0.1:8765/`。真实 KV 读写与侧栏生命周期必须在客户端验收。

### 改造建议

- 复制整个目录作为你的 React 插件起点；修改 `manifest.json` 的 `id` / `name` / `version` / `description` / `author` / `icon`，不要沿用 `official.*` ID 与官方署名。
- 保留 `base: './'`、`outDir: 'dist/ui'`、`sourcemap: false`、`modulePreload.polyfill: false`；不要开启 `build.manifest`（会生成隐藏的 `.vite/manifest.json`）；不要把源码/依赖/配置文件打进 ZIP。
- 保留「先探测宿主、再调用」与 KV 数据归一化；持久化一律用 `host.kv`，不要用 `localStorage` / `sessionStorage` / `IndexedDB`（侧栏 opaque origin 沙箱禁用这些接口，访问抛 `SecurityError`）。切聊天只隐藏侧栏不销毁；关标签/切插件且无其它存活 surface 或登出/切号时才释放页面与桥上下文（`SESSION_CHANGED`），重要状态要落 KV。
- 需要平台只读数据、通知、热键、窗口/浮层时，按对应文档扩展 `manifest` 与 `src/host.ts` 类型；平台数据走 `host.platform.request` 并声明对应只读 scope；只声明实际用到的能力。
- 升级 React / Vite / TypeScript 后先重跑 `npm run typecheck`、`npm run build`、`python tools/check_static.py --zip ...`，再在客户端验收；完整说明见 [React/Vite 开发指南](react-vite.md)。

## 改造与复用建议（通用）

1. **复制目录，改身份**：把样例目录（如 `sample-sidebar-api/`）复制成你自己的项目，修改 `manifest.json` 的 `id`、`name`、`version`、`description`、`author`、`icon` 等；不要沿用 `official.*` ID 或官方样例名称发布自己的插件。
2. **删掉不用的声明与代码**：只保留实际用到的 `surfaces`、`capabilities`、`platformScopes`、`events`、`hotkeys`、`origins`；同步删掉没用到的按钮/日志/测试。权限越少，用户越信任。
3. **保持纯静态与 CSP 干净**：继续用 `ui/index.html` + 本地脚本/样式；不要引入运行时 CDN、内联脚本、远程字体；若要使用框架，构建后把运行时打进 `ui/`——React + Vite + TypeScript 的可运行模板见 `sample-react-sidebar` 与 [React/Vite 开发指南](react-vite.md)。
4. **保留 core/app 分层与错误归一化**：纯逻辑放 `core.js`（可在 Node 里自己测），DOM 放 `app.js`；所有宿主调用集中封装，错误显示成用户能懂的文案，不把原始错误对象直接渲染。
5. **清掉开发痕迹**：样例里的演示文案、mock 数据、截图、测试日志不要复制进你的插件、README 或发布材料。公开说明以本仓库文档为准。
6. **重新自检**：替换素材/代码后运行 `python tools/build_zip.py` 与 `python tools/check_static.py --zip dist/<你的包>.zip`；检查 ZIP 只含 `manifest.json` + `ui/**`；在真实客户端重新安装并验收。
7. **不要直接搬运的内容**：`tools/`、`README.md` 不进 ZIP；演示文案与截图只用于开发；样例的「官方」署名与 `official.*` 命名空间属于官方样例，不要冒用。

## 延伸阅读

- [5 分钟写出第一个插件](getting-started.md)：从零做出可安装的最小插件。
- [构建、校验与测试](testing.md) 与 [本地开发与安装](local-development.md)：完整自检与本地验收流程。
- [React/Vite 开发指南](react-vite.md)：用 React + Vite + TypeScript 构建插件的工程结构、CSP 约束、打包与自检。
- [Host Bridge API](../reference/host-bridge.md) 与 [平台只读 API](../reference/platform-api.md)：样例中每个调用对应的契约。
- [界面与驻留区](surfaces-and-ui.md)：sidebar / window / overlay 的声明与行为。
- [权限、安全与沙箱](permissions-and-security.md)：每个样例为什么声明这些权限、如何最小化。
- [错误码与排障](troubleshooting.md)：样例自检通过但真实客户端异常时怎么查。
- 官方样例仓库：<https://github.com/3v-tech/ybbubble-plugin-sample>；文档站：<https://3v-tech.github.io/ybbubble-plugin-docs/>。
