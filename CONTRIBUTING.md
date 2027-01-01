# 文档贡献规范

感谢参与 YBBubble 插件开发文档。本仓库面向插件开发者，准确、克制、可执行为第一原则。

## 改哪里

| 你要改的内容 | 对应位置 |
|---|---|
| 入门/本地开发/测试/包结构/manifest/界面驻留区 | `docs/guide/` 对应页面 |
| Host Bridge API、平台只读 API | `docs/reference/host-bridge.md`、`docs/reference/platform-api.md` |
| 权限/安全、发布与上下架、样例、排障、FAQ | `docs/guide/` 对应页面 |
| 首页/导航/变更记录 | `docs/index.md`、`mkdocs.yml`、`docs/changelog.md` |

## 准确性要求

1. **以当前公开行为与官方样例为准**：客户端中可观察到的插件安装/运行表现、官方样例（<https://github.com/3v-tech/ybbubble-plugin-sample>）以及公开平台接口的调用结果。不要在文档里推测或编造未公开的实现。
2. **不写未实现/未核实的 API**：方法名、参数、返回、错误码、限额必须能用公开契约或官方样例验证；不确定的宁可不写。
3. **发布政策口径**（作者视角）：官方市场只由 YBBubble 官方团队上传与管理，外部作者没有个人上传/自助上架；本地安装（本地 ZIP / 远端 URL）未签名、来源徽标显示「未认证」并需强风险确认；官方市场插件由平台签名、显示「已认证」；上架/下架按整个插件处理，作者如需上架、更新、下架或删除请联系官方团队。
4. **示例必须符合公开规则**：静态 HTML/CSS/JS、无 inline script、无远程脚本/样式/字体、资源相对路径；ZIP 只含根 `manifest.json` + `ui/**`（`logic/**` 预留、当前不执行）；严格遵守公开的大小/路径/命名限制。
5. **每页更新「最后核对」日期**，并在 `docs/changelog.md` 追加一行说明；全站 OpenAPI 版本标注保持一致（当前 `1.49.0`）。
6. **内嵌 manifest 示例须通过校验**：文档中 ```json 代码块里同时含 `"id"`、`"apiVersion"`、`"entry"` 的对象会按客户端公开规则做严格校验（`apiVersion`、SemVer、`id`、能力与 scope / topic 枚举去重、`icon`、`surfaces` 同 kind `id` 唯一、热键 `id` 等）。故意展示错误的反例请在代码块上方紧邻一行加 `<!-- verify-docs: allow-invalid-manifest -->` 豁免，并写明错误原因。

## 公开边界（不要写入）

- 内部任务/阶段编号、提交记录、测试数量、验收或审计数据、内部工作文档/源码路径；
- 管理员账号/名单、登录/会话细节、内部管理后台的实现与操作细节；
- 平台内部实现细节：数据库/迁移、内部服务与脚本、环境变量、内部签名/验签算法与字段、内部日志/审计字段；
- 内部部署/基础设施信息、密钥/凭据、测试账号、内部临时路径；
- 旧开发者中心、自签上传、认证申请、通知等已不适用机制（可在 FAQ/变更记录中简短说明「不提供/已不适用」）。

`scripts/verify_docs.py` 会扫描部分禁用词/内部路径；人工评审仍需把关。发现疑似内部信息请勿合入，并联系维护者确认公开口径。

## 风格

- 面向插件开发者、中文、直接可操作；先给结论/步骤，再给解释。
- 每页顶部一句说明 + `适用版本 / 最后核对`。
- 代码块标语言；文件/方法/字段用反引号；表格用于字段/能力/错误码。
- 站内链接使用同仓库 `.md` 相对路径；不要断链；不要引用仅内部可访问的链接或资源。
- 避免营销词、空话、过度承诺；限制/未实现项明确标注。

## 本地检查

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\verify_docs.py
.\.venv\Scripts\python.exe -m mkdocs build --strict
```

Linux/macOS 将 `.\.venv\Scripts\python.exe` 换成 `.venv/bin/python` 即可。提交前必须保证以上两步通过。

## 提交与评审

- 通过 GitHub Pull Request 提交到 `main`；一个主题一个 PR，标题简洁。
- 涉及接口/清单/政策变更：先确认对应公开行为已生效；在 PR 描述附依据（官方样例、公开文档或实测结果），并同步 `docs/changelog.md`。
- 不提交构建产物 `site/`、`.venv/`、缓存文件；不手改生成产物。
- 合并到 `main` 后由 GitHub Actions 自动校验、构建并部署 GitHub Pages；PR 只校验不发布。
