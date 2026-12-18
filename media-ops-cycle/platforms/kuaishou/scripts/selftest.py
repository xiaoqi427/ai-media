#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kuaishou-ops-cycle 自检：结构与离线行为测试。

仅使用 Python 标准库，不联网、不落真实凭据。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SKILL_NAME = "kuaishou-ops-cycle"

REQUIRED_FILES = [
    "SKILL.md",
    "config/flow-template.json",
    "config/roles.yaml",
    "config/gates.yaml",
    "references/00-platform.md",
    "references/api-contract.md",
    "references/content-studio-contract.md",
    "templates/content-item.json",
    "templates/checklist.md",
    "templates/retro.md",
    "scripts/test_kuaishou_api.py",
    "tools/README.md",
    "tools/kuaishou_api.py",
]
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".py"}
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


def parse_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    data = {}
    for raw in lines[1:]:
        if raw.strip() == "---":
            return data
        if ":" not in raw or raw.lstrip().startswith(" "):
            continue
        key, value = raw.strip().split(":", 1)
        data[key.strip()] = value.strip().strip("\"'")
    return None


def main():
    for rel in REQUIRED_FILES:
        check("file " + rel, (SKILL_DIR / rel).is_file())

    text = read_text("SKILL.md") or ""
    frontmatter = parse_frontmatter(text)
    check("frontmatter exists", frontmatter is not None)
    if frontmatter:
        check("skill name", frontmatter.get("name") == SKILL_NAME, frontmatter.get("name"))

    flow_text = read_text("config/flow-template.json")
    flow_error = ""
    flow = None
    try:
        flow = json.loads(flow_text or "")
    except json.JSONDecodeError as exc:
        flow_error = str(exc)
    check("flow json", flow is not None, flow_error)
    if flow:
        check("flow platform", flow.get("platform") == "kuaishou", flow.get("platform"))
        check("flow stages", len(flow.get("stages", [])) == 11, flow.get("stages"))

    item_text = read_text("templates/content-item.json")
    item_error = ""
    item = None
    try:
        item = json.loads(item_text or "")
    except json.JSONDecodeError as exc:
        item_error = str(exc)
    check("item json", item is not None, item_error)
    if item:
        check("item platform", item.get("platform") == "kuaishou", item.get("platform"))

    api = read_text("tools/kuaishou_api.py") or ""
    for needle in (
        "KUAISHOU_APP_ID",
        "KUAISHOU_APP_SECRET",
        "10000306",
        "KuaishouRateLimitError",
        "KuaishouCircuitOpenError",
        "MemoryTokenStore",
    ):
        check("api needle " + needle, needle in api)

    gates = read_text("config/gates.yaml") or ""
    check("owner publish gate", "mode: manual" in gates and "assignee: human:owner" in gates)

    for path in SKILL_DIR.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        body = read_text(str(path.relative_to(SKILL_DIR))) or ""
        rel = str(path.relative_to(SKILL_DIR))
        for label, needle in (
            ("scheme", SCHEME_PLAIN),
            ("scheme-tls", SCHEME_TLS),
            ("user-root", USER_ROOT),
            ("home-root", HOME_ROOT),
        ):
            check("no " + label + " in " + rel, needle not in body)

    test_script = SKILL_DIR / "scripts" / "test_kuaishou_api.py"
    try:
        proc = subprocess.run(
            [sys.executable, str(test_script)],
            capture_output=True,
            text=True,
            timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        check("run behavior tests", False, exc)
    else:
        tail = (proc.stdout or proc.stderr).strip().splitlines()[-3:]
        check("run behavior tests", proc.returncode == 0, " | ".join(tail))
        for line in tail:
            print("  [behavior] " + line)

    print("")
    print("TOTAL %d  FAIL %d" % (total, len(failures)))
    if failures:
        print("FAILED: " + ", ".join(failures))
        return 1
    print("OK " + SKILL_NAME)
    return 0


if __name__ == "__main__":
    sys.exit(main())
