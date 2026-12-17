#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""微信生态本地准备工具：视频号竖屏包 + 公众号文章检查。

只调用本机 ffmpeg/ffprobe，不联网、不上传、不读写账号凭据、不点发布。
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
VIDEO_TEMPLATE = ROOT / "templates" / "publish-plan.json"
ARTICLE_TEMPLATE = ROOT / "templates" / "article-plan.json"

VIDEO_TITLE_MIN = 6
VIDEO_TITLE_MAX = 16
DESC_MAX = 1000
TOPIC_MIN = 2
TOPIC_MAX = 3

ARTICLE_TITLE_MAX = 64
DIGEST_MAX = 120
BODY_MAX = 20000

SCHEME_PLAIN = "http" + "://"
SCHEME_TLS = "https" + "://"

SENSITIVE_WORDS = [
    "包治", "治愈", "根治", "药到病除", "荐股", "保本", "保收益",
    "稳赚", "包过", "保过", "国家级", "最高级", "第一品牌",
    "绝对", "100%有效", "零风险",
]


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


def normalize_line(text):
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
    return normalize_line(path.read_text(encoding="utf-8"))


def read_body(path):
    if not path.is_file():
        fail("body-file 不存在或不可读: " + str(path))
    return path.read_text(encoding="utf-8")


def unique_output(export_dir, date_tag):
    candidate = export_dir / (date_tag + "-vertical.mp4")
    index = 2
    while candidate.exists():
        candidate = export_dir / (date_tag + "-vertical-" + str(index) + ".mp4")
        index += 1
    return candidate


def cover_check(path, width, height):
    if not path.is_file():
        return False, "missing"
    info = probe(path)
    ok = info["width"] == width and info["height"] == height
    return ok, str(info["width"]) + "x" + str(info["height"])


def build_video_plan(args, title, description, topics, out, assets_dir, duration):
    plan = json.loads(VIDEO_TEMPLATE.read_text(encoding="utf-8"))
    plan["item"] = args.item or args.package.name
    plan["account"] = args.account
    plan["created_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    plan["source"] = {"file": str(args.source), "duration_s": duration}
    plan["video"] = {"file": str(out), "spec": "1080x1920 30fps H.264/AAC"}
    plan["short_title"] = title
    plan["description"] = description
    plan["topics"] = topics
    plan["covers"] = {
        "vertical_9x16": str(assets_dir / "cover-9x16.jpg"),
        "vertical_3x4": str(assets_dir / "cover-3x4.jpg"),
        "vertical_6x7": str(assets_dir / "cover-6x7.jpg"),
        "horizontal_4x3": str(assets_dir / "cover-4x3.jpg") if args.cover_4x3 else "",
    }
    plan["declarations"] = {
        "ai_generated": bool(args.ai_generated),
        "ai_text": bool(args.ai_text),
        "original": bool(args.original),
        "commercial": bool(args.commercial),
    }
    plan["publish_options"] = {
        "collection": args.collection,
        "location": args.location,
        "activity": args.activity,
        "extension_link": args.extension_link,
        "scheduled_at": args.scheduled_at,
        "visibility": args.visibility,
    }
    plan["commands"] = {
        "upload": "在视频号助手或微信客户端上传 " + str(out),
        "fill": "按 " + str(assets_dir / "title.txt") + " 与 " + str(assets_dir / "desc.txt") + " 填写",
        "topics": "按发布页话题入口逐条添加: " + ", ".join(topics),
    }
    return plan


def extract_cover(video, at, out, crop=None):
    cmd = ["ffmpeg", "-y", "-v", "warning", "-i", str(video), "-ss", str(at), "-frames:v", "1"]
    if crop:
        cmd += ["-vf", crop]
    cmd += ["-q:v", "2", "-update", "1", str(out)]
    subprocess.run(cmd, check=True)


def make_wide_cover(source, out):
    cmd = [
        "ffmpeg", "-y", "-v", "warning", "-i", str(source),
        "-vf", "scale=1440:1080:force_original_aspect_ratio=increase,crop=1440:1080",
        "-q:v", "2", "-update", "1", str(out),
    ]
    subprocess.run(cmd, check=True)


def video_main(args):
    if args.dry_run and args.confirm:
        fail("--dry-run 与 --confirm 不能同时使用")
    if not args.source.is_file():
        fail("source 不存在或不可读")
    if args.overlay and not args.overlay.is_file():
        fail("overlay 不存在或不可读")
    if args.cover_4x3 and not args.cover_4x3.is_file():
        fail("cover-4x3 不存在或不可读")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        fail("需要本机 ffmpeg 与 ffprobe")

    title = read_required(args.title_file, "title-file")
    description = read_required(args.desc_file, "desc-file")
    topics = parse_topics(args.topics)

    if not VIDEO_TITLE_MIN <= len(title) <= VIDEO_TITLE_MAX:
        fail("短标题长度需在 %d–%d 字之间，当前 %d 字" % (VIDEO_TITLE_MIN, VIDEO_TITLE_MAX, len(title)))
    if not 1 <= len(description) <= DESC_MAX:
        fail("描述长度需在 1–%d 字之间，当前 %d 字" % (DESC_MAX, len(description)))
    if not TOPIC_MIN <= len(topics) <= TOPIC_MAX:
        fail("话题需 %d–%d 个，当前 %d 个" % (TOPIC_MIN, TOPIC_MAX, len(topics)))

    source_info = probe(args.source)
    if source_info["duration_s"] <= 0:
        fail("source 时长无效")
    if not source_info["width"] or not source_info["height"]:
        fail("source 没有视频流")

    warnings = []
    if args.source_vertical:
        if not (source_info["width"] == 1080 and source_info["height"] == 1920):
            warnings.append("source 标记为竖屏但不是 1080x1920；将等比缩放并补边")
    elif source_info["width"] <= source_info["height"]:
        warnings.append("source 不是横屏，仍按 1080x1920 输出，请人工确认")
    if not source_info["has_audio"]:
        warnings.append("source 没有音轨，请确认是否符合预期")

    package = args.package
    export_dir = package / "export"
    assets_dir = package / "assets"
    date_tag = datetime.now().strftime("%Y-%m-%d")
    out = unique_output(export_dir, date_tag)
    plan_path = package / "publish-plan.json"

    if plan_path.exists() and args.confirm and not args.dry_run:
        fail("publish-plan.json 已存在；换一个 package，或先人工处理旧计划")

    plan = build_video_plan(args, title, description, topics, out, assets_dir, source_info["duration_s"])

    if args.source_vertical:
        vertical_filter = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
            "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,fps=30[base]"
        )
        if args.overlay:
            cmd = ["ffmpeg", "-y", "-v", "warning", "-i", str(args.source), "-i", str(args.overlay)]
            cmd += [
                "-filter_complex", vertical_filter + ";[1:v]scale=1080:1920[ov];[base][ov]overlay=0:0[outv]",
                "-map", "[outv]", "-map", "0:a?",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                "-r", "30", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", str(out),
            ]
        elif (source_info["width"] == 1080 and source_info["height"] == 1920
              and source_info["video_codec"] == "h264"
              and abs(fps_value(source_info["fps"]) - 30.0) <= 0.05):
            cmd = ["ffmpeg", "-y", "-v", "warning", "-i", str(args.source),
                   "-c", "copy", "-movflags", "+faststart", str(out)]
        else:
            cmd = ["ffmpeg", "-y", "-v", "warning", "-i", str(args.source),
                   "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,"
                          "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,fps=30",
                   "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                   "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                   "-movflags", "+faststart", str(out)]
    else:
        filters = [
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=20:2,eq=brightness=-0.10:saturation=0.85[bg]",
            "[0:v]scale=1080:608:force_original_aspect_ratio=decrease,"
            "pad=1080:608:(ow-iw)/2:(oh-ih)/2:color=black[fg]",
            "[bg][fg]overlay=0:656[base]",
        ]
        if args.overlay:
            filters.append("[1:v]scale=1080:1920[ov]")
            filters.append("[base][ov]overlay=0:0[outv]")
        else:
            filters.append("[base]null[outv]")

        cmd = ["ffmpeg", "-y", "-v", "warning", "-i", str(args.source)]
        if args.overlay:
            cmd += ["-i", str(args.overlay)]
        cmd += [
            "-filter_complex", ";".join(filters),
            "-map", "[outv]", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-r", "30", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(out),
        ]

    at = min(max(args.cover_at, 0.0), max(source_info["duration_s"] - 0.1, 0.0))

    if args.dry_run:
        print(" ".join(str(part) for part in cmd))
        print(" ".join(str(part) for part in [
            "ffmpeg", "-y", "-v", "warning", "-i", str(out), "-ss", str(at),
            "-frames:v", "1", "-q:v", "2", "-update", "1", str(assets_dir / "cover-9x16.jpg"),
        ]))
        print(" ".join(str(part) for part in [
            "ffmpeg", "-y", "-v", "warning", "-i", str(out), "-ss", str(at),
            "-frames:v", "1", "-vf", "crop=1080:1440:0:240",
            "-q:v", "2", "-update", "1", str(assets_dir / "cover-3x4.jpg"),
        ]))
        print(" ".join(str(part) for part in [
            "ffmpeg", "-y", "-v", "warning", "-i", str(out), "-ss", str(at),
            "-frames:v", "1", "-vf", "crop=1080:1260:0:330",
            "-q:v", "2", "-update", "1", str(assets_dir / "cover-6x7.jpg"),
        ]))
        if args.cover_4x3:
            print(" ".join(str(part) for part in [
                "ffmpeg", "-y", "-v", "warning", "-i", str(args.cover_4x3),
                "-vf", "scale=1440:1080:force_original_aspect_ratio=increase,crop=1440:1080",
                "-q:v", "2", "-update", "1", str(assets_dir / "cover-4x3.jpg"),
            ]))
        plan["status"] = "dry-run"
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    if not args.confirm:
        fail("写入文件需要 --confirm；只看计划请加 --dry-run")

    export_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    try:
        run(cmd)
        extract_cover(out, at, assets_dir / "cover-9x16.jpg")
        extract_cover(out, at, assets_dir / "cover-3x4.jpg", "crop=1080:1440:0:240")
        extract_cover(out, at, assets_dir / "cover-6x7.jpg", "crop=1080:1260:0:330")
        if args.cover_4x3:
            make_wide_cover(args.cover_4x3, assets_dir / "cover-4x3.jpg")
    except subprocess.CalledProcessError as exc:
        fail("ffmpeg 处理失败: " + str(exc))

    (assets_dir / "title.txt").write_text(title + "\n", encoding="utf-8")
    (assets_dir / "desc.txt").write_text(description + "\n", encoding="utf-8")

    video_info = probe(out)
    checks = []
    checks.append(("video 1080x1920", video_info["width"] == 1080 and video_info["height"] == 1920,
                   str(video_info["width"]) + "x" + str(video_info["height"])))
    checks.append(("video h264", video_info["video_codec"] == "h264", str(video_info["video_codec"])))
    checks.append(("video 30fps", abs(fps_value(video_info["fps"]) - 30.0) <= 0.05, str(video_info["fps"])))
    checks.append(("audio aac or none", (not video_info["has_audio"]) or video_info["audio_codec"] == "aac",
                   str(video_info["audio_codec"])))
    for label, path, width, height in (
        ("cover 9x16", assets_dir / "cover-9x16.jpg", 1080, 1920),
        ("cover 3x4", assets_dir / "cover-3x4.jpg", 1080, 1440),
        ("cover 6x7", assets_dir / "cover-6x7.jpg", 1080, 1260),
        ("cover 4x3", assets_dir / "cover-4x3.jpg", 1440, 1080),
    ):
        if label == "cover 4x3" and not args.cover_4x3:
            continue
        ok, detail = cover_check(path, width, height)
        checks.append((label, ok, detail))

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


def body_stats(body):
    chars = len(re.sub(r"\s", "", body))
    paragraphs = len([p for p in re.split(r"\n\s*\n", body) if p.strip()])
    headings = len([line for line in body.splitlines() if line.strip().startswith("#")])
    images = len(re.findall(r"!\[[^\]]*\]\([^)]+\)", body))
    images += len(re.findall(r"<img\b", body, flags=re.IGNORECASE))
    return {
        "chars": chars,
        "paragraphs": paragraphs,
        "headings": headings,
        "images": images,
    }


def ratio_ok(width, height, target, tolerance=0.08):
    if not width or not height:
        return False
    return abs((width / height) - target) <= tolerance


def article_main(args):
    if args.dry_run and args.confirm:
        fail("--dry-run 与 --confirm 不能同时使用")
    if args.cover_wide and not args.cover_wide.is_file():
        fail("cover-wide 不存在或不可读")
    if args.cover_square and not args.cover_square.is_file():
        fail("cover-square 不存在或不可读")
    if (args.cover_wide or args.cover_square) and not shutil.which("ffprobe"):
        fail("检查封面需要本机 ffprobe")

    title = read_required(args.title_file, "title-file")
    digest = read_required(args.digest_file, "digest-file")
    body = read_body(args.body_file)
    stats = body_stats(body)

    if not 1 <= len(title) <= ARTICLE_TITLE_MAX:
        fail("标题长度需在 1–%d 字之间，当前 %d 字" % (ARTICLE_TITLE_MAX, len(title)))
    if not 1 <= len(digest) <= DIGEST_MAX:
        fail("摘要长度需在 1–%d 字之间，当前 %d 字" % (DIGEST_MAX, len(digest)))
    if not 1 <= stats["chars"] <= BODY_MAX:
        fail("正文字数需在 1–%d 之间，当前 %d" % (BODY_MAX, stats["chars"]))

    package = args.package
    assets_dir = package / "assets"
    plan_path = package / "article-plan.json"

    if plan_path.exists() and args.confirm and not args.dry_run:
        fail("article-plan.json 已存在；换一个 package，或先人工处理旧计划")

    plan = json.loads(ARTICLE_TEMPLATE.read_text(encoding="utf-8"))
    plan["item"] = args.item or package.name
    plan["account"] = args.account
    plan["created_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    plan["title"] = title
    plan["digest"] = digest
    plan["body_file"] = str(args.body_file)
    plan["cover"] = {
        "wide": str(args.cover_wide) if args.cover_wide else "",
        "square": str(args.cover_square) if args.cover_square else "",
    }
    plan["stats"] = stats
    plan["declarations"] = {
        "original": bool(args.original),
        "repost": bool(args.repost),
        "ai_generated": bool(args.ai_generated),
        "commercial": bool(args.commercial),
    }
    plan["commands"] = {
        "preview": "在公众号后台排版并用手机预览",
        "publish": "Owner 在公众号后台群发",
    }

    checks = []
    warnings = []

    checks.append({"check": "title length", "ok": 1 <= len(title) <= ARTICLE_TITLE_MAX,
                   "hard": True, "detail": str(len(title))})
    checks.append({"check": "digest length", "ok": 1 <= len(digest) <= DIGEST_MAX,
                   "hard": True, "detail": str(len(digest))})
    checks.append({"check": "body length", "ok": 1 <= stats["chars"] <= BODY_MAX,
                   "hard": True, "detail": str(stats["chars"])})
    checks.append({"check": "headings >= 2", "ok": stats["headings"] >= 2,
                   "hard": False, "detail": str(stats["headings"])})
    checks.append({"check": "paragraphs >= 3", "ok": stats["paragraphs"] >= 3,
                   "hard": False, "detail": str(stats["paragraphs"])})
    checks.append({"check": "images >= 1", "ok": stats["images"] >= 1,
                   "hard": False, "detail": str(stats["images"])})

    has_link = SCHEME_PLAIN in body or SCHEME_TLS in body
    if has_link:
        warnings.append("正文含外部链接；确认是否在白名单/已认证主体范围内")
    checks.append({"check": "external links", "ok": not has_link,
                   "hard": False, "detail": "found" if has_link else "none"})

    hits = sorted({word for word in SENSITIVE_WORDS if word in body})
    if hits:
        warnings.append("正文含高风险词，请人工复核: " + ", ".join(hits))
    checks.append({"check": "sensitive words", "ok": not hits,
                   "hard": False, "detail": ", ".join(hits) if hits else "none"})

    if args.original and args.repost:
        checks.append({"check": "original/repost conflict", "ok": False,
                       "hard": True, "detail": "不能同时声明原创与转载"})
    if args.ai_generated and args.original:
        checks.append({"check": "ai/original conflict", "ok": False,
                       "hard": True, "detail": "AI 内容通常不能声明原创"})
    if args.repost and not args.source_note:
        checks.append({"check": "repost authorization", "ok": False,
                       "hard": True, "detail": "转载需提供授权来源说明"})
    if args.commercial and args.original:
        warnings.append("商业合作内容通常不适合声明原创，请复核")

    if args.cover_wide:
        info = probe(args.cover_wide)
        ok = ratio_ok(info["width"], info["height"], 900 / 383) and info["width"] >= 900
        checks.append({"check": "cover wide 2.35:1", "ok": ok,
                       "hard": False, "detail": str(info["width"]) + "x" + str(info["height"])})
    else:
        warnings.append("未提供 cover-wide；公众号首图建议 2.35:1")

    if args.cover_square:
        info = probe(args.cover_square)
        ok = ratio_ok(info["width"], info["height"], 1.0) and info["width"] >= 200
        checks.append({"check": "cover square 1:1", "ok": ok,
                       "hard": False, "detail": str(info["width"]) + "x" + str(info["height"])})

    format_ok = all(item["ok"] for item in checks if item["hard"])
    plan["status"] = "ready-for-publish" if format_ok else "needs-fix"
    plan["gates"]["format"] = "pass" if format_ok else "fail"
    plan["checks"] = checks
    plan["warnings"] = warnings

    if args.dry_run:
        plan["status"] = "dry-run"
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    if not args.confirm:
        fail("写入文件需要 --confirm；只看计划请加 --dry-run")

    assets_dir.mkdir(parents=True, exist_ok=True)
    (assets_dir / "title.txt").write_text(title + "\n", encoding="utf-8")
    (assets_dir / "digest.txt").write_text(digest + "\n", encoding="utf-8")
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "plan": str(plan_path),
        "format_ok": format_ok,
        "checks": checks,
        "warnings": warnings,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if format_ok else 3


def build_parser():
    parser = argparse.ArgumentParser(description="微信生态本地准备：视频号竖屏包 + 公众号文章检查（不发布）")
    sub = parser.add_subparsers(dest="command", required=True)

    video = sub.add_parser("video", help="生成视频号竖屏发布包")
    video.add_argument("--package", required=True, type=Path, help="内容工作区目录")
    video.add_argument("--source", required=True, type=Path, help="横屏成片，或配合 --source-vertical 的竖屏成片")
    video.add_argument("--source-vertical", action="store_true", help="源已是 1080x1920 竖屏：跳过横转竖")
    video.add_argument("--title-file", required=True, type=Path, help="短标题文本")
    video.add_argument("--desc-file", required=True, type=Path, help="描述文本")
    video.add_argument("--topics", required=True, help="2–3 个话题，逗号分隔")
    video.add_argument("--overlay", type=Path, help="1080x1920 透明 PNG 角标")
    video.add_argument("--cover-at", type=float, default=3.0, help="抽封面帧的秒数")
    video.add_argument("--cover-4x3", type=Path, help="已有 4:3 横版封面源图")
    video.add_argument("--account", default="", help="账号标识，仅写入计划")
    video.add_argument("--item", default="", help="工作项名，默认取目录名")
    video.add_argument("--collection", default="", help="合集名称")
    video.add_argument("--location", default="", help="位置")
    video.add_argument("--activity", default="", help="活动")
    video.add_argument("--extension-link", default="", help="扩展链接说明")
    video.add_argument("--scheduled-at", default="", help="定时发布时间")
    video.add_argument("--visibility", default="public", help="可见范围")
    video.add_argument("--ai-generated", action="store_true", help="含 AI 生成画面/配音/数字人")
    video.add_argument("--ai-text", action="store_true", help="含 AI 生成文案")
    video.add_argument("--original", action="store_true", help="符合原创声明条件")
    video.add_argument("--commercial", action="store_true", help="含商业合作/广告")
    video.add_argument("--confirm", action="store_true", help="确认写入文件")
    video.add_argument("--dry-run", action="store_true", help="只打印计划与命令")
    video.add_argument("--json-out", type=Path, help="摘要写入 JSON")
    video.set_defaults(func=video_main)

    article = sub.add_parser("article", help="检查公众号文章并生成计划")
    article.add_argument("--package", required=True, type=Path, help="内容工作区目录")
    article.add_argument("--title-file", required=True, type=Path, help="标题文本")
    article.add_argument("--digest-file", required=True, type=Path, help="摘要文本")
    article.add_argument("--body-file", required=True, type=Path, help="正文 Markdown")
    article.add_argument("--cover-wide", type=Path, help="2.35:1 首图")
    article.add_argument("--cover-square", type=Path, help="1:1 小图")
    article.add_argument("--account", default="", help="账号标识，仅写入计划")
    article.add_argument("--item", default="", help="工作项名，默认取目录名")
    article.add_argument("--source-note", default="", help="转载授权来源说明")
    article.add_argument("--original", action="store_true", help="声明原创")
    article.add_argument("--repost", action="store_true", help="声明转载")
    article.add_argument("--ai-generated", action="store_true", help="含 AI 生成内容")
    article.add_argument("--commercial", action="store_true", help="含商业合作/广告")
    article.add_argument("--confirm", action="store_true", help="确认写入文件")
    article.add_argument("--dry-run", action="store_true", help="只打印计划")
    article.add_argument("--json-out", type=Path, help="摘要写入 JSON")
    article.set_defaults(func=article_main)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print("command failed: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
