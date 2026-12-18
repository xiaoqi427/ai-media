#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""media-ops-cycle 统一自检：根结构、平台模块 frontmatter、禁用串，并依次运行合规、viral-lab、ai-director 与五个平台模块自检。

仅使用 Python 标准库，只读本技能目录，不联网。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROOT_NAME = "media-ops-cycle"
PLATFORMS = ["bilibili", "douyin", "xiaohongshu", "weixin", "kuaishou"]
PLATFORM_NAMES = {
    "bilibili": "bili-ops-cycle",
    "douyin": "douyin-ops-cycle",
    "xiaohongshu": "xhs-ops-cycle",
    "weixin": "weixin-ops-cycle",
    "kuaishou": "kuaishou-ops-cycle",
}
REQUIRED_FILES = [
    "SKILL.md",
    "core/workflow.md",
    "core/compliance.md",
    "core/compliance/README.md",
    "core/compliance/rulebook.json",
    "core/compliance/RULES.md",
    "core/compliance/lint.py",
    "core/compliance/selftest.py",
    "core/compliance/CHANGELOG.md",
    "core/compliance/UPDATE-PROTOCOL.md",
    "core/platform-matrix.md",
    "core/viral-lab/SKILL.md",
    "core/viral-lab/references/01-teardown.md",
    "core/viral-lab/references/02-models.md",
    "core/viral-lab/references/03-topic-forge.md",
    "core/viral-lab/references/04-library.md",
    "core/viral-lab/templates/teardown-card.md",
    "core/viral-lab/templates/teardown-record.json",
    "core/viral-lab/templates/model-card.md",
    "core/viral-lab/templates/combine-sheet.md",
    "core/viral-lab/templates/topic-brief.md",
    "core/viral-lab/templates/topic-library-entry.json",
    "core/viral-lab/models/success-models.json",
    "core/viral-lab/library/topics.json",
    "core/viral-lab/scripts/viral_lab.py",
    "core/viral-lab/scripts/teardown.py",
    "core/viral-lab/scripts/selftest.py",
    "scripts/selftest.py",
]
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".py", ".txt"}
SKIP_DIRS = {"__pycache__", ".git", "node_modules", "platforms"}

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


def iter_root_texts():
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        yield path


def main():
    if not ROOT.is_dir():
        print("FAIL  root missing")
        return 1

    for rel in REQUIRED_FILES:
        check("file " + rel, (ROOT / rel).is_file())

    text = read_text(ROOT / "SKILL.md")
    fm = parse_frontmatter(text or "")
    check("frontmatter exists", fm is not None)
    if fm:
        check("skill name", fm.get("name") == ROOT_NAME, fm.get("name"))
        check("description present", bool(fm.get("description")))

    for platform in PLATFORMS:
        base = ROOT / "platforms" / platform
        check("platform dir " + platform, base.is_dir())
        skill_text = read_text(base / "SKILL.md")
        check("platform SKILL.md " + platform, skill_text is not None)
        pfm = parse_frontmatter(skill_text or "")
        check("platform frontmatter " + platform, pfm is not None)
        if pfm:
            check(
                "platform name " + platform,
                pfm.get("name") == PLATFORM_NAMES[platform],
                pfm.get("name"),
            )
        check("platform selftest " + platform, (base / "scripts" / "selftest.py").is_file())

    for path in iter_root_texts():
        body = read_text(path) or ""
        rel = path.relative_to(ROOT)
        for label, needle in (
            ("scheme", SCHEME_PLAIN),
            ("scheme-tls", SCHEME_TLS),
            ("user-root", USER_ROOT),
            ("home-root", HOME_ROOT),
        ):
            check("no " + label + " in " + str(rel), needle not in body)

    compliance_selftest = ROOT / "core" / "compliance" / "selftest.py"
    if compliance_selftest.is_file():
        try:
            proc = subprocess.run(
                [sys.executable, str(compliance_selftest)],
                capture_output=True,
                text=True,
                timeout=180,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            check("run compliance selftest", False, exc)
        else:
            tail = (proc.stdout or proc.stderr or "").strip().splitlines()[-3:]
            check("run compliance selftest", proc.returncode == 0, " | ".join(tail))
            for line in tail:
                print("  [compliance] " + line)

    lab_selftest = ROOT / "core" / "viral-lab" / "scripts" / "selftest.py"
    if lab_selftest.is_file():
        try:
            proc = subprocess.run(
                [sys.executable, str(lab_selftest)],
                capture_output=True,
                text=True,
                timeout=180,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            check("run viral-lab selftest", False, exc)
        else:
            tail = (proc.stdout or proc.stderr or "").strip().splitlines()[-3:]
            check("run viral-lab selftest", proc.returncode == 0, " | ".join(tail))
            for line in tail:
                print("  [viral-lab] " + line)

    director_selftest = ROOT.parent / "ai-director" / "scripts" / "selftest.py"
    if director_selftest.is_file():
        try:
            proc = subprocess.run(
                [sys.executable, str(director_selftest)],
                capture_output=True,
                text=True,
                timeout=180,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            check("run ai-director selftest", False, exc)
        else:
            tail = (proc.stdout or proc.stderr or "").strip().splitlines()[-3:]
            check("run ai-director selftest", proc.returncode == 0, " | ".join(tail))
            for line in tail:
                print("  [ai-director] " + line)

    for platform in PLATFORMS:
        script = ROOT / "platforms" / platform / "scripts" / "selftest.py"
        if not script.is_file():
            continue
        try:
            proc = subprocess.run(
                [sys.executable, str(script)],
                capture_output=True,
                text=True,
                timeout=180,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            check("run selftest " + platform, False, exc)
            continue
        tail = (proc.stdout or proc.stderr or "").strip().splitlines()[-3:]
        check("run selftest " + platform, proc.returncode == 0, " | ".join(tail))
        for line in tail:
            print("  [" + platform + "] " + line)

    print("")
    print("TOTAL %d  FAIL %d" % (total, len(failures)))
    if failures:
        print("FAILED: " + ", ".join(failures))
        return 1
    print("OK media-ops-cycle")
    return 0


if __name__ == "__main__":
    sys.exit(main())
