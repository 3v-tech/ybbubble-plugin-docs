# 5 分钟写出第一个插件

> 从零做出一个能装进 YBBubble 客户端、在右侧栏打开，并能读写宿主 KV 的最小纯 UI 插件。
>
> **适用版本**：插件 API 1.0（`apiVersion: "1.0"`）· **最后核对**：2027-01-02

这篇教程不依赖额外工具或前端构建链：只需要文本编辑器、Python 3（打 ZIP 与自检用）和 YBBubble 客户端。做完后你会得到：

- 一个合法的插件 ZIP：根目录 `manifest.json` + `ui/**`，无多余顶层文件；
- 一个符合宿主 CSP 的右侧栏页面：读取 `host.getContext()`，用 `host.kv` 保存并回显问候语；
- 一次真实的「安装本地插件 → 强风险确认 → 安装 → 从右侧栏打开」体验。

!!! info "先了解发布边界"
    - 本教程的 ZIP 通过客户端「**安装本地插件**」加载（弹窗默认「本地 ZIP」，也可切换「远端 URL」）；本地包**没有平台签名**，来源徽标显示「未认证」，安装前必须勾选风险确认，风险自负。请只安装你信任的来源。
    - **官方市场**只由 YBBubble 官方团队（管理员）在内部管理后台上传与管理，没有开发者中心、个人上传或自签上架。上架与上下架规则见 [发布与上下架](publishing.md)。
    - 当前只支持**纯 UI 插件**：`logic/**` 仅预留、不执行；不允许 `native/`、`server/` 或可执行文件。详见 [插件包结构](package-format.md)。
    - **插件功能默认开启**：所有用户都能使用插件市场安装官方认证包，也能安装本地未签名包（本地 ZIP / 远端 URL / 本机回环链接，都会弹确认，未签名标「未认证」并需勾选风险确认）。用户可在全局「设置 → 启用插件功能」关闭/重开（重启保持），环境变量 `YBBUBBLE_PLUGINS_ENABLED` 显式设置时可强制覆盖。

## 前置条件

| 需要 | 说明 |
|---|---|
| YBBubble 桌面客户端 | 插件功能已启用（默认开启；如被关闭可在「设置 → 启用插件功能」打开）；能在右侧 rail 底部看到拼图图标「插件」并打开插件页 |
| 文本编辑器 | 任意能保存 UTF-8（无 BOM）文本的编辑器 |
| Python 3 | 仅用标准库，用于 `tools/build_zip.py` 与自检脚本；`python --version` 能输出版本即可。Windows 上若 `python` 不可用，把命令中的 `python` 换成 `py -3` |

不需要 Node.js、npm 或任何前端框架。想给逻辑写自动化测试时，再安装 Node（见 [构建、校验与测试](testing.md)）。

## 第 1 步：准备目录

在任意位置新建一个文件夹（路径不要含中文或空格更省心），例如 `my-first-plugin/`：

```text
my-first-plugin/
├── manifest.json          # 必需：位于 ZIP 根目录
├── ui/                    # 必需：所有界面资源
│   ├── index.html         # manifest.entry 指向的入口
│   ├── styles.css
│   └── app.js
├── tools/
│   ├── build_zip.py       # 本地打包脚本（不会进入 ZIP）
│   └── check_plugin.py    # 自检脚本（可选；完整版见「构建、校验与测试」）
└── dist/                  # 打包输出（不会进入 ZIP）
```

!!! warning "只有 `manifest.json` 与 `ui/**` 会进入 ZIP"
    `tools/`、`tests/`、`README.md`、`dist/` 只留在你的项目里。ZIP 的**根**必须是 `manifest.json` 和 `ui/`，不能多包一层 `my-first-plugin/` 文件夹，也不能把 README、构建脚本一起压进去——这会被客户端包校验直接拒绝（顶层只允许规定条目，且根目录必须有 `manifest.json`）。

## 第 2 步：写 `manifest.json`

在项目根目录创建 `manifest.json`。这是本示例的完整内容，可以原样复制：

```json
{
  "schemaVersion": "1.0",
  "apiVersion": "1.0",
  "id": "com.example.hello-sidebar",
  "name": "我的第一个插件",
  "version": "1.0.0",
  "description": "右侧栏最小示例：读取宿主上下文，并用宿主 KV 保存一条问候语。",
  "author": "示例作者",
  "entry": "ui/index.html",
  "surfaces": {
    "sidebar": [
      {
        "id": "main",
        "title": "我的第一个插件"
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

几个要点：

- **必填字段**只有 `id`、`name`、`version`、`apiVersion`、`entry` 五个；其余按需声明。`apiVersion` 当前只支持 `"1.0"`，`version` 必须是 SemVer 2.0.0。
- `id` 是插件的唯一标识，也是「同 ID 覆盖安装 / 保留数据」的键。请使用自己的反向域名风格 ID（不要用 `official.` 开头冒充官方）。示例里的 `com.example.hello-sidebar` 只是占位，正式发布前换成你的。
- `entry` 必须指向 `ui/` 下的一个真实文件；本示例是 `ui/index.html`。
- `surfaces.sidebar` 声明一个右侧栏驻留区；**只有声明了 `sidebar` 的已启用插件才会出现在右侧 rail 里**。`id` 用 `main` 即可，`title` 是驻留区标题。
- 本示例不需要任何系统能力或平台数据，所以 `capabilities`、`platformScopes`、`origins`、`hotkeys`、`events` 全为空数组。**只声明你真正用到的项**——安装预览与插件详情会把所有声明展示为用户可见的「权限」。
- `author` 只是元数据，不是官方认证；不要在这里写「官方」来暗示认证。官方市场的发布者展示与认证由 YBBubble 官方团队与平台统一管理，见 [manifest.json 参考](manifest.md)。

## 第 3 步：写界面

### `ui/index.html`

CSP 必须与宿主下发的冻结策略一致。本示例没有外部 `origins`，所以 `connect-src` 为 `'none'`；**脚本只能外链本地文件**，不能写内联 `<script>` 或 `onclick="..."`。

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="color-scheme" content="dark light" />
    <!-- 与宿主下发的 CSP 一致（无 origins 时为 connect-src 'none'）。脚本只能来自本地文件。 -->
    <meta
      http-equiv="Content-Security-Policy"
      content="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' data: blob:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'; worker-src 'none'"
    />
    <title>我的第一个插件</title>
    <link rel="stylesheet" href="./styles.css" />
    <script src="./app.js" defer></script>
  </head>
  <body>
    <main class="page">
      <header class="page-header">
        <p class="eyebrow">YBBubble 插件示例</p>
        <h1>我的第一个插件</h1>
        <p id="host-state" class="host-state" role="status">正在连接宿主…</p>
      </header>

      <section class="card" aria-labelledby="context-title">
        <h2 id="context-title">宿主上下文</h2>
        <p class="card-hint">以下信息来自 <code>host.getContext()</code>。</p>
        <dl class="facts">
          <div class="fact">
            <dt>插件 ID</dt>
            <dd id="ctx-plugin" class="mono">—</dd>
          </div>
          <div class="fact">
            <dt>版本</dt>
            <dd id="ctx-version">—</dd>
          </div>
          <div class="fact">
            <dt>驻留区</dt>
            <dd id="ctx-surface">—</dd>
          </div>
          <div class="fact">
            <dt>实例</dt>
            <dd id="ctx-instance">—</dd>
          </div>
        </dl>
      </section>

      <section class="card" aria-labelledby="greeting-title">
        <h2 id="greeting-title">保存在宿主 KV 的问候语</h2>
        <p class="card-hint">输入一句话并保存；关闭再打开插件后仍会回显。</p>

        <label class="field-label" for="greeting">问候语</label>
        <input
          id="greeting"
          class="field-input"
          type="text"
          maxlength="60"
          autocomplete="off"
          placeholder="例如：你好，YBBubble"
          disabled
        />

        <div class="actions">
          <button id="save" class="button" type="button" disabled>保存到宿主 KV</button>
          <button id="reload" class="button button--ghost" type="button" disabled>重新读取</button>
        </div>

        <p id="message" class="message" role="status" aria-live="polite"></p>
      </section>
    </main>
  </body>
</html>
```

### `ui/styles.css`

样式完全自包含：不加载远程字体或远程 CSS，使用系统字体；默认深色，系统为浅色时通过 `prefers-color-scheme` 切换一套可读的浅色 token。

```css
/*
 * 我的第一个插件 · styles.css
 * 自包含样式：不加载远程字体/样式；默认深色，prefers-color-scheme: light 时切换浅色。
 * 主题与配色可按自己的品牌调整；关键是深/浅两套都要保证可读性与对比度。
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
  --radius: 10px;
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
  gap: 14px;
  width: 100%;
  max-width: 760px;
  margin: 0 auto;
  padding: 20px 16px 28px;
}

.page-header {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.eyebrow {
  margin: 0;
  color: var(--accent);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

h1 {
  margin: 0;
  font-size: 22px;
  line-height: 1.3;
  overflow-wrap: anywhere;
}

h2 {
  margin: 0;
  font-size: 15px;
  line-height: 1.4;
}

.host-state {
  margin: 2px 0 0;
  color: var(--text-muted);
  font-size: 13px;
  overflow-wrap: anywhere;
}

.card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
}

.card-hint {
  margin: 0;
  color: var(--text-subtle);
  font-size: 12px;
  line-height: 1.6;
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

.facts {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 8px;
  margin: 0;
}

.fact {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--surface-muted);
}

.fact dt {
  color: var(--text-subtle);
  font-size: 11px;
}

.fact dd {
  margin: 0;
  color: var(--text);
  font-size: 13px;
  overflow-wrap: anywhere;
}

.field-label {
  color: var(--text-muted);
  font-size: 12px;
  font-weight: 600;
}

.field-input {
  width: 100%;
  min-height: 36px;
  padding: 7px 10px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface-muted);
  color: var(--text);
  font: inherit;
}

.field-input::placeholder {
  color: var(--text-subtle);
}

.field-input:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}

.field-input:disabled {
  cursor: not-allowed;
  opacity: 0.65;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.button {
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

.button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.message {
  min-height: 20px;
  margin: 0;
  color: var(--text-muted);
  font-size: 12px;
  line-height: 1.6;
  overflow-wrap: anywhere;
}

@media (max-width: 360px) {
  .page {
    padding: 14px 10px 20px;
  }

  .card {
    padding: 12px;
  }

  .facts {
    grid-template-columns: 1fr;
  }
}
```

### `ui/app.js`

只通过 `window.ybbubbleHost` 与宿主交互；所有宿主数据都用 `textContent` 写入 DOM，不拼 HTML、不写 `innerHTML`、不直连网络。

```javascript
/*
 * 我的第一个插件 · app.js
 * 只通过 window.ybbubbleHost 与宿主交互；不直连网络、不加载远程资源、不拼接 HTML。
 */
(function () {
  "use strict";

  var KV_KEY = "greeting.v1";
  var host = typeof window !== "undefined" ? window.ybbubbleHost : undefined;

  var els = {
    hostState: document.getElementById("host-state"),
    plugin: document.getElementById("ctx-plugin"),
    version: document.getElementById("ctx-version"),
    surface: document.getElementById("ctx-surface"),
    instance: document.getElementById("ctx-instance"),
    greeting: document.getElementById("greeting"),
    save: document.getElementById("save"),
    reload: document.getElementById("reload"),
    message: document.getElementById("message")
  };

  function setText(el, text) {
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

  function surfaceLabel(surface) {
    if (surface === "sidebar") return "右侧栏（sidebar）";
    if (surface === "window") return "独立窗口（window）";
    if (surface === "overlay") return "置顶浮层（overlay）";
    return surface ? String(surface) : "未知";
  }

  function hasRequiredHost() {
    return Boolean(
      host &&
        typeof host === "object" &&
        typeof host.getContext === "function" &&
        host.kv &&
        typeof host.kv.get === "function" &&
        typeof host.kv.set === "function"
    );
  }

  async function loadGreeting(fromUser) {
    try {
      var saved = await host.kv.get(KV_KEY);
      if (typeof saved === "string" && saved.length > 0) {
        els.greeting.value = saved;
        setText(els.message, fromUser ? "已从宿主 KV 重新读取。" : "已读取上次保存的问候语。");
      } else if (fromUser) {
        els.greeting.value = "";
        setText(els.message, "宿主 KV 中还没有保存过问候语。");
      }
    } catch (error) {
      setText(els.message, "读取问候语失败：" + describeError(error));
    }
  }

  async function saveGreeting() {
    var value = els.greeting.value.trim();
    if (!value) {
      setText(els.message, "请先输入问候语，再保存。");
      els.greeting.focus();
      return;
    }
    els.save.disabled = true;
    try {
      await host.kv.set(KV_KEY, value);
      setText(els.message, "已保存到宿主 KV（键 " + KV_KEY + "）。重新打开插件仍会保留。");
    } catch (error) {
      setText(els.message, "保存失败：" + describeError(error));
    } finally {
      els.save.disabled = false;
      els.reload.disabled = false;
    }
  }

  async function boot() {
    if (!hasRequiredHost()) {
      setText(
        els.hostState,
        "未检测到插件宿主：请在 YBBubble 客户端中打开本插件（用浏览器直接打开时不会连接宿主）。"
      );
      setText(els.message, "当前是普通浏览器环境，无法调用宿主 KV。");
      return;
    }

    setText(els.hostState, "已连接宿主");
    try {
      var context = await host.getContext();
      setText(els.plugin, context.pluginId || "—");
      setText(els.version, context.version || "—");
      setText(els.surface, surfaceLabel(context.surface));
      setText(els.instance, context.instanceId || "—");
    } catch (error) {
      setText(els.hostState, "读取宿主上下文失败：" + describeError(error));
    }

    els.greeting.disabled = false;
    els.save.disabled = false;
    els.reload.disabled = false;
    await loadGreeting(false);
  }

  els.save.addEventListener("click", saveGreeting);
  els.reload.addEventListener("click", function () {
    loadGreeting(true);
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
```

这段脚本体现了几个后面会反复用到的约定：

- **先探测再调用**：普通浏览器里没有 `window.ybbubbleHost`。此时页面应显示「未检测到插件宿主」，禁用依赖宿主的功能，而不是报错或伪造数据。用静态服务器直接打开 `ui/index.html` 就能看到这一降级态。
- **`getContext()` 返回 `{ pluginId, version, surface, instanceId }` 及可选 `surfaceId`**：不包含登录用户、角色或 token；侧栏的 `instanceId` 恒为 `default`；`surfaceId` 是当前 surface 在 manifest 中声明的 `id`（如 `"main"`，旧客户端或未知时可能为 `null`/缺省）。
- **KV 无需额外能力声明**：`host.kv.get(key)` 直接返回保存的 JSON 值（没有则 `null`）；`host.kv.set(key, value)` 成功返回 `null`；key 规则为 `[A-Za-z0-9._-]{1,128}`，值必须是 JSON。KV 按「插件 + 当前用户」隔离，重启客户端后仍在，详见 [Host Bridge API](../reference/host-bridge.md)。
- **错误是普通对象**：桥调用失败时 reject `{ code, message, details? }`，按 `code` / `details.reason` 分支，`message` 只用于展示。

## 第 4 步：打包成 ZIP

在 `tools/build_zip.py` 保存下面的脚本。它只把根 `manifest.json` 与 `ui/**` 写进 ZIP，并跳过隐藏文件和系统垃圾文件（如 `Thumbs.db`）；`tools/`、`tests/`、`dist/` 永远不会进入包内。

```python
#!/usr/bin/env python3
"""把 manifest.json 与 ui/** 打包为 YBBubble 插件 zip（仅 Python 标准库）。

用法:
    python tools/build_zip.py
    python tools/build_zip.py --out dist/my-first-plugin.zip

只会把 ZIP 根的 manifest.json 与 ui/ 下的普通文件写入包内；
tools/、tests/、dist/、README 等不会进入 zip。
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "dist" / "my-first-plugin.zip"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
UNIX_FILE_MODE = 0o100644 << 16
SKIP_NAMES = {"Thumbs.db", "desktop.ini"}


def collect() -> list[tuple[str, Path]]:
    manifest = ROOT / "manifest.json"
    if not manifest.is_file():
        raise SystemExit("错误：项目根目录缺少 manifest.json")
    entries: list[tuple[str, Path]] = [("manifest.json", manifest)]
    ui_dir = ROOT / "ui"
    if not ui_dir.is_dir():
        raise SystemExit("错误：缺少 ui/ 目录")
    files = sorted((p for p in ui_dir.rglob("*") if p.is_file()), key=lambda p: p.as_posix())
    if not files:
        raise SystemExit("错误：ui/ 下没有可打包文件")
    for path in files:
        if path.is_symlink():
            raise SystemExit(f"错误：拒绝打包符号链接 {path.relative_to(ROOT).as_posix()}")
        rel = path.relative_to(ROOT).as_posix()
        parts = rel.split("/")
        if not rel.startswith("ui/") or any(part.startswith(".") for part in parts):
            raise SystemExit(f"错误：拒绝打包隐藏文件或非法路径 {rel}")
        if path.name in SKIP_NAMES:
            continue
        entries.append((rel, path))
    return entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="打包 YBBubble 插件 zip（manifest.json + ui/**）")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="输出 zip 路径")
    args = parser.parse_args(argv)
    out_path = args.out.resolve()
    entries = collect()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arcname, source in entries:
            info = zipfile.ZipInfo(arcname, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # Unix，使 external_attr 被识别为普通文件
            info.external_attr = UNIX_FILE_MODE
            zf.writestr(info, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    data = out_path.read_bytes()
    print(f"zip: {out_path}")
    print(f"size: {len(data)} bytes")
    print(f"sha256: {hashlib.sha256(data).hexdigest()}")
    print(f"entries ({len(entries)}):")
    for arcname, source in entries:
        print(f"  {arcname}  ({source.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

在项目根目录运行：

```powershell
python tools/build_zip.py
python -m zipfile -l dist/my-first-plugin.zip
```

你会看到类似输出（条目只应有 `manifest.json` 与 `ui/` 下的文件）：

```text
zip: .../my-first-plugin/dist/my-first-plugin.zip
size: 4946 bytes
sha256: ab946480d55f4f3b74d4acc2bf878c60e5551d6f4285e8ed6fc7fa4f76128bc5
entries (4):
  manifest.json  (530 bytes)
  ui/app.js  (4147 bytes)
  ui/index.html  (2711 bytes)
  ui/styles.css  (4357 bytes)
```

`python -m zipfile -l dist/my-first-plugin.zip` 应列出 4 个条目，且 `manifest.json` 在最顶层，**不是** `my-first-plugin/manifest.json`。

!!! tip "先自检再安装"
    把 [构建、校验与测试](testing.md) 里的 `tools/check_plugin.py` 也放进 `tools/`，然后运行 `python tools/check_plugin.py dist/my-first-plugin.zip`。它会在安装前检查 ZIP 布局、大小限制、manifest 严格 JSON 与常见字段规则，并打印 ZIP 的 SHA-256。自检通过不等于官方认证，最终仍以客户端安装校验为准。

## 第 5 步：在客户端安装并打开

1. **打开插件页**：点击主窗口右侧 rail 底部的拼图图标「插件」，进入插件页的「已安装」标签页。
2. **选择安装本地插件**：点击「安装本地插件」；弹窗默认选择「本地 ZIP」（顶部还可在「本地 ZIP」/「远端 URL」间切换，本教程保持本地 ZIP）。选择步骤警告标题为「本地插件为未认证来源」，正文为「无法确认来源与安全性，请仅安装你信任的来源。」；选择 `dist/my-first-plugin.zip`，再点「下一步」。这一步只校验并预览，不会写盘，也不会安装。
3. **确认未认证风险**：你会看到「确认安装未认证插件」：
    - 确认步骤**不重复显示未认证警告**，也没有任何警告/alert 框；未认证风险由选择步骤的警告与下方勾选框承担（风险确认语义不变：仍必须勾选后才能安装）。
    - 预览：名称、版本、发布者（来自 `author`；没有则回退 `publisher.id` 或「未声明」）、简介（只显示一行，超出用省略号；完整内容可悬停查看），以及**实际声明的权限**（本示例没有任何能力、平台 scope 或 origins，所以不显示权限列表）。
    - 首次安装不会显示覆盖提示；如已安装同 `id` 插件，这里会显示「已安装 vX；继续将覆盖为 vY，并保留现有数据。」。
    - 勾选「我已知晓：该插件为未认证来源，安装或覆盖现有版本的风险由我自行承担。」然后点击「我已知晓风险，继续安装」。未勾选时按钮不可用（底部按钮还有「取消」/「返回重新选择」）。**这个确认不能绕过**。
4. **打开右侧栏**：安装完成后插件默认启用，右侧 rail 会出现它自己的图标（本示例没有声明 `icon`，rail 用插件名首字符作为头像占位）。点击图标，右侧内容区出现插件页面（同层沙箱 iframe）。
    - 右键点击图标（或聚焦后按 `Shift+F10`）还有菜单：「固定到顶部」「弹出独立窗口」「在插件页查看」「关闭标签页」（标签已打开时才有）。本示例未声明 `window`，点「弹出独立窗口」只会提示该插件未声明独立窗口、无法弹出。
5. **验收首屏**：页面应显示「已连接宿主」，以及：
    - 插件 ID：`com.example.hello-sidebar`
    - 版本：`1.0.0`
    - 驻留区：右侧栏（sidebar）
    - 实例：`default`
6. **验收 KV**：输入一条问候语，点击「保存到宿主 KV」，提示「已保存到宿主 KV…」。切到「文字聊天」再点回侧栏图标（切聊天只隐藏侧栏 iframe 不销毁，页面与内存状态仍在），或重启客户端后再打开，输入框仍回显刚才的问候语——重启后回显来自 `host.kv`（侧栏沙箱不支持 `localStorage`，存了会直接报错）。
7. **验收停用/卸载**：在插件页「已安装」列表里，卡片上的开关可启用/停用；点「卸载」后默认**保留插件数据**（重新安装可恢复），也可以勾选「同时清除插件数据（清除后无法恢复）」再卸载。卸载后重新安装同一个 ZIP，KV 里的问候语仍在（若未清除数据）。

!!! tip "也可以从远端 URL 导入或用本地链接触发"
    安装弹窗顶部可切到「远端 URL」填写 `https://` 插件地址导入（本机联调可用回环 `http://`）；也可用本地回环链接唤起客户端确认。两者仍需用户确认与未认证风险勾选，不会静默安装。详见[从远端 URL 导入](local-development.md#remote-url)与[用本地链接唤起安装确认](local-development.md#install-link)。

!!! note "覆盖安装的行为"
    再次通过「安装本地插件」（本地 ZIP 或远端 URL）安装**相同 `id`** 的包，会覆盖当前版本并保留现有插件数据与启用状态；确认步骤会显示带版本号的覆盖提示「已安装 vX；继续将覆盖为 vY，并保留现有数据。」（首次安装不显示覆盖提示）。本地安装只保留当前版本、不提供回滚。覆盖后旧的插件界面会被释放，需要重新点开 rail 图标加载新版本。详见 [本地开发与安装](local-development.md)。

## 第 6 步：确认你做到了

| 检查项 | 预期 |
|---|---|
| ZIP 根 | `manifest.json` + `ui/index.html` + `ui/styles.css` + `ui/app.js`，没有外层文件夹 |
| 安装流程 | 弹窗默认「本地 ZIP」（可切「远端 URL」）；先预览再强风险确认，确认前不写盘；安装后显示「未认证」来源徽标 |
| 右侧栏 | 点击 rail 图标后出现页面，显示插件 ID、版本、`sidebar`、`default` |
| 宿主上下文 | `getContext()` 的 `pluginId` 与 `manifest.id` 一致 |
| KV | 保存后重新打开仍回显；卸载时默认保留、勾选清除后消失 |
| 浏览器直接打开 | 显示「未检测到插件宿主」，不报错、不显示假数据 |
| 控制台 | 无 CSP violation、无未捕获异常、无外部网络请求 |

## 打包前检查清单

- [ ] ZIP 根是 `manifest.json` 与 `ui/**`；没有 `my-first-plugin/` 外层目录，没有 `README.md`、`tools/`、`tests/`、`dist/`、`signature.json`。
- [ ] `manifest.id` 是你自己的唯一 ID（不要用 `official.` 开头）；`version` 是 SemVer；`apiVersion` 是 `"1.0"`；`entry` 指向真实存在的 `ui/...` 文件。
- [ ] ZIP ≤ 32 MiB，条目数 ≤ 2000，manifest ≤ 1 MiB；没有可执行扩展名、符号链接、加密条目。
- [ ] HTML 没有内联 `<script>`、内联事件处理器（`onclick=` 等）或 `javascript:` URL；脚本全部是 `./` 相对的本地文件。
- [ ] 没有远程字体、远程 CSS、远程图片、CDN 或 `fetch` 直连（除非你已在 `origins` 中声明并在 CSP 中一致放行）。
- [ ] `capabilities`、`platformScopes`、`origins`、`hotkeys`、`events` 只声明了实际用到的项。
- [ ] 用 `tools/check_plugin.py` 自检通过，并在真实客户端里完整走过一次安装、打开、保存与卸载。
- [ ] 若你希望上架官方市场：请先阅读 [发布与上下架](publishing.md)——由 YBBubble 官方团队评估并操作，没有开发者自助上传入口。

## 常见问题

| 现象 | 可能原因 | 处理 |
|---|---|---|
| 安装时提示「无法安装插件 / 插件包校验失败」 | ZIP 里多了外层目录、README、可执行文件，或 manifest 不符合规则 | 运行 `tools/check_plugin.py` 查看自检分类；对照 [插件包结构](package-format.md) 与 [manifest.json 参考](manifest.md) |
| 装好了但右侧 rail 看不到图标 | 插件未启用；或 manifest 没有声明 `surfaces.sidebar`；或安装失败 | 到插件页「已安装」确认已启用；检查 `surfaces.sidebar` 与 `entry` |
| 点开侧栏空白/黑屏 | 入口路径不对；资源用了 `/app.js` 或 `../app.js`；内联脚本被 CSP 拦截；JS 报错 | 如客户端提供调试工具，查看 Console/Network；或用浏览器静态预览排查；确认所有资源是 `./` 相对路径且文件在 ZIP 中 |
| 页面显示「未检测到插件宿主」 | 你是在普通浏览器里直接打开的，而不是在客户端安装后打开 | 浏览器里出现该提示是正常降级；请在客户端 rail 中打开 |
| 输入内容后重开插件没了 | 没有保存到 `host.kv`（只改了内存变量）；或卸载时勾选了清除数据 | 用 `host.kv.set` 保存并在启动时 `kv.get` 读回；确认没有勾选清除数据；见 [本地开发与安装](local-development.md) |
| 改了代码重新安装没变化 | 旧界面实例还在；或新 ZIP 没有重新生成 | 重新运行 `build_zip.py`；覆盖安装后重新点开 rail 图标 |
| 普通浏览器预览时页面一直转圈 | 没有处理无宿主分支 | 先探测 `window.ybbubbleHost`，无宿主时显示降级提示并禁用按钮 |

更多错误定位见 [错误码与排障](troubleshooting.md)。

## 下一步

- 想改造成侧栏 + 独立窗口 + 置顶浮层：[界面与驻留区](surfaces-and-ui.md)
- 想调用平台只读数据、通知、热键、文件、音频：[Host Bridge API](../reference/host-bridge.md) · [平台只读 API](../reference/platform-api.md)
- 想理解权限与安全边界：[权限、安全与沙箱](permissions-and-security.md)
- 想拆逻辑写测试、做完整发布前检查：[构建、校验与测试](testing.md)
- 想参考更完整的官方实现：[官方样例导览](samples.md)
