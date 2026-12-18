#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 PR 正文是否填了必需的「问题」「性能影响」两段（参考 Orca 的 PR 正文检查）。"""

from __future__ import annotations

import os
import re
import sys

MAX_BODY_UNITS = 65536
REQUIRED_SECTIONS = (
    ("问题 / Problem", ("problem", "问题")),
    ("性能影响 / Performance", ("performance", "性能")),
)
PLACEHOLDERS = {
    "n/a", "na", "none", "todo", "tbd", "待补充", "无", "-", "—", "...", "…",
}


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)


def split_sections(body: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_title: str | None = None
    buffer: list[str] = []
    in_fence = False
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            if current_title is not None:
                buffer.append(line)
            continue
        if not in_fence and re.match(r"^##\s+", line):
            if current_title is not None:
                sections.append((current_title, "\n".join(buffer)))
            current_title = re.sub(r"^##\s+", "", line).strip()
            buffer = []
        elif current_title is not None:
            buffer.append(line)
    if current_title is not None:
        sections.append((current_title, "\n".join(buffer)))
    return sections


def meaningful_content(text: str) -> str:
    kept: list[str] = []
    in_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped.startswith("#"):
            continue
        kept.append(line)
    return re.sub(r"\s+", " ", "\n".join(kept)).strip()


def is_placeholder(text: str) -> bool:
    low = text.strip().lower()
    if not low or low in PLACEHOLDERS:
        return True
    match = re.match(r"^none\s*,?\s*because\b\s*(.*)$", low)
    if match and not match.group(1).strip(" .。:：-—"):
        return True
    return False


def find_section(sections: list[tuple[str, str]], keywords: tuple[str, ...]) -> str | None:
    for title, body in sections:
        low = title.lower()
        if any(keyword.lower() in low for keyword in keywords):
            return meaningful_content(body)
    return None


def main() -> int:
    body = os.environ.get("PR_BODY") or ""
    errors: list[str] = []
    if len(body.encode("utf-16-le")) // 2 > MAX_BODY_UNITS:
        errors.append(f"PR 正文超过 {MAX_BODY_UNITS} 字符上限")
    clean = strip_html_comments(body)
    sections = split_sections(clean)
    for label, keywords in REQUIRED_SECTIONS:
        content = find_section(sections, keywords)
        if content is None:
            errors.append(f"缺少「## {label}」段落")
        elif is_placeholder(content):
            errors.append(f"「{label}」段落为空或只有占位文字，请写清实际情况")
    if errors:
        for err in errors:
            print(f"::error::{err}")
        print(f"PR 正文检查未通过：{len(errors)} 项问题")
        return 1
    print("PR 正文必需段落检查通过（问题 / 性能影响）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
