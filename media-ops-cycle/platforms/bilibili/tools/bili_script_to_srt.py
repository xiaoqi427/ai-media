#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把分段配音稿转成 SRT 字幕。

用法：
  python3 tools/bili_script_to_srt.py --in 配音分段稿.md --out video.srt --duration 264
  python3 tools/bili_script_to_srt.py --in script.md --out video.srt

识别 `## S01 ...（约 12 秒）` 这样的分段标题；按标注时长排轴。
指定 --duration 时按实际成片总时长等比缩放，避免字幕越跑越快。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HEADING_RE = re.compile(r"^##\s+(S\d+)\b(.*)$")
DURATION_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:秒|s|sec)", re.IGNORECASE)


def parse_segments(text):
    segments = []
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        heading = HEADING_RE.match(line)
        if heading:
            if current and current["lines"]:
                segments.append(current)
            found = DURATION_RE.search(heading.group(2))
            current = {
                "id": heading.group(1),
                "seconds": float(found.group(1)) if found else 10.0,
                "lines": [],
            }
            continue
        if not current or not line or line.startswith("#"):
            continue
        line = re.sub(r"^[-*>]\s*", "", line)
        current["lines"].append(line)
    if current and current["lines"]:
        segments.append(current)
    return segments


def stamp(seconds):
    total_ms = int(round(seconds * 1000))
    hours, rest = divmod(total_ms, 3600_000)
    minutes, rest = divmod(rest, 60_000)
    secs, millis = divmod(rest, 1000)
    return str(hours).zfill(2) + ":" + str(minutes).zfill(2) + ":" + str(secs).zfill(2) + "," + str(millis).zfill(3)


def build_srt(segments, duration, min_seconds):
    total = sum(item["seconds"] for item in segments)
    if total <= 0:
        raise SystemExit("分段总时长为 0，无法排轴")
    factor = (float(duration) / total) if duration else 1.0
    cursor = 0.0
    blocks = []
    for index, item in enumerate(segments, start=1):
        length = max(float(min_seconds), item["seconds"] * factor)
        text = " ".join(item["lines"]).strip()
        blocks.append(str(index))
        blocks.append(stamp(cursor) + " --> " + stamp(cursor + length))
        blocks.append(text)
        blocks.append("")
        cursor += length
    return "\n".join(blocks)


def main():
    parser = argparse.ArgumentParser(description="分段配音稿转 SRT")
    parser.add_argument("--in", dest="input", required=True, help="分段配音稿 Markdown")
    parser.add_argument("--out", default="", help="SRT 输出路径；缺省打印")
    parser.add_argument("--duration", type=float, default=0, help="成片总时长（秒），用于等比缩放")
    parser.add_argument("--min-seconds", type=float, default=1.2, help="单段最短时长")
    args = parser.parse_args()

    segments = parse_segments(Path(args.input).read_text(encoding="utf-8"))
    if not segments:
        print("没有识别到分段标题（## S01 ...）", file=sys.stderr)
        sys.exit(1)
    srt = build_srt(segments, args.duration, args.min_seconds)
    if args.out:
        Path(args.out).write_text(srt, encoding="utf-8")
        print("wrote " + args.out + " (" + str(len(segments)) + " 段)")
    else:
        print(srt)


if __name__ == "__main__":
    main()
