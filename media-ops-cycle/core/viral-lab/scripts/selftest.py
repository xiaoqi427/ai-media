#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""media-viral-lab 自检：模型库、题材库、模板、CLI 全流程（临时副本）、teardown 解析辅助。

离线运行，不联网，不改动真实库文件。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
sys.path.insert(0, str(HERE))
import viral_lab as vl
import teardown as td
import diagnose as dg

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


def run_cli(args):
    proc = subprocess.run(
        [sys.executable, str(HERE / "viral_lab.py")] + args,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


REQUIRED = [
    "SKILL.md",
    "references/01-teardown.md",
    "references/02-models.md",
    "references/03-topic-forge.md",
    "references/04-library.md",
    "references/05-craft.md",
    "references/06-postmortem.md",
    "templates/teardown-card.md",
    "templates/teardown-record.json",
    "templates/model-card.md",
    "templates/combine-sheet.md",
    "templates/topic-brief.md",
    "templates/publish-gate.md",
    "templates/topic-library-entry.json",
    "templates/postmortem.json",
    "models/success-models.json",
    "models/benchmarks.json",
    "library/topics.json",
    "scripts/viral_lab.py",
    "scripts/teardown.py",
    "scripts/diagnose.py",
    "scripts/selftest.py",
]


def test_models():
    doc = vl.load_models(vl.DEFAULT_MODELS)
    check("models schema", doc.get("schema_version") == "viral-models.v1", doc.get("schema_version"))
    check("models dimensions meta", all(d in doc.get("dimensions", {}) for d in vl.DIMENSIONS))
    check("craft dimension registered", "craft" in vl.DIMENSIONS and "craft" in vl.DIM_LABEL)
    models = doc.get("models", [])
    ids = [m.get("id") for m in models]
    check("model ids unique", len(ids) == len(set(ids)))
    check("model count >= 40", len(models) >= 40, len(models))
    for dim in vl.DIMENSIONS:
        n = sum(1 for m in models if m.get("dimension") == dim)
        check(f"dimension {dim} has >= 5 models", n >= 5, n)
    valid_platforms = set(vl.PLATFORMS)
    for m in models:
        mid = m.get("id", "?")
        check(f"model {mid} id prefix", str(mid).startswith(str(m.get("dimension")) + "."), mid)
        check(
            f"model {mid} core fields",
            all(m.get(k) for k in ("name", "definition", "formula", "fit", "risk")),
        )
        check(f"model {mid} confidence valid", m.get("confidence") in vl.CONFIDENCES, m.get("confidence"))
        check(f"model {mid} status active", m.get("status") == "active", m.get("status"))
        plats = m.get("platforms", [])
        check(f"model {mid} platforms valid", bool(plats) and set(plats) <= valid_platforms, plats)
        ev = m.get("evidence", [])
        creators = len({e.get("creator") for e in ev})
        expect_conf = "validated" if creators >= 3 else ("candidate" if len(ev) >= 1 else "seed")
        check(
            f"model {mid} evidence consistency",
            m.get("evidence_count") == len(ev)
            and m.get("distinct_creators") == creators
            and m.get("confidence") == expect_conf,
            (m.get("evidence_count"), m.get("distinct_creators"), m.get("confidence")),
        )
    return doc


def test_library(models_doc):
    lib = vl.load_library(vl.DEFAULT_LIBRARY)
    check("library schema", lib.get("schema_version") == "viral-topics.v1")
    topics = lib.get("topics", [])
    tids = [t.get("id") for t in topics]
    check("topic ids unique", len(tids) == len(set(tids)))
    check("library has seed topics >= 3", len(topics) >= 3, len(topics))
    index = vl.model_map(models_doc)
    valid_platforms = set(vl.PLATFORMS)
    for t in topics:
        tid = t.get("id", "?")
        check(f"topic {tid} status valid", t.get("status") in vl.TOPIC_STATUSES, t.get("status"))
        plats = t.get("platforms", [])
        check(f"topic {tid} platforms valid", bool(plats) and set(plats) <= valid_platforms, plats)
        arch = t.get("archetype")
        check(
            f"topic {tid} archetype exists",
            arch in index and index[arch].get("dimension") == "topic",
            arch,
        )
        parts = [p for p in str(t.get("model_combo", "")).split("|") if p]
        check(f"topic {tid} combo models exist", bool(parts) and all(p in index for p in parts), parts)
        check(
            f"topic {tid} required text",
            all(t.get(k) for k in ("title", "pillar", "audience", "pain", "promise")),
        )


def test_templates(model_index):
    rec = json.loads((LAB / "templates" / "teardown-record.json").read_text(encoding="utf-8"))
    errs = vl.validate_record(rec, model_index)
    check("teardown-record template validates", not errs, errs)
    check("teardown-record template has craft layer", len(rec.get("layers", {}).get("craft", [])) >= 1, rec.get("layers", {}).get("craft"))
    craft_text = (LAB / "references" / "05-craft.md").read_text(encoding="utf-8")
    check(
        "craft reference covers anti-flicker casting voice sound rhythm",
        all(k in craft_text for k in ("字幕零闪烁", "选角一致", "声音层次", "镜头节奏", "craft.steady-subtitle")),
    )
    scheme = "http" + "://"
    abs_tokens = (scheme, "https" + "://", "/" + "Users/", "/" + "home/")
    check(
        "craft reference hygiene (no urls or absolute paths)",
        not any(tok in craft_text for tok in abs_tokens),
    )
    entry = json.loads((LAB / "templates" / "topic-library-entry.json").read_text(encoding="utf-8"))
    check(
        "topic-library-entry template fields",
        all(k in entry for k in ("id", "title", "status", "platforms", "archetype", "model_combo", "performance")),
    )
    check(
        "topic-library-entry combo models exist",
        all(p in model_index for p in str(entry.get("model_combo", "")).split("|") if p),
    )
    checks = {
        "teardown-card.md": "拆解卡",
        "combine-sheet.md": "组合",
        "topic-brief.md": "画题",
        "publish-gate.md": "发布前硬门槛",
        "model-card.md": "模型 id",
    }
    for name, token in checks.items():
        text = (LAB / "templates" / name).read_text(encoding="utf-8")
        check(f"template {name} tokens", token in text, token)


def test_validate_learn_combine(tmp, rec_template, model_index):
    # --- validate
    good = json.loads(json.dumps(rec_template))
    good["teardown_id"] = "td-selftest-good"
    check("validate accepts template record", not vl.validate_record(good, model_index))

    bad_unknown = json.loads(json.dumps(rec_template))
    bad_unknown["layers"]["hook"] = ["hook.does-not-exist"]
    errs = vl.validate_record(bad_unknown, model_index)
    check("validate rejects unknown model", any("不存在" in e for e in errs), errs)

    bad_dim = json.loads(json.dumps(rec_template))
    bad_dim["layers"]["hook"] = ["structure.listicle"]
    errs = vl.validate_record(bad_dim, model_index)
    check("validate rejects wrong dimension", any("不能放进" in e for e in errs), errs)

    bad_empty = json.loads(json.dumps(rec_template))
    bad_empty["layers"] = {}
    errs = vl.validate_record(bad_empty, model_index)
    check("validate rejects empty layers", any("至少命中" in e for e in errs), errs)

    bad_dur = json.loads(json.dumps(rec_template))
    bad_dur["duration_sec"] = 0
    errs = vl.validate_record(bad_dur, model_index)
    check("validate rejects zero duration", any("duration_sec" in e for e in errs), errs)

    # --- learn
    tmp_models = Path(tmp) / "models.json"
    shutil.copy(vl.DEFAULT_MODELS, tmp_models)
    seed_doc = json.loads(tmp_models.read_text(encoding="utf-8"))
    for m in seed_doc.get("models", []):
        m["evidence"] = []
        m["evidence_count"] = 0
        m["distinct_creators"] = 0
        m["confidence"] = "seed"
    tmp_models.write_text(json.dumps(seed_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    records_dir = Path(tmp) / "records"
    records_dir.mkdir()
    for i, creator in enumerate(["创作者甲", "创作者乙", "创作者丙"], 1):
        r = json.loads(json.dumps(rec_template))
        r["teardown_id"] = f"td-test-{i:03d}"
        r["creator"] = creator
        r["layers"] = {
            "hook": ["hook.question"],
            "structure": ["structure.listicle"] if i == 1 else [],
        }
        (records_dir / f"r{i}.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    (records_dir / "note.json").write_text(json.dumps({"schema_version": "other"}), encoding="utf-8")
    (records_dir / "broken.json").write_text("{", encoding="utf-8")

    rc, out, err = run_cli(["learn", "--records", str(records_dir), "--models", str(tmp_models)])
    check("learn dry-run exit 0", rc == 0, err)
    check("learn dry-run report", "变化（2）" in out and "预演" in out and "跳过：2" in out, out[:500])
    before = json.loads(tmp_models.read_text(encoding="utf-8"))
    q0 = next(m for m in before["models"] if m["id"] == "hook.question")
    check("learn dry-run does not write", q0["confidence"] == "seed" and q0["evidence_count"] == 0, q0["confidence"])

    report_path = Path(tmp) / "learn-report.md"
    rc, out, err = run_cli(
        [
            "learn", "--records", str(records_dir), "--models", str(tmp_models),
            "--write", "--out", str(report_path),
        ]
    )
    check("learn write exit 0", rc == 0, err)
    check("learn writes report", report_path.exists() and "成功逻辑学习报告" in report_path.read_text(encoding="utf-8"))
    after = json.loads(tmp_models.read_text(encoding="utf-8"))
    q = next(m for m in after["models"] if m["id"] == "hook.question")
    check(
        "learn validates hook.question from 3 creators",
        q["confidence"] == "validated" and q["distinct_creators"] == 3 and q["evidence_count"] == 3,
        q,
    )
    lst = next(m for m in after["models"] if m["id"] == "structure.listicle")
    check(
        "learn marks structure.listicle candidate",
        lst["confidence"] == "candidate" and lst["evidence_count"] == 1 and lst["distinct_creators"] == 1,
        lst,
    )
    untouched = next(m for m in after["models"] if m["id"] == "hook.pain-point")
    check(
        "learn leaves untouched model seed",
        untouched["confidence"] == "seed" and untouched["evidence_count"] == 0,
        untouched,
    )

    rc, out, err = run_cli(["learn", "--records", str(records_dir), "--models", str(tmp_models), "--write"])
    check("learn second run idempotent", rc == 0 and "变化（0）" in out, out[:300])

    unknown_path = Path(tmp) / "unknown.json"
    unk = json.loads(json.dumps(rec_template))
    unk["teardown_id"] = "td-test-unknown"
    unk["layers"] = {"hook": ["hook.unknown-x"]}
    unknown_path.write_text(json.dumps(unk, ensure_ascii=False), encoding="utf-8")
    rc, out, err = run_cli(["learn", "--records", str(unknown_path), "--models", str(tmp_models)])
    check("learn reports unknown model", rc == 0 and "hook.unknown-x" in out and "未登记模型（1）" in out, out[:500])

    # --- combine
    out1 = Path(tmp) / "combo1.md"
    out2 = Path(tmp) / "combo2.md"
    out3 = Path(tmp) / "combo3.md"
    rc, _, err = run_cli(
        ["combine", "--platform", "douyin", "--count", "3", "--rng-seed", "11", "--out", str(out1)]
    )
    check("combine exit 0", rc == 0, err)
    run_cli(["combine", "--platform", "douyin", "--count", "3", "--rng-seed", "11", "--out", str(out2)])
    check(
        "combine deterministic for same seed",
        out1.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8"),
    )
    rc, _, err = run_cli(
        [
            "combine", "--platform", "bilibili", "--count", "2", "--rng-seed", "11",
            "--hook", "question", "--structure", "listicle", "--out", str(out3),
        ]
    )
    t3 = out3.read_text(encoding="utf-8")
    check("combine honors fixed dimensions", rc == 0 and "hook.question|structure.listicle|" in t3, t3[:300])
    check("combine count sections", t3.count("## 组合 ") == 2, t3.count("## 组合 "))

    # --- model-add
    rc, out, err = run_cli(
        ["model-add", "--id", "hook.new-trick", "--dimension", "hook", "--name", "新钩子",
         "--definition", "测试用", "--models", str(tmp_models)]
    )
    check("model-add exit 0", rc == 0 and "ADDED hook.new-trick" in out, out + err)
    rc, out, err = run_cli(
        ["model-add", "--id", "hook.new-trick", "--dimension", "hook", "--name", "新钩子",
         "--definition", "测试用", "--models", str(tmp_models)]
    )
    check("model-add rejects duplicate id", rc != 0, out + err)
    rc, out, err = run_cli(
        ["model-add", "--id", "bad-prefix", "--dimension", "hook", "--name", "x",
         "--definition", "y", "--models", str(tmp_models)]
    )
    check("model-add enforces id prefix", rc != 0, out + err)
    rc, out, err = run_cli(["models", "--dimension", "hook", "--models", str(tmp_models)])
    check("models lists dimension", rc == 0 and "hook.new-trick" in out and "hook.question" in out, out[:300])
    rc, out, err = run_cli(["models", "--confidence", "validated", "--models", str(tmp_models), "--json"])
    parsed = json.loads(out)
    check("models --json filters confidence", rc == 0 and [m["id"] for m in parsed] == ["hook.question"], out[:200])
    return tmp_models


def test_forge_library(tmp, tmp_models, model_index):
    lib_path = Path(tmp) / "topics.json"
    shutil.copy(vl.DEFAULT_LIBRARY, lib_path)
    brief_md = Path(tmp) / "brief.md"
    brief_json = Path(tmp) / "brief.json"
    rc, out, err = run_cli(
        [
            "forge", "--platform", "bilibili", "--seed-topic", "零基础用 AI 做头像接单",
            "--pillar", "AI效率工具", "--audience", "想接私活的上班族",
            "--pain", "不知道从哪接单", "--promise", "3 个提示词出 9 张可用头像",
            "--evidence", "实测录屏", "--evidence", "客户聊天记录",
            "--count", "3", "--rng-seed", "5",
            "--out", str(brief_md), "--record", str(brief_json),
            "--library", str(lib_path), "--models", str(tmp_models),
        ]
    )
    check("forge exit 0", rc == 0, err)
    md = brief_md.read_text(encoding="utf-8")
    check(
        "forge brief content",
        "约束六件套" in md and "零基础用 AI 做头像接单" in md and "实测录屏" in md and "查重" in md,
    )
    bj = json.loads(brief_json.read_text(encoding="utf-8"))
    check("forge record schema", bj.get("schema_version") == "viral-topic-brief.v1", bj.get("schema_version"))
    check("forge candidate count", len(bj.get("candidates", [])) == 3, len(bj.get("candidates", [])))
    ok_cand = all(
        len(c["combo_code"].split("|")) == len(vl.DIMENSIONS)
        and all(mid in model_index for mid in c["combo_code"].split("|"))
        for c in bj["candidates"]
    )
    check("forge candidate combos valid", ok_cand)
    check(
        "forge duplicate_check present",
        {"query", "flagged", "closest", "threshold"} <= set(bj.get("duplicate_check", {})),
    )

    dup_json = Path(tmp) / "brief-dup.json"
    rc, out, err = run_cli(
        [
            "forge", "--platform", "bilibili",
            "--seed-topic", "2026 AI工具红黑榜：只留5个，3类别碰",
            "--count", "1", "--rng-seed", "5", "--record", str(dup_json),
            "--library", str(lib_path), "--models", str(tmp_models),
        ]
    )
    dj = json.loads(dup_json.read_text(encoding="utf-8"))
    check("forge flags duplicate seed topic", rc == 0 and dj["duplicate_check"]["flagged"] is True, dj.get("duplicate_check"))

    # --- library add from brief
    rc, out, err = run_cli(
        [
            "library", "add", "--from-brief", str(brief_json), "--pick", "1",
            "--title", "AI头像接单保姆教程：3个提示词出9张", "--score", "85",
            "--library", str(lib_path),
        ]
    )
    check("library add from brief", rc == 0 and "ADDED tp-" in out, out + err)
    added_id = out.strip().split()[1] if out.strip() else ""
    lib_after = json.loads(lib_path.read_text(encoding="utf-8"))
    added = next((t for t in lib_after["topics"] if t["id"] == added_id), None)
    check(
        "library add entry fields",
        added is not None
        and added["archetype"] == bj["candidates"][0]["models"]["topic"]
        and added["model_combo"] == bj["candidates"][0]["combo_code"]
        and added["score"] == 85
        and added["status"] == "candidate"
        and added["platforms"] == ["bilibili"]
        and bool(added["promise"]),
        added,
    )

    rc, out, err = run_cli(
        [
            "library", "add", "--from-brief", str(brief_json), "--pick", "1",
            "--title", "AI头像接单保姆教程：3个提示词出9张", "--library", str(lib_path),
        ]
    )
    check("library add rejects duplicate", rc != 0 and "疑似重复" in (out + err), out + err)
    rc, out, err = run_cli(
        [
            "library", "add", "--from-brief", str(brief_json), "--pick", "1",
            "--title", "AI头像接单保姆教程：3个提示词出9张", "--allow-duplicate",
            "--notes", "第二条测试", "--library", str(lib_path),
        ]
    )
    check("library add allows duplicate with flag", rc == 0 and "ADDED tp-" in out, out + err)

    rc, out, err = run_cli(["library", "search", "--query", "红黑榜", "--library", str(lib_path)])
    check("library search finds seed topic", rc == 0 and "tp-20261214-001" in out, out)
    rc, out, err = run_cli(["library", "list", "--status", "candidate", "--library", str(lib_path)])
    check("library list filters status", rc == 0 and "candidate" in out and "published" not in out, out[:300])

    rc, out, err = run_cli(
        [
            "library", "update", added_id, "--status", "published",
            "--views", "12000", "--likes", "900", "--favorites", "1500", "--comments", "80",
            "--lesson", "教程类收藏率高，封面要放提示词截图",
            "--source-teardown", "td-20261214-001", "--library", str(lib_path),
        ]
    )
    check("library update exit 0", rc == 0, err)
    lib_up = json.loads(lib_path.read_text(encoding="utf-8"))
    t = next(x for x in lib_up["topics"] if x["id"] == added_id)
    check(
        "library update fields",
        t["status"] == "published"
        and t["performance"].get("views") == 12000
        and t["performance"].get("likes") == 900
        and "教程类收藏率高，封面要放提示词截图" in t["lessons"]
        and t["source_teardowns"] == ["td-20261214-001"]
        and bool(t.get("published_at")),
        t,
    )

    rc, out, err = run_cli(["library", "stats", "--library", str(lib_path)])
    check("library stats output", rc == 0 and "总数：" in out and "按题材模型" in out and "published" in out, out[:400])
    rc, out, err = run_cli(["library", "gaps", "--platform", "weixin", "--library", str(lib_path), "--models", str(tmp_models)])
    check(
        "library gaps lists uncovered weixin archetypes",
        rc == 0 and "topic.tutorial" in out and "缺口" in out,
        out[:300],
    )
    rc, out, err = run_cli(["library", "gaps", "--library", str(lib_path), "--models", str(tmp_models), "--platform", "bilibili"])
    check("library gaps bilibili non-empty", rc == 0, err)


def test_teardown_helpers(model_index):
    check("extract_bvid from text", td.extract_bvid("看这个 " + "BV1ab411c7xy" + " 不错") == "BV1ab411c7xy")
    rejected = False
    try:
        td.extract_bvid("没有编号")
    except SystemExit:
        rejected = True
    check("extract_bvid rejects garbage", rejected)
    check("parse_fps rational", abs(td.parse_fps("30000/1001") - 29.97) < 0.01 and td.parse_fps("0/0") == 0.0)
    check("sanitize_stem", td.sanitize_stem("AI 编程_实录 v2!!") == "ai-编程-实录-v2", td.sanitize_stem("AI 编程_实录 v2!!"))
    times = td.plan_frame_times(60, [10.5, 20.0, 40.0], 12)
    check("plan_frame_times early dense", all(t in times for t in (0.0, 0.5, 1.0, 2.0, 3.0)), times)
    check("plan_frame_times includes scene cuts", 10.5 in times and 20.0 in times, times)
    check(
        "plan_frame_times sorted capped",
        times == sorted(times) and len(times) <= 12 and len(set(times)) == len(times),
        times,
    )
    short = td.plan_frame_times(2.5, [], 12)
    check(
        "plan_frame_times short video stays in range",
        bool(short) and all(0 <= t < 2.5 for t in short) and short[0] == 0.0 and len(short) >= 3,
        short,
    )

    with tempfile.TemporaryDirectory() as t2:
        srt = Path(t2) / "a.srt"
        srt.write_text(
            "1\n00:00:00,000 --> 00:00:02,000\n第一句口播\n\n2\n00:00:02,000 --> 00:00:04,000\n第二句口播\n",
            encoding="utf-8",
        )
        text = td.read_transcript(str(srt))
        check("read_transcript strips srt scaffolding", text == "第一句口播 第二句口播", text)
        check("read_transcript missing file", td.read_transcript(str(Path(t2) / "none.srt")) == "")

    meta = td.base_meta("douyin", "demo.mp4")
    meta["title"] = "示例短视频"
    meta["duration_sec"] = 30
    meta["stats"] = {"view": 10000, "like": 800, "coin": 0, "favorite": 300, "reply": 40, "danmaku": 12}
    meta["frames"] = [{"index": 1, "time_sec": 0.0, "file": "frames/a-01-00.00s.jpg"}]
    meta["local"] = {
        "width": 1080, "height": 1920, "fps": 30.0, "duration": 30.0, "has_audio": True,
        "scene_cuts": [5.2], "loudness": {"mean_db": -18.0, "max_db": -3.0},
    }
    draft = td.render_draft(meta)
    check(
        "render_draft sections",
        all(k in draft for k in ("拆解草稿", "数据卡", "七层模型回填", "关键帧", "洞察回填", "本地视频分析")),
    )
    check(
        "render_draft frame listing and rates",
        "frames/a-01-00.00s.jpg" in draft and "8.00%" in draft,
        draft[:400],
    )
    rec = td.build_record(meta)
    check(
        "build_record skeleton",
        rec["schema_version"] == "viral-teardown.v1"
        and rec["duration_sec"] == 30
        and all(rec["layers"][d] == [] for d in vl.DIMENSIONS)
        and rec["stats"]["view"] == 10000,
    )
    check("build_record skeleton awaits fill (validate fails)", bool(vl.validate_record(rec, model_index)))
    draft_noframes = td.render_draft(td.base_meta("other", "x.mp4"))
    check("render_draft no-frames hint", "未抽帧" in draft_noframes)


def test_diagnose(models_doc):
    benchmarks = dg.load_json(dg.DEFAULT_BENCHMARKS)
    check("benchmarks schema", benchmarks.get("schema_version") == "viral-benchmarks.v1", benchmarks.get("schema_version"))
    defaults = benchmarks.get("defaults", {})
    check(
        "benchmarks defaults complete",
        all(
            k in defaults
            for k in (
                "distribution_floor", "cover_ctr_min", "avg_view_ratio_min", "two_sec_bounce_max",
                "three_sec_rate_min", "like_rate_min", "comment_rate_min", "share_rate_min", "fav_rate_min", "follow_rate_min",
            )
        ),
        sorted(defaults),
    )

    check("benchmarks weixin 3s override 45", benchmarks.get("platform_overrides", {}).get("weixin", {}).get("three_sec_rate_min") == 45.0, benchmarks.get("platform_overrides", {}).get("weixin"))

    tpl = json.loads((LAB / "templates" / "postmortem.json").read_text(encoding="utf-8"))
    check("postmortem template validates", not dg.validate_review(tpl), dg.validate_review(tpl))
    check("postmortem template includes 3s fields", tpl["platforms"]["douyin"].get("three_sec_rate") == 60.0 and tpl["platforms"]["douyin"].get("avg_view_time_sec") == 21.0, tpl["platforms"]["douyin"])
    ok_res = dg.diagnose(tpl, benchmarks, models_doc)
    check("diagnose template healthy verdict", ok_res["overall"]["score"] >= 70 and ok_res["overall"]["label"] == "可放大", ok_res["overall"])
    check("diagnose template no critical finding", not any(f["level"] == "critical" for r in ok_res["platforms"].values() for f in r["findings"]))

    bad = {
        "schema_version": "viral-postmortem.v1",
        "id": "pm-selftest-bad",
        "title": "2026 AI工具红黑榜｜旧品牌·栏目名 01：5个真省时间，3类只是假忙",
        "avoid_in_title": ["旧品牌"],
        "video": {
            "duration_sec": 255,
            "hook_text": "大家好，我是主讲人，今天我们来聊聊 AI。",
            "has_real_demo": False,
            "has_human_presence": False,
            "ai_voice": True,
            "has_interaction_cta": False,
            "has_pinned_comment": False,
        },
        "platforms": {
            "douyin": {
                "title": "GPT-6.3 Astra刷屏！GPT在各行各业能干啥？实测盘点",
                "duration_sec": 255,
                "views": 78,
                "likes": 2,
                "comments": 0,
                "shares": 0,
                "favorites": 0,
                "follows": 0,
                "cover_ctr": 0,
                "avg_view_ratio": 10.19,
            },
            "bilibili": {
                "title": "2026 AI工具红黑榜｜旧品牌·栏目名 01：5个真省时间，3类只是假忙",
                "views": 100,
                "likes": 5,
                "comments": 1,
                "self_comments": 1,
                "shares": 0,
                "favorites": 0,
                "coins": 0,
            },
        },
    }
    check("diagnose bad fixture validates", not dg.validate_review(bad), dg.validate_review(bad))
    res = dg.diagnose(bad, benchmarks, models_doc)
    check("diagnose bad verdict rebuild", res["overall"]["score"] < 45 and res["overall"]["label"] == "需重做", res["overall"])
    codes = {f["code"] for r in res["platforms"].values() for f in r["findings"]}
    check(
        "diagnose finds cover/retention/engagement/conversion leaks",
        {"cover_ctr_low", "retention_low", "like_rate_low", "comment_rate_low", "share_rate_low", "fav_rate_low", "follow_rate_low"} <= codes,
        sorted(codes),
    )
    c_codes = {f["code"] for f in res["content_findings"]}
    check(
        "diagnose content checks flag title/hook/demo/human/cta",
        {"title_too_long", "title_internal_label", "title_avoid_term", "title_generic_word", "hook_greeting", "no_real_demo", "ai_voice_no_human", "no_interaction_cta", "no_pinned_comment"} <= c_codes,
        sorted(c_codes),
    )
    check(
        "diagnose does not blame duration",
        not any("时长" in f.get("scope", "") or "duration" in f.get("code", "") for f in res["content_findings"]) and "45–75" not in res["overall"]["advice"],
        res["content_findings"],
    )
    ret_rx = next((p for p in res["prescriptions"] if p["key"] == "retention_low"), None)
    check(
        "retention prescription focuses on content not shortening",
        bool(ret_rx) and "不是时长" in ret_rx["action"] and "拆条" not in ret_rx["action"] and "45–75" not in ret_rx["action"],
        ret_rx,
    )
    bili = res["platforms"]["bilibili"]
    check("self_comments excluded from comment rate", bili["rates"]["comment_rate"] == 0.0 and bili["rates"]["comments_effective"] == 0, bili["rates"])
    check("diagnose rates math", res["platforms"]["douyin"]["rates"]["like_rate"] == round(2 / 78 * 100, 2), res["platforms"]["douyin"]["rates"])
    rx_keys = {p["key"] for p in res["prescriptions"]}
    check(
        "diagnose prescriptions cover leaks",
        {"packaging_low", "retention_low", "no_real_demo", "ai_voice_no_human", "engagement_low", "follow_rate_low"} <= rx_keys,
        sorted(rx_keys),
    )
    model_index = vl.model_map(models_doc)
    rx_models = [m["id"] for p in res["prescriptions"] for m in p["models"]]
    check("diagnose prescriptions only existing validated models", bool(rx_models) and all(model_index.get(mid, {}).get("confidence") == "validated" for mid in rx_models), rx_models)
    check("diagnose marks small sample gap", any("小样本" in g for r in res["platforms"].values() for g in r["gaps"]), res["platforms"]["douyin"]["gaps"])
    check(
        "diagnose 2s bounce high",
        any(f["code"] == "two_sec_bounce_high" for f in dg.diagnose({**bad, "platforms": {"douyin": {**bad["platforms"]["douyin"], "two_sec_bounce": 62.0}}}, benchmarks, models_doc)["platforms"]["douyin"]["findings"]),
    )

    # 微信视频号 3 秒漏斗回归：3 秒完播 30%、整条完播 4.3%
    wx = json.loads(json.dumps(tpl))
    wx["platforms"] = {
        "weixin": {
            "title": "这5个工具实测，3个别碰",
            "duration_sec": 400,
            "views": 12093,
            "likes": 0,
            "comments": 0,
            "shares": 0,
            "favorites": 0,
            "follows": 0,
            "three_sec_rate": 30.0,
            "complete_rate": 4.3,
            "avg_view_time_sec": 20.0,
        }
    }
    check("weixin 3s fixture validates", not dg.validate_review(wx), dg.validate_review(wx))
    wx_res = dg.diagnose(wx, benchmarks, models_doc)
    wx_p = wx_res["platforms"]["weixin"]
    fn = wx_p.get("funnel")
    check(
        "weixin 3s funnel per-100 math (30% / 4.3%)",
        bool(fn)
        and fn["per_100"] == {"drop_before_3s": 70.0, "drop_after_3s": 25.7, "full_completion": 4.3}
        and fn["conditional_completion"] == 14.33,
        fn,
    )
    wx_codes = {x["code"] for x in wx_p["findings"]}
    check("weixin 3s low finding raised", "three_sec_rate_low" in wx_codes, sorted(wx_codes))
    wx_rx = next((p for p in wx_res["prescriptions"] if p["key"] == "three_sec_rate_low"), None)
    check(
        "weixin 3s prescription blames hook not duration",
        bool(wx_rx) and "3 秒完播低与总时长无关" in wx_rx["title"] and "不要先砍时长" in wx_rx["action"] and "保持现有总时长" in wx_rx["action"],
        wx_rx,
    )
    check("weixin 3s next experiment says don't cut length first", "不要先砍时长" in wx_res["next_experiment"] and "保持总时长不变" in wx_res["next_experiment"], wx_res["next_experiment"])
    check(
        "weixin avg view ratio derived from avg_view_time_sec",
        wx_p["metrics"].get("avg_view_ratio") == 5.0 and wx_p["metrics"].get("avg_view_ratio_derived") is True and any("推算" in g for g in wx_p["gaps"]),
        (wx_p["metrics"].get("avg_view_ratio"), wx_p["gaps"]),
    )
    wx_md = dg.render_markdown(wx_res)
    check(
        "weixin 3s markdown shows columns and per-100 funnel",
        all(k in wx_md for k in ("3 秒完播", "完播率", "每 100 次播放", "3 秒前流失 70.00", "3 秒后流失 25.70", "看完 4.30", "3 秒后条件完播 14.33%")),
        wx_md[:600],
    )

    # 3 秒字段校验：越界/负数拒绝；别名可归一化
    bad_three = json.loads(json.dumps(tpl))
    bad_three["platforms"]["douyin"]["three_sec_rate"] = 130
    check("validate rejects three_sec_rate > 100", bool(dg.validate_review(bad_three)))
    bad_avg_time = json.loads(json.dumps(tpl))
    bad_avg_time["platforms"]["douyin"]["avg_view_time_sec"] = -1
    check("validate rejects negative avg_view_time_sec", bool(dg.validate_review(bad_avg_time)))
    alias_three = json.loads(json.dumps(wx))
    alias_three["platforms"]["weixin"].pop("three_sec_rate")
    alias_three["platforms"]["weixin"]["3s_completion_rate"] = 30.0
    alias_three["platforms"]["weixin"].pop("avg_view_time_sec")
    alias_three["platforms"]["weixin"]["avg_watch_time_sec"] = 20.0
    check("three_sec_rate and avg_view_time_sec aliases normalize", not dg.validate_review(alias_three), dg.validate_review(alias_three))
    alias_res = dg.diagnose(alias_three, benchmarks, models_doc)
    check("alias funnel matches canonical", alias_res["platforms"]["weixin"]["funnel"]["conditional_completion"] == 14.33, alias_res["platforms"]["weixin"]["funnel"])

    # 缺数据平台/缺 views/非法百分比都要被校验拒绝
    no_views = json.loads(json.dumps(tpl))
    del no_views["platforms"]["douyin"]["views"]
    check("validate rejects missing views", bool(dg.validate_review(no_views)))
    unknown = json.loads(json.dumps(tpl))
    unknown["platforms"]["unknown-platform"] = {"views": 1}
    check("validate rejects unknown platform", any("未知平台" in e for e in dg.validate_review(unknown)))
    bad_pct = json.loads(json.dumps(tpl))
    bad_pct["platforms"]["douyin"]["cover_ctr"] = 180
    check("validate rejects percentage > 100", bool(dg.validate_review(bad_pct)))
    bad_schema = json.loads(json.dumps(tpl))
    bad_schema["schema_version"] = "other"
    check("validate rejects wrong schema", bool(dg.validate_review(bad_schema)))

    md = dg.render_markdown(res)
    check(
        "diagnose markdown sections",
        all(k in md for k in ("复盘诊断", "平台数据与漏斗", "主要漏点", "包装与内容自检", "处方", "数据缺口", "下一条实验")),
        md[:300],
    )

    postmortem_ref = (LAB / "references" / "06-postmortem.md").read_text(encoding="utf-8")
    scheme = "http" + "://"
    abs_tokens = (scheme, "https" + "://", "/" + "Users/", "/" + "home/")
    check("postmortem reference hygiene (no urls or absolute paths)", not any(tok in postmortem_ref for tok in abs_tokens))
    check("postmortem reference covers commands and boundaries", all(k in postmortem_ref for k in ("diagnose.py", "viral-postmortem.v1", "数据缺口", "self_comments")))

    rc_proc = subprocess.run(
        [sys.executable, str(HERE / "diagnose.py"), str(LAB / "templates" / "postmortem.json")],
        capture_output=True, text=True,
    )
    check("diagnose CLI markdown exit 0", rc_proc.returncode == 0 and "复盘诊断" in rc_proc.stdout and "处方" in rc_proc.stdout, rc_proc.stderr[:300])
    with tempfile.TemporaryDirectory() as tmp:
        bad_path = Path(tmp) / "bad.json"
        bad_path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
        md_path = Path(tmp) / "report.md"
        json_path = Path(tmp) / "report.json"
        p1 = subprocess.run([sys.executable, str(HERE / "diagnose.py"), str(bad_path), "--out", str(md_path)], capture_output=True, text=True)
        check("diagnose CLI writes markdown", p1.returncode == 0 and md_path.exists() and "需重做" in md_path.read_text(encoding="utf-8"), p1.stderr[:300])
        p2 = subprocess.run([sys.executable, str(HERE / "diagnose.py"), str(bad_path), "--json", "--out", str(json_path)], capture_output=True, text=True)
        parsed = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else {}
        check("diagnose CLI writes diagnosis json", p2.returncode == 0 and parsed.get("schema_version") == "viral-diagnosis.v1" and parsed.get("overall", {}).get("label") == "需重做", p2.stderr[:300])
        bad_in = Path(tmp) / "invalid.json"
        bad_in.write_text(json.dumps({"schema_version": "viral-postmortem.v1", "id": "x", "title": "x", "platforms": {}}), encoding="utf-8")
        p3 = subprocess.run([sys.executable, str(HERE / "diagnose.py"), str(bad_in)], capture_output=True, text=True)
        check("diagnose CLI invalid input exit 2", p3.returncode == 2 and "校验失败" in p3.stderr, (p3.returncode, p3.stderr[:200]))


def main():
    for rel in REQUIRED:
        check("file exists " + rel, (LAB / rel).exists())
    models_doc = test_models()
    model_index = vl.model_map(models_doc)
    test_library(models_doc)
    test_templates(model_index)
    rec_template = json.loads((LAB / "templates" / "teardown-record.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp_models = test_validate_learn_combine(tmp, rec_template, model_index)
        test_forge_library(tmp, tmp_models, model_index)
    test_teardown_helpers(model_index)
    test_diagnose(models_doc)
    print("")
    print("TOTAL %d  FAIL %d" % (total, len(failures)))
    if failures:
        print("FAILED: " + ", ".join(failures[:10]))
        return 1
    print("OK media-viral-lab selftest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
