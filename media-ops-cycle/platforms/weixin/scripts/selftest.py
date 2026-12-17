#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""weixin-ops-cycle 平台模块自检：结构、frontmatter、双线阶段、门禁、角色、模板与禁用串。

仅使用 Python 标准库，只读本模块与顶层微信技能，不联网。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILL_NAME = "weixin-ops-cycle"
PLATFORM = "weixin"
DEEP_DIR = SKILL_DIR

STAGES = [
    "positioning", "trend-scan", "topic", "script", "packaging",
    "produce", "qa", "compliance", "publish-gate", "publish", "retro",
]
FORMS = ["video", "article", "both"]
ROLE_IDS = [
    "content-planner", "script-writer", "packager", "producer",
    "qa-inspector", "compliance-checker", "publisher", "owner",
]
REQUIRED_FILES = [
    "SKILL.md",
    "config/flow-template.json",
    "config/gates.yaml",
    "config/roles.yaml",
    "references/platform-spec.md",
    "references/source-map.md",
    "references/content-studio-contract.md",
    "templates/content-item.json",
    "templates/script.md",
    "templates/article-outline.md",
    "templates/checklist.md",
    "templates/retro.md",
    "templates/hot-scan.md",
    "tools/README.md",
    "scripts/selftest.py",
]
DEEP_FILES = [
    "SKILL.md",
    "references/platform-spec.md",
    "references/content-studio-contract.md",
    "templates/publish-plan.json",
    "templates/article-plan.json",
    "tools/weixin-prep.py",
]
GATE_EXPECTATIONS = {
    "format": ("auto", None),
    "compliance": ("auto", None),
    "promotion": ("manual", "human:owner"),
    "publish": ("manual", "human:owner"),
}
ITEM_FIELDS = [
    "id", "title", "platform", "form", "stage", "status", "owner_role",
    "account", "trend_scan", "content", "packaging", "production",
    "publish", "promotion", "gates", "handoffs", "updated_at",
]
TEMPLATE_NEEDLES = {
    "templates/script.md": ["0–3 秒", "钩子", "分镜", "CTA", "AI 声明"],
    "templates/checklist-video.md": ["发布前硬门槛", "原生竖屏", "3:4 封面", "只发一次", "3 秒完播率", "条件完播"],
    "templates/article-outline.md": ["搜索意图", "摘要", "小标题", "可执行清单", "原创"],
    "templates/checklist.md": ["format", "compliance", "publish", "AI", "原创"],
    "templates/retro.md": ["24h", "72h", "7d", "可复用", "下一轮"],
    "templates/hot-scan.md": ["扫描时间", "共性规律", "候选选题", "方法论增量"],
    "references/platform-spec.md": ["1080×1920", "2.35:1", "1080×1440", "64 字", "120 字"],
    "references/content-studio-contract.md": ["content-studio/weixin", "publish-plan.json", "article-plan.json", "human:owner"],
    "references/source-map.md": ["2026-12-14", "未获取", "不编造", "以页面为准"],
    "references/04-video-production.md": ["深色排版框 v3", "--text-max-width 840", "888×500", "--safe-margin 96"],
    "references/14-sph-web-ops.md": ["openDeleteDialog", "hidePicker", "pageSize", "--text-max-width 840"],
}
TOOLS_NEEDLES = ["每次执行", "--confirm", "不上传", "不点最终发布", "weixin-prep.py", "video", "article"]
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".py", ".txt"}
SKIP_DIRS = {"__pycache__", ".git", "node_modules"}

# 违规串在运行时拼接，避免自检脚本命中自身。
SCHEME_PLAIN = "http" + "://"
SCHEME_TLS = "https" + "://"
USER_ROOT = "/" + "Users" + "/"
HOME_ROOT = "/" + "home" + "/"

failures = []
total = 0


def check(label, ok, detail=""):
    global total
    total += 1
    if ok:
        print("PASS  " + label)
    else:
        print("FAIL  " + label + " :: " + str(detail))
        failures.append(label)


def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def parse_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    data = {}
    for raw in lines[1:]:
        if raw.strip() == "---":
            return data
        if not raw.strip() or raw.lstrip().startswith("#") or ":" not in raw:
            continue
        if len(raw) - len(raw.lstrip(" ")) > 0:
            continue
        key, value = raw.strip().split(":", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        data[key.strip()] = value
    return None


def parse_gates(text):
    gates = {}
    current = None
    in_gates = False
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.strip() == "gates:":
            in_gates = True
            continue
        if not in_gates:
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if indent == 0:
            in_gates = False
            current = None
            continue
        if indent == 2 and stripped.endswith(":"):
            current = stripped[:-1]
            gates[current] = ""
            continue
        if current and indent >= 4:
            gates[current] += stripped + "\n"
    return gates


def iter_texts():
    for path in SKILL_DIR.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        yield path


def main():
    if not SKILL_DIR.is_dir():
        print("FAIL  skill dir missing")
        return 1

    for rel in REQUIRED_FILES:
        check("file " + rel, (SKILL_DIR / rel).is_file())

    for rel in DEEP_FILES:
        check("deep file " + rel, (DEEP_DIR / rel).is_file())

    deep_skill = read_text(DEEP_DIR / "SKILL.md") or ""
    check("deep skill has 视频号", "视频号" in deep_skill)
    check("deep skill has 公众号", "公众号" in deep_skill)

    text = read_text(SKILL_DIR / "SKILL.md") or ""
    fm = parse_frontmatter(text)
    check("frontmatter exists", fm is not None)
    if fm:
        check("skill name", fm.get("name") == SKILL_NAME, fm.get("name"))
        check("description present", bool(fm.get("description")))
        check("status active", fm.get("status") == "active", fm.get("status"))
        check("layer", fm.get("layer") == "01-value-loops", fm.get("layer"))

    for stage in STAGES:
        check("stage " + stage, stage in text)
    for form in FORMS:
        check("form " + form, "`" + form + "`" in text)
    check("owner publish gate", "human:owner" in text)
    check("prep tool linked", "tools/weixin-prep.py" in text)

    gates_text = read_text(SKILL_DIR / "config/gates.yaml") or ""
    gates = parse_gates(gates_text)
    for gate, (mode, assignee) in GATE_EXPECTATIONS.items():
        block = gates.get(gate)
        check("gate " + gate, block is not None)
        if block is None:
            continue
        check("gate mode " + gate, "mode: " + mode in block, block)
        if assignee:
            check("gate assignee " + gate, "assignee: " + assignee in block, block)

    roles_text = read_text(SKILL_DIR / "config/roles.yaml") or ""
    check("role count", roles_text.count("- id:") == len(ROLE_IDS), roles_text.count("- id:"))
    for role in ROLE_IDS:
        check("role " + role, ("id: " + role) in roles_text)

    try:
        flow = json.loads((SKILL_DIR / "config/flow-template.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        flow = None
        check("flow json", False, exc)
    else:
        check("flow json", True)
    if flow:
        check("flow platform", flow.get("platform") == PLATFORM, flow.get("platform"))
        check("flow stages", flow.get("stages") == STAGES, flow.get("stages"))
        check("flow forms", flow.get("content_forms") == FORMS, flow.get("content_forms"))

    try:
        item = json.loads((SKILL_DIR / "templates/content-item.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        item = None
        check("item json", False, exc)
    else:
        check("item json", True)
    if item:
        for field in ITEM_FIELDS:
            check("item field " + field, field in item)
        check("item platform", item.get("platform") == PLATFORM, item.get("platform"))

    for rel, needles in TEMPLATE_NEEDLES.items():
        body = read_text(SKILL_DIR / rel) or ""
        for needle in needles:
            check("needle " + rel + " :: " + needle, needle in body)

    tools_text = read_text(SKILL_DIR / "tools/README.md") or ""
    for needle in TOOLS_NEEDLES:
        check("tools needle " + needle, needle in tools_text)

    for rel, needles in {
        "SKILL.md": ["发布前硬门槛（P0", "原生竖屏", "只发一次", "不要先砍时长", "3 秒两段漏斗"],
        "references/02-video-content.md": ["发布前硬门槛（P0", "不要先砍时长", "10–15 秒", "原生竖屏"],
        "references/03-video-packaging.md": ["同一承诺", "1080×1440", "旧品牌名"],
        "references/07-data.md": ["3 秒两段漏斗", "每 100 次播放", "条件完播", "不要先砍时长"],
    }.items():
        body = read_text(SKILL_DIR / rel) or ""
        for needle in needles:
            check("p0 needle " + rel + " :: " + needle, needle in body)

    for path in iter_texts():
        body = read_text(path) or ""
        rel = str(path.relative_to(SKILL_DIR))
        for label, needle in (
            ("scheme", SCHEME_PLAIN),
            ("scheme-tls", SCHEME_TLS),
            ("user-root", USER_ROOT),
            ("home-root", HOME_ROOT),
        ):
            check("no " + label + " in " + rel, needle not in body)

    print("")
    print("TOTAL %d  FAIL %d" % (total, len(failures)))
    if failures:
        print("FAILED: " + ", ".join(failures))
        return 1
    print("OK " + SKILL_NAME + " platform module")
    return 0


if __name__ == "__main__":
    sys.exit(main())
