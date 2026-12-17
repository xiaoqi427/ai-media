#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抖音发布包准备：横转竖、双封面、标题/简介文本、publish-plan.json。

只调用本机 ffmpeg/ffprobe，不联网、不上传、不读写账号凭据、不点发布按钮。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERTICAL = Path(__file__).resolve().parent / "douyin-vertical.py"
PLAN_TEMPLATE = ROOT / "templates" / "publish-plan.json"

TITLE_MAX = 30
DESC_MAX = 1000
TOPIC_MIN = 3
TOPIC_MAX = 5


def fail(message):
    print("ERROR " + message, file=sys.stderr)
    raise SystemExit(2)


def run(cmd, dry_run=False):
    if dry_run:
        print(" ".join(str(part) for part in cmd))
        return
    subprocess.run(cmd, check=True)


def probe(path):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_format", "-show_streams", str(path),
        ],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    return {
        "duration_s": round(float(data.get("format", {}).get("duration", 0)), 3),
        "size_bytes": int(data.get("format", {}).get("size", 0)),
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": video.get("r_frame_rate"),
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name"),
        "has_audio": bool(audio),
    }


def fps_value(raw):
    if not raw or "/" not in str(raw):
        return 0.0
    num, den = str(raw).split("/", 1)
    try:
        return float(num) / float(den)
    except (ValueError, ZeroDivisionError):
        return 0.0


def normalize_text(text):
    return re.sub(r"\s+", " ", text.replace("\r", " ").replace("\n", " ")).strip()


def parse_topics(raw):
    items = []
    seen = set()
    for part in re.split(r"[,，]", raw):
        topic = part.strip().strip("#").strip()
        if topic and topic not in seen:
            seen.add(topic)
            items.append(topic)
    return items


def read_required(path, label):
    if not path.is_file():
        fail(label + " 不存在或不可读: " + str(path))
    return normalize_text(path.read_text(encoding="utf-8"))


def unique_output(export_dir, date_tag):
    candidate = export_dir / (date_tag + "-vertical.mp4")
    index = 2
    while candidate.exists():
        candidate = export_dir / (date_tag + "-vertical-" + str(index) + ".mp4")
        index += 1
    return candidate


def ensure_aac(video, dry_run=False):
    info = probe(video)
    if not info["has_audio"] or info["audio_codec"] == "aac":
        return info
    temp = video.with_name(video.stem + ".aac.mp4")
    run([
        "ffmpeg", "-v", "warning", "-y", "-i", str(video),
        "-map", "0:v:0", "-map", "0:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(temp),
    ], dry_run)
    if not dry_run:
        temp.replace(video)
    return probe(video)


def cover_check(path, width, height):
    if not path.is_file():
        return False, "missing"
    info = probe(path)
    ok = info["width"] == width and info["height"] == height
    return ok, str(info["width"]) + "x" + str(info["height"])


def build_plan(args, title, description, topics):
    base = json.loads(PLAN_TEMPLATE.read_text(encoding="utf-8"))
    base["item"] = args.item or args.package.name
    base["account"] = args.account
    base["created_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    base["source"] = {"file": str(args.source), "duration_s": 0}
    base["video"] = {"file": "", "spec": "1080x1920 30fps H.264/AAC"}
    base["title"] = title
    base["description"] = description
    base["topics"] = topics
    base["covers"] = {"vertical_9x16": "", "vertical_3x4": "", "horizontal_4x3": ""}
    base["ai_declaration"] = args.ai_declaration
    base["original_declaration"] = bool(args.original_declaration)
    base["gates"] = {
        "format": "fail",
        "compliance": "pending",
        "promotion": "not-applicable",
        "publish": "owner",
    }
    base["authorization"] = {"authorized_by": "", "authorized_at": ""}
    base["receipt"] = {
        "work_id": "", "url": "", "published_at": "", "review_status": "",
    }
    return base


def main():
    parser = argparse.ArgumentParser(description="生成抖音竖屏发布包（不发布）")
    parser.add_argument("--package", required=True, type=Path, help="内容工作区目录")
    parser.add_argument("--source", required=True, type=Path, help="16:9 横屏成片")
    parser.add_argument("--title-file", required=True, type=Path, help="标题文本")
    parser.add_argument("--desc-file", required=True, type=Path, help="简介文本")
    parser.add_argument("--topics", required=True, help="3–5 个话题，逗号分隔")
    parser.add_argument("--overlay", type=Path, help="1080x1920 透明 PNG 角标")
    parser.add_argument("--bg", type=Path, help="1080x1920 深色排版框背景图（如 sph-vertical.py 生成），替代 gblur 模糊底")
    parser.add_argument("--cover-at", type=float, default=3.0, help="抽封面帧的秒数")
    parser.add_argument("--cover-4x3", type=Path, help="已有 4:3 横版封面源图")
    parser.add_argument("--safe-margin", type=int, default=0, help="竖屏左右安全边距 px（防全面屏裁边，深色排版框推荐 96）")
    parser.add_argument("--account", default="", help="账号标识，仅写入计划")
    parser.add_argument("--item", default="", help="工作项名，默认取目录名")
    parser.add_argument("--ai-declaration", default="内容由AI生成")
    parser.add_argument("--original-declaration", action="store_true")
    parser.add_argument("--confirm", action="store_true", help="确认写入文件")
    parser.add_argument("--dry-run", action="store_true", help="只打印计划与命令")
    parser.add_argument("--json-out", type=Path, help="摘要写入 JSON")
    args = parser.parse_args()

    if not args.source.is_file():
        fail("source 不存在或不可读")
    if args.overlay and not args.overlay.is_file():
        fail("overlay 不存在或不可读")
    if args.bg and not args.bg.is_file():
        fail("bg 不存在或不可读")
    if args.cover_4x3 and not args.cover_4x3.is_file():
        fail("cover-4x3 不存在或不可读")
    if args.safe_margin < 0 or args.safe_margin * 2 >= 1080:
        fail("safe-margin 需在 0 到 width/2 之间")
    if not VERTICAL.is_file():
        fail("找不到竖屏工具: " + str(VERTICAL))
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        fail("需要本机 ffmpeg 与 ffprobe")

    title = read_required(args.title_file, "title-file")
    description = read_required(args.desc_file, "desc-file")
    topics = parse_topics(args.topics)

    if not 1 <= len(title) <= TITLE_MAX:
        fail("标题长度需在 1–%d 字之间，当前 %d 字" % (TITLE_MAX, len(title)))
    if not 1 <= len(description) <= DESC_MAX:
        fail("简介长度需在 1–%d 字之间，当前 %d 字" % (DESC_MAX, len(description)))
    if not TOPIC_MIN <= len(topics) <= TOPIC_MAX:
        fail("话题需 %d–%d 个，当前 %d 个" % (TOPIC_MIN, TOPIC_MAX, len(topics)))

    source_info = probe(args.source)
    if source_info["duration_s"] <= 0:
        fail("source 时长无效")
    if not source_info["width"] or not source_info["height"]:
        fail("source 没有视频流")
    if args.package.exists() and not args.package.is_dir():
        fail("package 不是目录")
    warnings = []
    if source_info["width"] and source_info["height"] and source_info["width"] <= source_info["height"]:
        warnings.append("source 不是横屏，仍按 1080x1920 输出，请人工确认")

    package = args.package
    export_dir = package / "export"
    assets_dir = package / "assets"
    date_tag = datetime.now().strftime("%Y-%m-%d")
    out = unique_output(export_dir, date_tag)
    plan_path = package / "publish-plan.json"

    if plan_path.exists() and args.confirm and not args.dry_run:
        fail("publish-plan.json 已存在；换一个 package，或先人工处理旧计划")

    plan = build_plan(args, title, description, topics)
    if args.safe_margin:
        plan["safe_margin"] = args.safe_margin
    if args.bg:
        plan["background"] = {"mode": "image", "bg": str(args.bg)}
    plan["source"]["duration_s"] = source_info["duration_s"]
    plan["video"]["file"] = str(out)
    plan["covers"] = {
        "vertical_9x16": str(assets_dir / "cover.jpg"),
        "vertical_3x4": str(assets_dir / "cover-3x4.jpg"),
        "horizontal_4x3": str(assets_dir / "cover-4x3.jpg") if args.cover_4x3 else "",
    }
    plan["commands"] = {
        "upload": "node <media-ops-cycle>/platforms/douyin/tools/douyin-publish.mjs upload --file "
                  + str(out) + " --confirm",
        "fill": "node <media-ops-cycle>/platforms/douyin/tools/douyin-publish.mjs fill "
                + "--title-file " + str(assets_dir / "title.txt")
                + " --desc-file " + str(assets_dir / "desc.txt") + " --confirm",
        "topics": "node <media-ops-cycle>/platforms/douyin/tools/douyin-publish.mjs topics "
                  + "--desc-file " + str(assets_dir / "desc.txt")
                  + " --topics '" + ",".join(topics) + "' --confirm",
    }

    if args.dry_run:
        cmd = [sys.executable, str(VERTICAL), "--input", str(args.source), "--out", str(out),
               "--cover-at", str(args.cover_at), "--cover-dir", str(assets_dir),
               "--cover-prefix", "cover", "--dry-run"]
        if args.overlay:
            cmd += ["--overlay", str(args.overlay)]
        if args.bg:
            cmd += ["--bg", str(args.bg)]
        if args.cover_4x3:
            cmd += ["--cover-4x3", str(args.cover_4x3)]
        if args.safe_margin:
            cmd += ["--safe-margin", str(args.safe_margin)]
        run(cmd, dry_run=False)
        plan["status"] = "dry-run"
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    if not args.confirm:
        fail("写入文件需要 --confirm；只看计划请加 --dry-run")

    export_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    cmd = [sys.executable, str(VERTICAL), "--input", str(args.source), "--out", str(out),
           "--cover-at", str(args.cover_at), "--cover-dir", str(assets_dir),
           "--cover-prefix", "cover", "--json-out", str(assets_dir / "vertical-report.json")]
    if args.overlay:
        cmd += ["--overlay", str(args.overlay)]
    if args.bg:
        cmd += ["--bg", str(args.bg)]
    if args.cover_4x3:
        cmd += ["--cover-4x3", str(args.cover_4x3)]
    if args.safe_margin:
        cmd += ["--safe-margin", str(args.safe_margin)]
    try:
        run(cmd)
    except subprocess.CalledProcessError as exc:
        fail("竖屏转换失败: " + str(exc))

    video_info = ensure_aac(out)
    (assets_dir / "title.txt").write_text(title + "\n", encoding="utf-8")
    (assets_dir / "desc.txt").write_text(description + "\n", encoding="utf-8")

    checks = []
    checks.append(("video 1080x1920", video_info["width"] == 1080 and video_info["height"] == 1920,
                   str(video_info["width"]) + "x" + str(video_info["height"])))
    checks.append(("video h264", video_info["video_codec"] == "h264", str(video_info["video_codec"])))
    checks.append(("video 30fps", abs(fps_value(video_info["fps"]) - 30.0) <= 0.05, str(video_info["fps"])))
    checks.append(("audio aac or none", (not video_info["has_audio"]) or video_info["audio_codec"] == "aac",
                   str(video_info["audio_codec"])))
    for label, path, width, height in (
        ("cover 9x16", assets_dir / "cover.jpg", 1080, 1920),
        ("cover 3x4", assets_dir / "cover-3x4.jpg", 1080, 1440),
        ("cover 4x3", assets_dir / "cover-4x3.jpg", 1440, 1080),
    ):
        if label == "cover 4x3" and not args.cover_4x3:
            continue
        ok, detail = cover_check(path, width, height)
        checks.append((label, ok, detail))

    if not video_info["has_audio"]:
        warnings.append("成片没有音轨，请在发布前确认是否符合预期")

    format_ok = all(item[1] for item in checks)
    plan["status"] = "ready-for-publish" if format_ok else "needs-fix"
    plan["gates"]["format"] = "pass" if format_ok else "fail"
    plan["format_checks"] = [
        {"check": item[0], "ok": item[1], "detail": item[2]} for item in checks
    ]
    plan["warnings"] = warnings

    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "plan": str(plan_path),
        "video": str(out),
        "format_ok": format_ok,
        "checks": plan["format_checks"],
        "warnings": warnings,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if format_ok else 3


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print("ffmpeg failed: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
