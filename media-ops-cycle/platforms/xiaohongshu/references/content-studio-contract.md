# content-studio 内容工作区契约

本技能只定义契约，不创建 `content-studio/` 目录；目录由 Owner 或上层工作区初始化。契约之外不写任何文件。

## 根目录

`<workspace>/content-studio/`，按平台分目录；本技能只操作 `xiaohongshu/` 下的工作项。

## 目录布局

```text
content-studio/
  xiaohongshu/
    <item-id>/
      item.json          # 工作项（字段见 templates/content-item.json）
      note.md            # 笔记草稿
      assets/            # 封面、信息卡、素材与授权说明
      compliance.md      # 合规检查单与结论
      publish.json       # Owner 人工发布回执
      data.json          # Owner 手工回填的数据卡
      retro.md           # 复盘卡
      iterate.md         # 迭代卡
```

## 工作项字段

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | `xhs-<yyyymmdd>-<slug>`，全局唯一 |
| title | string | 工作标题，不等于发布标题 |
| platform | string | 固定 `xiaohongshu` |
| stage | string | 九阶段 id 之一 |
| status | string | draft / in-progress / ready-for-publish / published / measured / archived |
| owner_role | string | 当前负责角色（见 config/roles.yaml） |
| inputs | array | 输入工件相对路径 |
| outputs | array | 产出工件相对路径 |
| gates | object | format / quality / compliance / publish 四门的最近结论 |
| handoffs | array | 交接记录，元素含 from、to、artifact、at |
| updated_at | string | ISO-8601 时间 |

## 状态流转

- `draft → in-progress → ready-for-publish`：由技能内角色推进。
- `ready-for-publish → published`：只能由 Owner 人工发布后，凭 `publish.json` 回执推进。
- `published → measured → archived`：Owner 回填数据后由 content-planner 推进。
- 任何阶段回退都要写明原因，不删除历史交接记录。

## 硬约束

- 不存凭据、Cookie、Token、二维码内容。
- 不写平台绝对 URL；引用平台内容只用 Owner 提供的脱敏编号与截图相对路径。
- 事件与成品只写内容工作区，不写技能目录。
- 文件缺失时降级为只产出草稿与检查单，不虚构已完成产物。
