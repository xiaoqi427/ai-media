#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""横屏成片转抖音竖屏：模糊背景或深色排版框背景 + 居中横屏，可选角标、封面抽帧与双封面。

--safe-margin 96 把前景缩到 888x500 居中（左右各 96px）：19.5:9 / 20:9 手机按屏高铺满裁边时，
裁切线落在前景内（不露两侧背景条），文字与右下 AI 水印仍在可见区。
--bg 传入 1080x1920 背景图（如 sph-vertical.py 生成的深色排版框）替代 gblur 模糊底，
避免缩小后的前景在虚化底上显出一个图层。

只调用本机 ffmpeg/ffprobe，不上传任何文件，不读写账号凭据。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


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
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    return {
        "duration_s": round(float(data.get("format", {}).get("duration", 0)), 3),
        "size_bytes": int(data.get("format", {}).get("size", 0)),
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": video.get("r_frame_rate"),
    }


def fg_geometry(args):
    if args.safe_margin <= 0:
        return args.width, args.fg_height, 0, args.fg_y
    fg_w = args.width - 2 * args.safe_margin
    fg_h = round(fg_w * args.fg_height / args.width)
    fg_x = (args.width - fg_w) // 2
    fg_y = args.fg_y + (args.fg_height - fg_h) // 2
    return fg_w, fg_h, fg_x, fg_y


def build_filter(args):
    fg_w, fg_h, fg_x, fg_y = fg_geometry(args)
    if args.bg:
        base = (
            f"[0:v]scale={fg_w}:{fg_h}:flags=lanczos[fg];"
            f"[1:v][fg]overlay={fg_x}:{fg_y}:shortest=1[base]"
        )
    else:
        base = (
            f"[0:v]split=2[a][b];"
            f"[a]scale=270:480:force_original_aspect_ratio=increase,"
            f"crop=270:480,gblur=sigma={args.blur},"
            f"scale={args.width}:{args.height}:flags=bicubic,"
            f"eq=brightness={args.brightness}:saturation={args.saturation}[blur];"
            f"[b]scale={fg_w}:{fg_h}:flags=lanczos[fg];"
            f"[blur][fg]overlay={fg_x}:{fg_y}:shortest=1[base]"
        )
    if args.overlay:
        overlay_index = 2 if args.bg else 1
        return base + f";[base][{overlay_index}:v]overlay=0:0:format=auto[v]"
    return base.replace("[base]", "[v]")


def is_file_1080x1920(path, width, height):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", str(path),
        ],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip() == f"{width}x{height}"


def convert(args):
    cmd = ["ffmpeg", "-v", "warning", "-y", "-i", str(args.input)]
    if args.bg:
        cmd += ["-loop", "1", "-i", str(args.bg)]
    if args.overlay:
        cmd += ["-loop", "1", "-i", str(args.overlay)]
    cmd += [
        "-filter_complex", build_filter(args),
        "-map", "[v]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf),
        "-pix_fmt", "yuv420p", "-r", str(args.fps),
        "-c:a", "copy", "-movflags", "+faststart", "-shortest",
        str(args.out),
    ]
    run(cmd, args.dry_run)


def extract_covers(args):
    cover_dir = args.cover_dir or (args.out.parent / "assets")
    if not args.dry_run:
        cover_dir.mkdir(parents=True, exist_ok=True)
    cover = cover_dir / (args.cover_prefix + ".jpg")
    cover_3x4 = cover_dir / (args.cover_prefix + "-3x4.jpg")
    cover_4x3 = cover_dir / (args.cover_prefix + "-4x3.jpg")

    run([
        "ffmpeg", "-v", "warning", "-y", "-ss", str(args.cover_at),
        "-i", str(args.out), "-frames:v", "1", "-update", "1", "-q:v", "2", str(cover),
    ], args.dry_run)

    crop_h = round(args.width * 4 / 3)
    crop_y = max(0, (args.height - crop_h) // 2)
    run([
        "ffmpeg", "-v", "warning", "-y", "-i", str(cover),
        "-vf", f"crop={args.width}:{crop_h}:0:{crop_y}",
        "-frames:v", "1", "-update", "1", "-q:v", "2", str(cover_3x4),
    ], args.dry_run)

    if args.cover_4x3:
        run([
            "ffmpeg", "-v", "warning", "-y", "-i", str(args.cover_4x3),
            "-vf", "scale=1440:1080:force_original_aspect_ratio=increase,crop=1440:1080",
            "-frames:v", "1", "-update", "1", "-q:v", "2", str(cover_4x3),
        ], args.dry_run)

    return {
        "cover": str(cover),
        "cover_3x4": str(cover_3x4),
        "cover_4x3": str(cover_4x3) if args.cover_4x3 else None,
    }


def main():
    parser = argparse.ArgumentParser(description="16:9 横屏成片转 9:16 抖音竖屏")
    parser.add_argument("--input", required=True, type=Path, help="横屏成片")
    parser.add_argument("--out", required=True, type=Path, help="竖屏输出")
    parser.add_argument("--overlay", type=Path, help="1080x1920 透明 PNG 角标，可选")
    parser.add_argument("--bg", type=Path,
                        help="1080x1920 背景图（如 sph-vertical.py 生成的深色排版框），替代 gblur 模糊底")
    parser.add_argument("--cover-at", type=float, help="抽封面帧的秒数")
    parser.add_argument("--cover-dir", type=Path, help="封面输出目录，默认输出目录下 assets")
    parser.add_argument("--cover-prefix", default="cover", help="封面文件名前缀")
    parser.add_argument("--cover-4x3", type=Path, help="已有 4:3 横版封面源图")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fg-height", type=int, default=608)
    parser.add_argument("--fg-y", type=int, default=656)
    parser.add_argument("--safe-margin", type=int, default=0,
                        help="左右安全边距 px；如 120 把前景缩到 840 宽居中（防全面屏裁边）")
    parser.add_argument("--blur", type=int, default=14)
    parser.add_argument("--brightness", default="-0.18")
    parser.add_argument("--saturation", default="0.85")
    parser.add_argument("--crf", type=int, default=21)
    parser.add_argument("--preset", default="veryfast")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--dry-run", action="store_true", help="只打印命令")
    parser.add_argument("--json-out", type=Path, help="把结果摘要写入 JSON")
    args = parser.parse_args()

    if not args.input.is_file():
        parser.error("input 不存在或不可读")
    if args.overlay and not args.overlay.is_file():
        parser.error("overlay 不存在或不可读")
    if args.bg and not args.bg.is_file():
        parser.error("bg 不存在或不可读")
    if args.cover_4x3 and not args.cover_4x3.is_file():
        parser.error("cover-4x3 不存在或不可读")
    if args.safe_margin < 0 or args.safe_margin * 2 >= args.width:
        parser.error("--safe-margin 需在 0 到 width/2 之间")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        parser.error("需要本机 ffmpeg 与 ffprobe")
    if args.bg and not is_file_1080x1920(args.bg, args.width, args.height):
        parser.error("bg 必须是 %dx%d 图片" % (args.width, args.height))

    if not args.dry_run:
        args.out.parent.mkdir(parents=True, exist_ok=True)
    convert(args)

    fg_w, fg_h, fg_x, fg_y = fg_geometry(args)
    summary = {
        "output": str(args.out),
        "input": probe(args.input),
        "layout": {"safe_margin": args.safe_margin, "fg_w": fg_w, "fg_h": fg_h, "fg_x": fg_x, "fg_y": fg_y},
        "background": {"mode": "image" if args.bg else "blur", "bg": str(args.bg) if args.bg else None},
    }
    if not args.dry_run:
        summary["result"] = probe(args.out)
    if args.cover_at is not None:
        summary["covers"] = extract_covers(args)
    summary["dry_run"] = args.dry_run

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print("ffmpeg failed: " + str(exc), file=sys.stderr)
        sys.exit(1)
