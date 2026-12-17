# content-studio 内容工作区契约

本技能只定义契约，不创建 `content-studio/` 目录；目录由 Owner 或上层工作区初始化。成片 MP4 落 Owner 素材目录，不进内容工作区。

## 根目录

`<workspace>/content-studio/`，按平台分目录；本技能只操作 `bilibili/` 下的工作项。

## 目录布局

```text
content-studio/
  bilibili/
    account-audit.md     # 账号体检卡（账号级，每月/方向变化时）
    content-plan.md      # 内容日历（账号级，每周更新）
    <item-id>/
      item.json          # 工作项（字段见 templates/content-item.json）
      package.md         # 成稿包（标题/逐字稿/分镜/简介/置顶/合集规划）
      voice.md           # 配音分段稿
      hot-scan.md        # 爆款扫描卡（每轮必做）
      topic-score.md     # 选题评分（scripts/topic_score.py 输出）
      production.json    # hs 项目号、报价、实扣、成片相对路径、AI 制作栈
      qa.md              # 验片记录（规格/音量/抽帧/字幕/成本/弹幕触发）
      compliance.md      # 合规检查单与结论
      publish.json       # bvid、授权时间、投稿时间、审核状态
      community-ops.md   # 置顶评论、5 类弹幕、三连、合集、联合投稿、跨平台
      data.json          # 公开只读数据或 Owner 导出
      retro.md           # 复盘卡与迭代卡
      live-plan.md       # 直播支线（可选，单独排期）
      assets/            # 封面、分镜图、打码清单、素材授权说明
```

- 账号级文件（`account-audit.md`、`content-plan.md`）不属于某一条视频，供账号增长外环使用。
- 单条视频只读写自己的 `<item-id>/` 目录；不跨工作项改文件。

## 工作项字段

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | `bili-<yyyymmdd>-<slug>`，全局唯一 |
| title | string | 工作标题，不等于发布标题 |
| platform | string | 固定 `bilibili` |
| stage | string | 十一阶段 id 之一 |
| status | string | draft / in-progress / producing / exported / ready-for-publish / published / measured / archived |
| owner_role | string | 当前负责角色（见 config/roles.yaml） |
| inputs | array | 输入工件相对路径 |
| outputs | array | 产出工件相对路径 |
| gates | object | format / compliance / spend / publish 的最近结论 |
| account | object | lifecycle_stage、persona、username、pillars、capacity |
| content | object | needs、viewpoint、hook、share_trigger |
| packaging | object | title、cover、partition、tags、scheduled_at |
| production | object | pid、run_id、quote_peanuts、cost_peanuts、export_file、ai_stack |
| publish | object | bvid、authorized_at、submitted_at、review_state |
| ops | object | pinned_comment、collection、danmaku_triggers、three_click、collab、cross_platform、checked_at |
| trend_scan | object | scanned_at、source、sample_size、candidates、new_patterns |
| handoffs | array | 交接记录，元素含 from、to、artifact、at |
| updated_at | string | ISO-8601 时间 |

## 账号级文件

- `account-audit.md`：账号体检卡，含人设三问、用户名、定位卡、内容支柱、生命周期、产能、下一步；每月或方向变化时更新。
- `content-plan.md`：内容日历，含选题池、两大需求、核心观点、分享触发点、发布时段、状态；每周更新。
- 账号级文件不绑定单个 bvid；单条视频的 `item.json` 通过 `account` 字段只读引用当前阶段与定位，不复制账号级文件内容。
- 账号外环的结论写回账号级文件，再影响下一条视频的 `positioning`/`topic`；不要在单条视频里改账号战略。

## 状态流转

- `draft → in-progress → producing → exported → ready-for-publish`：由技能内角色推进。
- `ready-for-publish → published`：Owner 授权且流水线拿到 bvid 后推进。
- `published → measured → archived`：数据回收与复盘完成后推进。
- 任何阶段回退都要写明原因，不删除历史交接记录。

## 硬约束

- 不存凭据、Cookie、Token、二维码内容。
- 不写平台绝对链接；引用平台内容只用 bvid 与截图相对路径。
- 成片 MP4 只存在 Owner 素材目录，路径写相对或占位，不写机器绝对路径。
- 事件与成品只写内容工作区，不写技能目录。
- 文件缺失时降级为只产出成稿包与检查单，不虚构已完成产物。
