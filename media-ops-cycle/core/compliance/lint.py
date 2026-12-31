#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""media-ops 合规检查器（规则库见 rulebook.json，版本与演进见 CHANGELOG.md / UPDATE-PROTOCOL.md）。

仅使用 Python 标准库，只读本地规则库，不联网、不登录、不发布。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULEBOOK_PATH = HERE / "rulebook.json"
RULES_MD_PATH = HERE / "RULES.md"
SEVERITY_ORDER = ("block", "warn", "manual")
SEVERITY_LABEL = {"block": "自动拦截", "warn": "自动提醒", "manual": "人工复核"}


def load_rulebook(path=RULEBOOK_PATH):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    compiled = {}
    for rule in data["rules"]:
        compiled[rule["id"]] = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in rule.get("patterns", [])
        ]
    return data, compiled


def platform_label(rb, key):
    return rb.get("platforms", {}).get(key, key)


def scope_label(rb, key):
    return rb.get("scopes", {}).get(key, key)


def rule_applies(rule, platform=None, scope=None):
    platforms = rule.get("platforms") or ["all"]
    if platform and "all" not in platforms and platform not in platforms:
        return False
    scopes = rule.get("scopes") or ["all"]
    if scope and "all" not in scopes and scope not in scopes:
        return False
    return True


def evaluate(text, rb, compiled, platform=None, scope=None):
    findings = []
    for rule in rb["rules"]:
        if rule.get("status") != "active":
            continue
        if not rule_applies(rule, platform, scope):
            continue
        if rule["severity"] == "manual":
            continue
        hits = []
        for rx in compiled[rule["id"]]:
            for match in rx.finditer(text):
                fragment = match.group(0)
                if fragment not in hits:
                    hits.append(fragment)
                break
        if hits:
            findings.append(
                {
                    "rule_id": rule["id"],
                    "title": rule["title"],
                    "severity": rule["severity"],
                    "matched": hits[:5],
                    "safe": rule["safe_examples"][:1],
                    "basis": rule["basis"],
                }
            )
    return findings


def manual_rules(rb, platform=None, scope=None):
    return [
        rule
        for rule in rb["rules"]
        if rule.get("status") == "active"
        and rule["severity"] == "manual"
        and rule_applies(rule, platform, scope)
    ]


def candidate_status(findings):
    severities = {item["severity"] for item in findings}
    if "block" in severities:
        return "block"
    if "warn" in severities:
        return "warn"
    return "pass"


def parse_quotes(text):
    """Extract markdown blockquote candidates; consecutive > lines form one candidate."""
    candidates = []
    buf = []
    start_line = 0
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if stripped.startswith(">"):
            content = stripped[1:]
            if content.startswith(" "):
                content = content[1:]
            if not buf:
                start_line = lineno
            buf.append(content.strip())
        else:
            if buf:
                candidate = " ".join(part for part in buf if part).strip()
                if candidate:
                    candidates.append({"line": start_line, "text": candidate})
                buf = []
    if buf:
        candidate = " ".join(part for part in buf if part).strip()
        if candidate:
            candidates.append({"line": start_line, "text": candidate})
    return candidates


def header_line(rb):
    counts = {key: 0 for key in SEVERITY_ORDER}
    for rule in rb["rules"]:
        if rule.get("status") == "active":
            counts[rule["severity"]] = counts.get(rule["severity"], 0) + 1
    return (
        "规则库 v%s ｜ 更新 %s ｜ 下次复核 %s ｜ 规则 %d 条（block %d / warn %d / manual %d）"
        % (
            rb["version"],
            rb["updated_at"],
            rb["next_review_at"],
            sum(counts.values()),
            counts["block"],
            counts["warn"],
            counts["manual"],
        )
    )


def render_rules(rb):
    counts = {key: 0 for key in SEVERITY_ORDER}
    for rule in rb["rules"]:
        if rule.get("status") == "active":
            counts[rule["severity"]] = counts.get(rule["severity"], 0) + 1
    lines = []
    lines.append("# 合规规则库（自动生成，请勿手改）")
    lines.append("")
    lines.append("> 唯一事实源：`rulebook.json`。修改规则后运行 `python3 lint.py --write-rules` 重新生成本文件，再运行 `python3 selftest.py`。")
    lines.append("")
    lines.append(
        "- 版本：v%s ｜ 更新：%s ｜ 下次复核：%s（每 %s 天至少一次）"
        % (rb["version"], rb["updated_at"], rb["next_review_at"], rb.get("review_cadence_days", 7))
    )
    lines.append(
        "- 规则数：%d 条（block %d ｜ warn %d ｜ manual %d）"
        % (sum(counts.values()), counts["block"], counts["warn"], counts["manual"])
    )
    lines.append("- 总原则：%s" % rb.get("principle", ""))
    lines.append("")
    lines.append("## 级别")
    lines.append("")
    for key in SEVERITY_ORDER:
        lines.append("- `%s`：%s" % (key, rb["severity_levels"][key]))
    lines.append("")
    lines.append("## 怎么用")
    lines.append("")
    lines.append("```bash")
    lines.append("python3 lint.py --text '加我微信领资料' --platform douyin --scope comment")
    lines.append("python3 lint.py --file 评论库.md --quotes --platform xiaohongshu --scope comment")
    lines.append("python3 lint.py --status")
    lines.append("python3 lint.py --list-rules --platform bilibili --scope comment")
    lines.append("```")
    lines.append("")
    lines.append("## 规则总览")
    lines.append("")
    lines.append("| ID | 级别 | 标题 | 平台 | 范围 |")
    lines.append("|---|---|---|---|---|")
    for rule in rb["rules"]:
        platforms = "全部" if "all" in rule["platforms"] else "、".join(
            platform_label(rb, key) for key in rule["platforms"]
        )
        scopes = "全部" if "all" in rule["scopes"] else "、".join(
            scope_label(rb, key) for key in rule["scopes"]
        )
        lines.append(
            "| %s | %s | %s | %s | %s |"
            % (rule["id"], rule["severity"], rule["title"], platforms, scopes)
        )
    lines.append("")
    for severity in SEVERITY_ORDER:
        lines.append("## %s（%s）" % (severity, SEVERITY_LABEL[severity]))
        lines.append("")
        for rule in rb["rules"]:
            if rule["severity"] != severity:
                continue
            platforms = "全部" if "all" in rule["platforms"] else "、".join(
                platform_label(rb, key) for key in rule["platforms"]
            )
            scopes = "全部" if "all" in rule["scopes"] else "、".join(
                scope_label(rb, key) for key in rule["scopes"]
            )
            lines.append("### %s %s" % (rule["id"], rule["title"]))
            lines.append("")
            lines.append("- 状态：%s ｜ 分类：%s ｜ 平台：%s ｜ 范围：%s" % (
                rule.get("status", "active"), rule.get("category", "-"), platforms, scopes
            ))
            if rule.get("patterns"):
                lines.append("- 自动匹配（正则，忽略大小写）：")
                for pattern in rule["patterns"]:
                    lines.append("  - `%s`" % pattern)
            lines.append("- 禁止示例：")
            for item in rule.get("bad_examples", []):
                lines.append("  - %s" % item)
            lines.append("- 安全替代 / 做法：")
            for item in rule.get("safe_examples", []):
                lines.append("  - %s" % item)
            lines.append("- 依据：%s" % rule.get("basis", "-"))
            lines.append(
                "- 校验：%s ｜ 下次复核：%s"
                % (rule.get("verified_at", "-"), rule.get("review_by", "-"))
            )
            lines.append("")
    watchlist = rb.get("watchlist") or []
    if watchlist:
        lines.append("## 观察清单（未来会变严的方向）")
        lines.append("")
        for item in watchlist:
            lines.append("- **%s**（%s）：%s" % (item["topic"], item.get("status", "watch"), item["why"]))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def print_finding(finding):
    safe = finding["safe"][0] if finding["safe"] else ""
    hits = "、".join("「%s」" % item for item in finding["matched"])
    text = "%s %s %s：命中 %s" % (
        finding["severity"].upper(), finding["rule_id"], finding["title"], hits
    )
    if safe:
        text += "；改成：%s" % safe
    print(text)


def print_manuals(manuals):
    if not manuals:
        return
    print("")
    print("[MANUAL] 以下人工复核项必须逐条确认（linter 不判断事实真伪）：")
    for rule in manuals:
        print("  - %s %s" % (rule["id"], rule["title"]))


def cmd_status(rb):
    print(header_line(rb))
    today = date.today().isoformat()
    if today > rb["next_review_at"]:
        print("REVIEW DUE：今天 %s 已超过下次复核日 %s，请按 UPDATE-PROTOCOL.md 复核。" % (today, rb["next_review_at"]))
    else:
        print("复核状态：在有效期内（今天 %s，下次复核 %s）。" % (today, rb["next_review_at"]))
    watchlist = rb.get("watchlist") or []
    if watchlist:
        print("观察清单（未来会变严的方向）：")
        for item in watchlist:
            print("  - %s：%s" % (item["topic"], item["why"]))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="media-ops 合规检查器：按规则库检查文本/评论草稿；只读本地规则，不联网。"
    )
    parser.add_argument("--text", help="直接检查一段文本")
    parser.add_argument("--file", action="append", default=[], help="检查文件；可重复")
    parser.add_argument("--quotes", action="store_true", help="从文件中提取 markdown 引用块，每条候选单独检查")
    parser.add_argument("--platform", choices=["bilibili", "douyin", "xiaohongshu", "weixin", "kuaishou"], help="目标平台；省略则检查所有平台规则")
    parser.add_argument("--scope", choices=["content", "comment", "profile", "commerce"], help="目标场景；省略则检查全部范围")
    parser.add_argument("--strict", action="store_true", help="把 warn 也视为失败")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--list-rules", action="store_true", help="列出当前适用的规则")
    parser.add_argument("--status", action="store_true", help="显示规则库版本、复核状态与观察清单")
    parser.add_argument("--write-rules", action="store_true", help="按 rulebook.json 重新生成 RULES.md")
    parser.add_argument("--check-rules", action="store_true", help="检查 RULES.md 是否与 rulebook.json 同步")
    parser.add_argument("--version", action="store_true", help="显示规则库版本")
    args = parser.parse_args(argv)

    rb, compiled = load_rulebook()

    if args.version:
        print("v%s（%s）" % (rb["version"], rb["updated_at"]))
        return 0
    if args.status:
        return cmd_status(rb)
    if args.write_rules:
        content = render_rules(rb)
        RULES_MD_PATH.write_text(content, encoding="utf-8")
        print("已生成 RULES.md（v%s，%d 字节）" % (rb["version"], len(content.encode("utf-8"))))
        return 0
    if args.check_rules:
        expected = render_rules(rb)
        current = RULES_MD_PATH.read_text(encoding="utf-8") if RULES_MD_PATH.is_file() else ""
        if current == expected:
            print("OK RULES.md 与 rulebook.json 同步（v%s）" % rb["version"])
            return 0
        print("FAIL RULES.md 与 rulebook.json 不同步，请运行 python3 lint.py --write-rules")
        return 1
    if args.list_rules:
        for rule in rb["rules"]:
            if rule.get("status") != "active" or not rule_applies(rule, args.platform, args.scope):
                continue
            platforms = "全部" if "all" in rule["platforms"] else ",".join(rule["platforms"])
            scopes = "全部" if "all" in rule["scopes"] else ",".join(rule["scopes"])
            print("[%s] %s %s（平台 %s ｜ 范围 %s）" % (
                rule["severity"], rule["id"], rule["title"], platforms, scopes
            ))
        return 0

    candidates = []
    if args.text is not None:
        candidates.append({"label": "text", "text": args.text})
    for path_str in args.file:
        path = Path(path_str)
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as exc:
            print("FAIL 读取失败 %s：%s" % (path_str, exc), file=sys.stderr)
            return 2
        if args.quotes:
            extracted = parse_quotes(raw)
            for idx, item in enumerate(extracted, 1):
                item["label"] = "%s#quote%d（行 %d）" % (path.name, idx, item["line"])
                candidates.append(item)
        else:
            candidates.append({"label": path.name, "text": raw})
    if not candidates:
        parser.print_help()
        return 2

    manuals = manual_rules(rb, args.platform, args.scope)
    results = []
    counts = {"pass": 0, "block": 0, "warn": 0}
    for candidate in candidates:
        findings = evaluate(candidate["text"], rb, compiled, args.platform, args.scope)
        status = candidate_status(findings)
        counts[status] += 1
        results.append(
            {
                "label": candidate["label"],
                "text": candidate["text"],
                "status": status,
                "findings": findings,
            }
        )

    exit_code = 1 if counts["block"] > 0 or (args.strict and counts["warn"] > 0) else 0

    if args.json:
        print(
            json.dumps(
                {
                    "rulebook": {
                        "version": rb["version"],
                        "updated_at": rb["updated_at"],
                        "next_review_at": rb["next_review_at"],
                    },
                    "platform": args.platform,
                    "scope": args.scope,
                    "strict": args.strict,
                    "results": results,
                    "manual_rules": [
                        {"rule_id": rule["id"], "title": rule["title"]}
                        for rule in manuals
                    ],
                    "summary": {
                        "total": len(candidates),
                        "pass": counts["pass"],
                        "block": counts["block"],
                        "warn": counts["warn"],
                        "strict": args.strict,
                    },
                    "exit_code": exit_code,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return exit_code

    print(header_line(rb))
    if args.platform:
        print("检查平台：%s ｜ 场景：%s" % (
            platform_label(rb, args.platform),
            scope_label(rb, args.scope) if args.scope else "全部",
        ))
    elif args.scope:
        print("检查平台：全部（含各平台专属规则） ｜ 场景：%s" % scope_label(rb, args.scope))
    print("")
    for idx, result in enumerate(results, 1):
        prefix = "[%02d] %s" % (idx, result["label"]) if len(results) > 1 else result["label"]
        if result["status"] == "pass":
            preview = result["text"].replace("\n", " ")
            if len(preview) > 46:
                preview = preview[:46] + "…"
            print("%s | PASS | %s" % (prefix, preview) if len(results) > 1 else "%s | PASS" % prefix)
            continue
        print("%s | %s" % (prefix, result["status"].upper()))
        for finding in result["findings"]:
            print("  " + finding["severity"] + " " + finding["rule_id"] + " " + finding["title"] + "：命中 " + "、".join("「%s」" % x for x in finding["matched"]))
            if finding["safe"]:
                print("    安全写法：%s" % finding["safe"][0])
    print_manuals(manuals)
    print("")
    print(
        "候选 %d ｜ PASS %d ｜ BLOCK %d ｜ WARN %d ｜ 人工复核项 %d 类 ｜ 退出码 %d"
        % (len(results), counts["pass"], counts["block"], counts["warn"], len(manuals), exit_code)
    )
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
