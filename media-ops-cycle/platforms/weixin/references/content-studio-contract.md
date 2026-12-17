# 内容工作区与阶段契约

## 工作区

```
content-studio/weixin/<item>/
  item.json              # 内容项状态
  video/                 # 视频脚本、分镜、素材
  article/               # 图文提纲、正文、配图
  assets/                # 标题、描述、摘要、封面、角标
  export/                # 成片
  publish-plan.json      # 视频号计划
  article-plan.json      # 公众号计划
  receipt.json           # 发布回执
```

`<item>` 建议：`<日期>-<主题>`，例如 `20261220-ai-tools`。

## 内容项字段

| 字段 | 说明 |
|---|---|
| id | 工作项 ID |
| title | 内容标题 |
| platform | `weixin` |
| form | `video` / `article` / `both` |
| stage | 当前阶段 |
| status | 状态 |
| owner_role | 当前负责人 |
| account | 账号标识 |
| trend_scan | 扫描卡 |
| content | 选题、脚本/提纲 |
| packaging | 标题、描述/摘要、封面、话题 |
| production | 成片/正文/配图 |
| publish | 发布计划与回执 |
| gates | format/compliance/promotion/publish |
| handoffs | 交接记录 |
| updated_at | 更新时间 |

## 阶段与状态

```
positioning → trend-scan → topic → script → packaging → produce
→ qa → compliance → publish-gate → publish → retro
```

| 状态 | 含义 |
|---|---|
| draft | 草稿 |
| in-progress | 进行中 |
| blocked | 被阻塞 |
| ready-for-review | 待检查 |
| ready-for-publish | 待发布 |
| published | 已发布 |
| retro-done | 已复盘 |
| cancelled | 已取消 |

## 角色

| 角色 | 职责 | 产物 |
|---|---|---|
| content-planner | 定位、选题、扫描 | 定位卡、选题卡、扫描卡 |
| script-writer | 视频脚本/文章提纲 | 逐字稿、分镜、提纲 |
| packager | 标题、描述、封面、话题 | 包装包 |
| producer | 拍摄、剪辑、排版 | 成片、图文 |
| qa-inspector | 验片、预览 | 验片/预览报告 |
| compliance-checker | AI/原创/广告/版权 | 合规检查单 |
| publisher | 上传、填写、回执 | 发布回执 |
| owner | 授权、最终发布 | 授权记录 |

## 门禁

| 门禁 | 类型 | 负责人 | 通过标准 |
|---|---|---|---|
| format | 自动 | 工具 | 规格、文件、字段齐全 |
| compliance | 自动+人工 | compliance-checker | 声明、授权、敏感类通过 |
| promotion | 人工 | human:owner | 加热/投流/互选/带货预算批准 |
| publish | 人工 | human:owner | Owner 明确授权并点发布 |

## 交接

每次交接写清：

- 从谁到谁。
- 交接了什么文件。
- 还有什么没做。
- 下一步动作与截止时间。

## 完成定义

一条内容完成，需要：

- [ ] 视频号成片/公众号正文完成。
- [ ] 包装完成（标题、描述/摘要、封面、话题/排版）。
- [ ] 规格检查通过。
- [ ] 合规检查通过（AI/原创/转载/广告/版权）。
- [ ] Owner 授权发布。
- [ ] 发布回执回填。
- [ ] 24h/7d 数据记录。
- [ ] 复盘结论写回工作区。
