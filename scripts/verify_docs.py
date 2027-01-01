#!/usr/bin/env python3
"""YBBubble 插件开发文档的本地/CI 校验（仅标准库）。

检查：
1. mkdocs.yml 导航中引用的所有 Markdown 文件存在；
2. docs/**/*.md 的站内相对链接与图片目标存在；
3. 公开文档中不出现内部任务编号/本地绝对路径/内部管理员或部署标识；
4. 每页有 H1；禁止 TODO/FIXME 占位；
5. 关键导航文件均非空；
6. 内嵌 manifest 示例：扫描 ```json / ```yaml 围栏块，对 ```json 中形如 manifest 的对象
   （dict 且同时含 "id"、"apiVersion"、"entry"）按客户端公开规则校验；含注释等无法
   json.loads 的块跳过解析不误报。故意错误的反例可在代码块上方紧邻处加
   `<!-- verify-docs: allow-invalid-manifest -->` 豁免 manifest 字段规则；
7. OpenAPI 版本一致性：全站出现的 `OpenAPI <x.y.z>` 标注必须都是 1.49.0。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Iterator

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
MKDOCS = ROOT / "mkdocs.yml"
README = ROOT / "README.md"
CONTRIBUTING = ROOT / "CONTRIBUTING.md"

EXPECTED_OPENAPI_VERSION = "1.49.0"
ALLOW_INVALID_MANIFEST_MARKER = "verify-docs: allow-invalid-manifest"

CAPABILITY_VALUES = {
    "notify.send",
    "hotkey.global",
    "file.pickRead",
    "audio.play",
    "external.open",
}
PLATFORM_SCOPE_VALUES = {
    "platform.me.read",
    "platform.characters.read",
    "platform.esi.read",
}
EVENT_TOPIC_VALUES = {
    "voice.connection.changed",
    "voice.channel.changed",
    "voice.members.changed",
    "client.lifecycle",
}

SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
SAFE_IDENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

errors: list[str] = []
warnings: list[str] = []


def rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def is_safe_identifier(value: object, max_len: int) -> bool:
    if not isinstance(value, str) or not value.isascii():
        return False
    encoded = value.encode("utf-8")
    if not encoded or len(encoded) > max_len:
        return False
    if not SAFE_IDENT_RE.fullmatch(value):
        return False
    if ".." in value or value.endswith("."):
        return False
    return True


def is_valid_semver(value: object) -> bool:
    if not isinstance(value, str) or not value or len(value) > 128 or not value.isascii():
        return False
    return SEMVER_RE.fullmatch(value) is not None


def check_enum_list(value: object, allowed: set[str], field: str) -> list[str]:
    problems: list[str] = []
    if not isinstance(value, list):
        return [f"{field} 必须是字符串数组，实际为 {type(value).__name__}"]
    seen: set[object] = set()
    for index, item in enumerate(value):
        if not isinstance(item, str) or item not in allowed:
            problems.append(f"{field}[{index}] 不在允许值内：{item!r}")
        elif item in seen:
            problems.append(f"{field}[{index}] 重复声明：{item!r}")
        seen.add(item)
    return problems


def validate_manifest_example(obj: dict[str, object]) -> list[str]:
    problems: list[str] = []
    if obj.get("apiVersion") != "1.0":
        problems.append(f"apiVersion 必须为 \"1.0\"，实际为 {obj.get('apiVersion')!r}")
    if "version" in obj and not is_valid_semver(obj.get("version")):
        problems.append(f"version 若为 manifest 声明须符合 SemVer x.y.z(-pre)(+build) 且 ≤128 字符，实际为 {obj.get('version')!r}")
    if "id" in obj and not is_safe_identifier(obj.get("id"), 128):
        problems.append(
            f"id 非法（须 1–128 位 ASCII [A-Za-z0-9._-]、首字符字母/数字、不含 '..'、不以 '.' 结尾）：{obj.get('id')!r}"
        )

    if "capabilities" in obj:
        problems.extend(check_enum_list(obj["capabilities"], CAPABILITY_VALUES, "capabilities"))
    if "platformScopes" in obj:
        problems.extend(check_enum_list(obj["platformScopes"], PLATFORM_SCOPE_VALUES, "platformScopes"))
    if "events" in obj:
        problems.extend(check_enum_list(obj["events"], EVENT_TOPIC_VALUES, "events"))

    if "icon" in obj and obj["icon"] is not None:
        icon = obj["icon"]
        if not isinstance(icon, str) or not icon.startswith("ui/"):
            problems.append(f"icon 若为字符串必须以 'ui/' 开头，实际为 {icon!r}")

    if "surfaces" in obj:
        surfaces = obj["surfaces"]
        if not isinstance(surfaces, dict):
            problems.append("surfaces 若存在必须是对象")
        else:
            for kind in ("sidebar", "window", "overlay"):
                if kind not in surfaces:
                    continue
                items = surfaces[kind]
                if not isinstance(items, list):
                    problems.append(f"surfaces.{kind} 必须是数组")
                    continue
                seen_ids: set[str] = set()
                for index, item in enumerate(items):
                    label = f"surfaces.{kind}[{index}]"
                    if not isinstance(item, dict):
                        problems.append(f"{label} 必须是对象")
                        continue
                    sid = item.get("id")
                    if not is_safe_identifier(sid, 64):
                        problems.append(f"{label}.id 非法：{sid!r}")
                    elif sid in seen_ids:
                        problems.append(f"{label}.id 在同一 kind 内重复：{sid!r}")
                    else:
                        seen_ids.add(sid)

    if "hotkeys" in obj:
        hotkeys = obj["hotkeys"]
        if not isinstance(hotkeys, list):
            problems.append("hotkeys 若存在必须是数组")
        else:
            seen_hotkeys: set[str] = set()
            for index, item in enumerate(hotkeys):
                label = f"hotkeys[{index}]"
                if not isinstance(item, dict):
                    problems.append(f"{label} 必须是对象")
                    continue
                hid = item.get("id")
                if not is_safe_identifier(hid, 64):
                    problems.append(f"{label}.id 非法（须 1–64 位安全标识符）：{hid!r}")
                elif hid in seen_hotkeys:
                    problems.append(f"{label}.id 重复声明：{hid!r}")
                else:
                    seen_hotkeys.add(hid)
                if "default" in item and item["default"] is not None:
                    default = item["default"]
                    if (
                        not isinstance(default, str)
                        or not default.strip()
                        or len(default) > 64
                        or any(ord(ch) < 32 or ord(ch) == 127 for ch in default)
                    ):
                        problems.append(f"{label}.default 非法（须非空、≤64 字符、无控制字符）：{default!r}")
                if "purpose" in item and item["purpose"] is not None and not isinstance(item["purpose"], str):
                    problems.append(f"{label}.purpose 若存在必须是 string")

    return problems


FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def iter_fenced_blocks(text: str) -> Iterator[tuple[str, int, str, list[str]]]:
    lines = text.splitlines()
    in_fence = False
    fence_char = ""
    fence_len = 0
    buf: list[str] = []
    start_line = 0
    lang = ""
    prev_lines: list[str] = []
    for idx, line in enumerate(lines):
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            rest = match.group(2).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                buf = []
                start_line = idx + 1
                lang = rest.split()[0].lower() if rest else ""
                prev_lines = [item for item in lines[max(0, idx - 3) : idx] if item.strip()]
            elif marker[0] == fence_char and len(marker) >= fence_len and not rest:
                yield lang, start_line, "\n".join(buf), prev_lines
                in_fence = False
                buf = []
            continue
        if in_fence:
            buf.append(line)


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

# 7) embedded manifest examples in json fences (yaml fences scanned but not parsed: stdlib only)
manifest_checked = 0
manifest_exempted = 0
for f in md_files:
    text = f.read_text(encoding="utf-8")
    for lang, start_line, body, prev_lines in iter_fenced_blocks(text):
        if lang not in ("json", "yaml"):
            continue
        if lang != "json":
            continue
        try:
            parsed = json.loads(body)
        except ValueError:
            # 含 // 注释、省略号或截断片段等非纯 JSON 示例：按约定跳过解析，不误报。
            continue
        if isinstance(parsed, dict) and {"id", "apiVersion", "entry"}.issubset(parsed.keys()):
            exempt = any(ALLOW_INVALID_MANIFEST_MARKER in line for line in prev_lines)
            if exempt:
                manifest_exempted += 1
                continue
            manifest_checked += 1
            for problem in validate_manifest_example(parsed):
                errors.append(f"{rel(f)}:{start_line}: invalid manifest example -> {problem}")

# 8) OpenAPI version consistency across site
openapi_versions: list[str] = []
for f in scan_files:
    text = f.read_text(encoding="utf-8")
    for m in re.finditer(r"OpenAPI[\s*]+(\d+\.\d+\.\d+)", text):
        version = m.group(1)
        openapi_versions.append(version)
        if version != EXPECTED_OPENAPI_VERSION:
            line_no = text.count("\n", 0, m.start()) + 1
            errors.append(
                f"{rel(f)}:{line_no}: OpenAPI version {version} inconsistent with expected {EXPECTED_OPENAPI_VERSION}"
            )
if not openapi_versions:
    errors.append(f"no OpenAPI version marker found on site (expected {EXPECTED_OPENAPI_VERSION})")

print(f"docs: {len(md_files)} pages, nav: {len(nav_files)} entries")
print(
    f"manifest examples: {manifest_checked} checked, {manifest_exempted} exempted; "
    f"OpenAPI markers: {len(openapi_versions)} (expected {EXPECTED_OPENAPI_VERSION})"
)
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
