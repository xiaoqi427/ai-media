#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xhs-ops-cycle 自检：结构、frontmatter、九阶段、角色、门禁、工作项模板与违规串。

仅使用 Python 标准库，只读本技能目录，不联网。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILL_NAME = "xhs-ops-cycle"
PLATFORM = "xiaohongshu"
EXTRA_TEMPLATE = "templates/note.md"

STAGES = [
    "positioning", "topic", "draft", "packaging", "compliance",
    "publish-gate", "data", "retro", "iterate",
]
ROLE_IDS = [
    "content-planner", "content-writer", "packager",
    "compliance-checker", "owner",
]
ASSIGNABLE_TYPES = {"role:bot", "worker", "human:owner"}
CONTENT_STATUSES = [
    "draft", "in-progress", "ready-for-publish",
    "published", "measured", "archived",
]
REQUIRED_FILES = [
    "SKILL.md",
    "config/flow-template.json",
    "config/roles.yaml",
    "config/gates.yaml",
    "references/platform-spec.md",
    "references/content-studio-contract.md",
    "references/content-quality.md",
    "references/publish-automation.md",
    "templates/content-item.json",
    "templates/checklist.md",
    "templates/quality-review.md",
    "templates/publish-profile.example.json",
    EXTRA_TEMPLATE,
    "scripts/selftest.py",
    "scripts/publish_preflight.py",
]
TOOL_FILES = [
    "tools/README.md",
    "tools/cdp-client.mjs",
    "tools/cdp.mjs",
    "tools/cdp-find-eval.mjs",
    "tools/cdp-newtab.mjs",
    "tools/cdp-ax-click.mjs",
    "tools/xhs-note-cards.mjs",
    "tools/xhs-note-action.mjs",
    "tools/xhs-edit-dump.mjs",
    "tools/xhs-set-visibility.mjs",
    "tools/pw-cdp.mjs",
    "tools/xhs-editor-patch.mjs",
]
KNOWLEDGE_FILES = [
    "references/knowledge-map.md",
    "references/00-platform.md",
    "references/01-positioning.md",
    "references/02-content.md",
    "references/03-traffic.md",
    "references/04-private-domain.md",
    "references/05-monetization.md",
    "references/06-growth.md",
    "references/07-compliance.md",
    "playbooks/launch-30d.md",
    "playbooks/viral-note.md",
    "playbooks/private-domain.md",
    "playbooks/first-money.md",
    "playbooks/account-audit.md",
    "templates/positioning-canvas.md",
    "templates/note-brief.md",
    "templates/title-cover-pack.md",
    "templates/rfm-matrix.md",
    "templates/compliance-wordlist.md",
    "templates/ai-prompt-pack.md",
    "chapters/01-value-and-positioning.md",
    "chapters/02-persona-and-differentiation.md",
    "chapters/03-content-and-ai.md",
    "chapters/04-traffic.md",
    "chapters/05-private-domain.md",
    "chapters/06-lifecycle.md",
    "chapters/07-monetization.md",
    "chapters/08-growth.md",
    "references/glossary.md",
    "references/patterns.md",
    "references/cheatsheet.md",
]
ITEM_FIELDS = [
    "id", "title", "platform", "stage", "status", "owner_role",
    "inputs", "outputs", "gates", "handoffs", "updated_at",
]
GATE_EXPECTATIONS = {
    "format": ("auto", "block"),
    "quality": ("auto", "block"),
    "compliance": ("auto", "block"),
    "publish-preflight": ("auto", "block"),
    "publish": ("manual", "block"),
}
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


def strip_scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_inline_list(value):
    value = value.strip()
    if not (value.startswith("[") and value.endswith("]")):
        return [strip_scalar(value)] if value else []
    inner = value[1:-1].strip()
    if not inner:
        return []
    return [strip_scalar(item) for item in inner.split(",")]


def parse_roles(text):
    roles = []
    current = None
    in_roles = False
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        if indent == 0:
            in_roles = line == "roles:"
            continue
        if not in_roles:
            continue
        if line.startswith("- "):
            if current is not None:
                roles.append(current)
            current = {}
            line = line[2:].strip()
        if current is None or ":" not in line:
            continue
        key, value = line.split(":", 1)
        current[key.strip()] = value.strip()
    if current is not None:
        roles.append(current)
    for role in roles:
        for key in ("inputs", "outputs", "assignable_types"):
            if key in role:
                role[key] = parse_inline_list(role[key])
    return roles


def parse_gates(text):
    gates = {}
    current = None
    in_gates = False
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        if indent == 0:
            in_gates = line == "gates:"
            current = None
            continue
        if not in_gates:
            continue
        if indent == 2 and line.endswith(":") and " " not in line[:-1]:
            current = line[:-1].strip()
            gates[current] = {}
            continue
        if current and ":" in line:
            key, value = line.split(":", 1)
            gates[current][key.strip()] = strip_scalar(value)
    return gates


def parse_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    data = {}
    parent = None
    for raw in lines[1:]:
        if raw.strip() == "---":
            return data
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if ":" not in raw:
            continue
        key, value = raw.strip().split(":", 1)
        key = key.strip()
        value = strip_scalar(value)
        if indent == 0:
            parent = key if value == "" else None
            data[key] = {} if value == "" else value
        elif parent:
            data[parent][key] = value
    return None


def check_structure():
    for rel in REQUIRED_FILES:
        path = SKILL_DIR / rel
        check("文件存在 " + rel, path.is_file() and path.stat().st_size > 0)


def check_tools():
    for rel in TOOL_FILES:
        path = SKILL_DIR / rel
        check("工具文件存在 " + rel, path.is_file() and path.stat().st_size > 0)
    skill = read_text("SKILL.md") or ""
    check("SKILL.md 含工具脚本章节", "工具脚本（tools/）" in skill)
    check("SKILL.md 含自我进化章节", "自我进化（每次实操后必做）" in skill)
    readme = read_text("tools/README.md") or ""
    for token in ("默认只读", "--confirm", "不代登录", "不保存凭据",
                  "每次实操后", "按钮映射", "edit / delete / data / person / pin",
                  "Playwright", "editorView", "不点发布"):
        check("tools/README.md 含 " + token, token in readme)
    patch = read_text("tools/xhs-editor-patch.mjs") or ""
    check("xhs-editor-patch.mjs 默认 dry-run", "dry-run" in patch)
    check("xhs-editor-patch.mjs 不点发布/更新", "never clicks 发布/更新" in patch)


def check_audit_playbook():
    audit = read_text("playbooks/account-audit.md") or ""
    for token in ("默认只读", "L0–L7", "只隐藏不删除", "需要 Owner 决定", "不绕过平台限制"):
        check("account-audit.md 含 " + token, token in audit)


def check_knowledge():
    for rel in KNOWLEDGE_FILES:
        path = SKILL_DIR / rel
        check("知识层文件存在 " + rel, path.is_file() and path.stat().st_size > 0)
    skill = read_text("SKILL.md") or ""
    check("SKILL.md 含知识层章节", "知识层（分层加载）" in skill)
    check("SKILL.md 引用 knowledge-map", "references/knowledge-map.md" in skill)
    for rel in ("references/00-platform.md", "references/07-compliance.md"):
        body = read_text(rel) or ""
        check(rel + " 含检查单", "检查单" in body)
    check("SKILL.md 含主题深读", "主题深读（chapters/）" in skill)
    for rel in [r for r in KNOWLEDGE_FILES if r.startswith("chapters/")]:
        body = read_text(rel) or ""
        check(rel + " 含检查单", "检查单" in body)
        check(rel + " 含关联", "## 关联" in body)


def check_frontmatter():
    text = read_text("SKILL.md") or ""
    data = parse_frontmatter(text)
    check("SKILL.md 含 frontmatter", isinstance(data, dict))
    if not isinstance(data, dict):
        return
    check("frontmatter name 与目录一致", data.get("name") == SKILL_NAME, data.get("name"))
    desc = str(data.get("description") or "")
    check("description 含触发词与技能名", "触发" in desc and SKILL_NAME in desc, desc[:80])
    metadata = data.get("metadata") or {}
    check("metadata.author 存在", bool(metadata.get("author")), metadata)
    check("frontmatter status 为 draft", data.get("status") == "draft", data.get("status"))
    check("frontmatter layer 为 01-value-loops", data.get("layer") == "01-value-loops", data.get("layer"))


def check_roles():
    text = read_text("config/roles.yaml") or ""
    roles = parse_roles(text)
    ids = [role.get("id") for role in roles]
    check("roles.yaml 可解析出角色", bool(roles), len(roles))
    check("roles 恰好 5 个", len(roles) == 5, len(roles))
    check("角色 id 与约定一致", ids == ROLE_IDS, ids)
    for role in roles:
        rid = role.get("id", "?")
        for field in ("name", "responsibility", "handoff", "default_assignee"):
            check("角色 " + str(rid) + " 含 " + field, bool(role.get(field)))
        for field in ("inputs", "outputs", "assignable_types"):
            value = role.get(field)
            check(
                "角色 " + str(rid) + " 含 " + field,
                isinstance(value, list) and bool(value),
                value,
            )
        types = role.get("assignable_types") or []
        check(
            "角色 " + str(rid) + " 可指派类型合法",
            bool(types) and set(types) <= ASSIGNABLE_TYPES,
            types,
        )
    owner = next((role for role in roles if role.get("id") == "owner"), {})
    check(
        "owner 仅可指派 human:owner",
        owner.get("assignable_types") == ["human:owner"],
        owner.get("assignable_types"),
    )
    return set(ids)


def check_gates():
    gates = parse_gates(read_text("config/gates.yaml") or "")
    for name, (mode, on_fail) in GATE_EXPECTATIONS.items():
        gate = gates.get(name) or {}
        check("gates.yaml 含 " + name + " 门", bool(gate), list(gates))
        check(
            name + " 门为 " + mode + "/" + on_fail,
            gate.get("mode") == mode and gate.get("on_fail") == on_fail,
            gate,
        )
    publish = gates.get("publish") or {}
    check(
        "publish 门 assignee 为 human:owner",
        publish.get("assignee") == "human:owner",
        publish.get("assignee"),
    )


def check_flow_template(role_ids):
    data, error = load_json("config/flow-template.json")
    check("flow-template.json 可解析", isinstance(data, dict), error)
    if not isinstance(data, dict):
        return
    stages = data.get("stages")
    check("flow-template 含 stages 数组", isinstance(stages, list), type(stages).__name__)
    if not isinstance(stages, list):
        return
    ids = [stage.get("id") for stage in stages if isinstance(stage, dict)]
    check("九阶段齐全且顺序正确", ids == STAGES, ids)
    stage_roles = []
    for stage in stages:
        if not isinstance(stage, dict):
            check("阶段项为对象", False, repr(stage))
            continue
        sid = stage.get("id", "?")
        for field in ("title", "role", "entry", "exit", "gate"):
            check("阶段 " + str(sid) + " 含 " + field, bool(stage.get(field)), stage.get(field))
        gate = stage.get("gate") if isinstance(stage.get("gate"), dict) else {}
        for field in ("name", "mode", "on_fail"):
            check("阶段 " + str(sid) + " gate 含 " + field, bool(gate.get(field)), gate.get(field))
        stage_roles.append(stage.get("role"))
        check(
            "阶段 " + str(sid) + " 角色在 roles.yaml 中",
            stage.get("role") in role_ids,
            stage.get("role"),
        )
        expected = GATE_EXPECTATIONS.get(gate.get("name"))
        check(
            "阶段 " + str(sid) + " 门禁取值与 gates.yaml 一致",
            expected is not None
            and (gate.get("mode"), gate.get("on_fail")) == expected,
            gate,
        )
    check("五个角色均被阶段引用", set(stage_roles) == set(ROLE_IDS), sorted(set(stage_roles)))
    publish = next(
        (s for s in stages if isinstance(s, dict) and s.get("id") == "publish-gate"),
        None,
    )
    check("存在 publish-gate 阶段", publish is not None)
    if publish:
        gate = publish.get("gate") or {}
        check(
            "publish gate 为 manual/block",
            gate.get("name") == "publish"
            and gate.get("mode") == "manual"
            and gate.get("on_fail") == "block",
            gate,
        )
        check("publish-gate 负责角色为 owner", publish.get("role") == "owner", publish.get("role"))
    packaging = next(
        (s for s in stages if isinstance(s, dict) and s.get("id") == "packaging"),
        None,
    )
    check("存在 packaging 阶段", packaging is not None)
    if packaging:
        gate = packaging.get("gate") or {}
        check(
            "packaging gate 为 quality/auto/block",
            gate.get("name") == "quality"
            and gate.get("mode") == "auto"
            and gate.get("on_fail") == "block",
            gate,
        )


def check_content_item():
    data, error = load_json("templates/content-item.json")
    check("content-item.json 可解析", isinstance(data, dict), error)
    if not isinstance(data, dict):
        return
    missing = [field for field in ITEM_FIELDS if field not in data]
    check("content-item 字段齐全", not missing, missing)
    check("content-item platform 正确", data.get("platform") == PLATFORM, data.get("platform"))
    check("content-item stage 合法", data.get("stage") in STAGES, data.get("stage"))
    check("content-item status 合法", data.get("status") in CONTENT_STATUSES, data.get("status"))


def iter_text_files():
    for path in sorted(SKILL_DIR.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        yield path


def check_forbidden():
    hits = []
    for path in iter_text_files():
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for needle in (SCHEME_PLAIN, SCHEME_TLS, USER_ROOT, HOME_ROOT):
                if needle in line:
                    hits.append(str(path.relative_to(SKILL_DIR)) + ":" + str(number))
    check("无 URL、工作区绝对路径等违规串", not hits, "; ".join(hits[:8]))


def check_quality():
    text = read_text("references/content-quality.md") or ""
    for token in ("钩子", "目标读者", "差异化", "具体度", "视觉", "可收藏", "CTA", "≥4"):
        check("content-quality.md 含 " + token, token in text)
    review = read_text("templates/quality-review.md") or ""
    check("quality-review 含评分表与门槛", "评分" in review and "≥4" in review)


def check_publish_automation():
    runbook = read_text("references/publish-automation.md") or ""
    for token in ("默认不点", "base64", "ClipboardEvent", "type_text",
                  "hash16", "笔记含AI合成内容", "publish_preflight.py",
                  "停在发布按钮", "profile.json", "发布后修订",
                  "editorView", "更新成功", "xhs-editor-patch.mjs"):
        check("publish-automation.md 含 " + token, token in runbook)
    skill = read_text("SKILL.md") or ""
    check("SKILL.md 含发布自动化章节", "发布自动化（publish-assist" in skill)
    check("SKILL.md 引用预检脚本", "publish_preflight.py" in skill)
    checklist = read_text("templates/checklist.md") or ""
    check("checklist 含 AI 声明项", "笔记含AI合成内容" in checklist)
    check("checklist 含发布预检门", "publish_preflight.py" in checklist)
    spec = read_text("references/platform-spec.md") or ""
    check("platform-spec 含 AI 声明要求", "笔记含AI合成内容" in spec)
    gates = parse_gates(read_text("config/gates.yaml") or "")
    preflight_gate = gates.get("publish-preflight") or {}
    check(
        "publish-preflight 门为 auto/block 且 optional",
        preflight_gate.get("mode") == "auto"
        and preflight_gate.get("on_fail") == "block"
        and preflight_gate.get("optional") == "true",
        preflight_gate,
    )


def check_preflight_fixture():
    import struct
    import tempfile

    module = None
    try:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "publish_preflight_under_test", SKILL_DIR / "scripts" / "publish_preflight.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as exc:  # noqa: BLE001
        check("publish_preflight.py 可导入", False, exc)
        return
    check("publish_preflight.py 可导入", True)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        kit = root / "publish-kit"
        kit.mkdir()
        ihdr = module.PNG_SIG + b"\x00\x00\x00\x0dIHDR" + struct.pack(">II", 1080, 1440)
        for name in ("01-cover.png", "02-card.png"):
            (kit / name).write_bytes(ihdr)
        (kit / "title.txt").write_text("测试标题", encoding="utf-8")
        (kit / "body.txt").write_text("正文内容", encoding="utf-8")
        (kit / "tags.txt").write_text("#标签A #标签B", encoding="utf-8")
        state = {
            "title": "测试标题",
            "body_visible_chars": 480,
            "body_has_url": False,
            "images": [
                {"name": "01-cover.png", "hash16": "aaaaaaaa", "cover": True},
                {"name": "02-card.png", "hash16": "bbbbbbbb"},
            ],
            "topics": ["标签A", "标签B"],
            "declaration": {"type": module.AI_DECLARATION},
            "ai_generated": True,
            "publish_clicked": False,
        }
        errors, _ = module.validate_state(state, kit)
        check("预检夹具全部合规时通过", not errors, errors)
        bad = dict(state)
        bad["declaration"] = {}
        errors, _ = module.validate_state(bad, kit)
        check(
            "预检拦下缺失 AI 声明",
            any("AI" in err for err in errors),
            errors,
        )
        bad = dict(state)
        bad["publish_clicked"] = True
        errors, _ = module.validate_state(bad, kit)
        check("预检拦下已点发布", any("点击发布" in err for err in errors), errors)
        bad = dict(state)
        bad["images"] = [
            {"name": "01-cover.png", "hash16": "aaaaaaaa", "cover": True},
            {"name": "02-card.png", "hash16": "aaaaaaaa"},
        ]
        errors, _ = module.validate_state(bad, kit)
        check("预检拦下重复图片", any("重复图片" in err for err in errors), errors)


def main():
    print("== " + SKILL_NAME + " selftest ==")
    check_structure()
    check_tools()
    check_audit_playbook()
    check_knowledge()
    check_frontmatter()
    role_ids = check_roles()
    check_gates()
    check_flow_template(role_ids)
    check_content_item()
    check_quality()
    check_publish_automation()
    check_preflight_fixture()
    check_forbidden()
    print("---")
    print("selftest: %d/%d pass" % (total - len(failures), total))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
