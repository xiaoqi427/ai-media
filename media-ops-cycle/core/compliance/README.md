# 合规模块（media-ops-compliance）

media-ops-cycle 共享内核下的**专门合规模块**：独立规则库、独立版本、独立检查器与自检，可持续收紧。

一句话：**规则进 JSON，检查靠脚本，变化留版本，复核有日期。**

## 为什么单独成模块

- 合规会越来越严：平台规则、AI 标识、站外导流、软广披露都在收紧，规则必须能快速增删改，而不是散在几篇长文档里。
- 一处更新，全平台生效：B站 / 抖音 / 小红书 / 微信 / 快手五个平台与评论区/内容/主页等场景共用同一规则库。
- 可验证：每条自动规则都有正例与反例，每次改动都跑自检；版本记录可追溯。

## 文件

| 文件 | 作用 |
|---|---|
| `rulebook.json` | 唯一事实源：版本、复核日期、26 条规则、观察清单；规则字段含级别、平台、场景、正则、正反例、依据、复核日 |
| `RULES.md` | 由 `lint.py --write-rules` 生成的人类可读版，不要手改 |
| `lint.py` | 本地只读检查器：文本 / 文件 / Markdown 引用块批量检查，支持平台与场景过滤、JSON 输出、严格模式 |
| `selftest.py` | 自检：元数据、正则、每条自动规则正反例、文档同步、CLI 退出码 |
| `CHANGELOG.md` | 版本演化记录 |
| `UPDATE-PROTOCOL.md` | 不断进化机制：触发来源、改规则流程、定级、版本号、通知与复核节奏 |

## 快速使用

在本目录下运行：

```bash
python3 lint.py --text '加我微信领资料' --platform douyin --scope comment
python3 lint.py --file 评论库.md --quotes --platform xiaohongshu --scope comment
python3 lint.py --file 草稿.md --platform weixin --scope content
python3 lint.py --status
python3 lint.py --list-rules --platform bilibili --scope comment
python3 selftest.py
```

退出码约定：有 block → 1；`--strict` 下 warn 也算失败；manual 项只提醒，不判断事实真伪，必须人工逐条确认。

## 接入发布门

- 内容（标题/正文/脚本/封面文案/口播）：`--scope content --platform <平台>`
- 评论区/回复/置顶：`--scope comment --platform <平台>`；发布动作仍由 Owner 人工执行
- 主页昵称/签名/简介：`--scope profile --platform <平台>`
- 结论写进工作项 `gates.compliance`：例如 `pass (rulebook v1.0.0, 0 block / 0 warn, manual checked)`；改版后必须重跑。
- 平台模块自带 checklist 继续保留；与本模块冲突时按更严一侧处理。

## 当前版本

v1.0.0（2026-12-14），26 条规则：block 12 / warn 3 / manual 11；下次复核 2026-12-21。  
观察清单：AI 生成/合成内容标识、评论区与私信站外导流、软性商业合作与返佣披露、虚假测评与黑榜点名边界、数字人与深度合成。

## 演化

只改 `rulebook.json` → 运行 `python3 lint.py --write-rules` → 更新 `CHANGELOG.md` → 运行 `python3 selftest.py` → 按 `UPDATE-PROTOCOL.md` 通知 Owner。不要把规则只写进聊天或临时文档。
