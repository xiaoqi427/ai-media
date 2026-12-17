#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""进化台账自检：结构、命名、必需段落、索引覆盖、绝对路径门禁。只读、标准库、不联网。"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RECORDS = ROOT / "records"
REQUIRED_FILES = ["README.md", "TEMPLATE.md", "LOG.md", "selftest.py"]
REQUIRED_SECTIONS = ["## 方案", "## 执行日志", "## 验证证据", "## 结果与后续"]
META_FIELDS = ["| ID |", "| 开始日期 |", "| 最后更新 |", "| 状态 |", "| 对象 |", "| 触发 |", "| 验证结论 |"]
FILENAME_RE = re.compile(r"^EVO-(\d{8})-(\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
FORBIDDEN = ["/" + "Users" + "/", "/" + "home" + "/", "BEGIN PRIVATE KEY", "BEGIN RSA PRIVATE KEY"]

failures: list[str] = []
total = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global total
    total += 1
    if ok:
        print("PASS  " + label)
    else:
        print("FAIL  " + label + " :: " + str(detail))
        failures.append(label)


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def main() -> int:
    for name in REQUIRED_FILES:
        check("file " + name, (ROOT / name).is_file())
    check("records dir", RECORDS.is_dir())

    template = read(ROOT / "TEMPLATE.md")
    for sec in REQUIRED_SECTIONS:
        check("template " + sec, sec in template)

    files = sorted(p for p in RECORDS.glob("*.md"))
    check("records present", len(files) > 0, len(files))

    ids: set[str] = set()
    for path in files:
        m = FILENAME_RE.match(path.name)
        check("filename " + path.name, m is not None)
        if not m:
            continue
        evo_id = f"EVO-{m.group(1)}-{m.group(2)}"
        ids.add(evo_id)
        body = read(path)
        meta_line = next((ln for ln in body.splitlines() if ln.startswith("| ID |")), "")
        check("id matches filename " + evo_id, f"| ID | {evo_id} |" in meta_line, meta_line[:80])
        for field in META_FIELDS:
            check(f"{evo_id} field {field}", field in body)
        for sec in REQUIRED_SECTIONS:
            check(f"{evo_id} section {sec}", sec in body)
        date_value = "2026-" + m.group(1)[4:6] + "-" + m.group(1)[6:8]
        check(f"{evo_id} start date matches id", f"| 开始日期 | {date_value} |" in body)
        for bad in FORBIDDEN:
            check(f"{evo_id} no forbidden {bad!r}", bad not in body)

    log = read(ROOT / "LOG.md")
    linked = set(re.findall(r"\((records/(EVO-\d{8}-\d{2}-[a-z0-9-]+\.md))\)", log))
    linked_names = {name for _, name in linked}
    for _, name in sorted(linked):
        check("log link exists " + name, (RECORDS / name).is_file())
    for path in files:
        check("log references " + path.name, path.name in linked_names)
    for evo_id in sorted(ids):
        check("log row " + evo_id, f"[{evo_id}]" in log)

    for name in ["README.md", "LOG.md", "TEMPLATE.md"]:
        body = read(ROOT / name)
        for bad in FORBIDDEN:
            check(f"{name} no forbidden {bad!r}", bad not in body)

    print(f"TOTAL {total} FAIL {len(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
