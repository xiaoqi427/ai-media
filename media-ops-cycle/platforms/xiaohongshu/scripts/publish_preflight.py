#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布前预检：核对发布页编辑器状态与发布包，全部通过才允许进入发布门。

状态文件字段（editor-state.json）：
  title                  string   发布页标题
  body_visible_chars     int      正文可见字数
  body_has_url           bool     正文是否含外链
  images                 list     [{name, hash16, cover?}]，按上传顺序
  topics                 list     实际插入的话题名（不含 #）
  declaration            object   {type: "笔记含AI合成内容"}
  ai_generated           bool     内容是否含 AI 生成（默认 true）
  publish_clicked        bool     是否已点过发布（预检时必须 false）

用法：
  python3 scripts/publish_preflight.py --state <editor-state.json> --kit <publish-kit>
仅使用 Python 标准库，只读输入，不联网。
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

PNG_SIG = b"\x89PNG\r\n\x1a\n"
EXPECTED_IMAGE_SIZE = (1080, 1440)
AI_DECLARATION = "笔记含AI合成内容"
MAX_TITLE = 20
MAX_BODY = 1000
MAX_TOPICS = 10
MIN_TOPICS = 1


def read_png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if len(head) < 24 or head[:8] != PNG_SIG:
        raise ValueError("不是有效 PNG：" + path.name)
    return struct.unpack(">II", head[16:24])


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def load_kit(kit_dir: Path) -> dict:
    errors = []
    images = sorted(kit_dir.glob("*.png")) if kit_dir.is_dir() else []
    if not images:
        errors.append("发布包缺少 PNG 图片")
    for path in images:
        try:
            width, height = read_png_size(path)
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
            continue
        if (width, height) != EXPECTED_IMAGE_SIZE:
            errors.append("%s 尺寸为 %dx%d，应为 %dx%d" % (
                path.name, width, height, EXPECTED_IMAGE_SIZE[0], EXPECTED_IMAGE_SIZE[1],
            ))
    title = read_text(kit_dir / "title.txt") if kit_dir.is_dir() else ""
    body = read_text(kit_dir / "body.txt") if kit_dir.is_dir() else ""
    tags_text = read_text(kit_dir / "tags.txt") if kit_dir.is_dir() else ""
    tags = [token for token in tags_text.split() if token.startswith("#")]
    if not title:
        errors.append("发布包缺少 title.txt")
    if not body:
        errors.append("发布包缺少 body.txt")
    if not tags:
        errors.append("发布包缺少 tags.txt 或标签为空")
    return {
        "images": images,
        "title": title,
        "body": body,
        "tags": [tag.lstrip("#") for tag in tags],
        "errors": errors,
    }


def validate_state(state: dict, kit_dir: Path) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    kit = load_kit(kit_dir)
    errors.extend(kit["errors"])

    title = str(state.get("title") or "").strip()
    if not title:
        errors.append("状态缺少 title")
    elif len(title) > MAX_TITLE:
        errors.append("标题 %d 字，超过上限 %d" % (len(title), MAX_TITLE))
    if kit["title"] and title and title != kit["title"]:
        errors.append("发布页标题与 title.txt 不一致")

    body_len = state.get("body_visible_chars")
    if not isinstance(body_len, int) or not (0 < body_len <= MAX_BODY):
        errors.append("正文可见字数无效：%r（上限 %d）" % (body_len, MAX_BODY))
    if state.get("body_has_url"):
        errors.append("正文含外链")

    images = state.get("images") or []
    if not isinstance(images, list) or not images:
        errors.append("状态缺少 images")
    else:
        if len(kit["images"]) and len(images) != len(kit["images"]):
            errors.append("发布页图片 %d 张，发布包 %d 张" % (len(images), len(kit["images"])))
        if not images[0].get("cover"):
            errors.append("第 1 张图片未标记为封面")
        hashes = [item.get("hash16") for item in images if item.get("hash16")]
        if len(hashes) != len(set(hashes)):
            errors.append("存在重复图片（hash16 重复）")
        for item in images:
            width, height = item.get("width"), item.get("height")
            if width is not None and height is not None and (width, height) != EXPECTED_IMAGE_SIZE:
                errors.append("%s 尺寸为 %sx%s" % (item.get("name", "?"), width, height))

    topics = state.get("topics") or []
    if not isinstance(topics, list) or not (MIN_TOPICS <= len(topics) <= MAX_TOPICS):
        errors.append("话题数量无效：%r（应为 %d-%d）" % (len(topics), MIN_TOPICS, MAX_TOPICS))
    else:
        if len(topics) != len(set(topics)):
            errors.append("话题存在重复")
        missing = [tag for tag in kit["tags"] if tag not in topics]
        if missing:
            errors.append("发布包标签未全部插入：" + "、".join(missing))
        extra = [tag for tag in topics if tag not in kit["tags"]]
        if extra:
            warnings.append("发布页存在发布包之外的话题：" + "、".join(extra))

    declaration = state.get("declaration") or {}
    if state.get("ai_generated", True):
        if declaration.get("type") != AI_DECLARATION:
            errors.append("AI 生成内容未声明为「%s」" % AI_DECLARATION)

    if state.get("publish_clicked"):
        errors.append("预检必须在点击发布之前运行")

    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="小红书发布页预检")
    parser.add_argument("--state", required=True, help="editor-state.json 路径")
    parser.add_argument("--kit", required=True, help="publish-kit 目录")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = parser.parse_args(argv)

    state_path = Path(args.state)
    kit_dir = Path(args.kit)
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print("FAIL  读取状态文件失败：" + str(exc))
        return 2

    errors, warnings = validate_state(state, kit_dir)
    passed = not errors
    if args.json:
        print(json.dumps({"pass": passed, "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        for warning in warnings:
            print("WARN  " + warning)
        for error in errors:
            print("FAIL  " + error)
        print("PUBLISH_PREFLIGHT_PASS" if passed else "PUBLISH_PREFLIGHT_FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
