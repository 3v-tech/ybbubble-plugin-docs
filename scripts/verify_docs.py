#!/usr/bin/env python3
"""YBBubble 插件开发文档的本地/CI 校验（仅标准库）。

检查：
1. mkdocs.yml 导航中引用的所有 Markdown 文件存在；
2. docs/**/*.md 的站内相对链接与图片目标存在；
3. 公开文档中不出现内部任务编号/本地绝对路径/内部管理员或部署标识；
4. 每页有 H1；禁止 TODO/FIXME 占位；
5. 关键导航文件均非空。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
MKDOCS = ROOT / "mkdocs.yml"
README = ROOT / "README.md"
CONTRIBUTING = ROOT / "CONTRIBUTING.md"

errors: list[str] = []
warnings: list[str] = []


def rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


# 1) nav files referenced from mkdocs.yml
mk = MKDOCS.read_text(encoding="utf-8")
nav_files = re.findall(r":\s*([A-Za-z0-9_./-]+\.md)\s*$", mk, re.M)
nav_files = list(dict.fromkeys(nav_files))
if not nav_files:
    errors.append("mkdocs.yml: no nav Markdown files found")
for name in nav_files:
    p = DOCS / name
    if not p.is_file():
        errors.append(f"nav file missing: docs/{name}")
    elif p.stat().st_size < 80:
        errors.append(f"nav file too small: docs/{name} ({p.stat().st_size} B)")

md_files = sorted(DOCS.rglob("*.md"))
if len(md_files) < 10:
    errors.append(f"expected >=10 docs pages, found {len(md_files)}")

# 2) local links and images in docs
link_re = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
in_fence = re.compile(r"^\s*(```|~~~)")
for f in md_files:
    text = f.read_text(encoding="utf-8")
    in_code = False
    for lineno, line in enumerate(text.splitlines(), 1):
        if in_fence.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        for m in link_re.finditer(line):
            target = m.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            if target.startswith("/"):
                warnings.append(f"{rel(f)}:{lineno}: absolute site link not checked: {target}")
                continue
            resolved = (f.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"{rel(f)}:{lineno}: broken link -> {target}")
            elif resolved.is_dir():
                errors.append(f"{rel(f)}:{lineno}: link points to directory -> {target}")

# 3) forbidden public-doc markers / internal leakage
FORBIDDEN = [
    (r"\bSW-\d{1,3}\b", "internal task id (SW-xx)"),
    (r"\bP0-[A-Z]", "internal task/plan id (P0-...)"),
    (r"\bWave\s*\d", "internal wave report"),
    (r"gitee|Gitee|GITEE", "Gitee reference (docs are hosted on GitHub)"),
    (r"\bwiki\b|Wiki", "Wiki deployment/reference is not part of these docs"),
    (r"\bEd25519\b|platform_signature|manifest_sha256|package_sha256", "internal signing/hash implementation detail"),
    (r"/api/v1/plugins/admin", "internal admin API path"),
    (r"\bEIMS\b|\bSSO\b", "internal identity/SSO implementation detail"),
    (r"VERSION_EXISTS", "internal admin-side error code"),
    (r"白名单", "prefer 允许清单/允许列表; avoid allowlist wording"),
    (r"D:[\\/]vvv", "local absolute path D:\\vvv"),
    (r"C:[\\/]Users", "local absolute path C:\\Users"),
    (r"local-e2e", "local e2e/test workspace name"),
    (r"admin_access\.py", "internal admin allowlist module"),
    (r"ybb_plugins_admin_session", "internal admin cookie name"),
    (r"admin\_sso|router_admin_web\.py", "internal admin SSO module"),
    (r"manager\.py|service_market\.py|package\.py", "internal source filename reference"),
    (r"TODO|FIXME|TBD\b", "placeholder TODO/FIXME/TBD"),
]
scan_files = md_files + [README, CONTRIBUTING]
for f in scan_files:
    text = f.read_text(encoding="utf-8")
    for pattern, label in FORBIDDEN:
        for m in re.finditer(pattern, text, re.I):
            line_no = text.count("\n", 0, m.start()) + 1
            snippet = text.splitlines()[line_no - 1].strip()[:140]
            errors.append(f"{rel(f)}:{line_no}: forbidden marker [{label}]: {snippet}")

# 4) H1 + non-empty page checks
for f in md_files:
    text = f.read_text(encoding="utf-8")
    if not re.search(r"^#\s+\S", text, re.M):
        errors.append(f"{rel(f)}: missing H1")
    if len(text) < 300:
        warnings.append(f"{rel(f)}: short page ({len(text)} chars)")

# 5) README / CONTRIBUTING existence
for p in (README, CONTRIBUTING):
    if not p.is_file():
        errors.append(f"missing required file: {rel(p)}")

# 6) mkdocs needs every md in nav only (extra pages allowed but report)
known = {str(DOCS / n) for n in nav_files}
for f in md_files:
    if str(f) not in known:
        warnings.append(f"{rel(f)}: not in mkdocs nav")

print(f"docs: {len(md_files)} pages, nav: {len(nav_files)} entries")
if warnings:
    print(f"warnings: {len(warnings)}")
    for w in warnings[:30]:
        print("  WARN  " + w)
if errors:
    print(f"ERRORS: {len(errors)}")
    for e in errors[:80]:
        print("  ERROR " + e)
    sys.exit(1)
print("verify_docs: OK")
