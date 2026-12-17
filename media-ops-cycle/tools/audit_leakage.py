#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author xiaoqi427
"""静态防泄漏安全审计工具。

扫描代码库与 .media-ops-cycle 目录，防止 API Token、Cookie、Session 及敏感凭据被误提交或外泄。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# 违规与敏感关键字正则模式
SENSITIVE_PATTERNS = [
    (r"(?i)(api[_-]?key|secret[_-]?key)\s*[:=]\s*['\"][a-zA-Z0-9_\-]{16,}['\"]", "明文 API 密钥"),
    (r"(?i)(password|passwd)\s*[:=]\s*['\"][^'\"]+['\"]", "明文密码"),
    (r"(?i)bearer\s+[a-zA-Z0-9_\-\.]{20,}", "明文 Bearer Token"),
    (r"(?i)(access[_-]?token|refresh[_-]?token)\s*[:=]\s*['\"][a-zA-Z0-9_\-]{16,}['\"]", "明文访问令牌"),
    (r"ghp_[a-zA-Z0-9]{36}", "GitHub 个人访问令牌"),
    (r"sk-[a-zA-Z0-9]{32,}", "大模型服务密钥 (sk-*)"),
]

# 允许忽略的文件名
IGNORE_FILES = {
    ".DS_Store",
    "rulebook.json",
    "audit_leakage.py",
}

# 忽略的后缀
IGNORE_SUFFIXES = {".png", ".jpg", ".jpeg", ".mp4", ".gif", ".webp", ".ico", ".bin"}


def audit_file(file_path: Path) -> list[str]:
    """审计单个文本文件，返回告警列表。"""
    issues = []
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return issues

    for pattern, desc in SENSITIVE_PATTERNS:
        matches = re.finditer(pattern, content)
        for m in matches:
            issues.append(f"命中敏感规则 [{desc}] (行 {content[:m.start()].count(chr(10)) + 1})")
    return issues


def audit_directory(root_dir: Path) -> int:
    """递归审计目标目录。"""
    print(f"[AUDIT] 正在对目录执行敏感信息扫描: {root_dir}")
    total_files = 0
    total_issues = 0

    for path in root_dir.rglob("*"):
        if not path.is_file():
            continue
        if path.name in IGNORE_FILES or path.suffix in IGNORE_SUFFIXES:
            continue
        # 忽略 git 内部目录
        if ".git" in path.parts:
            continue

        total_files += 1
        issues = audit_file(path)
        if issues:
            print(f"[WARN] 发现潜在泄漏风险: {path.relative_to(root_dir)}")
            for issue in issues:
                print(f"       -> {issue}")
            total_issues += len(issues)

    print(f"\n[AUDIT RESULT] 扫描文件数: {total_files}, 发现敏感风险数: {total_issues}")
    if total_issues > 0:
        print("[FAIL] 安全审计未通过，存在敏感信息泄漏风险！")
        return 1
    print("[PASS] 安全审计通过，未发现敏感凭据泄漏。")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="media-ops-cycle 防泄漏安全审计")
    parser.add_argument(
        "--target",
        type=str,
        default="",
        help="目标扫描目录（默认 media-ops-cycle 目录）",
    )
    args = parser.parse_args()

    if args.target:
        target = Path(args.target).resolve()
    else:
        target = Path(__file__).resolve().parent.parent

    return audit_directory(target)


if __name__ == "__main__":
    sys.exit(main())
