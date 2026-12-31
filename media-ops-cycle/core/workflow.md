# 共享运营内核：工作项与交接

五个平台共享同一套工作项约定；平台模块只覆盖差异部分。

## 一条内容 = 一个工作项

工作项是运营的最小追踪单位：一条视频、一篇笔记、一篇文章或一组同主题内容。工作项至少包含：

- `id`、`title`、`platform`、`stage`、`status`、`owner_role`
- `inputs` / `outputs`：本阶段进入与产出的文件或链接
- `gates`：format / compliance / publish（抖音与微信另有 promotion）
- `publish`：授权人、发布时间、发布回执
- `retro`：数据与结论
- `updated_at`

各平台模块的 `templates/content-item.json` 是字段基线，可加字段，不删基线字段。

## 状态机

统一状态（平台模块可少用，不可自造）：

`draft → in-progress → producing → exported → ready-for-publish → published → measured → archived`

- `ready-for-publish`：所有自动门禁通过，只差 Owner 授权。
- `published`：已发布并回填平台内容 ID 与链接。
- `measured`：数据已回填并完成复盘。
- `archived`：系列结束或不再迭代。

## 角色与交接

| 角色 | 主要产出 | 交给谁 |
|---|---|---|
| content-planner | 账号体检、选题卡、内容日历 | script-writer |
| script-writer | 脚本、分镜、图文提纲、配音稿 | packager / producer |
| packager | 标题、封面、标签、简介、发布字段 | producer / qa-inspector |
| producer | 成片 / 成图 / 图文、字幕、导出文件 | qa-inspector |
| qa-inspector | 验片 / 验图 / 手机预览报告、问题清单 | 对应角色返工 |
| compliance-checker | 合规检查单 | publisher |
| publisher | 发布回执、配套动作 | owner / retro |
| owner | 发布授权、超预算与投流批准 | — |

交接必须带三样：文件路径、版本或时间、未决问题。口头结论不入交接。

## 阶段映射

| 共享动作 | B站 | 抖音 | 小红书 | 微信 |
|---|---|---|---|---|
| 定方向 | positioning | positioning | positioning | positioning |
| 找样本 | trend-scan | trend-scan | topic（含样本拆解） | trend-scan（视频号/公众号） |
| 定选题 | topic | topic | topic | topic |
| 写内容 | draft | script | draft | script（视频脚本/图文提纲） |
| 做包装 | packaging | packaging | packaging | packaging |
| 生产 | produce | produce | （图文即成品） | produce（视频/图文） |
| 验片 / 验图 | qa | qa | quality（含在 compliance 前） | qa（验片/手机预览） |
| 合规 | compliance | compliance | compliance | compliance |
| 发布授权 | publish-gate | publish-gate | publish-gate | publish-gate |
| 发布 | publish | publish | publish | publish |
| 复盘 | retro | retro | data → retro → iterate | retro |

微信的 `form` 字段区分 `video` / `article` / `both`；`both` 在 topic 阶段就把视频结论与文章证据分工写清，避免一稿两用变成同文复制。

## Tags First

建任务或开工前先在描述首行写标签：

`tags: project=<项目>; type=内容创作; flow=media-ops-cycle/<platform>; route=auto; env=none`

检索历史先按标签命中，再关键词；写回记忆必须带标签。完整口径见共享标签规范。

## 门禁纪律

- 自动门禁失败即 block，不带着问题进下一阶段。
- publish 门永远等 Owner；授权要具体到「哪条内容、哪个平台、哪个时间」。
- 投流、抽奖、商业合作属于额外花费或对外承诺，单独报 Owner，不藏在发布门里。
