# 视频号助手网页实操：上传、替换、复核与发表后核对

> 入口是 Owner 已登录的 Chrome 里的视频号助手。默认流程只做「上传素材 + 填页面字段 + 复核」，最终「发表」由 Owner 点；Owner 明确授权 bot 代发时（如 2026-12-15「微信视频号，给我定时晚上9点发」）可按下文「定时发表」节完成定时并点发表。不改账号设置，不读 Cookie/Token。2026-12-14 首条视频号（v1 模糊底 → v2 深色排版底）实测；2026-12-16 深色排版框长片（`--safe-margin 96 --text-max-width 840`）实测。

## 页面与 DOM

- 发表页路径 `platform/post/create`；管理列表路径 `platform/post/list`。
- 页面内容在 `wujie-app` 的 shadowRoot 里：`document.querySelector('wujie-app').shadowRoot.querySelector('#app').innerText` 才能读到文字；外层 DOM 几乎只有 `<wujie-app>`。
- Chrome DevTools MCP 的 `evaluate_script` 的 `function` 参数必须是函数声明（如 `() => { ... }`），传 IIFE 字符串会报 `fn is not a function`。
- `take_snapshot` 的 `filePath` 只能落在 MCP 工作区根（临时目录 T 或聊天 scratch），写到 `/tmp` 会被拒（Access denied）。

## 上传成片

1. 上传触发元素是隐藏 input 的包装：
   - 成片：给 `.ant-upload-btn` 加 `aria-label="上传视频文件"`（或 role=button）；
   - 封面：给 `.single-cover-uploader-wrap .wrap` 加 `role="button"` 与 `aria-label`。
   加临时属性只为本机快照能取到 uid，不改页面功能。
2. `take_snapshot` 到工作区临时文件，grep 出带该 aria-label 的 uid。
3. `upload_file` 传本地成片路径；等转码完成后复核视频尺寸/时长与 blob 预览地址。
4. 换版本时先删旧上传再传新文件（不要叠传）：
   - 点预览旁 `.tag-inner`（文字「删除」）→ 弹出确认框里的小号主按钮 `weui-desktop-btn weui-desktop-btn_primary weui-desktop-btn_mini`「删除」；
   - 删除后上传区 `.ant-upload-btn` 重新出现，再上传新成片。

### 删后必须重查的两个副作用

| 副作用 | 实测现象 | 处理 |
|---|---|---|
| 定时单选被重置 | 删除上传后「定时发表」radio 跳回选中，时间默认 19:00 | 点回 `radio[value="0"]`（0=不定时，1=定时），复核时间输入框隐藏 |
| 自定义封面被清空 | 封面回到默认（自然尺寸 1080×1920 的抽帧） | 重新上传 3:4 封面：`.edit-btn` 编辑 → 对话框「上传封面」→ 确认；预览 natural 810×1080，提示「个人主页和分享卡片（3:4）」 |

短标题、描述/话题（`.input-editor`）、位置、AI 声明等字段要逐项复核是否保留；不要假设「只删了视频其它都没动」。

### 删除已定时的旧版本（2026-12-16 v3 换版实测）

- 定时未生效的旧版直接在管理列表删：卡片 `.post-feed-item` 的 `__vue__` 调 `item.__vue__.openDeleteDialog(item.__vue__.$props.post)` → 外层 `.weui-desktop-dialog__wrp` 点「确定」→ 列表条数 −1（3→2）；删后不存在「删除中」残留，可立刻上传新版并重新定时。
- 删除前先读旧卡片的 `objectId/createTime/effectiveTime` 留档；删后把旧包 `publish-plan.json` 标 `deleted-replaced-by-v3`、`valid:false`，加 `replaced_by` 指向新 objectId 与新包，旧回执原样留档。
- 新版重新走完整流程（上传→短标题/描述/话题→封面→位置→AI 标注→合集/定时）并逐项回读，不要沿用旧 objectId 或旧 reqid。

### 2026-12-16 深色排版框成片（v3）字段要点

- 成片：`sph-vertical.py --safe-margin 96 --text-max-width 840`，前景 888×500@(96,710)，文字宽 840；背景图 `export/2026-12-16-vertical-bg.png` 与视频一起归档。
- 短标题（示例 11 字）；描述 188 字 + `#人工智能 #AI #大模型`（总 202 字，首话题前无空格）；不显示位置；AI 标注「含AI生成内容」（`post_create` 的 `tagInfo.tagType=1`、`originalFlag=0`）；3:4 封面；合集可自动带入已有合集名（`.display-text` → `.option-item` 含该合集名可选）。
- 定时回访 automation 的 prompt 要写清新 objectId 与 effectiveTime；旧 objectId 已删，不得用来回填 `published`。

## 发布前复核（全部通过才交给 Owner 点发表）

用 `evaluate_script` 一次性读出并核对：

- 短标题 input 文本；
- `.input-editor` 描述 + `#话题` 文本；
- 定时 radio：`value="0"`（不定时）选中，时间输入隐藏；
- AI 声明：`.mark-tag-option.is-selected` 含「含AI生成内容」；
- 位置：`hasLocation`「不显示位置」；
- 封面：预览 `naturalWidth × naturalHeight`（3:4 为 810×1080）；
- 视频：1080×1920、时长与本地一致；
- 页面错误收集数组为空（无误报/缺项）。

## 本地上传 vs 服务端预览：md5 对一遍

发布页预览 `<video>` 的 src 是服务端预览流（finder 视频域）。用 curl 把预览流下载到临时文件，比对**字节数 + md5** 与本地成片一致，再交给 Owner 点发表：

- 本例：32,029,543 字节，md5 `5e21c61bf19e337db100eeb5d3f8569b`（本地 v2 与服务端预览一致）。
- 作用：排除「页面看着是新版，实际传的还是旧版/转码中版本」。

## Owner 点「发表」之后：看列表，不假设立即公开

- 打开 `platform/post/list`，卡片 `.post-feed-item`：
  - 若 `.unposted-info .effective-time` 显示「将于 YYYY-MM-DD HH:MM发表」→ 已提交但为**定时发表**，不是立即上线；此时没有公开链接、没有作品 ID，不能写回执里的 url/work_id。
  - 本例：Owner 答复「已发表」后，列表显示「将于2026年12月14日 20:00发表」，操作有「修改并重新发表 / 删除」，缩略图 540×720。
- 「将于…发表」要记录 scheduled_at，并在生效时间后回访列表/公开页，拿到链接和作品 ID 再补回执；不猜测、不编造。
- 列表若显示已发表但公开页 00:00，是平台转码中，稍后再核。
- 不替 Owner 点「修改并重新发表」「删除」；需要改内容先问 Owner。

## 定时发表（bot 代点，Owner 明确授权时）

> 2026-12-15 第二条（GPT 跨行业视频）实测：Owner 指令「微信视频号，给我定时晚上9点发」= 授权 bot 在已登录的视频号助手完成上传、填字段、定时与点「发表」。无此授权仍按上节只交给 Owner 点。

- 页面字段：
  - 短标题 `input[placeholder*="短标题"]`：6–16 字；**禁止 `-`、`.` 等特殊字符**（报错「标题包含特殊字符，符号仅支持书名号、引号、冒号、加号、问号、百分号、摄氏度，逗号可用空格代替」），报错时「发表」按钮带 `weui-desktop-btn_disabled`；改完用原生 value setter + `input`/`change` 事件，确认报错消失。
  - 描述 `.input-editor`：先 MCP fill 纯文本，再把光标移到末尾，点 `#话题` 后逐条输入话题名 + 空格，平台自动包成 `<span class="hl topic">`；最后删掉尾部空格。2–3 个话题。
  - 位置 `.position-display-wrap` → `.location-filter-wrap` 的 `.location-item`「不显示位置」；默认会带出城市，必须显式选。
  - AI 标注 `.mark-tag-option` 选「含AI生成内容」，选中带 `.is-selected`。
- 定时时间选择器 `input[placeholder="请选择发表时间"]` 是 readonly，打开 `dl.weui-desktop-picker__date` 选小时/分钟后，**只改 picker 的 `pick` 不会回写父组件**：
  - 要拿到时间选择器内部组件 `mp-time-picker`（`dl.__vue__` / 子组件遍历），先 `tp.selectTime(h, 'Hour')`、`tp.selectTime(m, 'Minute')`，**必须再显式调 `tp.hidePicker()`**（漏掉它 `wrapTime` 会停在默认 21:00）；`picker-hide` → 父组件 `handleTimeSelect` → `$emit('input', pick)` → `.post-time-wrap.time` 更新；
  - 提交前读 `.post-time-wrap.__vue__.$data.time`、picker `selected/pick`、输入框显示值三者一致，再用 `date -r <ts/1000>` 核对是目标时间（例：`effectiveTime=1797339600` ↔ 2026-12-15 21:00 +08）。
- 点「发表」后必须看列表，不看页面提示：
  - 列表 `.post-feed-item` 的 `__vue__.$props.post`：`objectId`、`createTime`、`effectiveTime`、`status`、`desc.shortTitle`、`desc.description`、`desc.media[]`（md5sum/fileSize/width/height/videoPlayLen）；
  - **列表接口分页陷阱**：`post_list` 请求默认 `pageSize` 很小只返回第一页，新发的 v3 可能不在第一页（v3 实测 reqid 1148、v2 为 608）；核对新作品要 `pageSize: 1000` 或翻页，别拿第一页 reqid/条目误判没发上；
  - 卡片 `.effective-time` 文字「将于2026年12月15日 21:00发表」= 定时成功；定时期间 `shortLink` 为空，没有公开链接/作品 ID，不能写 published。
- 时间设错/字段错要改：卡片操作「修改并重新发表」（`.opr-item-wrap .action-content`）→ 跳回 `post/create` 并预填（同 objectId）；**修改页不会回填 AI 标注**（所有 `.mark-tag-option` 无 `.is-selected`），时间也会回到 19:00 默认，必须重新勾选「含AI生成内容」、重设定时并复核后再次发表。
- 封面：`.cover-preview-wrap .edit-btn` → `.edit-cover-dialog` → 给 `.single-cover-uploader-wrap .wrap` 加 `aria-label` → MCP `upload_file`（文件须在 `$TMPDIR` 下，先拷临时副本）→ 点「确认」；重载修改页后封面预览变为服务端缩略图 540×720，提示仍为「个人主页和分享卡片（3:4）」即保留成功。
- AI 标注是否真的提交：请求 `finder_update_post_info` / `post_create` 的 `postReq.tagInfo.tagType` 对应 `finder_get_object_tag_list`：**1 = 含AI生成内容，0 = 无需标注**（3=虚构剧情，8=个人观点，2=营销广告）；`tagKey` 每次不同不必比对。`originalFlag=0` 为未声明原创。
- 列表 post 对象里没有 tagInfo 字段，核对 AI 标注以「最后一次 post_create / finder_update_post_info 请求体 tagInfo.tagType=1」+ 发布后公开页的作者提示为准；若中途改过再看一次最后请求，不能只看第一次。
- 定时到点后回访：设一次性 automation（`--once --by <生效+5分钟> --item <n>`），列表文字变「2026年12月15日 21:00」、操作区出现置顶/分享/评论管理、`shortLink` 非空 → 打开 `weixin.qq.com/sph/<shortLink>` 核对公开页，再回填 publish-plan.json 的 receipt（published / url / work_id / published_at）并关 item。未生效不要写 published。

## 检查单

- [ ] 上传的是当前版本；服务端预览 md5 与本地一致。
- [ ] 删旧传新后，定时已切回「不定时」。
- [ ] 自定义封面已重传，预览为 3:4（810×1080）。
- [ ] 短标题、描述/话题、位置、AI 声明逐项复核。
- [ ] 未获 Owner 明确授权时全程未点「发表」；由 Owner 点。获授权代点时按「定时发表」节确认定时时间戳与最后请求 tagInfo.tagType=1。
- [ ] 点完立即看列表：区分「审核中 / 已发表 / 将于…发表」；定时则记录时间并安排回访。
- [ ] 未编造链接或作品 ID；链接从公开页/内容管理读取。
