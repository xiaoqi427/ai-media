#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""选题评分：把候选选题按需求、承诺、证据、观点、分享、竞争、成本打分。

用法：
  python3 scripts/topic_score.py --in templates/topic-candidates.json
  python3 scripts/topic_score.py --in candidates.json --out topic-score.md --top 5

输入字段（1–5 分，缺省按 3 分）：
  need 需求强度 / promise 结果承诺 / evidence 证据可得 /
  viewpoint 观点差异 / share 分享理由 / competition 竞争度 / effort 制作成本

只使用标准库，不联网，不读写技能目录之外的内容（除非显式指定 --out）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WEIGHTS = {
    "need": 0.25,
    "promise": 0.20,
    "evidence": 0.15,
    "viewpoint": 0.15,
    "share": 0.15,
    "feasibility": 0.05,
    "competition": 0.05,
}
SCORE_FIELDS = ("need", "promise", "evidence", "viewpoint", "share", "competition", "effort")
FIELD_LABELS = {
    "need": "需求",
    "promise": "承诺",
    "evidence": "证据",
    "viewpoint": "观点",
    "share": "分享",
    "competition": "竞争",
    "effort": "成本",
    "feasibility": "可行",
}
TOP_LIMIT = 50


def clamp_score(value):
    try:
        score = int(round(float(value)))
    except (TypeError, ValueError):
        return 3
    return max(1, min(5, score))


def clean(text):
    return " ".join(str(text or "").split()).replace("|", "\\|")


def score_candidate(candidate):
    raw = {field: clamp_score(candidate.get(field, 3)) for field in SCORE_FIELDS}
    values = {
        "need": raw["need"],
        "promise": raw["promise"],
        "evidence": raw["evidence"],
        "viewpoint": raw["viewpoint"],
        "share": raw["share"],
        "feasibility": 6 - raw["effort"],
        "competition": 6 - raw["competition"],
    }
    total = sum(values[key] * weight for key, weight in WEIGHTS.items()) * 20.0
    if total >= 85:
        verdict = "强推"
    elif total >= 70:
        verdict = "可做"
    else:
        verdict = "回炉"
    return {
        "title": clean(candidate.get("title") or "未命名选题"),
        "total": round(total, 1),
        "values": values,
        "raw": raw,
        "verdict": verdict,
    }


def render(rows, source, top):
    lines = []
    lines.append("# 选题评分")
    lines.append("")
    lines.append("- 输入：" + clean(source))
    lines.append("- 候选数：" + str(len(rows)))
    lines.append("- 评分口径：需求 25%、承诺 20%、证据 15%、观点 15%、分享 15%、可行 5%、竞争 5%")
    lines.append("- 说明：总分 20–100；≥85 强推，≥70 可做，其余回炉。分数只作排序，最终由人判断。")
    lines.append("")
    lines.append("| # | 选题 | 总分 | 需求 | 承诺 | 证据 | 观点 | 分享 | 竞争 | 成本 | 建议 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for index, row in enumerate(rows[:top], start=1):
        values = row["values"]
        raw = row["raw"]
        lines.append(
            "| "
            + " | ".join(
                [
                    str(index),
                    row["title"],
                    format(row["total"], ".1f"),
                    str(values["need"]),
                    str(values["promise"]),
                    str(values["evidence"]),
                    str(values["viewpoint"]),
                    str(values["share"]),
                    str(values["competition"]),
                    str(raw["effort"]),
                    row["verdict"],
                ]
            )
            + " |"
        )
    lines.append("")
    lines.append("## 明细")
    lines.append("")
    for index, row in enumerate(rows[:top], start=1):
        lines.append(
            str(index)
            + ". "
            + row["title"]
            + "："
            + row["verdict"]
            + "（总分 "
            + format(row["total"], ".1f")
            + "；需求 "
            + str(row["values"]["need"])
            + "、承诺 "
            + str(row["values"]["promise"])
            + "、证据 "
            + str(row["values"]["evidence"])
            + "、观点 "
            + str(row["values"]["viewpoint"])
            + "、分享 "
            + str(row["values"]["share"])
            + "、竞争 "
            + str(row["values"]["competition"])
            + "、成本 "
            + str(row["raw"]["effort"])
            + "）"
        )
    lines.append("")
    lines.append("## 下一步")
    lines.append("")
    lines.append("- [ ] 对前 3 名补证据：实测、截图、账单、失败样本")
    lines.append("- [ ] 检查合规：不标题党、不洗稿、不引战、不侵权")
    lines.append("- [ ] 把选定选题写成选题卡，进入 draft 阶段")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="B站选题评分")
    parser.add_argument("--in", dest="input", required=True, help="候选选题 JSON 路径")
    parser.add_argument("--out", default="", help="输出 Markdown 路径；缺省打印到标准输出")
    parser.add_argument("--top", type=int, default=10, help="展示前 N 名（默认 10）")
    args = parser.parse_args()

    try:
        payload = json.loads(Path(args.input).expanduser().read_text(encoding="utf-8"))
    except OSError as exc:
        print("评分失败：无法读取输入（" + str(exc) + "）", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print("评分失败：JSON 解析错误（" + str(exc) + "）", file=sys.stderr)
        return 2

    candidates = payload.get("candidates") if isinstance(payload, dict) else None
    if not isinstance(candidates, list) or not candidates:
        print("评分失败：candidates 必须是非空数组", file=sys.stderr)
        return 2

    rows = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        rows.append(score_candidate(candidate))
    if not rows:
        print("评分失败：没有可评分的候选对象", file=sys.stderr)
        return 2

    rows.sort(key=lambda row: (-row["total"], row["title"]))
    top = max(1, min(TOP_LIMIT, args.top))
    report = render(rows, args.input, top)

    if args.out:
        path = Path(args.out).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report, encoding="utf-8")
        print("已写入 " + str(path))
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
