# 内容工作区契约（抖音）

每个工作项一个目录：`content-studio/douyin/<item>/`。

## 目录结构

```
content-studio/douyin/<item>/
  item.json          工作项字段与状态
  hot-scan.md        爆款扫描卡
  script.md          逐字稿、分镜、钩子版本
  checklist.md       发布前检查单
  publish.json       发布回执
  retro.md           数据复盘卡
  assets/            封面、图片、素材
  export/            成片与字幕
```

## item.json 基线字段

- `id`、`title`、`platform`（固定 `douyin`）、`stage`、`status`、`owner_role`
- `account`：定位卡、账号装修状态
- `trend_scan`：扫描时间、样本数、结论
- `content`：钩子、核心观点、证据
- `packaging`：标题、封面、话题、合集、定时
- `production`：成片文件、规格、字幕
- `publish`：授权人、时间、作品 ID、链接
- `promotion`：DOU+ 金额、目标、Owner 批准
- `gates`：format / compliance / promotion / publish 状态
- `handoffs`：交接记录
- `updated_at`

## 状态

`draft → in-progress → producing → exported → ready-for-publish → published → measured → archived`

## 约定

- 文件用 UTF-8，时间用 ISO 格式。
- 发布回执未填不得标 `published`。
- 数据未回填不得标 `measured`。
- 素材与成片留在本机，不上传第三方。
