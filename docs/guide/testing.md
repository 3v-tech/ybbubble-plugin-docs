# 构建、校验与测试

> 插件作者的自测路线：ZIP/manifest 静态自检 → 纯逻辑单测（Node + mock host）→ 无头浏览器/静态预览 → 真实客户端安装验收 → 发布前检查清单。
>
> **适用版本**：插件 API 1.0（`apiVersion: "1.0"`）· **最后核对**：2027-01-02

本页所有示例只用 Python 标准库与 Node 内置模块，不需要安装第三方依赖。打包脚本见 [5 分钟写出第一个插件](getting-started.md)；ZIP 与 manifest 的规则分别见 [插件包结构](package-format.md) 与 [manifest.json 参考](manifest.md)。

## 测试分层

| 层 | 什么时候跑 | 能发现什么 | 不能替代什么 |
|---|---|---|---|
| ① 静态自检（ZIP + manifest） | 每次打包后 | 布局/路径/大小/可执行扩展名/严格 JSON/字段枚举等打包与清单错误 | 页面逻辑错误、CSP 运行时问题 |
| ② 纯逻辑单测（Node + mock host） | 每次改 `core.js` | 错误归一化、KV 读写、数据校验、格式化、状态机 | DOM 渲染与真实宿主差异 |
| ③ 无头浏览器 / 静态预览 | 每次改 UI/样式 | 真实渲染、主题、宽度、无宿主降级、CSP 违规、控制台报错 | 真实宿主桥（除非注入 mock）与客户端承载细节 |
| ④ 真实客户端验收 | 每个版本发布前 | 安装/覆盖/启用/停用/卸载、权限门、真实平台数据、事件、窗口/浮层、通知/热键等系统能力 | —（这是最终依据） |

!!! tip "官方样例是现成的参考实现"
    5 个官方样例（`sample-sidebar-api`、`sample-capabilities`、`sample-overlay-voice`、`sample-data-panel`、`sample-react-sidebar`）都带有 `tools/build_zip.py` 与 `tools/check_static.py`，可作为打包与静态自检的现成参考；它们**不附带自动化测试**。前四个是手写静态页面；`sample-react-sidebar` 是 React + Vite + TypeScript 构建类样例，需要先 `npm ci && npm run build`，其 `check_static.py` 还会检查 `dist/ui/**` 构建产物（用法见 [React/Vite 开发指南](react-vite.md)）。本页的单测与 mock 做法供你按自己的项目需要搭建；不需要照搬，也不是发布所必需。见 [官方样例导览](samples.md)。

## 1. ZIP 与 manifest 静态自检

### 打包后先看三件事

1. **条目列表**：`python -m zipfile -l dist/my-first-plugin.zip`——根必须是 `manifest.json` 与 `ui/**`，不能有外层目录、README、tools/tests、`signature.json`。
2. **跑自检脚本**：把本页末尾「附录 A」的脚本保存为 `tools/check_plugin.py`，运行：

   ```powershell
   python tools/check_plugin.py dist/my-first-plugin.zip
   ```

   通过时输出 `✓ 通过自检`、条目列表与 ZIP 的 SHA-256；失败时输出 `✗ [分类] 原因` 并以非零退出。输出中的 `PACKAGE_*` / `MANIFEST_*` 只是这份自检脚本的分类标签，方便按 [manifest.json 参考](manifest.md) 与 [插件包结构](package-format.md) 的规则定位；客户端安装界面只显示通用失败文案。
3. **实际安装一次**：自检只是近似，最终以客户端「安装本地插件」的完整校验为准。

### 手工核对清单

- [ ] ZIP 根是 `manifest.json` 与 `ui/**`（可选的 `logic/**` 仅预留）；没有 `my-first-plugin/` 外层目录。
- [ ] `manifest.entry` 指向的文件存在且大小写一致；`manifest.icon` 若声明则存在、扩展名受支持、≤ 256 KiB。
- [ ] 没有 `README.md`、`LICENSE`、`tools/`、`tests/`、`dist/`、`signature.json`、`.git/`、`__MACOSX/`。
- [ ] `ui/` 与 `logic/` 下没有 `.py`、`.sh`、`.bat`、`.exe` 等可执行扩展名；没有符号链接；没有加密条目。
- [ ] ZIP ≤ 32 MiB；manifest ≤ 1 MiB；单文件解压后 ≤ 64 MiB；总解压 ≤ 128 MiB。
- [ ] manifest 是 UTF-8（无 BOM）的严格 JSON：无重复键、无浮点数（版本号是字符串）、整数不越界。
- [ ] `capabilities`、`platformScopes`、`events`、`hotkeys` 只包含实际使用的项；`origins` 仅在确需直连时声明，且与页面 CSP `meta` 的 `connect-src` 一致（或省略 `meta`）。

### 负向自测（可选）

自检脚本本身也值得测：复制一份合法 ZIP，构造这些坏包并确认被拒绝——外层目录、根级 `README.md`、`signature.json`、`ui/CON.txt`、`ui/App.js` + `ui/app.js`、`ui/helper.py`、`ui/../app.js`、`entry` 改到 `ui/` 外、manifest 里写浮点版本号或加 BOM、声明不存在的 `icon`。这能避免你的打包脚本或项目结构悄悄引入不合规内容。

## 2. 纯逻辑单测：Node + mock host

把不依赖 DOM 的逻辑拆到 `ui/core.js`，用 UMD 风格同时支持浏览器与 Node：

```javascript
/* ui/core.js —— 纯逻辑；浏览器挂到 window.HelloCore，Node 里用 CommonJS require。 */
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.HelloCore = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var KV_KEY = "greeting.v1";

  function normalizeGreeting(raw) {
    if (typeof raw !== "string") return "";
    return raw.trim().slice(0, 60);
  }

  async function loadGreeting(host) {
    var saved = await host.kv.get(KV_KEY);
    return normalizeGreeting(saved);
  }

  async function saveGreeting(host, text) {
    var value = normalizeGreeting(text);
    if (!value) return { ok: false, reason: "EMPTY" };
    await host.kv.set(KV_KEY, value);
    return { ok: true, value: value };
  }

  return {
    KV_KEY: KV_KEY,
    normalizeGreeting: normalizeGreeting,
    loadGreeting: loadGreeting,
    saveGreeting: saveGreeting
  };
});
```

测试文件 `tests/core.test.mjs` 用 Node 内置测试运行器，不装依赖；mock 只模拟你要用到的那几个桥方法：

```javascript
// tests/core.test.mjs —— 运行：node --test tests/core.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const Core = require("../ui/core.js");

function createMockHost(initial = {}) {
  const store = new Map(Object.entries(initial));
  return {
    kv: {
      get: async (key) => (store.has(key) ? store.get(key) : null),
      set: async (key, value) => {
        store.set(key, value);
        return null;
      }
    }
  };
}

test("normalizeGreeting 去空白并限制 60 字符", () => {
  assert.equal(Core.normalizeGreeting("  你好  "), "你好");
  assert.equal(Core.normalizeGreeting(42), "");
  assert.equal(Core.normalizeGreeting("a".repeat(80)).length, 60);
});

test("saveGreeting 空值不写 KV", async () => {
  const host = createMockHost();
  const result = await Core.saveGreeting(host, "   ");
  assert.deepEqual(result, { ok: false, reason: "EMPTY" });
  assert.equal(await host.kv.get(Core.KV_KEY), null);
});

test("saveGreeting 后 loadGreeting 能读回", async () => {
  const host = createMockHost();
  const saved = await Core.saveGreeting(host, "  你好，YBBubble  ");
  assert.equal(saved.ok, true);
  assert.equal(await Core.loadGreeting(host), "你好，YBBubble");
});
```

运行：

```powershell
node --test tests/core.test.mjs
```

建议覆盖的纯逻辑（按你的插件取舍）：

- **宿主探测**：`window.ybbubbleHost` 缺失 / 缺必需方法 / 完整 → 三种状态与降级提示；旧宿主缺可选方法时禁用对应功能。
- **错误归一化**：`{code, message, details?, retryAfter?}`、非结构 rejection、`Error` 实例；未知错误兜底；只依赖 `code` / `details.reason` 分支，不依赖 `message`。
- **数据形状校验**：平台/事件返回缺字段、类型错误、空数组、`null`；坏数据不让整页崩溃。
- **KV 逻辑**：读取默认值、保存、非法值拒绝、迁移/版本化 key、`kv.onChange` 回调里的幂等处理。
- **通知被跳过**：`{ skipped: true, reason }` 属正常，不重试、不回滚保存。
- **格式化**：时间、计数、角色/权限文案、截断与空态。
- **危险输入**：超长文本、控制字符、非字符串、`undefined`。

mock 只需要模拟你实际用的方法，且保持返回形状与 [Host Bridge API](../reference/host-bridge.md) 一致。**mock 文件只放在 `tests/`，永远不要放进 `ui/` 或 ZIP**；`ui/` 的代码也不能引用 `tests/` 下的文件。

## 3. 无头浏览器 / 静态预览

### 无宿主静态预览

```powershell
python -m http.server 8765 --directory ui
```

打开 `http://127.0.0.1:8765/index.html`：应当显示「未检测到插件宿主」的友好降级（按钮禁用、无假数据、无未捕获异常）。同时检查：

- 深/浅色：DevTools 的 Rendering → Emulate CSS media feature `prefers-color-scheme` 切换，确认两套 token 都清晰可读；
- 窄宽度：320px / 380px / 560px 下没有横向滚动，长文本会换行，按钮不会溢出；
- 纯静态页面没有任何外部请求（Network 面板只有本地资源）。

### 注入 mock 宿主做数据态预览与断言

普通浏览器里没有 `window.ybbubbleHost`。想在浏览器里看有数据/错误态的界面，需要在**页面脚本执行前**注入一个形状一致的 mock 宿主（官方样例不附带这类测试脚本，以下做法供你自建测试参考）：

- 用 Node 起一个本地静态服务托管 `ui/`；
- 用无头 Chrome/Edge，在导航前注入 mock 宿主脚本（CDP 的 `Page.addScriptToEvaluateOnNewDocument`，或 Playwright/Puppeteer 的 `page.addInitScript(...)` / `browserContext.addInitScript(...)`），按场景（成功、空数据、401/403、限流、scope 未授权、通知被跳过等）返回对应数据；
- 用浏览器自动化脚本驱动界面、断言 DOM、截图；脚本只依赖你选择的工具与 Node 内置模块，浏览器路径可用环境变量指定。

要点：

- mock 的形状必须对齐真实桥（返回值、reject 的 `{code, message, details?}`、`kv.onChange` 的推送语义），否则测试通过不代表真实可用；
- mock 是**测试工具**，不要放进 `ui/`，也不要让页面在真实宿主里引用测试脚本；
- 给关键状态留断言：宿主缺失、首次成功、空数据、加载/刷新失败、401、403、429/限流、scope 未授权、通知跳过；
- 测主题（深/浅）、窄宽（320/380/560）、键盘焦点与错误提示的 `role="status"` / `aria-live`；
- 无头浏览器截图的用途是**看布局与状态**，不能替代真实客户端（桥的真实承载、窗口/浮层、系统能力仍需真机验收）。

!!! note "不要用 mock 绕过真实宿主做「假验收」"
    mock 只用于开发与自动化测试；真实客户端中不存在 mock 脚本，真实数据只能来自 `window.ybbubbleHost`。不要把 mock 数据写死进 `ui/`，也不要在真实客户端里显示「演示数据」而不说明。

## 4. 真实客户端安装验收清单

发布前至少在**当前正式客户端**里完整走一遍。分组的清单如下；勾选不了的项目要么修，要么在发布说明里如实标注。

### A. 安装、覆盖与来源

- [ ] 重新打包最终 ZIP；`tools/check_plugin.py` 通过；ZIP 的 SHA-256 已记录。
- [ ] 安装弹窗默认「本地 ZIP」，顶部可切换「本地 ZIP」/「远端 URL」；本地警告标题为「本地插件为未认证来源」，正文为「无法确认来源与安全性，请仅安装你信任的来源。」；远端模式标题为「安装远端插件」、警告标题为「远端插件为未认证来源」、输入提示为「支持 https:// 地址；本机联调也可用 http://127.0.0.1 或 http://localhost。」。
- [ ] 「插件页 → 已安装 → 安装本地插件」选择 ZIP →「下一步」：预览的名称、版本、发布者、简介正确；权限列表只包含实际声明的 `capabilities` / `platformScopes` / `origins`，没有多余项。
- [ ] 确认步骤标题为「确认安装未认证插件」；确认步骤**不再显示未认证警告或任何警告/alert 框**（未认证风险由选择步骤的警告与勾选框承担）；勾选框为「我已知晓：该插件为未认证来源，安装或覆盖现有版本的风险由我自行承担。」；按钮为「取消」/「返回重新选择」/「我已知晓风险，继续安装」；未勾选时「我已知晓风险，继续安装」不可用；勾选后才能安装。
- [ ] 确认步骤的「简介」只显示一行，超出用省略号；悬停可看到完整简介（`title`）；窄窗口（如 902×561）下确认步骤不纵向溢出，标题与底部按钮完整可见。
- [ ] 安装成功后对话框关闭、列表出现该插件、来源徽标为「未认证」、默认启用；本地未签名包确认页清晰列出声明的 `capabilities` / `platformScopes` 与风险说明，并要求勾选风险确认（未勾选不可继续）。
- [ ] 若声明了 `minClientVersion`：用一个高于当前客户端版本的值预览/安装 → 客户端做 SemVer 比较并**拒绝安装**，提示所需版本与当前版本；改回兼容版本后正常安装。
- [ ] 首次安装（无已安装同 `id`）时，选择步骤与确认步骤均不显示通用覆盖提示；覆盖安装同一 `id` 的更新包时，确认步骤才显示「已安装 vX；继续将覆盖为 vY，并保留现有数据。」；确认后覆盖成功，`kv`/数据保留、启用状态保留；重新打开界面加载的是新版本（`getContext().version` 或页面显示一致）。
- [ ] 停用：界面关闭、热键/通知等释放；重新启用并重新打开后功能恢复。
- [ ] 卸载（不勾选清除）：界面关闭、插件从列表移除；重新安装同 `id` 后数据恢复。
- [ ] 卸载（勾选「同时清除插件数据」）：重装后回到默认值，旧 KV 不再出现。

### A2. 远端 URL 与本地链接触发（如涉及）

- [ ] 在安装弹窗切到「远端 URL」：标题变为「安装远端插件」，警告标题为「远端插件为未认证来源」，输入提示正确；填写 HTTPS 地址（本机联调可用 `http://127.0.0.1` / `http://localhost` / `http://[::1]`）→「下一步」后先下载到内存校验/预览（不写盘）；仍需勾选未认证风险确认后才能安装。
- [ ] 非法地址（非 https/回环 http、带账号密码、`#` 片段、控制字符或空白）、超过 5 次重定向、60 秒超时、超过 64 MiB 下载上限：均显示「无法下载插件」类普通提示，不回显底层错误或完整地址。
- [ ] 远端下载的包与本地 ZIP 同等对待：未签名、来源徽标「未认证」、不进入官方市场；已安装同 `id` 时覆盖当前版本并保留数据；「预览 → 确认」期间远端包被替换（SHA-256 不一致）时要求重新确认，不会安装与预览不符的内容。
- [ ] 本地链接（客户端运行即监听 60731，无需先启用插件功能；插件功能未启用时返回 503 提示页、不唤起窗口；启用时）：打开 `http://127.0.0.1:60731/plugins/install?url=<URL 编码后的地址>` 后主窗口被唤起并切到「插件 → 已安装」，弹出「收到插件安装请求」确认框（标题与说明正确、显示完整 URL、按钮「取消」/「继续安装」、默认焦点在「取消」）；点「取消」不下载不安装；点「继续安装」才进入远端预览并继续走未认证风险确认。
- [ ] 本地链接边界：`url` 缺失/重复/为空/非法返回 400；非 `GET` 返回 405；插件功能未启用返回 503 且不唤起窗口；客户端未运行时连接失败；浏览器打开成功请求时看到提示页「插件安装请求已发送」与「已唤起歪比爸宝。请在客户端弹窗中确认是否安装该插件；在你确认前不会下载或安装任何内容。」。

### B. 驻留区与界面

- [ ] **rail 图标**：已启用且声明了 `sidebar` 时出现；声明了合法 `icon` 时显示自定义图标，否则是通用图标/首字符回退；启用/禁用后图标相应出现/消失。
- [ ] **sidebar**：点击 rail 图标打开；`getContext()` 返回 `surface: "sidebar"`、`instanceId: "default"`、正确的 `pluginId`/`version` 与 `surfaceId`（等于当前 sidebar 声明 `id`）；多 sidebar 声明时各 `id` 唯一且按 `surfaceId` 渲染对应面板；页面高度撑满、内容超出时内部可滚动；320px 级窄宽度到宽窗口都能用、无横向溢出；切到聊天/设置或折叠右栏再回来**页面不重新加载、内存状态保留**（只隐藏不销毁）；显式「关闭标签页」后重新打开则重新加载并从 KV 恢复。
- [ ] **侧栏沙箱与存储隔离**：确认 iframe 为 `sandbox="allow-scripts"`（无 `allow-same-origin`）；在侧栏尝试读取 `localStorage`/`sessionStorage` 应抛 `SecurityError`（业务代码不应调用）；持久化用 `host.kv`（跨账号命名空间隔离）；另一个插件 iframe 的 DOM 无法从当前侧栏访问。
- [ ] **window**（若声明）：从 rail 图标右键菜单「弹出独立窗口」、插件页面调用 `host.surface.open({type:"window", id:"..."})` 或详情「窗口与浮层」控制区打开；默认尺寸约 560×720，可缩放但不小于 320×240；标题正确；`getContext().surface === "window"`、`surfaceId` 与 `instanceId` 合理；关闭窗口只是隐藏，再打开恢复同一实例（页面状态仍在）；详情控制区「销毁」会真销毁 WebView（重启不自动恢复）；`multiOpen: false` 重复打开复用已有实例；多开时共享 KV、`kv.onChange` 能同步（写入方自身不收到回推）。
- [ ] **overlay 与「窗口与浮层」控制区**（若声明）：由插件页面 `host.surface.open({type:"overlay", id:"..."})`（参数键为 `type` 非 `kind`）或详情「窗口与浮层」控制区打开；位于最上层、不占任务栏/Alt-Tab、不抢键盘焦点；默认约 320×180，最小 120×64；按 `interaction.default` 验证：`click-through` 下鼠标点击穿过浮层，`interactive` 下按钮可点且点击后才获得焦点；声明 `userSwitchable: true` 时在详情「窗口与浮层」可切换「鼠标穿透 ↔ 可交互」（`false` 时锁定）；控制区置顶开关、重置位置、隐藏、销毁均生效；插件 `surface.close` 只隐藏不销毁；`multiOpen: true` 下 `focus`/`close` 传准 `instanceId` 不触发 `SURFACE_SELECTOR_AMBIGUOUS`。
- [ ] **重启与登出生命周期**：重启客户端后在未登录前不提前弹出 window/overlay，完成登录认证后恢复此前可见实例；登出、切换账号或被强制下线时立即关闭 window/overlay、清理热键/音频与侧栏桥，旧页面桥调用收到 `SESSION_CHANGED`，重新登录后不错串旧账号窗口或 token。
- [ ] **更新入口**：「已安装」工具栏的「检查更新」按钮手动点击有 loading 与结果提示并触发检查；登录后自动检查与更新事件（`plugins://updates`）能刷新已安装页报告与更新徽标（限流生效不循环请求）。
- [ ] **插件页**：确认它只是宿主的「已安装 / 插件市场 / 全局设置」页面，不是你的 surface；你的插件不需要也无法往插件页注入界面。
- [ ] **键盘与可访问性**：只按 Tab 能到达所有可操作控件，焦点环可见；没有键盘陷阱；状态与错误通过 `role="status"` / `aria-live` 播报；图标按钮有 `aria-label`；中文文案准确、无内部术语。

### C. 权限、数据与系统能力

- [ ] **能力逐项验证**（只验证声明了的；没有声明的能力调用应得到 `CAPABILITY_NOT_DECLARED`，不要为了测试去声明用不到的能力）：
    - `notify.send`：发送测试通知；在客户端关闭通知总开关/开启勿扰/关闭单插件通知后发送 → 返回 `{skipped:true, reason}` 属正常，界面提示「已跳过/未发送」，不报错；
    - `hotkey.global`：按默认键触发；在「全局设置 → 插件热键」中改绑、禁用、恢复默认后行为正确；与其它插件/系统热键冲突时有降级路径（按钮仍可用或提示冲突）；把默认键改为与语音 PTT 键相同的组合 → 拒绝并返回 `HOTKEY_CONFLICT`（`details.reason: "PTT_CONFLICT"`）；关闭最后一个 surface（关侧栏标签且无 window/overlay 存活）后热键释放不再触发，切聊天隐藏侧栏时仍有效；
    - `external.open`：点击后由系统默认浏览器打开 https 链接；非 https 被拒绝；
    - `file.pickRead`：用户主动选择文件后能读取；取消选择时有正常提示；不要试图读取未选择文件；
    - `audio.play`：内置音频能播放/停止；无音频设备或失败时有降级提示；不自动循环扰民。
- [ ] **platformScopes**：每类只读数据都有真实数据状态与空态；401/登录失效时显示「需要登录」并停止自动重试；403（当前用户权限不足）原样/友好展示；429 或宿主 `RATE_LIMITED` 有倒计时/退避，不立即循环重试；`SCOPE_NOT_GRANTED` 时对应区块提示未授权，其它功能不受影响；页面不显示、不保存 token。
- [ ] **KV**：保存后关掉界面/重启客户端仍回显；侧栏与窗口同时打开时，一侧保存、另一侧收到 `kv.onChange` 并更新；正在编辑的草稿不被覆盖；卸载默认保留、勾选清除后消失。
- [ ] **events**（若声明）：订阅后，语音连接/频道/成员变化或客户端生命周期变化能实时驱动界面；关闭/停用后不再收到；重新打开后重新订阅；`events.getContext()` 的快照可作为首屏。
- [ ] **surface.\***：`surface.open` 只能打开已声明驻留区；未声明时收到 `SURFACE_NOT_DECLARED` 并在界面提示；达到实例上限时有提示（单插件 16、全应用 48）；`surface.close`/`focus` 对 sidebar 只是请求宿主 UI，不要假设关闭后脚本还运行。

### D. 错误、边界与清理

- [ ] 未检测到宿主（浏览器静态预览）：显示降级提示、禁用宿主功能、不伪造数据、不抛未捕获异常。
- [ ] 平台/事件返回畸形数据：保留上次正确状态或显示可读错误，不白屏、不把 `undefined` 渲染成「undefined」。
- [ ] 断网/超时/后端 5xx：有可重试提示，不自动狂刷。
- [ ] 长文本、空列表、超多成员、超长角色名不会破坏布局；滚动区域可用键盘/滚轮/触控板滚动。
- [ ] 深色、浅色、系统切换；最小宽度与放大窗口；高 DPI 下文字不模糊/不裁切（尽力而为）。
- [ ] 如客户端提供调试工具，Console 无报错；Network 没有未声明的外部请求；没有 CSP violation。
- [ ] 退出/重新登录、切换账号：KV 跟随当前用户命名空间；旧用户数据不串到新用户；未登录时（guest）或 `TOKEN_EXPIRED` 有正确降级。
- [ ] 停用/卸载后：窗口/浮层关闭、热键释放、通知不再发送、KV 订阅停止；卸载默认保留数据；勾选清除后 `data/` 与 `kv/` 被清空。

## 5. 发布前检查清单

### 包与版本

- [ ] ZIP 只含根 `manifest.json` 与 `ui/**`（+ 可选预留 `logic/**`）；没有 README、tools、tests、dist、`signature.json`、`.DS_Store`、`Thumbs.db`、`__MACOSX`。
- [ ] `tools/check_plugin.py` 通过；ZIP 大小、条目数、单文件/总解压大小都在限制内；icon ≤ 256 KiB 且显示正常。
- [ ] `version` 已递增且为合法 SemVer；`id` 未变；`apiVersion` 为 `"1.0"`；`entry` 与包内文件一致。
- [ ] `name`、`description`、`author`、`license` 准确；没有写「官方」「已认证」等误导性表述（除非由平台市场展示）。
- [ ] 记录这次发布 ZIP 的 SHA-256；**提交/分发后不再重新打包或改动该 ZIP**（官方市场以上架的最终包为准；需要改动请递增版本并重新提交）。

### 权限与安全

- [ ] 删除了所有未使用的 `capabilities`、`platformScopes`、`origins`、`events`、`hotkeys`；每项都能说清为什么需要。
- [ ] 没有内联脚本/事件处理器、`eval`、`new Function`、`document.write`、`window.open`、远程脚本/样式/字体/图片。
- [ ] 数据渲染用 `textContent`/DOM API；没有把不可信数据拼进 `innerHTML`、URL 或选择器。
- [ ] 所有资源是 `./` 相对路径且都在 `ui/` 下；没有 `localhost`、外网 CDN、开发机地址或硬编码环境。
- [ ] 没有 token、Cookie、API key、密码、个人数据、真实用户角色名/ID 写进代码、manifest、KV、localStorage 或日志。
- [ ] 完全不使用 `localStorage`/`sessionStorage`/IndexedDB（侧栏 opaque origin 下不可用）；持久数据走 `host.kv`/`host.fs`，并记住 KV 是明文存储。
- [ ] 外部链接通过 `host.openExternal`；`origins` 最小化，且页面 CSP `meta`（如有）与之同步。
- [ ] 错误信息不泄露内部路径、堆栈或敏感数据；面向用户的是中文、可操作的提示。

### 体验与无障碍

- [ ] 浅色/深色都验证；对比度足够；不依赖颜色单独传达状态（配文字/图标）。
- [ ] 320px 起（以及侧栏实际宽度）到放大窗口布局都正常，没有横向滚动；浮层在 320×180 与 120×64 下核心信息可见。
- [ ] 键盘可达、焦点可见、`aria-label` 与 `role="status"`/`aria-live` 到位；中文文案统一、无内部缩写；空态/加载态/错误态齐全。
- [ ] 动效克制；`prefers-reduced-motion` 下不强迫动画；不自动播放声音；通知频率合理、可由用户关闭。
- [ ] 隐私说明（页面内或 README）：读取哪些数据、保存哪些偏好及位置、卸载时数据如何处理。

### 真实客户端验收

- [ ] 完成上面的「真实客户端安装验收清单」全部适用项。
- [ ] 至少在一台干净环境（或新用户/新账号）安装一次，确认没有依赖开发机残留（KV、缓存、本地文件、环境变量）。
- [ ] 若希望上架官方市场：按 [发布与上下架](publishing.md) 的流程联系官方团队提交最终 ZIP；在官方团队确认已上架前，不要公开宣称「已上架/已认证」。

## 附录 A：`tools/check_plugin.py`（可直接复制的自检脚本）

把下面代码保存为项目的 `tools/check_plugin.py`（Python 3.9+，仅标准库；在 Python 3.13 上验证）。用法：

```powershell
python tools/check_plugin.py dist/my-first-plugin.zip
```

它覆盖：ZIP 大小/条目数/解压大小/压缩比/压缩方法、顶层允许布局、可执行扩展名、符号链接/加密/重复条目、路径规范与 Windows 保留名、严格 JSON、常见 manifest 字段与枚举、`entry`/`icon` 存在性与大小，并输出 ZIP 的 SHA-256。它**不是**官方校验器：不检查 HTML/JS 是否遵守 CSP，不替代客户端安装校验；失败时的 `PACKAGE_*` / `MANIFEST_*` 只是本脚本的分类标签，用于对照公开规则定位问题。

```python
#!/usr/bin/env python3
"""YBBubble 插件 zip 自检脚本（仅 Python 标准库，无第三方依赖）。

用法:
    python tools/check_plugin.py dist/my-first-plugin.zip

覆盖：ZIP 大小/条目数/解压大小/压缩比/压缩方法、顶层允许布局、可执行扩展名、
符号链接/加密、路径规范与 Windows 保留名、重复条目（精确与仅大小写不同）、
manifest 严格 JSON 与常见语义、entry/icon 存在性与大小。

说明：这是作者自检辅助，不是官方校验器；报错分类（PACKAGE_* / MANIFEST_*）
仅用于对照公开规则定位问题，最终以客户端「安装本地插件」的实际校验为准。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

MAX_ZIP = 32 * 1024 * 1024
MAX_ENTRIES = 2000
MAX_ENTRY = 64 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_RATIO = 100
MAX_MANIFEST = 1024 * 1024
MAX_ICON = 256 * 1024
MAX_NAME_BYTES = 512
MAX_SAFE_INT = 2**53 - 1

FORBIDDEN_EXT = {
    "exe", "dll", "so", "dylib", "com", "msi", "msix", "appx", "bat", "cmd",
    "ps1", "ps1xml", "vbs", "vbe", "wsf", "wsh", "scr", "jar", "sys", "drv",
    "sh", "bash", "zsh", "py", "node",
}
RESERVED_STEMS = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {
    f"LPT{i}" for i in range(1, 10)
}
CAPABILITIES = {"notify.send", "hotkey.global", "external.open", "file.pickRead", "audio.play"}
SCOPES = {"platform.me.read", "platform.characters.read", "platform.esi.read"}
EVENTS = {
    "voice.connection.changed",
    "voice.channel.changed",
    "voice.members.changed",
    "client.lifecycle",
}
ICON_EXT = {"svg": "image/svg+xml", "png": "image/png", "webp": "image/webp", "ico": "image/x-icon"}

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
SEMVER_RE = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-((?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
HOST_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
DRIVE_RE = re.compile(r"^[A-Za-z]:")
FORBIDDEN_HOSTS = ("localhost", "localdomain")
FORBIDDEN_SUFFIXES = (".localhost", ".local", ".localdomain", ".internal", ".home.arpa")
ALLOWED_CONTROL = set("\b\f\n\r\t")


class CheckError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def fail(code: str, message: str) -> None:
    raise CheckError(code, message)


def ascii_lower(text: str) -> str:
    return text.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"))


def is_reserved_segment(segment: str) -> bool:
    stem = segment.split(".", 1)[0].rstrip(" .").upper()
    return stem in RESERVED_STEMS


# ── ZIP 条目名与布局 ────────────────────────────────────────────────────────
def check_name(name: str) -> None:
    bad = "PACKAGE_INVALID_ENTRY_NAME"
    if not name:
        fail(bad, "条目名为空")
    for ch in name:
        if ord(ch) < 0x20 or ord(ch) == 0x7F or 0xD800 <= ord(ch) <= 0xDFFF:
            fail(bad, f"条目名含控制字符：{name!r}")
    if len(name.encode("utf-8")) > MAX_NAME_BYTES:
        fail(bad, f"条目名超过 {MAX_NAME_BYTES} 字节：{name!r}")
    if name.startswith("/") or name.startswith("\\") or DRIVE_RE.match(name):
        fail("PACKAGE_ABSOLUTE_PATH", f"条目名为绝对路径：{name!r}")
    if ".." in re.split(r"[/\\]", name):
        fail("PACKAGE_PATH_TRAVERSAL", f"条目名含 '..'：{name!r}")
    if "\\" in name:
        fail(bad, f"条目名必须用正斜杠 '/'：{name!r}")
    if ":" in name:
        fail(bad, f"条目名不得含 ':'：{name!r}")
    trimmed = name[:-1] if name.endswith("/") else name
    if not trimmed:
        fail(bad, "出现根目录条目 '/'")
    for segment in trimmed.split("/"):
        if not segment or segment == "." or not segment.strip():
            fail(bad, f"条目名不是规范化的相对 POSIX 路径：{name!r}")
        if segment.endswith(".") or segment.endswith(" "):
            fail(bad, f"路径段不得以 '.' 或空格结尾：{name!r}")
        if is_reserved_segment(segment):
            fail(bad, f"路径段是 Windows 保留设备名：{name!r}")


def check_layout(name: str) -> None:
    trimmed = name[:-1] if name.endswith("/") else name
    first = trimmed.split("/", 1)[0]
    first_lower = ascii_lower(first)
    if first_lower == "native":
        fail("PACKAGE_FORBIDDEN_NATIVE", f"禁止 native/：{name!r}")
    if first_lower == "server":
        fail("PACKAGE_FORBIDDEN_SERVER", f"禁止 server/：{name!r}")
    if name == "manifest.json":
        return
    if name.startswith("ui/") or name.startswith("logic/"):
        if not name.endswith("/"):
            file_name = name.rsplit("/", 1)[-1]
            if "." in file_name and ascii_lower(file_name.rsplit(".", 1)[1]) in FORBIDDEN_EXT:
                fail("PACKAGE_FORBIDDEN_EXECUTABLE", f"禁止的可执行扩展名：{name!r}")
        return
    fail("PACKAGE_UNEXPECTED_TOP_LEVEL", f"顶层条目不在允许布局（manifest.json / ui/ / logic/）内：{name!r}")


# ── 严格 JSON 与 manifest 语义 ───────────────────────────────────────────────
def check_json_value(value: object) -> None:
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, int):
        if not (-MAX_SAFE_INT <= value <= MAX_SAFE_INT):
            fail("MANIFEST_INTEGER_OUT_OF_RANGE", f"整数超出 ±(2^53−1)：{value}")
        return
    if isinstance(value, float):
        fail("MANIFEST_FLOAT_NOT_ALLOWED", f"manifest 不允许浮点数：{value}")
    if isinstance(value, str):
        for ch in value:
            cp = ord(ch)
            if cp < 0x20 and ch not in ALLOWED_CONTROL:
                fail("MANIFEST_CONTROL_CHAR_NOT_ALLOWED", f"字符串含禁止的控制字符 U+{cp:04X}")
            if 0xD800 <= cp <= 0xDFFF:
                fail("MANIFEST_INVALID_UNICODE", "字符串含孤立代理项")
        return
    if isinstance(value, list):
        for item in value:
            check_json_value(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                fail("MANIFEST_INVALID_JSON", "对象键必须为字符串")
            check_json_value(key)
            check_json_value(item)
        return
    fail("MANIFEST_INVALID_JSON", f"不支持的 JSON 值类型：{type(value).__name__}")


def parse_strict_manifest(raw: bytes) -> dict:
    if len(raw) > MAX_MANIFEST:
        fail("MANIFEST_TOO_LARGE", f"manifest.json 超过 1 MiB（{len(raw)} 字节）")
    if raw.startswith(b"\xef\xbb\xbf"):
        fail("MANIFEST_BOM_NOT_ALLOWED", "manifest.json 带 UTF-8 BOM，请另存为 UTF-8（无 BOM）")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail("MANIFEST_INVALID_UTF8", f"manifest.json 不是合法 UTF-8：{exc}")

    def pairs_hook(pairs: list[tuple[str, object]]) -> dict:
        result: dict = {}
        for key, value in pairs:
            if key in result:
                fail("MANIFEST_DUPLICATE_KEY", f"manifest 对象含重复键：{key!r}")
            result[key] = value
        return result

    def float_hook(literal: str) -> object:
        fail("MANIFEST_FLOAT_NOT_ALLOWED", f"manifest 不允许浮点数：{literal}（版本号请写成字符串）")

    def constant_hook(literal: str) -> object:
        fail("MANIFEST_INVALID_JSON", f"manifest 不允许非标准 JSON 常量：{literal}")

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=pairs_hook,
            parse_float=float_hook,
            parse_constant=constant_hook,
        )
    except CheckError:
        raise
    except json.JSONDecodeError as exc:
        fail("MANIFEST_INVALID_JSON", f"manifest.json 不是合法 JSON（不支持注释/尾随逗号）：{exc}")
    if not isinstance(parsed, dict):
        fail("MANIFEST_NOT_OBJECT", "manifest.json 顶层必须是 JSON 对象")
    check_json_value(parsed)
    return parsed


def check_safe_id(value: object, max_len: int) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value.encode("utf-8")) <= max_len
        and ID_RE.fullmatch(value) is not None
        and ".." not in value
        and not value.endswith(".")
    )


def check_string(value: object, field: str) -> None:
    if not isinstance(value, str):
        fail("MANIFEST_FIELD_TYPE_INVALID", f"{field} 必须为 string")


def check_enum_list(manifest: dict, field: str, allowed: set[str], label: str) -> None:
    if field not in manifest:
        return
    value = manifest[field]
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        fail("MANIFEST_FIELD_TYPE_INVALID", f"{field} 必须为 string 数组")
    seen: set[str] = set()
    for item in value:
        if item not in allowed:
            fail(f"MANIFEST_{label}_UNKNOWN", f"{field} 含未知取值：{item!r}")
        if item in seen:
            fail(f"MANIFEST_{label}_DUPLICATE", f"{field} 含重复取值：{item!r}")
        seen.add(item)


def check_entry(entry: object) -> str:
    if not isinstance(entry, str):
        fail("MANIFEST_FIELD_MISSING", "缺少必填字段 entry（string），例如 \"ui/index.html\"")
    bad = "MANIFEST_ENTRY_INVALID"
    if not entry.strip():
        fail(bad, "entry 不能为空或仅空白")
    for ch in entry:
        if ord(ch) < 0x20 or ord(ch) == 0x7F:
            fail(bad, "entry 不得含控制字符")
    if entry.startswith("/") or entry.endswith("/"):
        fail(bad, "entry 必须为相对文件路径（不得以 '/' 开头或结尾）")
    if "\\" in entry or ":" in entry:
        fail(bad, "entry 必须是 POSIX 相对路径（不得含反斜杠或冒号）")
    if "?" in entry or "#" in entry:
        fail(bad, "entry 不得包含 ? 或 #")
    segments = entry.split("/")
    if any(not seg or seg in {".", ".."} or not seg.strip() for seg in segments):
        fail(bad, "entry 必须是规范化相对 POSIX 路径（禁止空段、.、..）")
    if segments[0] != "ui" or len(segments) < 2:
        fail("MANIFEST_ENTRY_OUTSIDE_UI", "entry 必须位于 ui/ 目录下，例如 ui/index.html")
    return entry


def check_icon(icon: object) -> str | None:
    if not isinstance(icon, str):
        fail("MANIFEST_ICON_INVALID", "icon 若存在必须为 string 或 null")
    bad = "MANIFEST_ICON_INVALID"
    if not icon.strip():
        fail(bad, "icon 不能为空或仅空白")
    if len(icon.encode("utf-8")) > 256:
        fail(bad, "icon 路径超过 256 字节")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in icon):
        fail(bad, "icon 路径不得含控制字符")
    if icon.startswith("/") or icon.endswith("/"):
        fail(bad, "icon 必须是相对文件路径")
    if "\\" in icon or ":" in icon or "?" in icon or "#" in icon:
        fail(bad, "icon 必须是规范化相对 POSIX 路径（禁止反斜杠、冒号、?、#）")
    segments = icon.split("/")
    for segment in segments:
        if not segment or segment in {".", ".."} or not segment.strip():
            fail(bad, "icon 路径禁止空段、.、..、纯空白段")
        if segment.endswith(".") or segment.endswith(" "):
            fail(bad, "icon 路径段不得以 '.' 或空格结尾")
        if is_reserved_segment(segment):
            fail(bad, "icon 路径段不得为 Windows 保留设备名")
    if segments[0] != "ui" or len(segments) < 2:
        fail(bad, "icon 必须位于 ui/ 目录下，例如 ui/icon.svg")
    file_name = segments[-1]
    if "." not in file_name:
        fail("MANIFEST_ICON_UNSUPPORTED_TYPE", "icon 缺少扩展名（仅支持 .svg/.png/.webp/.ico）")
    stem, ext = file_name.rsplit(".", 1)
    if not stem:
        fail("MANIFEST_ICON_UNSUPPORTED_TYPE", "icon 缺少文件名")
    if ascii_lower(ext) not in ICON_EXT:
        fail("MANIFEST_ICON_UNSUPPORTED_TYPE", "icon 扩展名仅支持 .svg/.png/.webp/.ico")
    return icon


def check_origin(origin: object) -> None:
    if not isinstance(origin, str):
        fail("MANIFEST_FIELD_TYPE_INVALID", "origins 必须为 string 数组")
    if len(origin) > 200:
        fail("MANIFEST_ORIGIN_TOO_LONG", f"单条 origin 不得超过 200 字符：{origin!r}")
    if not origin or any(ch.isspace() or unicodedata.category(ch) == "Cc" for ch in origin):
        fail("MANIFEST_ORIGIN_INVALID", f"origin 含空白或控制字符：{origin!r}")
    if not origin.startswith("https://"):
        fail("MANIFEST_ORIGIN_INVALID", f"origin 必须以 https:// 开头：{origin!r}")
    host = origin[len("https://") :]
    bad = "MANIFEST_ORIGIN_INVALID"
    if not host:
        fail(bad, f"origin 缺少 host：{origin!r}")
    if "[" in host or "]" in host:
        fail("MANIFEST_ORIGIN_FORBIDDEN_HOST", f"origin 不允许 IPv6/方括号：{origin!r}")
    if ":" in host:
        fail(bad, "origin 不得包含端口（精确 origin 只写 scheme + host）")
    if any(ch in host for ch in "/?#@*\\%"):
        fail(bad, "origin 不得包含路径/查询/fragment/userinfo/通配符/转义")
    if any(ch.isupper() for ch in host):
        fail(bad, "origin 主机名必须为小写")
    if not host.isascii():
        fail(bad, "origin 主机名必须为 ASCII（请使用 punycode）")
    if host in FORBIDDEN_HOSTS or any(host.endswith(s) for s in FORBIDDEN_SUFFIXES):
        fail("MANIFEST_ORIGIN_FORBIDDEN_HOST", f"不允许本地/内部主机：{origin!r}")
    if all(ch in "0123456789." for ch in host):
        fail("MANIFEST_ORIGIN_FORBIDDEN_HOST", f"origin 不允许 IP 字面量：{origin!r}")
    labels = host.split(".")
    if len(labels) < 2:
        fail(bad, f"origin 主机名不完整：{origin!r}")
    for label in labels:
        if not label or len(label) > 63 or HOST_LABEL_RE.fullmatch(label) is None:
            fail(bad, f"origin 主机名标签非法：{origin!r}")
    if len(host) > 253:
        fail(bad, "origin 主机名超过 253 字符")
    if all(ch in "0123456789" for ch in labels[-1]):
        fail("MANIFEST_ORIGIN_FORBIDDEN_HOST", f"origin 顶级域不能为纯数字：{origin!r}")


def check_manifest(m: dict, file_names: set[str], file_sizes: dict[str, tuple[int, int]]) -> None:
    for field in ("id", "name", "version", "apiVersion", "entry"):
        if field not in m:
            fail("MANIFEST_FIELD_MISSING", f"缺少必填字段 {field}")
        if not isinstance(m[field], str):
            fail("MANIFEST_FIELD_TYPE_INVALID", f"{field} 必须为 string")

    if not check_safe_id(m["id"], 128) or is_reserved_segment(m["id"]):
        fail("MANIFEST_ID_INVALID", "id 须为 1–128 位 ASCII 安全标识符 [A-Za-z0-9._-]，首字符为字母/数字，不含 '..'、不以 '.' 结尾")
    if not m["name"].strip() or len(m["name"].strip()) > 128:
        fail("MANIFEST_FIELD_INVALID", "name 不能为空/仅空白，且不得超过 128 字符（按 trim 后计）")
    if len(m["version"]) > 64 or SEMVER_RE.fullmatch(m["version"]) is None:
        fail("MANIFEST_VERSION_INVALID", "version 须为合法 SemVer 2.0.0 且 ≤64 字符，例如 1.0.0")
    if m["apiVersion"] != "1.0":
        fail("MANIFEST_API_VERSION_UNSUPPORTED", 'apiVersion 仅支持 "1.0"')
    if "schemaVersion" in m and m["schemaVersion"] != "1.0":
        fail("MANIFEST_SCHEMA_VERSION_UNSUPPORTED", 'schemaVersion 若提供必须为 "1.0"')
    if "minClientVersion" in m:
        v = m["minClientVersion"]
        if not isinstance(v, str) or len(v) > 128 or SEMVER_RE.fullmatch(v) is None:
            fail("MANIFEST_SEMVER_INVALID", "minClientVersion 须为合法 SemVer 2.0.0（≤128 字符）")
    for field in ("description", "author", "license"):
        if field in m:
            check_string(m[field], field)
    if "publisher" in m:
        pub = m["publisher"]
        if not isinstance(pub, dict) or not isinstance(pub.get("id"), str) or not pub["id"].strip():
            fail("MANIFEST_PUBLISHER_ID_INVALID", 'publisher 必须为对象 {"id": "非空字符串"}（不支持字符串简写）')

    entry = check_entry(m["entry"])
    if "ui" in m:
        ui = m["ui"]
        if not isinstance(ui, dict):
            fail("MANIFEST_FIELD_TYPE_INVALID", "ui 若存在必须为对象")
        if "dir" in ui and ui["dir"] not in {"ui", "ui/"}:
            fail("MANIFEST_UI_DIR_INVALID", 'ui.dir 仅支持 "ui" 或 "ui/"')

    icon = None
    if "icon" in m and m["icon"] is not None:
        icon = check_icon(m["icon"])

    check_enum_list(m, "capabilities", CAPABILITIES, "CAPABILITY")
    check_enum_list(m, "platformScopes", SCOPES, "PLATFORM_SCOPE")
    check_enum_list(m, "events", EVENTS, "EVENT_TOPIC")

    if "origins" in m:
        origins = m["origins"]
        if not isinstance(origins, list) or any(not isinstance(x, str) for x in origins):
            fail("MANIFEST_FIELD_TYPE_INVALID", "origins 必须为 string 数组")
        if len(origins) > 8:
            fail("MANIFEST_ORIGINS_TOO_MANY", "origins 最多 8 条")
        seen: set[str] = set()
        for origin in origins:
            check_origin(origin)
            if origin in seen:
                fail("MANIFEST_ORIGIN_DUPLICATE", f"origins 含重复项：{origin!r}")
            seen.add(origin)

    if "hotkeys" in m:
        hotkeys = m["hotkeys"]
        if not isinstance(hotkeys, list):
            fail("MANIFEST_FIELD_TYPE_INVALID", "hotkeys 必须为对象数组")
        seen_ids: set[str] = set()
        for i, hk in enumerate(hotkeys):
            if not isinstance(hk, dict):
                fail("MANIFEST_FIELD_TYPE_INVALID", f"hotkeys[{i}] 必须为对象")
            if "id" not in hk:
                fail("MANIFEST_FIELD_MISSING", f"hotkeys[{i}] 缺少必填字段 id")
            hid = hk["id"]
            if not check_safe_id(hid, 64):
                fail("MANIFEST_HOTKEY_ID_INVALID", f"hotkeys[{i}].id 须为 1–64 位安全标识符 [A-Za-z0-9._-]")
            if hid in seen_ids:
                fail("MANIFEST_HOTKEY_DUPLICATE_ID", f"hotkeys[{i}].id 重复：{hid!r}")
            seen_ids.add(hid)
            for key in ("default", "purpose"):
                if key in hk:
                    check_string(hk[key], f"hotkeys[{i}].{key}")
            if "default" in hk:
                d = hk["default"]
                if not d.strip() or len(d) > 64 or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in d):
                    fail("MANIFEST_HOTKEY_DEFAULT_INVALID", f"hotkeys[{i}].default 须非空、≤64 字符、无控制字符")

    if "surfaces" in m:
        surfaces = m["surfaces"]
        if not isinstance(surfaces, dict):
            fail("MANIFEST_FIELD_TYPE_INVALID", "surfaces 必须为对象")
        for kind in ("sidebar", "window", "overlay"):
            if kind not in surfaces:
                continue
            items = surfaces[kind]
            if not isinstance(items, list):
                fail("MANIFEST_FIELD_TYPE_INVALID", f"surfaces.{kind} 必须为对象数组")
            seen_ids = set()
            for i, surface in enumerate(items):
                path = f"surfaces.{kind}[{i}]"
                if not isinstance(surface, dict):
                    fail("MANIFEST_FIELD_TYPE_INVALID", f"{path} 必须为对象")
                if "id" not in surface:
                    fail("MANIFEST_FIELD_MISSING", f"{path} 缺少必填字段 id")
                sid = surface["id"]
                if not check_safe_id(sid, 64):
                    fail("MANIFEST_SURFACE_ID_INVALID", f"{path}.id 须为 1–64 位安全标识符 [A-Za-z0-9._-]")
                if sid in seen_ids:
                    fail("MANIFEST_SURFACE_DUPLICATE_ID", f"surfaces.{kind} 内 id 重复：{sid!r}")
                seen_ids.add(sid)
                if "title" in surface:
                    check_string(surface["title"], f"{path}.title")
                if kind != "sidebar" and "multiOpen" in surface and not isinstance(surface["multiOpen"], bool):
                    fail("MANIFEST_FIELD_TYPE_INVALID", f"{path}.multiOpen 必须为 boolean")
                if kind == "overlay":
                    if "alwaysOnTop" in surface and not isinstance(surface["alwaysOnTop"], bool):
                        fail("MANIFEST_FIELD_TYPE_INVALID", f"{path}.alwaysOnTop 必须为 boolean")
                    if "defaultMonitor" in surface and not isinstance(surface["defaultMonitor"], str):
                        fail("MANIFEST_FIELD_TYPE_INVALID", f"{path}.defaultMonitor 必须为 string")
                    if "interaction" in surface:
                        it = surface["interaction"]
                        if not isinstance(it, dict):
                            fail("MANIFEST_FIELD_TYPE_INVALID", f"{path}.interaction 必须为对象")
                        if "default" in it and it["default"] not in {"click-through", "interactive"}:
                            fail("MANIFEST_INTERACTION_MODE_INVALID", f"{path}.interaction.default 仅允许 click-through / interactive")
                        if "userSwitchable" in it and not isinstance(it["userSwitchable"], bool):
                            fail("MANIFEST_FIELD_TYPE_INVALID", f"{path}.interaction.userSwitchable 必须为 boolean")

    if "logic" in m:
        logic = m["logic"]
        if logic is not None:
            if not isinstance(logic, dict):
                fail("MANIFEST_FIELD_TYPE_INVALID", "logic 必须为 null 或预留对象")
            for key in ("wasm", "sdk", "sha256"):
                if key in logic and not isinstance(logic[key], str):
                    fail("MANIFEST_FIELD_TYPE_INVALID", f"logic.{key} 若存在必须为 string")
    if "settings" in m and not isinstance(m["settings"], dict):
        fail("MANIFEST_FIELD_TYPE_INVALID", "settings 若存在必须为 JSON 对象")
    if "notifications" in m:
        n = m["notifications"]
        if not isinstance(n, dict):
            fail("MANIFEST_FIELD_TYPE_INVALID", "notifications 必须为对象")
        if "enabled" in n and not isinstance(n["enabled"], bool):
            fail("MANIFEST_FIELD_TYPE_INVALID", "notifications.enabled 必须为 boolean")
        if "purpose" in n and not isinstance(n["purpose"], str):
            fail("MANIFEST_FIELD_TYPE_INVALID", "notifications.purpose 必须为 string")

    if entry not in file_names:
        fail("ENTRY_MISSING", f"entry 指向的文件不在包内（或不是普通文件）：{entry!r}")
    if icon is not None:
        if icon not in file_sizes:
            fail("MANIFEST_ICON_NOT_FOUND", f"icon 指向的文件不在包内（或不是普通文件）：{icon!r}")
        size, compressed = file_sizes[icon]
        if size > MAX_ICON or compressed > MAX_ICON:
            fail("MANIFEST_ICON_TOO_LARGE", f"icon 文件超过 256 KiB（解压后 {size}、压缩后 {compressed}）")


# ── ZIP 主流程 ───────────────────────────────────────────────────────────────
def check_zip(path: Path) -> dict:
    raw = path.read_bytes()
    if len(raw) > MAX_ZIP:
        fail("PACKAGE_TOO_LARGE", f"ZIP 超过 32 MiB（{len(raw)} 字节）")
    try:
        zf = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as exc:
        fail("PACKAGE_INVALID_ZIP", f"不是可读取的 ZIP 文件：{exc}")
    zip_sha = hashlib.sha256(raw).hexdigest()
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ENTRIES:
            fail("PACKAGE_TOO_MANY_ENTRIES", f"条目数 {len(infos)} 超过 {MAX_ENTRIES}（含目录条目）")
        seen: set[str] = set()
        folded: set[str] = set()
        file_names: set[str] = set()
        file_sizes: dict[str, tuple[int, int]] = {}
        manifest_raw: bytes | None = None
        total = 0
        for info in infos:
            name = info.filename
            # 注意：Windows 上 Python zipfile 会把条目名里的 '\\' 归一为 '/'；
            # orig_filename 保留原始名称，必须一并校验（客户端按原始名称拒绝反斜杠）。
            raw_name = getattr(info, "orig_filename", name)
            candidates = [name] if raw_name == name else [name, raw_name]
            for candidate in candidates:
                if candidate in seen or ascii_lower(candidate) in folded:
                    fail("PACKAGE_DUPLICATE_ENTRY", f"重复条目（精确或仅大小写不同）：{candidate!r}")
                seen.add(candidate)
                folded.add(ascii_lower(candidate))
                check_name(candidate)
                check_layout(candidate)
            if info.flag_bits & 0x1 or info.flag_bits & 0x40:
                fail("PACKAGE_ENCRYPTED_NOT_ALLOWED", f"不允许加密条目：{name!r}")
            file_type = (info.external_attr >> 16) & 0o170000
            if file_type == 0o120000:
                fail("PACKAGE_SYMLINK_NOT_ALLOWED", f"不允许符号链接条目：{name!r}")
            is_dir = name.endswith("/")
            if file_type not in (0, 0o040000, 0o100000):
                fail("PACKAGE_UNSUPPORTED_ENTRY_TYPE", f"不支持的条目类型：{name!r}")
            if (file_type == 0o040000) != is_dir and file_type != 0:
                fail("PACKAGE_UNSUPPORTED_ENTRY_TYPE", f"条目类型与名称不一致：{name!r}")
            if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                fail("PACKAGE_UNSUPPORTED_COMPRESSION", f"仅支持 Stored/Deflate：{name!r}")
            declared, compressed = info.file_size, info.compress_size
            if is_dir:
                if declared != 0:
                    fail("PACKAGE_UNSUPPORTED_ENTRY_TYPE", f"目录条目不得携带数据：{name!r}")
                continue
            if declared > MAX_ENTRY:
                fail("PACKAGE_ENTRY_TOO_LARGE", f"单文件 {name!r} 解压后超过 64 MiB")
            if declared > 0 and declared > compressed * MAX_RATIO:
                fail("PACKAGE_COMPRESSION_RATIO_EXCEEDED", f"条目 {name!r} 压缩比超过 {MAX_RATIO}")
            total += declared
            if total > MAX_TOTAL:
                fail("PACKAGE_TOTAL_TOO_LARGE", "总解压大小超过 128 MiB")
            if name == "manifest.json" and declared > MAX_MANIFEST:
                fail("MANIFEST_TOO_LARGE", "manifest.json 超过 1 MiB")
            try:
                with zf.open(info, "r") as stream:
                    data = stream.read(declared + 1)
            except Exception as exc:  # CRC/解压/加密等
                fail("PACKAGE_INVALID_ZIP", f"读取条目 {name!r} 失败（CRC/解压校验）：{exc}")
            if len(data) != declared:
                fail("PACKAGE_INVALID_ZIP", f"条目 {name!r} 实际大小与声明不符")
            if name == "manifest.json":
                manifest_raw = data
            else:
                file_names.add(name)
                file_sizes[name] = (declared, compressed)

    if manifest_raw is None:
        fail("MANIFEST_MISSING", "ZIP 根目录缺少 manifest.json")
    manifest = parse_strict_manifest(manifest_raw)
    check_manifest(manifest, file_names, file_sizes)
    return {
        "id": manifest["id"],
        "name": manifest["name"],
        "version": manifest["version"],
        "entry": manifest["entry"],
        "sha256": zip_sha,
        "entries": [info.filename for info in infos],
        "size": len(raw),
        "total_uncompressed": total,
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] in {"-h", "--help"}:
        print("用法: python tools/check_plugin.py <插件.zip>")
        return 0 if len(argv) == 2 else 2
    zip_path = Path(argv[1])
    try:
        info = check_zip(zip_path)
    except CheckError as exc:
        print(f"✗ [{exc.code}] {exc.message}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"✗ [PACKAGE_INVALID_ZIP] 无法读取文件：{exc}", file=sys.stderr)
        return 1
    print(f"✓ 通过自检: {zip_path}")
    print(f"  id: {info['id']}  name: {info['name']}  version: {info['version']}")
    print(f"  entry: {info['entry']}")
    print(f"  size: {info['size']} bytes  解压后合计: {info['total_uncompressed']} bytes")
    print(f"  sha256: {info['sha256']}")
    print(f"  entries ({len(info['entries'])}):")
    for entry in info["entries"]:
        print(f"    {entry}")
    print("提示：自检不是官方校验器；请以客户端「安装本地插件」的实际校验为准。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

!!! note "自检脚本的已知边界"
    - 这是作者自检辅助，不是官方校验器；规则以 [插件包结构](package-format.md)、[manifest.json 参考](manifest.md) 与真实客户端为准。
    - 它没有检查 HTML/JS 的 CSP 合规（内联脚本、远程资源等）与运行时行为；这些要靠静态预览、无头浏览器与真实客户端验收。
    - 脚本报错时的 `PACKAGE_*` / `MANIFEST_*` 只是自检分类标签，方便按公开规则定位；客户端安装界面只显示通用失败文案，最终以真实客户端校验为准。官方市场上架校验还包含原始 ZIP ≤ 32 MiB、更新说明与仓库地址等发布材料要求。

相关页面：[5 分钟写出第一个插件](getting-started.md) · [插件包结构](package-format.md) · [manifest.json 参考](manifest.md) · [本地开发与安装](local-development.md) · [权限、安全与沙箱](permissions-and-security.md) · [错误码与排障](troubleshooting.md) · [发布与上下架](publishing.md) · [官方样例导览](samples.md)
