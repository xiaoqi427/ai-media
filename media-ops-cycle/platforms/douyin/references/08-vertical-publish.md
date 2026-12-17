# 横屏成片转竖屏并发布（复用流水线）

适用于已有 16:9 横屏成片，需要快速做一版 9:16 发抖音的场景。目标是保留完整横屏画面、内嵌字幕和侧边信息，不裁掉左右内容。

## 产物

- 竖屏成片：1080×1920，30fps，H.264/AAC，`+faststart`。
- 竖版封面：1080×1920 与 3:4 的 1080×1440。
- 横版封面：4:3 的 1440×1080。
- 发布回执：`item.json`、`publish.json`。

## 1. 横转竖

**文字密集/左右有侧栏的横屏成片默认用深色排版框 v3（2026-12-16 定稿）**：不用整屏模糊底，先用视频号 `sph-vertical.py` 生成 1080×1920 深色渐变排版底图（顶部品牌/标题/副标题/红条/关键词胶囊），再用 `douyin-vertical.py --bg` 把正片放上去。

- **v3（默认，行业篇起）**：`sph-vertical.py --safe-margin 96 --text-max-width 840 ...` 生成 bg（排版文字左右界 x=120..960）→ `douyin-vertical.py --input in-16x9.mp4 --out out-9x16.mp4 --bg bg.png --safe-margin 96 [--cover-at 40] [--cover-4x3 cover-16x9.jpg] --json-out report.json`。前景 **888×500** 放在 **x=96, y=710**；左右 96px 安全边覆盖 19.5:9（约 97px/侧）与 20:9（约 108px/侧）手机裁切，文字又在 120–960 内，所以**不遮字、也没有两侧露背景窄条**；深色排版底与前景同色系，观感统一。验收：全幅 OCR 正文 x 最小 ≥120、最大 ≤960；再做 20:9 裁切模拟 OCR（`crop=864:1920:108:0,scale=1080:1920`）无缺字。
- 教训（2026-12-16 横屏转竖屏 v1→v3）：v1 全宽 1080×608 在 20:9 下左侧大屏字被遮（Owner「左边很多字都遮住了」）；v2 `--safe-margin 120`（840×473@120,723 + 模糊底）虽不遮字，但两侧露出窄背景边，Owner 反馈「图层感、还不如之前那版」，视频号+抖音一起返工为 v3。`--safe-margin 120` 仅作旧版留档/简单画面退回，不再默认。
- 旧版无安全边距（模糊背景填充上下留白，横屏画面等比缩到 1080×608，居中放在 y=656）只在无边缘文字时使用：
- 无安全边距时的旧公式（模糊背景填充上下留白，横屏画面等比缩到 1080×608，居中放在 y=656）：

```
ffmpeg -i input-16x9.mp4 -loop 1 -i overlay-1080x1920.png \
  -filter_complex "[0:v]split=2[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,gblur=sigma=14,scale=1080:1920:flags=bicubic,eq=brightness=-0.18:saturation=0.85[bg];[b]scale=1080:608:flags=lanczos[fg];[bg][fg]overlay=0:656:shortest=1[base];[base][1:v]overlay=0:0:format=auto[v]" \
  -map "[v]" -map 0:a -c:v libx264 -preset veryfast -crf 21 -pix_fmt yuv420p -r 30 -c:a copy -movflags +faststart -shortest output-9x16.mp4
```

- 背景先缩到 270×480 再模糊放大，比直接大尺寸高斯模糊快，观感接近。
- `eq=brightness=-0.18:saturation=0.85` 压暗背景，避免和前景抢注意力。
- 前景用 lanczos，保留字幕边缘。
- 没有顶部角标时去掉第二个输入和 `[base][1:v]` 这一段。
- v3 验收：抽帧 OCR 确认正文文字 x 最小 ≥ 96、排版文字 x 落 120–960，且 20:9 裁切模拟 OCR 无缺字；检查画面两侧无模糊底/背景窄条露出。

## 2. 选封面帧

- 优先选人物表情稳定、没有半句话字幕、没有转场糊帧的一帧。
- 有 OCR 能力时抽帧识别字幕，避开句子被截断的帧。
- 竖版封面从成片直接抽帧；3:4 从 1080×1920 居中裁 `1080:1440:0:240`。
- 4:3 横版封面从已有横屏封面等比放大并居中裁 `1440:1080`。
- 工具加 `--cover-at <秒>` 会输出 `cover.jpg` 与 `cover-3x4.jpg`；加 `--cover-4x3 <源图>` 输出 `cover-4x3.jpg`。

## 3. 上传与字段

- 标题不超过 30 字，前 15 字放核心结论。
- 简介结构：一句话内容承诺 + 一句互动问题 + AI 声明；总长控制在 1000 字内。
- 话题不要直接输入一串 `#`：先点「#添加话题」，逐条输入关键词，点官方建议芯片，再按空格确认；否则只有最后一个会变成真话题。
- AI 声明：点页面可见文字「请选择自主声明」→ 在弹窗/单选里点 exact 文字「内容由AI生成」的 label → 点「确定」；成功后页面显示「自主声明 | 内容由AI生成 | 作者声明：内容由AI生成」。
- 封面（2026-12-16 v3 实测）：点 `div.coverControl-CjlzqC`（竖封面3:4）→「选择封面」打开 `.dy-creator-content-modal` → 真正生效的上传区是 `.semi-upload.upload-BvM5FF input[type=file]`（弹窗里第一个 `.semi-upload` 不是封面，别用）→ 传 `cover-3x4.jpg`（1080×1440）。**上传后弹窗文案仍是「上传封面/点击上传文件到这里」，不要误判失败**；以点「设置横封面」后出现「已优先同步竖封面底图和素材」为准 → 再用同一选择器传 `cover-4x3.jpg`（1440×1080）→ 点「完成」。
- 封面检测：完成后等「封面检测中 20% → 99% → 封面效果检测通过」，主页面出现 竖封面3:4 / 横封面4:3，封面区显示「封面检测通过 / 暂未发现封面低质问题」才算双封面生效。
- 超过 40 秒的竖屏视频，上传页可能提示优先横屏；这是提示，不是拦截，Owner 确认竖屏后可继续。

## 4. 发布前核对

- 发文助手快速检测仅支持 5 分钟以内视频；成片超过 5 分钟时显示不可用，属平台限制，记录说明即可。
- 封面检测通过，3:4 与 4:3 都已生效（见上节）。
- 作者声明显示「内容由AI生成」（作者声明：内容由AI生成）。
- 标题、简介、话题芯片与工作项一致（v3 实测：标题 18 字、简介 209 字 + 5 话题，编辑器长度 209+5×9=254）。
- 发布设置回读：不同时发布=true、公开=true、不允许保存（默认）=true、立即发布=true；同时发布到/允许/定时=false。
- 最终发布按钮是页面底部可见 `button` 且 innerText 精确为「发布」（class `button-dhlUZE primary-cECiOJ fixed-J9O8Yw`），不是导航栏的「作品发布」；发布按钮只在 Owner 授权后点，工具不自动点。

## 5. 发布回执

- 点击「发布」后观察：成功 toast「发布成功」并自动跳转 `creator-micro/content/manage?enter_from=publish`；`POST /web/api/media/aweme/create_v2/` 为创建接口（JSON body 约 14.6 KB，含标题/描述/话题/声明等）。
- 从内容管理卡片读作品 ID（React fiber `memoizedProps.item.aweme_id` / `create_time` / `status_value` 可读到），拼公开链接，记录发布时间、审核状态、AI 声明、封面、话题。
- 回填 `content-studio/douyin/<item>/item.json` 与 `publish.json`：`status` 用 `published`，`publish.status` 可记 `reviewing`。
- **若发布成功后登录态失效**（见「已知平台行为」）：拿不到管理页就写 `status: publish-success-pending-readback`，只记录已观测事实（点击时间、toast「发布成功」、跳转、首测 403 等），`work_id/aweme_id/item_id/url/review_status` 留 null，**绝不按时间戳猜 ID**；等 Owner 重新登录后再回读补齐。
- 公开页复核标题、简介、发布时间、作者声明。

## 6. 删旧重发（换版）

抖音不能单独替换已发布视频文件；换版只能删除旧作品 → 重新上传发布（旧赞评清零，需 Owner 明确同意）。

1. 内容管理页找到旧卡片（`[class*="creator-work-card"]`，React fiber `memoizedProps.item.aweme_id` 核对 ID），记录旧作品数（如 94）。
2. 点卡片内文字「删除作品」（`div.ghost-btn-hFvKoY.op-btn-K0QzkN`）→ 弹窗「确定要移除此作品吗」→ `.semi-modal-footer` 的「确定」→ toast「删除成功」。
3. reload 页面确认作品数 −1（94→93）且旧标题卡片消失。
4. 用新导出文件重走 upload / fill / topics / 封面 / 自主声明 / 发布；**旧 `publish.json`、`publish-plan.json` 标 `deleted-replaced-by-v3` / `valid:false`，加 `replaced_by` 指向新包，旧链接作废仅留档**（历次如是：v1→v2、v2→v3）。
5. 删前记录旧卡片数据（播放/点赞/评论）与作品总数；删后重新加载页面确认总数 −1 且旧卡片消失；再用手机 UA 打开 `www.iesdouyin.com/share/video/<旧ID>/` 确认 `filter_reason=status_deleted` 作为第二证据。

## 已知平台行为

- 多行简介提交后会被合并为单行，换行处显示字面量 `*`；需要干净单行时在发布前就写成一行。
- 发布后内容管理可能仍显示旧的最新作品，刷新后恢复。
- 分享弹窗没有复制链接，作品 ID 从管理卡片取。
- 竖屏上传后平台会转码，公开页播放器短时间可能显示 00:00。
- 封面选择弹窗内文件输入是 `.semi-upload.upload-BvM5FF input[type=file]`；竖封面 3:4 设置后还要点「设置横封面」设 4:3，再点「完成」；平台显示「封面效果检测通过 / 封面检测通过 / 暂未发现封面低质问题」才算过。
- 发布请求走 `POST /web/api/media/aweme/create_v2/`；成功 toast「发布成功」，跳到 `creator-micro/content/manage?enter_from=publish`。
- **首次点击发布可能返回 HTTP 403 空响应体**（无 toast、URL 未变，视为未提交）；v3 实测第二次点击同一按钮即成功。重试前确认第一下没有跳转/没有成功 toast，避免重复作品；成功后要回读确认只多了一条。
- **发布成功后会话可能立即失效**（v3 实测 19:06）：同时出现 toast「登陆失效，请重新登陆」「获取用户授权信息失败」，管理页显示「作品加载失败，请重试」，刷新变创作者登录页（扫码/验证码/密码登录），0 张作品卡片。接口特征：`/passport/token/beat/web/` 返回 `error_name=session_expired`；`/aweme/v1/creator/pc/user/info/` 返回 `status_code=8`「用户未登录」；重新解密注入本机 Cookie（含 sessionid/ttwid/sid_guard）仍是登录页，本地过期 `LOGIN_STATUS` 不可信。需 Owner 在 Chrome 的抖音创作者中心扫码重新登录后才能回读。
- 发布成功后写回执的响应监听别用宽泛正则：v3 成功响应体被后续图片响应（image/png 200）覆盖，导致 create_v2 成功 JSON 未存；监听 `create_v2` 时要按 URL 精确匹配并只记首条。
- 发布成功后的审核状态在管理页卡片为 `status_value`（v2 实测 141）、页面文字「审核中」；公开视频页 `www.douyin.com/video/<id>` 直接抓取只返回 JS 壳页（72,914 B），以创作者中心回读为准。
- 手机 UA 打开 `www.iesdouyin.com/share/video/<id>/` 可拿到 SSR `_ROUTER_DATA`：已删除作品 `filter_list[0].filter_reason=status_deleted`；审核中作品不出现。手机 UA 打开 `www.iesdouyin.com/share/user/<sec_uid>` 会触发 `/web/api/v2/aweme/post/`，只返回已公开作品（15 条含 2 条本账号公开视频），不能用来查审核中作品 ID。
- 内容管理页不显示手机端裁切预览；竖屏版式验收必须另做 20:9 裁切模拟 OCR（`crop=864:1920:108:0,scale=1080:1920`）。

## 边界

- 只处理 Owner 自己的账号与素材。
- 不保存账号、口令、Cookie、Token。
- 不自动投 DOU+；不自动点最终发布。
