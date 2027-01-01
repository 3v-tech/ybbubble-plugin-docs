# React/Vite 开发指南

> 想在插件里用 React、Vue 或其它前端框架？可以，但**框架只在构建阶段使用**：最终交给客户端的必须是没有服务端依赖的静态 `ui/**`。YBBubble 插件运行在沙箱 WebView / 同层沙箱 iframe 里，没有 Node.js、没有 SSR、没有构建服务器，也没有 Vite 开发服务器的 HMR。
>
> 本页以 **React 19 + Vite 7 + TypeScript** 为例；官方样例 [`sample-react-sidebar`](https://github.com/3v-tech/ybbubble-plugin-sample/tree/main/sample-react-sidebar) 可直接构建、安装、对照学习。
>
> **适用版本**：插件 API 1.0 · **最后核对**：2027-01-02

## 先给结论

- **可以**在构建阶段使用 React、Vue、Svelte、TypeScript、npm 包与构建工具；最终产物符合[插件包结构](package-format.md)与[权限、安全与沙箱](permissions-and-security.md#sandbox-csp)即可。
- **不能**依赖构建服务器、SSR、Node API、运行时 CDN/远程字体/远程脚本、Worker、`eval` / `new Function` 或内联脚本。
- 入口固定是 `ui/index.html`；React 只是把根节点挂到页面里。宿主能力仍通过宿主注入的 `window.ybbubbleHost` 调用，React 不改变权限模型。
- 推荐 **Vite**：配置少、产物默认是相对路径的外链脚本/样式；显式配置 `base: './'` 是最稳妥的最佳实践（宿主也已支持重写常见根相对 `/assets/...` 路径，原因见下文）。

## 官方样例：`sample-react-sidebar`

公开样例仓库 [`3v-tech/ybbubble-plugin-sample`](https://github.com/3v-tech/ybbubble-plugin-sample) 的 `sample-react-sidebar` 是一个完整的 **React + Vite + TypeScript** 侧栏便签：

- `host.getContext()` 展示当前驻留区与实例；`host.kv.get` / `host.kv.set` 读取/保存便签与「紧凑模式」偏好；
- 受控输入 + `<button type="button">` 点击保存，**不使用表单提交**；
- 普通浏览器无宿主时显示「未检测到插件宿主」并禁用保存；读取失败可重试；
- 构建产物只含 `index.html`、`assets/*.js`、`assets/*.css`、`icon.svg`，无内联脚本、无远程资源、无 `fetch` / `eval` / `new Function`；
- 仓库带 `tools/build_zip.py` 与 `tools/check_static.py`，并在 CI 中运行 `npm ci` → `npm run typecheck` → `npm run build` → 打包 → 静态检查。

在样例目录执行：

```powershell
cd sample-react-sidebar

npm ci                      # 安装锁定依赖（首次/依赖变化时）
npm run typecheck           # tsc --noEmit
npm run build               # 构建 → dist/ui/**（index.html + assets/** + icon.svg）
python tools/build_zip.py   # dist/sample-react-sidebar.zip（只含 manifest.json + ui/**）
python tools/check_static.py --zip dist/sample-react-sidebar.zip
```

要求 **Node.js ≥ 22.12**（样例 `package.json` 的 `engines` 约束与 CI 版本；Vite 7 本身还支持 Node 20.19+）与 Python 3（打包/自检只用标准库）。Node 只在开发机构建时需要，客户端运行的是纯静态 `ui/**`。样例的详细说明见其 README 与[官方样例导览](samples.md#react-sidebar)。

## 推荐项目结构

```text
my-react-plugin/
├─ manifest.json            # 最终 ZIP 根；entry 必须是 ui/index.html
├─ index.html               # Vite 入口（构建后成为 ui/index.html）；含 CSP meta
├─ package.json             # typecheck / build；锁定 react / vite / typescript 版本
├─ package-lock.json        # CI 用 npm ci 需要
├─ tsconfig.json
├─ vite.config.ts           # base './'、outDir 'dist/ui'、无 sourcemap
├─ public/
│  └─ icon.svg              # 构建时复制到 dist/ui/icon.svg → ZIP 内 ui/icon.svg
├─ src/
│  ├─ main.tsx              # createRoot(...).render(<App />)
│  ├─ App.tsx               # 页面、状态、宿主调用
│  ├─ host.ts               # 最小 Host Bridge 类型 + getHost()
│  ├─ state.ts              # 纯数据归一化/校验（可选；便于单测）
│  └─ styles.css            # 自包含样式；不要引用远程字体/样式
├─ tools/
│  ├─ build_zip.py          # 只收 manifest.json + dist/ui/**，映射为 ui/**
│  └─ check_static.py       # 源码 + dist/ui/** + ZIP 自检
├─ dist/                    # 构建产物（不进仓库、不进 ZIP 的源码层）
│  ├─ ui/                   # Vite 输出：index.html + assets/** + icon.svg
│  └─ my-react-plugin.zip
└─ README.md
```

**进入 ZIP 的永远只有 `manifest.json` 与 `ui/**`**：`src/`、`node_modules/`、`package.json`、`package-lock.json`、`vite.config.ts`、`tsconfig.json`、`tools/`、`README.md`、`public/` 都不能出现在 ZIP 里。不要多套一层 `my-react-plugin/` 目录。

## Vite 配置

```ts
// vite.config.ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // 强烈建议保留：侧栏页面地址形如 /__iframe/<token>/ui/index.html，相对 ./assets 最稳
  base: "./",
  build: {
    outDir: "dist/ui",
    emptyOutDir: true,
    sourcemap: false,
    // 客户端使用 WebView2（原生支持 modulepreload）；关闭旧浏览器 polyfill，
    // 避免它回退到 fetch()（冻结 CSP 的 connect-src 默认是 'none'）
    modulePreload: { polyfill: false },
  },
});
```

要点：

- **始终显式配置 `base: './'`（双保险，最稳）**。侧栏 iframe 的页面地址类似 `http://ybplugin.localhost/__iframe/<token>/ui/index.html`；独立窗口/浮层则是 `http://ybplugin.localhost/ui/index.html`。新版宿主在 serve HTML 时会把根相对 `src="/assets/..."` / `href="/assets/..."`（以及 `/ui/...`）重写为相对路径，CSS 中常见 `url(/assets/...)` 也会重写，因此默认 `base: '/'` 的根相对资源现在已可加载；但显式 `base: './'` 直接产出 `./assets/...` 不依赖重写规则，在 iframe 与原生 WebView 中都最可靠。JS 里引用的图片使用 `new URL("...", import.meta.url)` 形式的相对解析，也能正确加载。
- **`outDir: 'dist/ui'`**：让产物直接长成 `ui/index.html` + `ui/assets/**` + `ui/icon.svg`，打包脚本把 `dist/ui/**` 映射为 ZIP 内 `ui/**`。
- **`sourcemap: false`**：不把 `.map` 带进插件包（包体积与信息暴露都更小）。
- **不要开启 `build.manifest: true`**：Vite 会在输出目录生成隐藏的 `.vite/manifest.json`；插件包不应依赖隐藏文件，也不要把它打进去。
- 锁文件与固定版本：样例锁定 React `19.3.1`、Vite `7.3.8`、`@vitejs/plugin-react` `5.2.0`、TypeScript `5.9.3`；升级后请重新构建并在真实客户端验收。
- 如使用动态 `import()` / `React.lazy` 分包：在 `base: './'` 与上述配置下可用，动态分块仍从插件自身 `./assets/**` 加载；不要使用需要 Worker 的库（`worker-src 'none'`）。

## manifest 与入口

`manifest.json` 与手写样例完全一致，`entry` 固定为 `ui/index.html`；React 只是入口页里的脚本。一个最小侧栏例子：

```json
{
  "schemaVersion": "1.0",
  "apiVersion": "1.0",
  "id": "com.example.my-react-plugin",
  "name": "我的 React 插件",
  "version": "1.0.0",
  "minClientVersion": "1.0.0",
  "description": "用 React + Vite 构建的侧栏插件",
  "author": "你的名字",
  "publisher": { "id": "example" },
  "license": "MIT",
  "entry": "ui/index.html",
  "icon": "ui/icon.svg",
  "ui": { "dir": "ui/" },
  "logic": null,
  "surfaces": {
    "sidebar": [{ "id": "main", "title": "我的插件" }]
  },
  "platformScopes": [],
  "capabilities": [],
  "origins": [],
  "hotkeys": [],
  "events": []
}
```

- 只有声明了 `sidebar` 且启用的插件才会出现在右侧栏；`window` / `overlay` 需要按[界面与驻留区](surfaces-and-ui.md)另行声明。
- 只声明实际使用的 `capabilities`、`platformScopes`、`origins`、`events`、`hotkeys`。`origins` 为空时 `connect-src` 是 `'none'`。
- `entry` 必须在 `ui/` 下且指向真实文件；`icon` 放 `public/icon.svg` 构建后位于 `ui/icon.svg`，大小 ≤ 256 KiB，格式仅 `.svg` / `.png` / `.webp` / `.ico`。更多字段见 [manifest.json 参考](manifest.md) 与 [插件包结构](package-format.md)。

## 入口 HTML 与 CSP

`index.html` 保持极简，让 Vite 输出外链脚本与样式：

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="dark light" />
    <!-- 与宿主下发的冻结 CSP（无 origins）一致；若声明 origins，connect-src 要同步 -->
    <meta
      http-equiv="Content-Security-Policy"
      content="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' data: blob:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'; worker-src 'none'"
    />
    <title>我的 React 插件</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="./src/main.tsx"></script>
  </body>
</html>
```

构建后 Vite 会把它变成（实测样例产物）：

```html
<script type="module" crossorigin src="./assets/index-XXXXXXXX.js"></script>
<link rel="stylesheet" crossorigin href="./assets/index-XXXXXXXX.css">
```

- 没有内联 `<script>`、没有内联事件处理器、没有远程地址；模块脚本由 `script-src 'self'` 允许，相对路径在侧栏与独立窗口中都能解析。
- 宿主在 `<head>` 后注入桥脚本（`script-src 'self'` 允许）；`window.ybbubbleHost` 早于你的模块脚本执行，无需手动引入。
- `meta` 里的 CSP 与宿主响应头同时生效时浏览器取**交集**：若 manifest 声明了 `origins`，必须把 `meta` 的 `connect-src` 改成同样的来源列表，或直接省略页面里的 `meta`（由宿主响应头负责）。无 `origins` 时保持 `connect-src 'none'`。
- 页面里不要写 `<base>`（`base-uri 'none'`）；不要依赖 `meta refresh`；不要嵌 `<iframe>`（`frame-src 'none'`）。

### React 与冻结 CSP 的对应关系

| 冻结 CSP 指令 | 对 React / Vite 开发的含义 |
|---|---|
| `script-src 'self'` | 只能加载包内脚本；不能内联 `<script>`、内联事件、`eval` / `new Function`。Vite 生产构建默认只有外链模块脚本；不要引入需要 `eval` 的库或运行时 CDN。 |
| `style-src 'self' 'unsafe-inline'` | 打包后的 CSS 文件可加载；内联 `<style>`、`style="..."` 与常见 CSS-in-JS 注入可用。不要加载远程 CSS / 远程字体 / `@import` 远程地址。 |
| `img-src 'self' data: blob:` | 图片随包提供（Vite 小图会内联为 `data:` URL，允许）；不能引用远程图片。 |
| `font-src 'self' data:` | 使用系统字体栈或把字体文件打进包（Vite 输出到 `assets/`）；不要用远程字体服务。 |
| `media-src 'self' data: blob:` | 音频/视频随包提供；不要引用远程媒体。 |
| `connect-src 'none'`（未声明 origins） | 页面 `fetch` / XHR / WebSocket / EventSource 被拦。平台数据走 `host.platform.request`；确需直连外部 HTTPS 才声明 `origins`（见[权限、安全与沙箱](permissions-and-security.md#origins)）。 |
| `worker-src 'none'` | 不能创建 Worker / SharedWorker / ServiceWorker；避免依赖 Worker 的库。 |
| `frame-src 'none'` | 页面里不能再嵌 iframe。 |
| `form-action 'none'` + 侧栏 `sandbox` 无 `allow-forms` | **不要用 `<form>` / `type="submit"` / `onSubmit` 保存**；用 `<button type="button" onClick={...}>` + 受控输入调用 `host.kv.set`。 |
| `object-src 'none'` / `base-uri 'none'` | 不用 `<object>` / `<embed>` / `<base>`。 |

另外，侧栏 iframe 的 `sandbox` 也没有 `allow-modals`：`window.alert()` / `confirm()` / `prompt()` 在侧栏不可用，请用页面内状态、内联提示或确认按钮；普通浏览器预览里能弹窗不代表客户端侧栏里也能。

## 调用宿主：TypeScript 类型与推荐写法

平台目前**没有提供 npm 类型包**；按 [Host Bridge API](../reference/host-bridge.md) 自己写最小声明即可。样例的 `src/host.ts`：

```ts
export interface HostContext {
  pluginId: string;
  version: string;
  surface: string;
  instanceId: string;
  /** 当前 surface 声明 id（新版客户端返回；旧客户端或未指定时可缺省/null）。 */
  surfaceId?: string | null;
}

export interface HostKv {
  get(key: string): Promise<unknown>;
  set(key: string, value: unknown): Promise<null>;
}

export interface YbbubbleHost {
  getContext(): Promise<HostContext>;
  readonly kv?: HostKv;
}

export function getHost(): YbbubbleHost | undefined {
  return (window as unknown as { ybbubbleHost?: YbbubbleHost }).ybbubbleHost;
}
```

需要更多方法（`kv.delete/list/clear/onChange`、`log`、`notify`、`platform.request`、`surface.*` 等）时按文档补充声明即可；注意旧版宿主可能缺少较新的方法，调用前用 `typeof` 判断并降级处理 `NOT_IMPLEMENTED`。

### 启动读取与保存（不依赖表单）

下面是与样例同思路的精简片段（`normalize` / `describeError` / 错误状态渲染等完整实现见样例的 `src/state.ts` 与 `src/App.tsx`）：

```tsx
import { useCallback, useEffect, useState } from "react";
import { getHost } from "./host";

const STATE_KEY = "note.state.v1";
type NoteState = { note: string; compact: boolean };

export default function App() {
  const host = getHost(); // 普通浏览器里可能是 undefined
  const [draft, setDraft] = useState<NoteState>({ note: "", compact: false });
  const [saved, setSaved] = useState<NoteState>({ note: "", compact: false });
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const kv = host?.kv;
    if (!host || !kv || typeof kv.get !== "function" || typeof kv.set !== "function") return;
    void (async () => {
      try {
        const raw = await kv.get(STATE_KEY);
        if (cancelled) return;
        const state = normalize(raw); // 自己写防御式归一化：字段缺失/类型不对就回退默认值
        setDraft(state);
        setSaved(state);
        setReady(true);
      } catch (error) {
        if (!cancelled) setError(describeError(error));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [host]);

  const onSave = useCallback(async () => {
    const kv = host?.kv;
    if (!ready || !kv || typeof kv.set !== "function") return;
    try {
      await kv.set(STATE_KEY, { note: draft.note, compact: draft.compact });
      setSaved(draft);
    } catch (error) {
      setError(describeError(error));
    }
  }, [draft, host, ready]);

  return (
    <>
      <textarea value={draft.note} onChange={(e) => setDraft({ ...draft, note: e.target.value })} />
      <button type="button" onClick={() => void onSave()} disabled={!ready}>
        保存便签
      </button>
    </>
  );
}
```

要点：

- **先探测宿主再调用**：`getHost()` 返回 `undefined` 时显示降级提示并禁用依赖宿主的功能，不要抛错或伪造数据；浏览器静态预览也正是这种无宿主状态。
- **`host.kv` 可能不完整**：用 `typeof kv.get === "function"` / `typeof kv.set === "function"` 判断；不要假设所有客户端版本都有 `kv.onChange` 等较新方法。
- **自己维护「已保存 vs 草稿」**：保存成功后把草稿快照为 `saved`，用于决定按钮是否可点、是否显示「未保存」；保存失败保留草稿并给出可重试文案。
- **持久化一律用 `host.kv`**：按「插件 + 当前账号」隔离。侧栏 iframe 是 `sandbox="allow-scripts"` 的 **opaque origin**（无 `allow-same-origin`），`localStorage` / `sessionStorage` / IndexedDB 在侧栏沙箱内**被浏览器禁用，访问抛 `SecurityError`**，不要用它们存任何数据（包括临时缓存）。切到聊天/设置或折叠右栏时侧栏只隐藏不销毁（React state 仍在），但显式关标签、切换到其它插件且无其它存活 surface、或登出/切号时 iframe 会被释放，重要状态仍需保存到 `host.kv`。
- **错误展示**：只展示受控的短文案/错误码，不把原始错误对象或潜在敏感信息直接渲染进页面。
- **禁止 `dangerouslySetInnerHTML` / `innerHTML`**：React 默认转义文本；来自平台、事件或用户输入的内容用 JSX 文本插值（等价于 `textContent`），不要拼 HTML。

## 开发、预览与迭代

### 客户端内的迭代循环

客户端里没有 Vite 开发服务器；`vite dev` 依赖的本地 WebSocket / 本地 HTTP 地址会被 `connect-src` 拦截，也不能把 `http://127.0.0.1:5173` 之类地址写进 `origins`（`origins` 只接受精确 HTTPS 来源）。推荐循环：

```powershell
# 改 src/** 或样式后
npm run typecheck
npm run build
python tools/build_zip.py
python tools/check_static.py --zip dist/sample-react-sidebar.zip
# 之后在客户端「安装本地插件」覆盖同一个 ZIP（保留 KV 数据），或在插件页重新打开侧栏
```

也可以用 `npm run build -- --watch` 持续构建 `dist/ui`，再执行打包脚本并覆盖安装；不要期待不重新打包/安装就自动更新。

### 浏览器静态预览

```powershell
python -m http.server 8765 --directory dist/ui
# 打开 http://127.0.0.1:8765/
```

- 普通浏览器没有 `window.ybbubbleHost`，页面应显示无宿主降级态并禁用宿主相关功能；适合检查布局、深/浅色、紧凑模式、无宿主提示、控制台报错与 CSP 违规。
- 预览不经过客户端宿主，不验证真实 KV 读写、账号命名空间、权限门禁与侧栏生命周期；最终以真实客户端验收为准。
- 如需在浏览器里测试交互，可在页面加载前注入一个符合 Host Bridge 形状的 mock 对象（`getContext` / `kv.get` / `kv.set` 返回 Promise），但 mock 通过不等于客户端通过。
- 建议用本地 HTTP server 预览（如 `python -m http.server`）；直接用 `file://` 打开时，浏览器可能因 CORS 拦截 ES module 脚本，不能据此判断页面是否有问题。

### 真实客户端验收清单

- [ ] 安装本地 ZIP（或远端 URL）成功，来源徽标为「未认证」并完成强风险确认；
- [ ] 侧栏出现在右侧栏、能打开；窄窗口（约 900px 宽）下内容不溢出、不出现横向滚动条；
- [ ] 输入便签 → 保存 → 显示已保存；切换到其他页面再切回，内容从 `host.kv` 回填；
- [ ] 勾选紧凑模式并保存，重启客户端/重新打开后仍生效；切换账号或未登录时是独立命名空间（按 KV 语义）；
- [ ] 断开/隐藏宿主时（浏览器预览）显示降级提示，不报错、不伪造已保存；
- [ ] 浏览器 DevTools（若当前客户端提供调试入口）中无 CSP violation、无未捕获异常、无外部网络请求。

## 打包、自检与发布

```powershell
npm run build
python tools/build_zip.py
python tools/check_static.py --zip dist/sample-react-sidebar.zip
```

- `build_zip.py` 只收 `manifest.json` + `dist/ui/**`；固定时间戳/权限位，同一构建产物重复打包字节一致；输出 ZIP 路径、大小、SHA-256 与条目清单。**不要把 `src/`、`node_modules/`、`package.json`、锁文件、`vite.config.ts`、`tsconfig.json`、`tools/`、README 打进 ZIP**。
- `check_static.py` 是样例给的源码 + 构建产物 + ZIP 自检：manifest 严格 JSON 与字段、Vite 配置（`base: './'`、`outDir`、无 sourcemap/无隐藏 manifest）、源码禁止写法（内联脚本/事件、远程资源、表单提交、危险 DOM API、浏览器存储、弹窗、直连网络）、构建后 `index.html` 的 CSP meta 与相对资源、JS/CSS 高危调用、ZIP 顶层仅 `manifest.json` + `ui/**` 且与 `dist/ui/**` 逐字节一致。改完代码/依赖先跑它。
- 包限制与纯静态样例相同：官方市场发布上限 **32 MiB**（远端 URL 导入上限 64 MiB）、最多 2000 条目、单文件解压 ≤ 64 MiB、总解压 ≤ 128 MiB、单条目压缩比 ≤ 100、`manifest.json` ≤ 1 MiB、图标 ≤ 256 KiB；禁止符号链接、隐藏文件、可执行扩展名、路径穿越、加密条目与重复条目（含仅大小写不同）。完整规则见[插件包结构](package-format.md)。
- 自检与浏览器预览**不能替代真实客户端验收**；发布前按[构建、校验与测试](testing.md)与[本地开发与安装](local-development.md)在客户端验证。`sample-react-sidebar` 是侧栏 + KV 样例，不包含平台只读调用/通知/热键/窗口/浮层；需要这些能力时在同一套 Vite 工程里按对应文档扩展 manifest 与 `host.*` 调用。

## 常见问题与排错

| 现象 | 原因 | 处理 |
|---|---|---|
| 侧栏打开空白 / 资源加载异常 | 资源路径不在 `ui/` 下、被 CSP 拦截或页面抛了 `SecurityError`（误用 `localStorage`）等 | 推荐设置 `base: './'`（宿主已支持重写常见 `/assets/...` 根相对引用，但 `./assets/...` 最稳），确认 `index.html` 引用与 `dist/ui` 文件存在且无内联脚本 |
| 页面报 CSP violation（inline script / eval / 远程资源） | 使用了内联脚本、`eval` / `new Function`、CDN、远程字体或被注入内联启动脚本 | 用 Vite 生产构建；不要用 SSR 框架（如 Next.js）默认输出；把图片/字体打进包；检查构建产物 `index.html` 是否只有外链 `./assets/**` |
| 点「保存」无反应或状态一直「未保存」 | 用了 `<form>` / `type="submit"` / `onSubmit`，被 `form-action 'none'` 与无 `allow-forms` 的 sandbox 拦截 | 改用 `<button type="button" onClick>` + 受控输入 + `host.kv.set`，参考 [保存/提交类交互](troubleshooting.md#form-submit) |
| `fetch` / WebSocket / 本地 dev server 报错 | `connect-src` 默认 `'none'`；`vite dev` 的 HMR 与本地地址无法在客户端内使用 | 用 `npm run build` 产物重新安装迭代；平台数据走 `host.platform.request`；确需直连外部 HTTPS 才声明 `origins` 并同步 CSP `meta` |
| 动态 `import()` 分块加载失败 | 分块路径按根路径生成或 `modulePreload` polyfill 回退到 `fetch` | 保持 `base: './'`；本样例关闭 `modulePreload.polyfill`（WebView2 原生支持 modulepreload）；确认分块在 `dist/ui/assets/**` 内 |
| 切换侧栏后状态丢失 | 切聊天/折叠右栏只是隐藏不会丢内存；显式关闭标签、切换到其它插件 tab 卸载或登出/切号释放才会丢页面内存 | 重要状态保存到 `host.kv` 并在启动时读回；`kv` 按账号隔离，登出/切号后旧桥调用报 `SESSION_CHANGED` 属正常清理 |
| 打开页面报 `SecurityError` | 在侧栏调用了 `localStorage` / `sessionStorage` / IndexedDB | 侧栏为 opaque origin，浏览器禁用这些接口；全部改用 `host.kv` |
| `alert()` / `confirm()` / `prompt()` 无效 | 侧栏 sandbox 不含 `allow-modals` | 改用页面内提示条、确认按钮或两段式确认 |
| 浏览器预览正常、客户端里数据没保存 | 浏览器没有宿主，`host.kv` 调用被跳过/不可用 | 必须在客户端内验证；检查是否先判断了宿主、是否调用了 `host.kv.set`、是否被错误吞掉 |
| ZIP 被客户端拒绝：顶层出现 `src/`、`package.json` 或 `node_modules/` | 直接把整个工程或 `dist/` 目录整体压缩 | 用样例的 `build_zip.py`：只收 `manifest.json` + `dist/ui/**` 并映射为 `ui/**` |
| ZIP 被拒绝：隐藏文件 `.vite/manifest.json` | 开启了 `build.manifest: true` | 关闭该选项；不要在 `ui/` 放以 `.` 开头的文件/目录 |
| 升级 Vite/React 后页面异常 | 新版本改变了产物格式、默认目标或 polyfill | 锁定已验证版本；升级后重跑 `typecheck` / `build` / `check_static` 并在真实客户端验收 |
| 用 Next.js 等 SSR 框架可以吗 | 需要运行时服务端或输出内联/远程启动脚本，且常有绝对资源路径 | 不推荐；插件运行期没有 Node/SSR。需要 React 时用 Vite 输出纯静态 SPA 产物 |

## 延伸阅读

- [官方样例导览](samples.md) 与 [`sample-react-sidebar`](https://github.com/3v-tech/ybbubble-plugin-sample/tree/main/sample-react-sidebar)
- [插件包结构](package-format.md) 与 [manifest.json 参考](manifest.md)
- [权限、安全与沙箱](permissions-and-security.md)（冻结 CSP、存储边界、隐私与安全清单）
- [Host Bridge API](../reference/host-bridge.md) 与 [平台只读 API](../reference/platform-api.md)
- [界面与驻留区](surfaces-and-ui.md)（sidebar / window / overlay 的布局与生命周期）
- [构建、校验与测试](testing.md)、[本地开发与安装](local-development.md)、[错误码与排障](troubleshooting.md)
- [常见问题 FAQ](faq.md)
