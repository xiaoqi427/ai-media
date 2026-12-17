# 制作执行契约（花生AI · hs CLI）

本文件是 produce / publish 阶段的执行真值：命令、状态机、成本口径与已知坑位。所有命令在 Owner 已登录的机器上执行；技能不读取、不复制凭据文件。

## 工具与登录

- 官方 CLI：hs（花生AI 命令行）。检查：`hs --version`；登录态：`hs auth status`。
- 未登录时：给出登录命令 `hs auth login`，由 Owner 在浏览器完成扫码/授权；不代填凭据、不索要 token。
- 凭据由 hs 自管（用户主目录下的 .hs），技能与工作项均不落盘。

## 状态机

- 项目状态：PLANNING → PRODUCING → READY；另有 quota_exceeded、pending_questions。
- 轮询用 `hs wait --pid <pid> --deadline 3600`（后台跑，完成再继续）；不要自己 sleep 轮询。
- 制作中需要回答问题时，一次 `hs chat answer` 回答全部问题，答案写在先。

## 主链路

```bash
hs project create --script @成稿包.txt --aspect 16:9
hs use <pid>
hs project show --json                      # 复核 state / clip_count / clips_ready
hs plan confirm --estimate                  # 只出报价，不扣费
hs plan confirm                             # 扣费、不可撤；≤预算自动，超预算先问 Owner
hs wait --pid <pid> --deadline 3600         # 后台，READY 后继续
hs export --pid <pid> --out <素材目录>/NN-成片-<slug>.mp4
hs account bill --pid <pid> --run latest    # 实扣账单
```

- 成稿包给 `--script` 前先转纯文本（无 Markdown 标记、无括号注释），首尾各抽查一行。
- 报价是上限，不是账单；以 bill 为准。制作完成后核对实扣是否 ≤ 报价。
- 导出不花积分；渲染 + 下载一般 1–2 分钟/100MB 量级。

## 成本口径（2026-12 观测）

- 花生米与充值价 1:10 分：2000 花生米 = 20 元，即 100 花生米 ≈ 1 元。
- 新客赠送 1000 花生米、7 天有效；是否可叠加活动以平台为准。
- 一次 4–5 分钟标准版成片（41 镜头）报价约 550–600 花生米。
- 会员与花生米不互通；花生米不可提现/转让。

## 导出与缓存坑

- 同一项目的导出可能复用已完成的导出任务（返回同一 task_id），此时参数（如 --no-ai-mark）不生效，文件字节与旧版一致。
- 判定：task_id 相同且文件大小/哈希一致 → 未重渲染，不要声称「已去标」或「已是新版」。
- 平台成片角标可能烘焙在渲染里，参数去不掉；如实告知 Owner，必要时后期遮盖。
- `--watermark` 才是加平台水印；默认不加。
- 修改镜头/配音后再导出：确认 state 与 run 未变、task_id 已更新，再当作新版本验收。

## 验片（qa 阶段）

- 规格：`ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate -of json <mp4>`。
- 音量：`ffmpeg -hide_banner -i <mp4> -af volumedetect -f null -`，关注 mean_volume 与 max_volume；峰值接近 0 且有削波风险时回退。
- 抽帧：`ffmpeg -ss <时间点> -i <mp4> -frames:v 1 -q:v 2 out.jpg`，覆盖开场、红/黑榜段、结尾。
- 文字核对：当前模型看不了图时，用本机 Vision OCR（VNRecognizeTextRequest，zh-Hans）核对标题、字幕与角标位置；全程本机，不上传。
- 成本：bill 与报价对比，写入工作项 production。

## 投稿（publish 阶段）

```bash
hs publish --pid <pid> --title '<标题>' --tag '标签1,标签2' --set tid=188 --set 'desc=<简介>'         # 预览，不发出
hs publish --pid <pid> --title '<标题>' --tag '标签1,标签2' --set tid=188 --set 'desc=<简介>' --submit # Owner 授权后
```

- 预览先核对：title / tid / tag / desc / cover / copyright；封面默认平台建议帧。
- 只有 `--submit` 会公开；不可撤回。运行前必须有 Owner 授权记录。
- 若平台要求安全验证：把验证链接交 Owner，在浏览器完成后再继续；不绕验证。
- 回执：json 返回 bvid、aid、url；工作项 publish 记 bvid 与时间，不记录凭据。

### 接口投稿补充（2026-12-16 实测）

- 封面先传 B站 CDN：创作者中心接口 `POST /x/vu/web/cover/up?ts=<ms>`，`application/x-www-form-urlencoded` body `csrf=<bili_jct>&cover=data:image/png;base64,<b64>`（multipart 报 `{"code":-400}`；Cookie 用 hs 已存 B站登录态）→ 返回 `bfs/archive/<hash>.png` 封面 URL；`hs publish` 预览/提交用 `--cover <16:9 URL>`（本地路径能进 archive 但平台用不了）。
- hs `--set` / `--cover` 带不全：`--set` 只认 title / desc / tid / tag / cover / copyright / no_reprint / dynamic / source；4:3 封面（`cover43`）与 B站创作者声明（`neutral_mark`）要提交后走 `POST /x/vu/web/edit?t=<ms>&csrf=<bili_jct>`（`application/json`，必填字段按 `GET /x/vupre/web/archive/view?topic_grey=1&bvid=<bvid>` 回读原值回填 + `videos[{title,desc,filename,cid}]` + csrf）——实测 code 0，`cover43` 与 `neutral_mark: "作者声明：该视频使用人工智能合成技术"` 生效（`creation_statement` id 101）；审核中也能编辑。
- `--ai-label on` 只允许克隆音色配音的视频（平台 TTS 项目会报 `-400`）；状态回读 `GET /x/vupre/web/archive/view?topic_grey=1&bvid=<bvid>`（state -60 审核中 / -1 复核中；`state == 0` + 公开 view code 0 即上线）。

## 审核复查

- 公开只读接口：视图查询返回 code=0 即上线；code=-404 时到创作中心看稿件列表的 is_pubing 计数。
- 复查用一次性定时任务（约 2 小时后），出审即回报；驳回则带原文原因。
- 上线后才做配套：置顶评论、合集、动态。

## 发布配套

- 置顶评论：在视频页评论区以 Owner 账号发布成稿包文案，再置顶；评论为公开动作，仅在发布授权范围内执行。
- 合集：创作中心稿件编辑页可添加/新建合集（如「AI工具实测」）；若入口不可用，保留待办并告知 Owner，不反复试错。
- 不改动未授权字段；参数变更需重新预览。

## 已知坑位

- 网页残留遮罩（Dialog_wrap 一类）拦截点击时，先在页面内移除该节点再操作。
- 工作站浏览器若已登录平台，可用 Playwright 读取创作中心状态；只读优先，写操作必须落在授权范围内。
- 制作过程中的报价与账单命令都要带 `--pid` 与 `--run latest`，避免读错项目。
