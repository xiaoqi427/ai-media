#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bili-ops-cycle 自检：结构、frontmatter、十一阶段、八角色、四门禁、工作项模板、制作契约、爆款方法论与违规串。

仅使用 Python 标准库，只读本技能目录，不联网。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILL_NAME = "bili-ops-cycle"
PLATFORM = "bilibili"

STAGES = [
    "positioning", "trend-scan", "topic", "draft", "packaging",
    "produce", "qa", "compliance", "publish-gate", "publish", "retro",
]
ROLE_IDS = [
    "content-planner", "script-writer", "packager", "producer",
    "qa-inspector", "compliance-checker", "publisher", "owner",
]
ASSIGNABLE_TYPES = {"role:bot", "worker", "human:owner"}
CONTENT_STATUSES = [
    "draft", "in-progress", "producing", "exported",
    "ready-for-publish", "published", "measured", "archived",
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
    "references/05-operations.md",
    "references/06-live.md",
    "references/07-growth.md",
    "references/08-data.md",
    "references/09-ai-automation.md",
    "references/knowledge-map.md",
    "references/platform-spec.md",
    "references/production-contract.md",
    "references/content-studio-contract.md",
    "references/viral-playbook.md",
    "templates/account-audit.md",
    "templates/content-plan.md",
    "templates/community-ops.md",
    "templates/live-plan.md",
    "templates/retro.md",
    "templates/content-item.json",
    "templates/checklist.md",
    "templates/hot-scan.md",
    "templates/script.md",
    "templates/topic-candidates.json",
    "templates/voice-segments.md",
    "scripts/hot_scan.py",
    "scripts/topic_score.py",
    "scripts/selftest.py",
    "tools/README.md",
    "tools/bili_public_audit.py",
    "tools/bili_package_check.py",
    "tools/bili_make_assets.py",
    "tools/bili_script_to_srt.py",
]
ITEM_FIELDS = [
    "id", "title", "platform", "stage", "status", "owner_role",
    "inputs", "outputs", "gates", "production", "publish", "ops",
    "trend_scan", "account", "content", "packaging", "handoffs", "updated_at",
]
GATE_EXPECTATIONS = {
    "format": ("auto", "block"),
    "compliance": ("auto", "block"),
    "spend": ("auto", "block"),
    "publish": ("manual", "block"),
}
CONTRACT_NEEDLES = [
    "hs project create",
    "hs plan confirm --estimate",
    "hs wait --pid",
    "hs export",
    "hs publish",
    "--run latest",
]
PLAYBOOK_NEEDLES = ["前 30 秒", "HKRR", "时钟理论", "分享", "封面", "每轮扫描", "增量日志"]
HOT_SCAN_NEEDLES = ["爆款拆解", "方法论增量", "候选选题", "扫描时间"]
SCAN_SCRIPT_NEEDLES = ["popular?ps=", "只读", "--out", "同赛道候选"]
LAYERS = [
    ("references/00-platform.md", ["推荐链路", "互动权重", "分区选择", "投稿类型", "平台文化"]),
    ("references/01-account.md", ["人设三问", "用户名", "定位卡", "账号生命周期", "团队与矩阵"]),
    ("references/02-content.md", ["两大基础需求", "核心观点", "分享理由", "前 10 秒", "爆款痛点"]),
    ("references/03-packaging.md", ["封面", "标题", "分区", "标签", "简介", "定时发布"]),
    ("references/04-production.md", ["录音", "灯光", "稳定", "剪辑", "AI 制作栈"]),
    ("references/05-operations.md", ["视频跳转", "合集", "分P", "5 类弹幕", "一键三连", "联合投稿", "跨平台"]),
    ("references/06-live.md", ["开通", "直播设置", "直播分区", "直播技巧", "直播玩法"]),
    ("references/07-growth.md", ["账号生命周期", "分发", "团队", "账号矩阵", "竖版视频", "黄金发布时间", "商业化"]),
    ("references/08-data.md", ["创作中心", "数据中心", "粉丝管理", "互动管理", "收益管理", "漏斗"]),
    ("references/09-ai-automation.md", ["提示词契约", "工具栈", "自动化", "风控", "发布授权"]),
]
BOOK_MAP_NEEDLES = [
    "平台认知", "投稿前", "创作中心", "设备",
    "必剪", "粉丝运营", "直播", "高手",
    "人设", "两大基础需求", "5 类弹幕", "账号生命周期",
    "黄金发布时间", "创作中心", "直播", "剪辑",
]
TEMPLATE_NEEDLES = {
    "templates/account-audit.md": ["人设三问", "用户名", "内容支柱", "生命周期", "产能", "下一步"],
    "templates/content-plan.md": ["两大需求", "核心观点", "分享触发点", "发布时段", "状态"],
    "templates/community-ops.md": ["置顶评论", "弹幕", "一键三连", "合集", "联合投稿", "跨平台"],
    "templates/live-plan.md": ["直播目标", "分区", "设备", "流程", "合规", "复盘"],
    "templates/retro.md": ["漏斗", "完播", "互动", "账号生命周期", "下一轮"],
}
TOPIC_SCORE_NEEDLES = ["candidates", "总分", "强推", "--out"]
TOOLS_NEEDLES = {
    "tools/README.md": [
        "自我进化", "每次执行", "bili_public_audit.py", "bili_package_check.py",
        "bili_make_assets.py", "bili_script_to_srt.py", "不上传", "只读",
    ],
    "tools/bili_public_audit.py": ["只读", "--bvid", "--json-out", "urlopen"],
    "tools/bili_package_check.py": ["--desc-file", "TITLE_LIMIT", "--commercial", "--scheduled-at"],
    "tools/bili_make_assets.py": ["--cover-size", "make_cover_4x3", "make_banner", "make_avatar"],
    "tools/bili_script_to_srt.py": ["--duration", "HEADING_RE", "SRT"],
}
ACCOUNT_FIELDS = ["lifecycle_stage", "persona", "username", "pillars", "capacity"]
CONTENT_FIELDS = ["needs", "viewpoint", "hook", "share_trigger"]
PACKAGING_FIELDS = ["title", "cover", "partition", "tags", "scheduled_at"]
OPS_FIELDS = ["danmaku_triggers", "three_click", "collab", "cross_platform"]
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
            role[key] = parse_inline_list(role.get(key, ""))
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
            continue
        if not in_gates:
            continue
        if indent == 2 and line.endswith(":"):
            current = line[:-1].strip()
            gates[current] = {}
            continue
        if indent == 4 and current and ":" in line:
            key, value = line.split(":", 1)
            gates[current][key.strip()] = strip_scalar(value)
    return gates


def iter_text_files():
    for path in sorted(SKILL_DIR.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        yield path


def check_structure():
    for rel in REQUIRED_FILES:
        path = SKILL_DIR / rel
        check("文件存在 " + rel, path.is_file() and path.stat().st_size > 0)


def check_layers():
    for rel, needles in LAYERS:
        text = read_text(rel) or ""
        check("知识层可读 " + rel, bool(text))
        for needle in needles:
            check("知识层 " + rel + " 含 " + needle, needle in text)


def check_knowledge_map():
    text = read_text("references/knowledge-map.md") or ""
    check("知识映射可读", bool(text))
    for needle in BOOK_MAP_NEEDLES:
        check("知识映射含 " + needle, needle in text)


def check_templates():
    for rel, needles in TEMPLATE_NEEDLES.items():
        text = read_text(rel) or ""
        check("模板可读 " + rel, bool(text))
        for needle in needles:
            check("模板 " + rel + " 含 " + needle, needle in text)
    data, error = load_json("templates/topic-candidates.json")
    check("选题候选 JSON 可解析", isinstance(data, dict), error)
    candidates = data.get("candidates") if isinstance(data, dict) else None
    check("选题候选含 candidates 数组", isinstance(candidates, list) and bool(candidates), type(candidates).__name__)
    if isinstance(candidates, list):
        for index, candidate in enumerate(candidates):
            check(
                "选题候选 " + str(index + 1) + " 含 title 与评分字段",
                isinstance(candidate, dict)
                and bool(candidate.get("title"))
                and all(key in candidate for key in ("need", "promise", "evidence", "viewpoint", "share", "competition", "effort")),
                candidate,
            )


def check_topic_score():
    text = read_text("scripts/topic_score.py") or ""
    check("选题评分脚本可读", bool(text))
    for needle in TOPIC_SCORE_NEEDLES:
        check("选题评分脚本含 " + needle, needle in text)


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
    roles = parse_roles(read_text("config/roles.yaml") or "")
    ids = [role.get("id") for role in roles]
    check("roles.yaml 可解析出角色", bool(roles), len(roles))
    check("roles 恰好 8 个", len(roles) == 8, len(roles))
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
    spend = gates.get("spend") or {}
    budget = spend.get("budget_peanuts", "")
    check("spend 门含正整数预算", str(budget).isdigit() and int(budget) > 0, budget)
    check("spend 门 escalate 为 human:owner", spend.get("escalate") == "human:owner", spend.get("escalate"))
    return gates


def check_flow_template(role_ids, gates):
    data, error = load_json("config/flow-template.json")
    check("flow-template.json 可解析", isinstance(data, dict), error)
    if not isinstance(data, dict):
        return
    stages = data.get("stages")
    check("flow-template 含 stages 数组", isinstance(stages, list), type(stages).__name__)
    if not isinstance(stages, list):
        return
    ids = [stage.get("id") for stage in stages if isinstance(stage, dict)]
    check("十一阶段齐全且顺序正确", ids == STAGES, ids)
    layers = data.get("layers")
    check("flow-template 含 10 个知识层", isinstance(layers, list) and len(layers) == 10, type(layers).__name__)
    if isinstance(layers, list):
        for layer in layers:
            check(
                "知识层项含 id/title/file/covers",
                isinstance(layer, dict)
                and all(layer.get(key) for key in ("id", "title", "file", "covers")),
                layer,
            )
    subflows = data.get("subflows") if isinstance(data.get("subflows"), list) else []
    subflow_ids = [flow.get("id") for flow in subflows if isinstance(flow, dict)]
    check("flow-template 含账号增长外环", "account-cycle" in subflow_ids, subflow_ids)
    check("flow-template 含直播支线", "live-cycle" in subflow_ids, subflow_ids)
    account_cycle = next((flow for flow in subflows if isinstance(flow, dict) and flow.get("id") == "account-cycle"), {})
    check(
        "账号增长外环含体检/策略/日历/复盘",
        {"account-audit", "strategy", "calendar", "data-review"} <= set(account_cycle.get("stages") or []),
        account_cycle.get("stages"),
    )
    exit_needles = {
        "positioning": "账号体检卡",
        "trend-scan": "分区",
        "topic": "两大需求",
        "draft": "前 10 秒",
        "packaging": "定时发布",
        "produce": "AI 制作栈",
        "qa": "弹幕",
        "publish": "合集",
        "retro": "账号生命周期",
    }
    for stage_id, needle in exit_needles.items():
        stage = next((item for item in stages if isinstance(item, dict) and item.get("id") == stage_id), {})
        exit_text = " ".join(stage.get("exit") or [])
        check("阶段 " + stage_id + " 出口含 " + needle, needle in exit_text, stage.get("exit"))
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
            and (gate.get("mode"), gate.get("on_fail")) == expected
            and (gate.get("mode"), gate.get("on_fail"))
            == (gates.get(gate.get("name"), {}).get("mode"), gates.get(gate.get("name"), {}).get("on_fail")),
            gate,
        )
    check("八个角色均被阶段引用", set(stage_roles) == set(ROLE_IDS), sorted(set(stage_roles)))
    if "trend-scan" in ids and "topic" in ids:
        trend = stages[ids.index("trend-scan")]
        check("trend-scan 位于 topic 之前", ids.index("trend-scan") < ids.index("topic"), ids)
        check("trend-scan 负责角色为 content-planner", trend.get("role") == "content-planner", trend.get("role"))
        gate = trend.get("gate") or {}
        check(
            "trend-scan 挂 format 门",
            gate.get("name") == "format"
            and gate.get("mode") == "auto"
            and gate.get("on_fail") == "block",
            gate,
        )
    if "topic" in ids:
        topic = stages[ids.index("topic")]
        check(
            "topic 入口要求爆款扫描卡",
            any("爆款扫描卡" in entry for entry in (topic.get("entry") or [])),
            topic.get("entry"),
        )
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
    produce = next(
        (s for s in stages if isinstance(s, dict) and s.get("id") == "produce"),
        None,
    )
    check("存在 produce 阶段且挂 spend 门",
          bool(produce) and (produce.get("gate") or {}).get("name") == "spend",
          (produce or {}).get("gate"))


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
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}
    check(
        "content-item gates 含四门",
        set(GATE_EXPECTATIONS) <= set(gates),
        sorted(gates),
    )
    account_data = data.get("account") if isinstance(data.get("account"), dict) else {}
    content_data = data.get("content") if isinstance(data.get("content"), dict) else {}
    packaging_data = data.get("packaging") if isinstance(data.get("packaging"), dict) else {}
    ops_data = data.get("ops") if isinstance(data.get("ops"), dict) else {}
    for label, source, fields in (
        ("account", account_data, ACCOUNT_FIELDS),
        ("content", content_data, CONTENT_FIELDS),
        ("packaging", packaging_data, PACKAGING_FIELDS),
        ("ops", ops_data, OPS_FIELDS),
    ):
        missing = [field for field in fields if field not in source]
        check("content-item " + label + " 字段齐全", not missing, missing)


def check_contracts():
    text = read_text("references/production-contract.md") or ""
    for needle in CONTRACT_NEEDLES:
        check("制作契约含 " + needle, needle in text)
    playbook = read_text("references/viral-playbook.md") or ""
    for needle in PLAYBOOK_NEEDLES:
        check("爆款方法论含 " + needle, needle in playbook)
    hot_scan = read_text("templates/hot-scan.md") or ""
    for needle in HOT_SCAN_NEEDLES:
        check("扫描卡模板含 " + needle, needle in hot_scan)
    scanner = read_text("scripts/hot_scan.py") or ""
    for needle in SCAN_SCRIPT_NEEDLES:
        check("扫描脚本含 " + needle, needle in scanner)


def check_tools():
    for name, needles in TOOLS_NEEDLES.items():
        text = read_text(name) or ""
        check(name + " 可读", bool(text))
        for needle in needles:
            check(name + " 含 " + needle, needle in text)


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


def main():
    print("== " + SKILL_NAME + " selftest ==")
    check_structure()
    check_layers()
    check_knowledge_map()
    check_templates()
    check_topic_score()
    check_frontmatter()
    role_ids = check_roles()
    gates = check_gates()
    check_flow_template(role_ids, gates)
    check_content_item()
    check_contracts()
    check_tools()
    check_forbidden()
    print("---")
    print("selftest: %d/%d pass" % (total - len(failures), total))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
