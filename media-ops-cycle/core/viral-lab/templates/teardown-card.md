# 视频拆解卡 · <标题>

- 拆解编号：td-YYYYMMDD-NNN
- 平台：<bilibili | douyin | xiaohongshu | weixin | kuaishou | other>
- 参考：<bvid / 作品id / 本地文件名>
- 创作者：<creator>
- 发布时间：<YYYY-MM-DD>
- 时长：<mm:ss>
- 数据：播放 <> / 点赞 <> / 投币 <> / 收藏 <> / 评论 <> / 弹幕 <>
- 来源：<实时热门 / 对标账号 / 手动样本>
- 数据缺失项：<写 missing；没有就写「无」>

## 一、七层拆解（模型 id 来自 models/success-models.json，每层 1–2 个）

| 层 | 模型 id | 一句话依据（带秒数/画面/原话） |
|---|---|---|
| 题材 topic | | |
| 钩子 hook | | |
| 结构 structure | | |
| 情绪 emotion | | |
| 包装 package | | |
| 互动 interaction | | |
| 成片手艺 craft | | |

## 二、时间轴（≥5 段，带秒数）

- 00:00
- 00:30
- 01:30
- 03:00
- 结尾

## 三、爆点时刻（≥3 个）

1. <秒数 + 画面/情绪/信息点>
2. 
3. 

## 四、可复用 / 不可复用 / 风险

- 可复用（写成可执行模板句）：
  - 
- 不可复用（写清前提：人设/资源/时机）：
  - 
- 风险（合规 / 人设 / 版权）：
  - 

## 五、结论

- 这条最值得学的一个逻辑（一句话）：
- 不会照搬的部分：

---

> 机器记录：把上述内容填进 `teardown-record.json` 同名字段，保存为 `<teardowns>/td-xxx.json`。
> 流程：`python3 scripts/viral_lab.py validate <record.json>` → `python3 scripts/viral_lab.py learn --records <teardowns> --write`。
> 七层模型 id 可用 `python3 scripts/viral_lab.py models --dimension hook` 等命令查询。
