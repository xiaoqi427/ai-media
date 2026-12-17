#!/usr/bin/env python3
"""ai-director 自检：技能结构、参考文档、模板、审片工具好坏样例与卫生门禁。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SCRIPT = BASE / "scripts" / "director_review.py"
PASS = 0
FAIL = 0


def check(cond: bool, label: str):
    global PASS, FAIL
    if cond:
        PASS += 1
    else:
        FAIL += 1
        print(f"FAIL: {label}")


def read(rel: str) -> str:
    return (BASE / rel).read_text(encoding="utf-8")


def run_review(args):
    proc = subprocess.run([sys.executable, str(SCRIPT)] + args, capture_output=True, text=True, cwd=str(BASE))
    payload = None
    try:
        payload = json.loads(proc.stdout)
    except Exception:
        pass
    return proc.returncode, payload, proc.stdout, proc.stderr


def write_signal(path: Path, values):
    lines = []
    for i, v in enumerate(values):
        lines.append(f"frame:{i}    pts:{i}       pts_time:{i / 10:.1f}")
        lines.append(f"lavfi.signalstats.YAVG={v:.4f}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_timeline():
    return {
        "composition": {"fps": 30, "durationInFrames": 900},
        "scenes": [{"id": "s1", "startFrame": 0, "endFrame": 900, "durationInFrames": 900}],
        "cues": [
            {"id": 0, "scene": "s1", "kind": "line", "text": "都停一下。", "startFrame": 0, "endFrame": 150, "focus": "wide"},
            {"id": 1, "scene": "s1", "kind": "action", "text": None, "startFrame": 150, "endFrame": 180, "focus": "close"},
            {"id": 2, "scene": "s1", "kind": "line", "text": "以前一天三个 Bug，现在一天三十个。", "startFrame": 220, "endFrame": 420, "focus": "medium"},
            {"id": 3, "scene": "s1", "kind": "chat", "text": None, "startFrame": 450, "endFrame": 500, "focus": "wide"},
            {"id": 4, "scene": "s1", "kind": "line", "text": "删了，重写。", "startFrame": 540, "endFrame": 800, "focus": "close"},
        ],
    }


def main() -> int:
    required = [
        "SKILL.md",
        "references/01-director-role.md",
        "references/02-comedy-direction.md",
        "references/03-voice-and-performance.md",
        "references/04-review-and-gates.md",
        "templates/director-plan.json",
        "templates/review-scorecard.md",
        "scripts/director_review.py",
        "scripts/selftest.py",
    ]
    for rel in required:
        check((BASE / rel).is_file(), f"file exists: {rel}")

    skill = read("SKILL.md")
    check(skill.startswith("---\n"), "SKILL frontmatter start")
    parts = skill.split("---", 2)
    check(len(parts) >= 3, "SKILL frontmatter closed")
    front = parts[1] if len(parts) >= 3 else ""
    check("name: ai-director" in front, "frontmatter name")
    check('version: "1.0.0"' in front, "frontmatter version 1.0.0")
    for word in ["AI导演", "审核太累", "动作搞怪", "表演指导", "director_review.py", "Owner", "发布"]:
        check(word in skill, f"SKILL mentions {word}")

    ref1 = read("references/01-director-role.md")
    for word in ["决策权", "一页交付", "升级格式", "Owner", "绿灯"]:
        check(word in ref1, f"01-director-role mentions {word}")
    ref2 = read("references/02-comedy-direction.md")
    for word in ["动作 > 台词 > 字幕", "动作搞怪", "反应拍", "通用素材", "笑点密度", "反例清单", "visibleAction"]:
        check(word in ref2, f"02-comedy-direction mentions {word}")
    ref3 = read("references/03-voice-and-performance.md")
    for word in ["AI 占位", "human_recording", "licensed_actor", "actionCue", "读音", "blocker"]:
        check(word in ref3, f"03-voice-and-performance mentions {word}")
    ref4 = read("references/04-review-and-gates.md")
    for word in ["director_review.py", "blocker", "PASS", "NEEDS_WORK", "3 轮", "signalstats"]:
        check(word in ref4, f"04-review-and-gates mentions {word}")

    plan = json.loads(read("templates/director-plan.json"))
    check(plan.get("genre") == "comedy", "template plan genre comedy")
    check(isinstance(plan.get("beats"), list) and len(plan["beats"]) >= 5, "template plan >=5 beats")
    for b in plan.get("beats", []):
        for key in ["seconds", "visibleAction", "gag", "gagType", "reaction", "sound", "voice"]:
            check(bool(b.get(key)), f"template beat {b.get('id')} has {key}")
    check(read("templates/review-scorecard.md").count("Blocker") >= 1, "scorecard has blocker section")

    with tempfile.TemporaryDirectory(prefix="ai-director-selftest-") as td:
        tmp = Path(td)
        timeline_p = tmp / "timeline.json"
        timeline_p.write_text(json.dumps(make_timeline(), ensure_ascii=False), encoding="utf-8")
        source_p = tmp / "Broll.tsx"
        source_p.write_text("const subtitleCueAt = (cues, frame) => cues[0];\n", encoding="utf-8")
        source_bad_p = tmp / "Bad.tsx"
        source_bad_p.write_text("const cueAt = (cues, frame) => cues[0];\n", encoding="utf-8")
        good_sig = tmp / "good.sig"
        write_signal(good_sig, [60, 61, 59, 60, 62, 61, 60, 61, 60])
        bad_sig = tmp / "bad.sig"
        write_signal(bad_sig, [60, 61, 60, 110, 110, 60, 61, 60, 61])
        plan_template_p = BASE / "templates" / "director-plan.json"

        # 1) 好样例：final 全过
        code, payload, out, err = run_review([
            "--timeline", str(timeline_p), "--plan", str(plan_template_p), "--signal", str(good_sig),
            "--subtitle-source", str(source_p), "--stage", "final", "--genre", "comedy",
        ])
        check(code == 0, f"good final exit 0 (got {code})")
        check(bool(payload) and payload.get("verdict") == "PASS", "good final verdict PASS")
        check(bool(payload) and payload.get("totalScore", 0) >= 80, "good final score >= 80")
        check(bool(payload) and len(payload.get("blockers", [])) == 0, "good final no blockers")
        if payload:
            check(payload.get("metrics", {}).get("subtitle", {}).get("holdGapCount", 0) >= 1, "timeline gap detected")
            check(len(payload.get("dimensions", {})) == 5, "five dimensions present")

        # 2) 坏样例：strict 字幕、亮度跳变、UI 动作、AI 配音、多脸、笑点不足
        bad_plan = {
            "title": "bad", "genre": "comedy", "durationSeconds": 45,
            "voice": {"source": "ai_placeholder"},
            "characters": [{"name": "王总", "actorClip": "a"}, {"name": "王总", "actorClip": "b"}],
            "beats": [
                {"id": "b1", "seconds": 15, "visibleAction": "屏幕弹出聊天框", "gag": "", "gagType": "", "reaction": "", "sound": "", "voice": ""},
                {"id": "b2", "seconds": 15, "visibleAction": "标题文字出现", "gag": "标题变大了", "gagType": "verbal", "reaction": "", "sound": "", "voice": ""},
                {"id": "b3", "seconds": 15, "visibleAction": "播放 B-roll", "gag": "", "gagType": "", "reaction": "", "sound": "", "voice": ""},
            ],
        }
        bad_plan_p = tmp / "bad-plan.json"
        bad_plan_p.write_text(json.dumps(bad_plan, ensure_ascii=False), encoding="utf-8")
        code, payload, out, err = run_review([
            "--timeline", str(timeline_p), "--plan", str(bad_plan_p), "--signal", str(bad_sig),
            "--subtitle-source", str(source_p), "--subtitle-mode", "strict", "--stage", "final", "--genre", "comedy",
        ])
        check(code == 1, f"bad final exit 1 (got {code})")
        check(bool(payload) and payload.get("verdict") == "NEEDS_WORK", "bad final verdict NEEDS_WORK")
        blockers = " ".join((payload or {}).get("blockers", []))
        for needle in ["字幕会在 cue 空档", "亮度跳变", "视觉动作不合格", "笑点", "终审配音仍是 AI 占位", "选角不一致"]:
            check(needle in blockers, f"bad final blocker includes {needle}")

        # 3) 字幕源码没有续显实现 → blocker
        code, payload, _, _ = run_review([
            "--timeline", str(timeline_p), "--plan", str(plan_template_p), "--signal", str(good_sig),
            "--subtitle-source", str(source_bad_p), "--stage", "draft",
        ])
        check(code == 1 and payload is not None, "missing hold source -> NEEDS_WORK")
        check("未发现续显实现" in " ".join((payload or {}).get("blockers", [])), "missing hold source blocker")

        # 4) draft 允许 AI 占位（降分 + warning）；final 拦截
        ai_plan = json.loads(json.dumps(plan))
        ai_plan["voice"]["source"] = "ai_placeholder"
        ai_plan_p = tmp / "ai-plan.json"
        ai_plan_p.write_text(json.dumps(ai_plan, ensure_ascii=False), encoding="utf-8")
        code, payload, _, _ = run_review([
            "--timeline", str(timeline_p), "--plan", str(ai_plan_p), "--signal", str(good_sig),
            "--subtitle-source", str(source_p), "--stage", "draft",
        ])
        check(code == 0 and payload is not None and payload.get("verdict") == "PASS", "draft allows ai placeholder with score drop")
        check(any("AI 占位" in w for w in (payload or {}).get("warnings", [])), "draft ai placeholder warning")
        code, payload, _, _ = run_review([
            "--timeline", str(timeline_p), "--plan", str(ai_plan_p), "--signal", str(good_sig),
            "--subtitle-source", str(source_p), "--stage", "final",
        ])
        check(code == 1, "final rejects ai placeholder")

        # 5) 缺 plan/signal final 拦截
        code, payload, _, _ = run_review(["--timeline", str(timeline_p), "--stage", "final", "--subtitle-source", str(source_p)])
        check(code == 1, "final without plan/signal rejected")
        code, payload, _, _ = run_review(["--timeline", str(tmp / "missing.json")])
        check(code == 2 and payload is not None and "error" in payload, "missing input returns exit 2")

        # 6) 坏输入 JSON → exit 2
        broken = tmp / "broken.json"
        broken.write_text("{bad json", encoding="utf-8")
        code, payload, _, _ = run_review(["--timeline", str(broken)])
        check(code == 2, "invalid json returns exit 2")

        # 7) 模板 plan 缺 visibleAction 时不应 PASS
        weak = json.loads(json.dumps(plan))
        weak["beats"][0]["visibleAction"] = "屏幕弹出聊天框"
        weak_p = tmp / "weak-plan.json"
        weak_p.write_text(json.dumps(weak, ensure_ascii=False), encoding="utf-8")
        code, payload, _, _ = run_review([
            "--timeline", str(timeline_p), "--plan", str(weak_p), "--signal", str(good_sig),
            "--subtitle-source", str(source_p), "--stage", "draft",
        ])
        check(code == 1 and any("视觉动作不合格" in b for b in (payload or {}).get("blockers", [])), "UI-only visibleAction blocked")

    # 8) 卫生门禁：无网址、无绝对用户路径（运行时拼接避免自命中）
    scheme_plain = "http" + "://"
    scheme_tls = "https" + "://"
    user_root = "/" + "Users" + "/"
    home_root = "/" + "home" + "/"
    for rel in required:
        body = read(rel)
        check(scheme_plain not in body and scheme_tls not in body, f"no URL in {rel}")
        check(user_root not in body and home_root not in body, f"no absolute user path in {rel}")

    print(f"ai-director selftest: {PASS} passed, {FAIL} failed")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
