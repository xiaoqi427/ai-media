#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""media-ops-compliance 自检：规则库元数据、每条规则正反例、文档同步、CLI 行为。

只读本地文件，不联网。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lint  # noqa: E402

REQUIRED_META = [
    "module", "version", "updated_at", "next_review_at", "review_cadence_days",
    "principle", "platforms", "scopes", "severity_levels", "rules", "watchlist",
]
REQUIRED_RULE = [
    "id", "title", "category", "severity", "platforms", "scopes", "status",
    "patterns", "bad_examples", "safe_examples", "basis", "verified_at", "review_by",
]
VALID_SEVERITIES = {"block", "warn", "manual"}
VALID_PLATFORMS = {"all", "bilibili", "douyin", "xiaohongshu", "weixin", "kuaishou"}
VALID_SCOPES = {"all", "content", "comment", "profile", "commerce"}

failures = []
total = 0


def check(label, ok, detail=""):
    global total
    total += 1
    if ok:
        print("PASS  " + label)
    else:
        print("FAIL  " + label + " :: " + str(detail))
        failures.append(label)


def iso_ok(value):
    try:
        date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def main():
    rb, compiled = lint.load_rulebook()
    for key in REQUIRED_META:
        check("meta " + key, key in rb)
    check("module name", rb.get("module") == "media-ops-compliance", rb.get("module"))
    check("version semver", bool(re.fullmatch(r"\d+\.\d+\.\d+", str(rb.get("version", "")))), rb.get("version"))
    check("updated_at iso", iso_ok(rb.get("updated_at")))
    check("next_review_at iso", iso_ok(rb.get("next_review_at")))
    check("next review >= updated", str(rb.get("next_review_at")) >= str(rb.get("updated_at")))
    check("review cadence 1..30", isinstance(rb.get("review_cadence_days"), int) and 1 <= rb["review_cadence_days"] <= 30, rb.get("review_cadence_days"))
    check("principle present", bool(rb.get("principle")))
    check("severity levels complete", all(key in rb.get("severity_levels", {}) for key in VALID_SEVERITIES))
    check("watchlist present", isinstance(rb.get("watchlist"), list) and len(rb["watchlist"]) >= 3, len(rb.get("watchlist", [])))
    for item in rb.get("watchlist", []):
        check("watchlist item fields " + str(item.get("topic")), bool(item.get("topic")) and bool(item.get("why")) and bool(item.get("status")))

    rules = rb.get("rules", [])
    check("rule count >= 20", len(rules) >= 20, len(rules))
    ids = [rule.get("id") for rule in rules]
    check("rule ids unique", len(ids) == len(set(ids)), "duplicates=%s" % sorted({x for x in ids if ids.count(x) > 1}))
    counts = {key: 0 for key in VALID_SEVERITIES}
    for rule in rules:
        rid = rule.get("id", "?")
        for key in REQUIRED_RULE:
            check("%s has %s" % (rid, key), key in rule)
        check("%s id format" % rid, bool(re.fullmatch(r"CMP-[A-Z]+-[0-9]{3}", str(rid))), rid)
        check("%s severity valid" % rid, rule.get("severity") in VALID_SEVERITIES, rule.get("severity"))
        counts[rule.get("severity", "block")] = counts.get(rule.get("severity", "block"), 0) + 1
        check("%s status active" % rid, rule.get("status") == "active", rule.get("status"))
        check("%s platforms valid" % rid, bool(rule.get("platforms")) and set(rule["platforms"]) <= VALID_PLATFORMS, rule.get("platforms"))
        check("%s scopes valid" % rid, bool(rule.get("scopes")) and set(rule["scopes"]) <= VALID_SCOPES, rule.get("scopes"))
        check("%s bad_examples nonempty" % rid, bool(rule.get("bad_examples")))
        check("%s safe_examples nonempty" % rid, bool(rule.get("safe_examples")))
        check("%s basis present" % rid, bool(rule.get("basis")))
        check("%s verified_at iso" % rid, iso_ok(rule.get("verified_at")))
        check("%s review_by iso" % rid, iso_ok(rule.get("review_by")))
        check("%s review_by >= verified_at" % rid, str(rule.get("review_by")) >= str(rule.get("verified_at")))
        compiled_ids = compiled.get(rid, [])
        check("%s compiled patterns count" % rid, len(compiled_ids) == len(rule.get("patterns", [])))
        if rule.get("severity") == "manual":
            check("%s manual has no patterns" % rid, not rule.get("patterns"), rule.get("patterns"))
        else:
            check("%s auto has patterns" % rid, bool(rule.get("patterns")))
            for bad in rule.get("bad_examples", []):
                hit_ids = {f["rule_id"] for f in lint.evaluate(bad, rb, compiled)}
                check("%s catches bad example" % rid, rid in hit_ids, "example=%s hits=%s" % (bad, sorted(hit_ids)))
            for safe in rule.get("safe_examples", []):
                hit_ids = {f["rule_id"] for f in lint.evaluate(safe, rb, compiled)}
                check("%s spares safe example" % rid, rid not in hit_ids, "example=%s hits=%s" % (safe, sorted(hit_ids)))

    check("block count >= 10", counts["block"] >= 10, counts)
    check("warn count >= 1", counts["warn"] >= 1, counts)
    check("manual count >= 8", counts["manual"] >= 8, counts)

    safe_all = [ex for rule in rules if rule.get("severity") != "manual" for ex in rule.get("safe_examples", [])]
    global_hits = {}
    for ex in safe_all:
        for finding in lint.evaluate(ex, rb, compiled):
            global_hits.setdefault(finding["rule_id"], []).append((ex, finding["matched"]))
    check("safe examples trigger no block/warn globally", not global_hits, global_hits)

    # rule_applies scoping
    by_id = {rule["id"]: rule for rule in rules}
    check("platform-specific rule skipped on other platform", not lint.rule_applies(by_id["CMP-PLAT-001"], "douyin", "comment"))
    check("platform-specific rule applies on weixin", lint.rule_applies(by_id["CMP-PLAT-001"], "weixin", "comment"))
    check("comment-scope rule skipped on content", not lint.rule_applies(by_id["CMP-TRAFFIC-003"], "bilibili", "content"))
    check("comment-scope rule applies on comment", lint.rule_applies(by_id["CMP-TRAFFIC-003"], "bilibili", "comment"))
    check("all-scope rule applies anywhere", lint.rule_applies(by_id["CMP-GOV-001"], "xiaohongshu", "profile"))

    # evaluation samples
    sample = lint.evaluate("加我微信，全网第一", rb, compiled, "douyin", "comment")
    sample_ids = {item["rule_id"] for item in sample}
    check("sample catches link + extreme words", {"CMP-TRAFFIC-001", "CMP-AD-001"} <= sample_ids, sorted(sample_ids))
    check("sample status block", lint.candidate_status(sample) == "block", lint.candidate_status(sample))
    clean = lint.evaluate("我主页置顶那期写了完整红黑榜和账单", rb, compiled, "douyin", "comment")
    check("clean comment has no findings", not clean, clean)
    check("clean status pass", lint.candidate_status(clean) == "pass")
    manuals_douyin = {r["id"] for r in lint.manual_rules(rb, "douyin", "comment")}
    manuals_weixin = {r["id"] for r in lint.manual_rules(rb, "weixin", "comment")}
    check("manual rules include governance", "CMP-GOV-001" in manuals_douyin)
    check("weixin-only manual rule only on weixin", "CMP-PLAT-001" not in manuals_douyin and "CMP-PLAT-001" in manuals_weixin)

    # parse_quotes
    quotes = lint.parse_quotes("# t\n> line one\n> line two\n\ntext\n> second\n")
    check("parse_quotes count", len(quotes) == 2, quotes)
    check("parse_quotes joins multiline", quotes and quotes[0]["text"] == "line one line two", quotes)
    check("parse_quotes records line", quotes and quotes[0]["line"] == 2, quotes)

    # docs sync
    expected_rules = lint.render_rules(rb)
    actual_rules = (HERE / "RULES.md").read_text(encoding="utf-8") if (HERE / "RULES.md").is_file() else ""
    check("RULES.md exists", (HERE / "RULES.md").is_file())
    check("RULES.md synchronized", actual_rules == expected_rules, "run: python3 lint.py --write-rules")
    for rid in ids:
        check("RULES.md lists " + rid, rid in actual_rules)
    changelog = (HERE / "CHANGELOG.md").read_text(encoding="utf-8") if (HERE / "CHANGELOG.md").is_file() else ""
    check("CHANGELOG exists", (HERE / "CHANGELOG.md").is_file())
    check("CHANGELOG has version", ("[%s]" % rb["version"]) in changelog, rb["version"])
    check("CHANGELOG has updated_at", rb["updated_at"] in changelog)
    check("README exists", (HERE / "README.md").is_file())
    check("UPDATE-PROTOCOL exists", (HERE / "UPDATE-PROTOCOL.md").is_file())
    protocol = (HERE / "UPDATE-PROTOCOL.md").read_text(encoding="utf-8") if (HERE / "UPDATE-PROTOCOL.md").is_file() else ""
    for needle in ("rulebook.json", "--write-rules", "CHANGELOG.md", "selftest.py", "24 小时", "Owner"):
        check("UPDATE-PROTOCOL mentions " + needle, needle in protocol)

    # CLI behavior
    def run_cli(*args):
        proc = subprocess.run(
            [sys.executable, str(HERE / "lint.py"), *args],
            capture_output=True, text=True, timeout=30,
        )
        return proc.returncode, proc.stdout, proc.stderr

    code, out, err = run_cli("--check-rules")
    check("cli --check-rules", code == 0 and "OK" in out, (code, out, err))
    code, out, err = run_cli("--text", "加我微信", "--platform", "bilibili", "--scope", "comment", "--json")
    parsed = {}
    try:
        parsed = json.loads(out)
    except ValueError:
        pass
    check("cli block json exit 1", code == 1 and parsed.get("summary", {}).get("block", 0) >= 1, (code, out[:200], err))
    code, out, err = run_cli("--text", "我主页置顶那期写了完整红黑榜和账单", "--platform", "bilibili", "--scope", "comment", "--json")
    parsed = json.loads(out) if out.strip().startswith("{") else {}
    check("cli clean exit 0", code == 0 and parsed.get("summary", {}).get("pass", 0) == 1, (code, out[:200], err))
    code, out, err = run_cli("--text", "闭眼入", "--platform", "xiaohongshu", "--scope", "comment")
    check("cli warn exit 0 without strict", code == 0 and "WARN" in out, (code, out[:200], err))
    code, out, err = run_cli("--text", "闭眼入", "--platform", "xiaohongshu", "--scope", "comment", "--strict")
    check("cli warn exit 1 with strict", code == 1, (code, out[:200], err))
    code, out, err = run_cli("--status")
    check("cli --status shows version", code == 0 and rb["version"] in out and "观察清单" in out, (code, out[:200], err))
    code, out, err = run_cli("--list-rules", "--platform", "weixin", "--scope", "comment")
    check("cli --list-rules filters weixin", code == 0 and "CMP-PLAT-001" in out and "CMP-PLAT-001" not in run_cli("--list-rules", "--platform", "douyin", "--scope", "comment")[1], (code, out[:200], err))

    print("")
    print("TOTAL %d  FAIL %d" % (total, len(failures)))
    if failures:
        print("FAILED: " + ", ".join(failures))
        return 1
    print("OK media-ops-compliance selftest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
