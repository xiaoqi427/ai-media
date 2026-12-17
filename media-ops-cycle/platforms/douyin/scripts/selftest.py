#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""douyin-ops-cycle 自检：结构、frontmatter、十一阶段、八角色、四门禁、模板与违规串。

仅使用 Python 标准库，只读本技能目录，不联网。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILL_NAME = "douyin-ops-cycle"
PLATFORM = "douyin"

STAGES = [
    "positioning", "trend-scan", "topic", "script", "packaging",
    "produce", "qa", "compliance", "publish-gate", "publish", "retro",
]
ROLE_IDS = [
    "content-planner", "script-writer", "packager", "producer",
    "qa-inspector", "compliance-checker", "publisher", "owner",
]
REQUIRED_FILES = [
    "SKILL.md",
    "config/flow-template.json",
    "config/roles.yaml",
    "config/gates.yaml",
    "references/00-platform.md",
    "references/01-account.md",
    "references/02-content.md",
    "references/03-packaging.md",
    "references/04-production.md",
    "references/05-publish.md",
    "references/06-data.md",
    "references/07-compliance.md",
    "references/08-vertical-publish.md",
    "references/knowledge-map.md",
    "references/platform-spec.md",
    "references/content-studio-contract.md",
    "templates/content-item.json",
    "templates/script.md",
    "templates/checklist.md",
    "templates/retro.md",
    "templates/hot-scan.md",
    "scripts/selftest.py",
    "tools/README.md",
    "tools/douyin-publish.mjs",
    "tools/douyin-vertical.py",
]
GATE_EXPECTATIONS = {
    "format": ("auto", None),
    "compliance": ("auto", None),
    "promotion": ("manual", "human:owner"),
    "publish": ("manual", "human:owner"),
}
ITEM_FIELDS = [
    "id", "title", "platform", "stage", "status", "owner_role",
    "account", "trend_scan", "content", "packaging", "production",
    "publish", "promotion", "gates", "handoffs", "updated_at",
]
TEMPLATE_NEEDLES = {
    "templates/script.md": ["3 秒", "钩子", "分镜", "CTA"],
    "templates/checklist.md": ["format", "compliance", "publish", "AI", "发布前硬门槛", "原生竖屏", "≤18", "3:4"],
    "templates/retro.md": ["24h", "72h", "7d", "可复用", "下一轮", "3 秒完播", "封面点击率", "条件完播"],
    "templates/hot-scan.md": ["扫描时间", "共性规律", "候选选题", "方法论增量"],
    "references/08-vertical-publish.md": ["横转竖", "gblur", "safe-margin", "--bg", "888×500", "3:4", "4:3", "#添加话题", "内容由AI生成", "BvM5FF", "publish-success-pending-readback", "回执"],
}
TOOLS_NEEDLES = ["自我进化", "每次执行", "只读", "不上传", "confirm", "douyin-publish.mjs"]
TOOL_NEEDLES = {
    "tools/douyin-publish.mjs": ["connectOverCDP", "--confirm", "setInputFiles", "#添加话题", "upload"],
    "tools/douyin-vertical.py": ["--overlay", "gblur", "--safe-margin", "--cover-at", "faststart", "dry-run"],
}
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".py", ".txt", ".mjs"}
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


def read_text(rel):
    try:
        return (SKILL_DIR / rel).read_text(encoding="utf-8")
    except OSError:
        return None


def load_json(rel):
    text = read_text(rel)
    if text is None:
        return None, "文件缺失或不可读"
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, str(exc)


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

    text = read_text("SKILL.md")
    fm = parse_frontmatter(text or "")
    check("frontmatter exists", fm is not None)
    if fm:
        check("skill name", fm.get("name") == SKILL_NAME, fm.get("name"))
        check("description present", bool(fm.get("description")))

    body = text or ""
    for stage in STAGES:
        check("stage " + stage, stage in body)
    check("owner publish gate", "human:owner" in body)

    gates_text = read_text("config/gates.yaml") or ""
    gates = parse_gates(gates_text)
    for gate, (mode, assignee) in GATE_EXPECTATIONS.items():
        block = gates.get(gate)
        check("gate " + gate, block is not None)
        if block is None:
            continue
        check("gate mode " + gate, "mode: " + mode in block, block)
        if assignee:
            check("gate assignee " + gate, "assignee: " + assignee in block, block)

    roles_text = read_text("config/roles.yaml") or ""
    check("role count", roles_text.count("- id:") == len(ROLE_IDS), roles_text.count("- id:"))
    for role in ROLE_IDS:
        check("role " + role, ("id: " + role) in roles_text)

    flow, flow_err = load_json("config/flow-template.json")
    check("flow json", flow is not None, flow_err)
    if flow:
        check("flow platform", flow.get("platform") == PLATFORM, flow.get("platform"))
        check("flow stages", flow.get("stages") == STAGES, flow.get("stages"))

    item, item_err = load_json("templates/content-item.json")
    check("item json", item is not None, item_err)
    if item:
        for field in ITEM_FIELDS:
            check("item field " + field, field in item)

    for rel, needles in TEMPLATE_NEEDLES.items():
        body_text = read_text(rel) or ""
        for needle in needles:
            check("needle " + rel + " :: " + needle, needle in body_text)

    tools_text = read_text("tools/README.md") or ""
    for needle in TOOLS_NEEDLES:
        check("tools needle " + needle, needle in tools_text)

    for rel, needles in TOOL_NEEDLES.items():
        tool_text = read_text(rel) or ""
        for needle in needles:
            check("tool needle " + rel + " :: " + needle, needle in tool_text)

    spec_text = read_text("references/platform-spec.md") or ""
    check("vertical spec", "1080×1920" in spec_text)
    check("spec native vertical", "原生竖屏" in spec_text)
    check("spec cover 3:4", "3:4 封面 1080×1440" in spec_text)
    check("spec title 18", "≤18 字" in spec_text)
    check("spec 3s metric", "3 秒完播率" in spec_text)
    for rel, needles in {
        "SKILL.md": ["发布前硬门槛（P0", "原生竖屏", "不要先砍时长", "只发一次"],
        "references/02-content.md": ["发布前硬门槛（P0", "不要先砍时长", "10–15 秒"],
        "references/03-packaging.md": ["1080×1440", "≤18", "同一承诺"],
        "references/06-data.md": ["每 100 次播放", "条件完播", "不要先砍时长", "3 秒完播率"],
    }.items():
        body_text = read_text(rel) or ""
        for needle in needles:
            check("p0 needle " + rel + " :: " + needle, needle in body_text)

    for path in iter_texts():
        body_text = read_text(str(path.relative_to(SKILL_DIR))) or ""
        rel = str(path.relative_to(SKILL_DIR))
        for label, needle in (
            ("scheme", SCHEME_PLAIN),
            ("scheme-tls", SCHEME_TLS),
            ("user-root", USER_ROOT),
            ("home-root", HOME_ROOT),
        ):
            check("no " + label + " in " + rel, needle not in body_text)

    print("")
    print("TOTAL %d  FAIL %d" % (total, len(failures)))
    if failures:
        print("FAILED: " + ", ".join(failures))
        return 1
    print("OK " + SKILL_NAME)
    return 0


if __name__ == "__main__":
    sys.exit(main())
