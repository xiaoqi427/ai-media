# 合规模块变更记录

版本号语义：patch=措辞/误报修复；minor=新增规则、模式或平台/场景范围；major=schema 变更或大范围收紧/放宽（放宽既有红线须 Owner 明确同意）。

## [1.1.0] - 2026-12-18

### 变更

- 新增快手平台映射：`rulebook.json` platforms、`lint.py --platform kuaishou`、合规自检平台白名单与导读差异表。
- 快手先复用既有共性规则（尤其广告法、真实性、AI 声明、隐私、敏感类目与 Owner 授权）；平台专属细规则待拿到官方规则页证据后按协议补入。

### 依据与影响面

- 依据：GitHub issue #2 新增快手平台模块；`UPDATE-PROTOCOL.md` 触发信号 4「新平台模块上线前，先过一遍规则库」。
- 影响面：快手内容、评论、主页与商业合作草稿可显式选择 `--platform kuaishou`；既有平台规则行为不变。
- 下次复核日：2026-12-25。

## [1.0.0] - 2026-12-14

### 新增
- 初始规则库 v1.0.0：26 条规则（block 12 / warn 3 / manual 11），覆盖 10 个分类：ad-law、traffic、authenticity、engagement、brand、privacy、sensitive、ads、platform、governance。
- 自动检查器 `lint.py`：文本 / 文件 / Markdown 引用块批量检查；支持 `--platform`、`--scope`、`--strict`、`--json`、`--status`、`--list-rules`、`--write-rules`、`--check-rules`。
- 自检 `selftest.py`：规则元数据、正则编译、每条自动规则正反例、安全示例全局无误伤、文档同步、CLI 退出码。
- 观察清单 5 项：AI 生成/合成内容标识、评论区与私信站外导流、软性商业合作与返佣披露、虚假测评与黑榜点名边界、数字人与深度合成。
- `UPDATE-PROTOCOL.md`：触发信号、7 步改规则流程、定级与版本规则、每周复核与事故后 24 小时补规则要求。

### 说明
- 规则内容由 `media-ops-cycle/core/compliance.md` 与四平台合规章节 v1 迁入并结构化；未新增平台规则页链接，以发布/操作时平台页面为准。
- 范围重点覆盖「各平台热帖评论区引流」话术库，同时适用于内容、主页与商业合作场景。
- 下次复核日：2026-12-21。
