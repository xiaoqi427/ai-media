#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @author xiaoqi427
"""初始化 .media-ops-cycle 运行时与个性化配置目录。

仅使用 Python 标准库，确保配置、凭据与过程文件物理隔离，杜绝敏感信息泄漏。
"""

from __future__ import annotations

import argparse
import os
import shutil
import stat
import sys
from pathlib import Path


def init_workspace(target_root: Path, force: bool = False) -> int:
    """初始化目标路径下的 .media-ops-cycle 目录。"""
    dot_dir = target_root / ".media-ops-cycle"
    template_dir = (
        Path(__file__).resolve().parent.parent / "templates" / ".media-ops-cycle"
    )

    if not template_dir.is_dir():
        print("[FAIL] 模板目录不存在: " + str(template_dir))
        return 1

    print("[INFO] 开始初始化: " + str(dot_dir))
    dot_dir.mkdir(parents=True, exist_ok=True)

    subdirs = ["credentials", "sessions", "logs"]
    for s in subdirs:
        sub = dot_dir / s
        sub.mkdir(parents=True, exist_ok=True)
        # 敏感目录设置 0700 权限（仅本用户可读写）
        try:
            os.chmod(sub, stat.S_IRWXU)
        except OSError:
            pass
        gitkeep = sub / ".gitkeep"
        if not gitkeep.exists():
            gitkeep.touch()

    # 复制 .gitignore
    src_ignore = template_dir / ".gitignore"
    dst_ignore = dot_dir / ".gitignore"
    if src_ignore.is_file():
        shutil.copy2(src_ignore, dst_ignore)

    # 复制 README.md
    src_readme = template_dir / "README.md"
    dst_readme = dot_dir / "README.md"
    if src_readme.is_file():
        shutil.copy2(src_readme, dst_readme)

    # 复制 config.example.yaml
    src_example = template_dir / "config.example.yaml"
    dst_example = dot_dir / "config.example.yaml"
    if src_example.is_file():
        shutil.copy2(src_example, dst_example)

    # 生成 config.yaml（如不存在）
    dst_config = dot_dir / "config.yaml"
    if not dst_config.is_file() or force:
        shutil.copy2(src_example, dst_config)
        print("[OK] 已生成个性化配置文件: " + str(dst_config))
    else:
        print("[SKIP] 配置文件已存在: " + str(dst_config))

    print("[DONE] .media-ops-cycle 初始化完成。")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="初始化 .media-ops-cycle 运行环境")
    parser.add_argument(
        "--target",
        type=str,
        default="",
        help="目标工作区根路径（默认当前工作目录或代码库根目录）",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="强制覆盖已有 config.yaml",
    )
    args = parser.parse_args()

    if args.target:
        target_root = Path(args.target).resolve()
    else:
        # 默认找 ai-spec 根目录或当前目录
        candidate = Path(__file__).resolve().parents[4]
        if (candidate / ".git").is_dir() or (candidate / "skills").is_dir():
            target_root = candidate
        else:
            target_root = Path.cwd().resolve()

    return init_workspace(target_root, force=args.force)


if __name__ == "__main__":
    sys.exit(main())
