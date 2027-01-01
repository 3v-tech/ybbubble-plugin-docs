# 插件包结构

> 一个合法的 YBBubble 插件包是一个 ZIP：**根目录 `manifest.json` + `ui/**`**，可选预留 `logic/**`；其余一律不允许。
>
> **适用版本**：插件 API 1.0（`apiVersion: "1.0"`）· **最后核对**：2027-01-02

本页说明插件 ZIP 的布局、允许/禁止清单、大小与路径限制、manifest/entry/icon 的存在性要求，以及最常见的打包错误。字段含义见 [manifest.json 参考](manifest.md)；可运行的打包与自检脚本见 [构建、校验与测试](testing.md)。

## 包内布局

当前只有**纯 UI 插件**一种形态。ZIP 的根必须长这样（目录条目可省略，下面的目录只是为了展示层级）：

```text
my-plugin.zip
├── manifest.json            # 必需：位于 ZIP 根目录，严格 JSON
├── ui/                      # 必需：界面资源；入口与所有页面/样式/脚本/图片/音频都在这里
│   ├── index.html           # manifest.entry 指向的入口（示例：ui/index.html）
│   ├── styles.css
│   ├── app.js
│   ├── icon.svg             # 可选：manifest.icon 指向的自定义图标
│   └── assets/
│       └── chime.wav
└── logic/                   # 预留：当前客户端不加载、不执行；新插件不要依赖
    └── ...                  # 仍受路径、可执行扩展名、大小等规则约束
```

- **`ui/**` 是唯一的界面来源**：入口页面、脚本、样式、字体、图片、音频都在 `ui/` 下，用 `./` 相对路径引用。
- **`logic/**` 只是预留**：当前版本不加载、不执行其中的任何代码（包括 `.wasm`）。它按惰性资源处理，不能提供后台逻辑或原生能力；不要把功能建立在它之上。
- **没有 `native/` 或 `server/`**：纯 UI 插件不携带本地二进制或后台服务组件；这两个顶层目录会被显式拒绝。
- **ZIP 只允许根 `manifest.json`、`ui/**`、`logic/**`**，除此之外的顶层文件或目录都会被拒绝。

## 允许与禁止清单

| 位置 / 内容 | 是否允许 | 说明 |
|---|---|---|
| 根 `manifest.json`（小写，恰好一个） | ✅ 必需 | 不能改名、不能放子目录、不能有第二个；≤ 1 MiB |
| `ui/**` 普通文件 | ✅ 允许 | 所有界面资源；不得是可执行扩展名、符号链接或特殊文件 |
| `logic/**` 普通文件 | ⚠️ 预留 | 当前不加载、不执行；同样受路径、扩展名、大小限制 |
| 目录条目（以 `/` 结尾、无数据） | ✅ 可选 | 没有目录条目也完全合法；有的话不得携带数据 |
| `native/**`、`server/**` | ❌ 禁止 | 当前不支持原生或后台服务组件 |
| README、LICENSE、CHANGELOG、`tools/`、`tests/`、`dist/`、`package.json`、`.git/` 等任何其它顶层条目 | ❌ 禁止 | 顶层只允许 `manifest.json`、`ui/`、`logic/` |
| `signature.json`（或任何内置签名文件） | ❌ 禁止 | 官方市场插件由平台统一托管与签名，签名**不在 ZIP 内**；见下文「签名与来源」 |
| 符号链接 | ❌ 禁止 | 含指向图标等文件的链接 |
| 加密条目 | ❌ 禁止 | 不要给 ZIP 设置密码 |
| 可执行扩展名（见下表） | ❌ 禁止 | `ui/` 与 `logic/` 下都生效 |
| 绝对路径、`..`、反斜杠、盘符、冒号、Windows 保留名 | ❌ 禁止 | 路径必须规范、相对、POSIX 风格 |
| 重复条目（精确同名，或仅 ASCII 大小写不同） | ❌ 禁止 | 含重复的 `manifest.json` |
| Stored / Deflate 之外的压缩方法 | ❌ 禁止 | 不要用 bzip2、LZMA 等 |
| FIFO/设备/socket 等特殊条目、带数据的目录条目 | ❌ 禁止 | 用标准 ZIP 工具重新打包 |

!!! info "顶层规则是严格的"
    只允许 `manifest.json`、`ui/` 与 `logic/`。把 `README.md`、`LICENSE`、样例脚本、测试或 `dist/` 一起压进 ZIP 是最常见的失败原因——它们留在源码仓库里，不进包。

## 大小与资源限制

| 项目 | 上限 |
|---|---|
| ZIP 原始字节数 | 32 MiB（官方市场要求；自检脚本也按此上限检查） |
| ZIP 条目总数（**含目录条目**） | 2000 |
| 单个条目解压后大小 | 64 MiB |
| 全部条目解压后合计 | 128 MiB |
| 单条目压缩比（解压后 ÷ 压缩后） | 100 |
| `manifest.json` 原始字节数 | 1 MiB |
| 自定义图标文件 | 256 KiB（解压后与压缩后都要 ≤ 256 KiB） |
| 单个 ZIP 条目名 | 512 UTF-8 字节 |
| `manifest.icon` 路径 | 256 UTF-8 字节 |
| 压缩方法 | 仅 Stored（不压缩）与 Deflate |

- 压缩比检查按**每个条目**分别计算：`解压后 > 压缩后 × 100` 即拒绝；`compressed == 0` 且解压后大于 0 也视为超限。正常文本/代码远低于 100×，但高度重复的大文本、纯色大图要留意。
- 客户端会**实际解压并核对每个条目的声明大小与 CRC-32**，不是只看 ZIP 头。伪造声明大小、损坏的 ZIP 或 CRC 不符都会被拒绝。
- **32 MiB 是官方市场的发布上限，也是自检脚本的检查项**。请把它当作所有插件包的发布上限：超限的包无法上架，自检也会失败。平台上传门禁会对 ZIP 包结构（含顶层只允许 `manifest.json`、`ui/`、`logic/`，拒绝顶层 `README.md` 等）与 manifest 深层字段做校验；仍建议上传前先用正式客户端「安装本地插件」同一 ZIP 预验一次。
- **远端 URL 导入的下载上限为 64 MiB**（压缩 ZIP 原始字节）；下载完成后仍按本页规则校验（单文件解压、总解压、条目数等限制），官方市场发布上限仍为 32 MiB。见[从远端 URL 导入](local-development.md#remote-url)。

## 路径与文件名规则

包内条目名必须是**规范化、相对、POSIX 风格**的路径：

| 规则 | 正确示例 | 错误示例（会被拒绝） |
|---|---|---|
| 分隔符只用 `/` | `ui/assets/app.js` | `ui\assets\app.js` |
| 相对路径，不以 `/` 开头 | `ui/index.html` | `/ui/index.html`、`C:/ui/index.html` |
| 不含 `..` 路径段 | `ui/index.html` | `ui/../index.html` |
| 不含 `:`（盘符、ADS） | `ui/app.js` | `ui/app.js:stream` |
| 不含空段、`.` 段、纯空白段 | `ui/index.html` | `ui//app.js`、`ui/./app.js` |
| 路径段不以 `.` 或空格结尾 | `ui/app.js` | `ui/app.js.`、`ui/app.js ` |
| 不得是 Windows 保留设备名 | `ui/console.js` | `ui/CON.txt`、`ui/con.png`、`ui/COM1`、`ui/LPT9.log` |
| 不含控制字符（U+0000–U+001F、U+007F） | `ui/index.html` | 不可见控制字符 |
| 条目名 ≤ 512 UTF-8 字节 | 常规路径 | 超长路径 |
| 唯一（精确与 ASCII 大小写折叠后都唯一） | `ui/app.js` | 同时存在 `ui/app.js` 与 `ui/App.js` |

关于 Windows 保留名：`CON`、`PRN`、`AUX`、`NUL`、`COM1`–`COM9`、`LPT1`–`LPT9`（ASCII 大小写不敏感，带扩展名也算，例如 `CON.txt`）。

关于重复条目：Windows 文件系统大小写不敏感，`ui/App.js` 和 `ui/app.js` 解压时会冲突，因此**仅大小写不同**也视为重复。同理，`manifest.json` 只能出现一次。

关于隐藏文件：`ui/` 下以 `.` 开头的文件/目录（如 `.env`、`.hidden.js`、`.DS_Store`）不要依赖，运行时可能无法正常加载。打包脚本应直接过滤掉它们，也不要往 ZIP 里放任何密钥或凭据。

目录条目如果存在，必须以 `/` 结尾（如 `ui/`、`ui/assets/`）且不携带数据；普通文件条目不能以 `/` 结尾。推荐直接省略目录条目——`tools/build_zip.py` 就只写普通文件。

## 可执行扩展名

以下 25 个扩展名对 `ui/` 与 `logic/` 下的**非目录条目**生效（取文件名最后一个 `.` 之后的部分，ASCII 大小写不敏感）：

```text
exe  dll  so  dylib  com  msi  msix  appx  bat  cmd  ps1  ps1xml  vbs  vbe
wsf  wsh  scr  jar  sys  drv  sh  bash  zsh  py  node
```

- 命中即被拒绝，例如 `ui/helper.py`、`ui/run.sh`、`logic/build.bat`、`ui/TOOL.EXE`。
- **不要把构建/校验脚本放进 `ui/` 或 `logic/`**；`tools/` 留在源码项目里，不要压进 ZIP。
- `.wasm` 不在禁用列表中，但这不意味着它能执行：`logic/**` 只是预留惰性资源，当前不加载/不执行。`.js`/`.mjs` 允许（界面脚本本来就是本地 JS）。
- 该检查与是否真的能执行无关，是包规则的硬要求；不要试图用双扩展名、尾点或大小写绕过（`.exe.`、`CON.txt` 等路径规则也会拒绝）。

## `manifest.json`、`entry` 与 `icon` 的存在性

### `manifest.json`

- 必须在 **ZIP 根**，文件名恰好是小写 `manifest.json`；子目录里的 `manifest.json` 不算。
- 必须是严格 UTF-8（无 BOM）的合法 JSON，顶层为对象；不能有注释、尾随逗号、重复键、浮点数、`NaN`/`Infinity`、越界整数或禁止的控制字符。
- **文件本身可以是带缩进的普通 JSON**（推荐，便于阅读）；「严格」指的是解析规则，不是要求你写成一行。
- 未知顶层字段会被忽略；不要依赖未知字段，也不要把 `signature` 之类的字段塞进来。
- 完整字段规则见 [manifest.json 参考](manifest.md)。

### `entry`

- `entry` 是**必填字段**，必须是规范化相对 POSIX 路径，位于 `ui/` 下（如 `ui/index.html`），不得含 `?`、`#`、反斜杠或冒号。
- 它指向的文件必须作为**普通文件**存在于 ZIP 中；大小写必须完全一致，例如 `entry: "ui/index.html"` 而包内是 `ui/Index.html` 会被拒绝。
- 推荐固定写成 `ui/index.html`。所有驻留区都加载同一个 `entry`，见 [界面与驻留区](surfaces-and-ui.md)。

### `icon`

- 可选字段；缺省或 `null` 表示不使用自定义图标，界面回退为插件名首字符（头像占位）。
- 若提供，必须是 `ui/` 下的规范化相对 POSIX 路径（如 `ui/icon.svg`），路径 ≤ 256 字节；扩展名仅支持 `.svg`、`.png`、`.webp`、`.ico`（ASCII 大小写不敏感）。
- 文件必须在 ZIP 中存在且是普通文件（不是目录/符号链接）；**解压后与压缩后都 ≤ 256 KiB**。
- SVG 作为 `<img>` 的静态图使用，脚本不会执行；图标不会继承宿主文字色，设计时不要依赖 `currentColor`。建议图标在浅色、深色背景和小尺寸（约 32–36px）下都清晰可辨。

## 严格 JSON 规则

manifest 的校验不只看字段，还要求 JSON 本身满足一组严格规则：

| 规则 | 说明 |
|---|---|
| UTF-8，无 BOM | 文件开头不能带 BOM；Windows 记事本/部分编辑器保存时请选「UTF-8（无 BOM）」 |
| 标准 JSON，顶层为对象 | 不允许注释、尾随逗号、尾随内容；顶层必须是 `{ ... }` |
| 不允许重复键（任意嵌套层） | 不做「后者覆盖」；删除重复键 |
| 不允许浮点数 | `30.0`、`1e3`、`-0.0`、`0.5` 一律拒绝；**包括 `settings.schema` 里的数值**，请用整数或字符串 |
| 整数范围 ±(2^53−1) | 超出范围的整数请改用字符串 |
| 字符串不允许控制字符 | U+0000–U+001F 中只允许 `\b` `\f` `\n` `\r` `\t` 这些短转义；其它控制字符即使写成 `\u0001` 也拒绝 |
| 不允许孤立代理项 | 修正为合法 Unicode 文本 |
| 不允许 `NaN` / `Infinity` | 用标准 JSON 序列化器生成 |
| 大小 ≤ 1 MiB | 精简 `settings.schema` 等大块内容 |

## 签名与来源：作者需要知道的

!!! warning "不要把 `signature.json` 放进 ZIP，也不要自己签名"
    作者无需自签，也不能自签；ZIP 内出现 `signature.json` 会被顶层规则直接拒绝。

- **官方市场包**：由平台统一托管与签名，客户端显示「已认证」。作者只需提交原始 ZIP，**无需**生成密钥、签名文件或做任何签名操作。
- **不要改动已提交的 ZIP**：官方团队收到并上架的是你的最终包；需要改动请重新打包、提升版本号并重新提交。不要试图修改官方市场下发的包体。
- **本地安装包（本地 ZIP、远端 URL 下载或本地链接安装）**：一律视为未签名（`source=local`）→ 来源徽标「未认证」，安装前必须勾选强风险确认；不读取、也不接受任何包内签名文件。适合自用、测试和本地分发。
- 发布流程、上下架规则与官方市场的边界见 [发布与上下架](publishing.md) 与 [权限、安全与沙箱](permissions-and-security.md)。

## 正确与错误示例

```text
✅ 正确（ZIP 根直接是 manifest.json 与 ui/）
manifest.json
ui/index.html
ui/app.js
ui/styles.css
ui/icon.svg

❌ 错误 A：多包了一层文件夹
my-first-plugin/manifest.json        → 顶层 my-first-plugin/ 不在允许布局内
my-first-plugin/ui/index.html
（本质原因：把整个文件夹压成了 ZIP，而不是压文件夹里的内容）

❌ 错误 B：把源码仓库的辅助文件一起压进去
manifest.json
ui/index.html
README.md                            → 顶层条目不在允许布局内
tools/build_zip.py                   → 顶层条目不在允许布局内
tests/core.test.mjs                  → 顶层条目不在允许布局内
signature.json                       → 顶层条目不在允许布局内

❌ 错误 C：目录/路径不规范
ui\index.html                        → 反斜杠路径
ui/App.js + ui/app.js                → 仅大小写不同的重复条目
ui/CON.txt                           → Windows 保留名
ui/helper.py                         → 禁止的可执行扩展名

❌ 错误 D：入口与声明对不上
manifest: "entry": "index.html"      → 入口不在 ui/ 下
manifest: "entry": "ui/index.html"，包内只有 ui/Index.html → 入口文件不存在
```

打包时请用 `tools/build_zip.py` 这类只收集 `manifest.json` 与 `ui/**` 的脚本，而不是手动全选目录压缩。ZIP 根是否正确的快速判断：`python -m zipfile -l dist/my-first-plugin.zip` 的条目列表第一项应当是 `manifest.json`，而不是 `my-first-plugin/manifest.json`。

## 常见打包错误与修复

| 现象 | 典型原因 | 修复 |
|---|---|---|
| 提示顶层条目不合法 | ZIP 里多包了一层文件夹；把 `README.md`、`tools/`、`tests/`、`dist/`、`signature.json` 压了进去 | 只压 `manifest.json` 与 `ui/**`；用 `build_zip.py` 只收集这两部分 |
| 提示缺少 `manifest.json` | `manifest.json` 不在 ZIP 根（在子目录或被改名） | 把 `manifest.json` 放到 ZIP 最外层；文件名全小写 |
| 提示条目名非法 | 用了反斜杠、冒号、空段/`.` 段、尾点/尾空格、Windows 保留名或控制字符 | 路径统一写 `/`；避免 `CON`/`NUL` 等名称；用打包脚本生成条目名 |
| 提示绝对路径或路径穿越 | 条目名以 `/`/盘符开头，或包含 `..` | 使用相对包内路径，不带 `..` |
| 提示重复条目 | 重复条目；或 `ui/App.js` 与 `ui/app.js` 仅大小写不同；或重复 `manifest.json` | 删除重复文件；跨平台重名改用不同名字 |
| 提示禁止的可执行扩展名 | 把 `.py`/`.sh`/`.bat`/`.exe` 等辅助文件放进了 `ui/` 或 `logic/` | 辅助脚本放在源码 `tools/`，不要压进 ZIP |
| 提示不允许 `native/` 或 `server/` | 带了 `native/` 或 `server/` | 当前不支持原生或后台服务组件，删除这些目录 |
| 提示包或条目过大 | ZIP 超过 32 MiB；单文件解压后超过 64 MiB；总解压超过 128 MiB | 压缩图片/音频、删除无用资源；大文件改为按需加载的小资源 |
| 提示压缩比超限 | 单个条目压缩比超过 100×（大量重复文本、纯色大图等） | 减少重复内容；不要用极端压缩构造包 |
| 提示不支持的压缩方法 | 用了 Stored/Deflate 之外的压缩算法 | 用 `zipfile.ZIP_DEFLATED` 或 `ZIP_STORED` 重新打包 |
| 提示不允许符号链接 | 包里含符号链接（常见于从类 Unix 系统直接压缩） | 打包前把符号链接替换为真实文件 |
| 提示不允许加密条目 | 给 ZIP 设置了密码 | 重新生成无密码的 ZIP |
| 提示入口不在 `ui/` 下或入口文件不存在 | `entry` 写成 `index.html`、`app/index.html` 等，或 `entry` 与 ZIP 内条目大小写不一致 | `entry` 必须是 `ui/` 下真实存在的文件，例如 `ui/index.html` |
| 提示图标缺失、过大或格式不支持 | 声明了 icon 但没放文件、文件超 256 KiB、扩展名不支持 | 放入图标或删掉 `icon`；改用 `.svg/.png/.webp/.ico` 并压缩到 256 KiB 以内 |
| 提示 manifest 解析失败或字段不合法 | manifest 写了 `1.0` 这样的数字版本、编辑器加了 BOM、键重复，或字段类型/枚举/版本号/origins 不合规 | 版本号写字符串 `"1.0.0"`；另存为 UTF-8（无 BOM）；检查重复键；详见 [manifest.json 参考](manifest.md) |
| 提示 ZIP 损坏或无法读取 | ZIP 损坏、CRC 不符、声明大小与实际不符、不是 ZIP | 用新脚本重新打包；不要手工改 ZIP 字节 |

!!! note "隐藏文件与系统垃圾文件"
    `.DS_Store`、`Thumbs.db`、`desktop.ini`、`__pycache__/`、`__MACOSX/` 等不应进入 ZIP。它们通常不会让 ZIP 校验失败（除非命中路径/扩展名规则），但会在包里留下无用文件；打包脚本应主动跳过隐藏文件、`Thumbs.db` 等，`__MACOSX/` 是顶层目录，会被顶层规则拒绝。

!!! tip "客户端只显示通用提示，具体原因用自检定位"
    客户端「安装本地插件」对话框对校验失败只显示普通用户文案（如「插件包校验失败，请确认文件完整后重试」），不会直接展示细分分类。要定位具体原因，请运行 [构建、校验与测试](testing.md) 中的 `tools/check_plugin.py`，它按公开规则输出便于定位的分类标签，或对照本页与 [manifest.json 参考](manifest.md) 的规则。

相关页面：[manifest.json 参考](manifest.md) · [构建、校验与测试](testing.md) · [本地开发与安装](local-development.md) · [权限、安全与沙箱](permissions-and-security.md) · [发布与上下架](publishing.md)
