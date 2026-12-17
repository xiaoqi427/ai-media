# 发布自动化（publish-assist）

本参考把「Owner 登录一次 → 浏览器自动上传与填表 → 停在发布按钮」的实操沉淀为可复用流程。它只服务 `publish-gate`：**默认不点发布**；Owner 本人点击，或明确授权后才代点并回填回执。

## 0. 前置条件

- 内容包已就绪：`<item>/publish-kit/` 含按顺序命名的 PNG、`title.txt`、`body.txt`、`tags.txt`。
- 浏览器：Chrome DevTools MCP + **专用持久 profile**；Owner 已在该 profile 里完成一次登录（短信或扫码由 Owner 操作）。若 MCP 报 “browser is already running for ...chrome-profile”，改用 `tools/` 下的 raw CDP 脚本（默认 9222 端口），说明见 `tools/README.md`。
- 配置：工作区 `content-studio/.xhs-ops-cycle/profile.json`，字段见 `templates/publish-profile.example.json`。配置只放入口与路径，**不放账号、口令、Cookie、Token**。
- 证据目录：`<workspace>/results/<task>/evidence/`（持久目录，禁止只放临时目录）。

## 1. 红线

- 不读取、导出、写入登录凭据；不代填手机号/验证码；不自动登录。
- 默认不点「发布」。只有 Owner 明确授权（例如回复「授权自动发布」）才允许代点。
- AI 生成或合成的文字、图片必须声明「笔记含AI合成内容」；未声明不得进入发布门。
- 不点赞、不评论、不私信、不关注；不调用平台数据接口。

## 2. 流程

### 2.1 打开发布页并核对账号

1. 从 profile 读取 `publish_url`，在已登录的专用浏览器中打开图文发布页。
2. 只读页面显示名，与 `expected_account` 核对；不一致立即停，交 Owner。
3. 页面出现「图片编辑 n/18」即进入编辑器；关闭新手引导弹窗（若有）。

### 2.2 上传图片（不要用上传工具直接传本地路径）

MCP 的上传工具受 workspace roots 限制，工作区外路径会被拒绝。改为把图片转成 base64，在页面里构造 `File` 注入隐藏 input：

```js
// 单张图片一次 evaluate；b64 由本地文件分块读取后拼接
async () => {
  const input = document.querySelectorAll('input[type=file]')[0]; // 0 号支持多图
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let j = 0; j < bin.length; j++) bytes[j] = bin.charCodeAt(j);
  const dt = new DataTransfer();
  dt.items.add(new File([bytes], name, {type: 'image/png'}));
  input.files = dt.files;          // 每次只放当前这一张，避免重复
  input.dispatchEvent(new Event('change', {bubbles: true}));
  return {files: input.files.length};
}
```

读取 base64 时分块（每块 16000 字符）拼接，避免单次输出截断；`evaluate_script` 参数也有字节上限，实测单张 24 万字符可以，四张一起传会超。每传一张轮询 `图片编辑 n/18` 直到数量增加。

全部上传后做一次**顺序与重复校验**：把每张缩略图画到 16×16 canvas，取像素哈希；哈希重复说明重复上传，点击对应 `.img-container` 里的 `.close-btn` 删除，再补传缺失图。封面必须是第 1 张（哈希与封面文件一致）。

### 2.3 填标题

```js
const input = document.querySelector('input[placeholder*="标题"]');
const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
setter.call(input, title);
input.dispatchEvent(new Event('input', {bubbles: true}));
input.dispatchEvent(new Event('change', {bubbles: true}));
```

标题 ≤20 字；先按 `title.txt` 原样填，不临时改写。

### 2.4 填正文

正文是 TipTap/ProseMirror 的 `contenteditable`，直接改 `innerText` 不会进入编辑器状态。先全选删除，再派发粘贴事件：

```js
const editor = document.querySelector('.tiptap.ProseMirror');
editor.focus();
const sel = window.getSelection();
const range = document.createRange();
range.selectNodeContents(editor);
sel.removeAllRanges(); sel.addRange(range);
document.execCommand('delete');
const dt = new DataTransfer();
dt.setData('text/plain', body);
editor.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
```

粘贴后校验 `editor.innerText` 的首尾与长度，防止重复追加或残留空行。

### 2.5 插入话题

必须用**真实键盘事件**输入 `#话题`（`execCommand` 不会触发建议列表）：

1. 把光标放到正文末尾。
2. `type_text` 输入 `#话题名`。
3. 等待建议浮层出现，按 `Enter` 选中第一条。
4. 校验最后一个 `a.tiptap-topic` 的 `data-topic.name` 与目标完全一致；不一致立即停下修正。
5. 重复到 `tags.txt` 全部插入，总数 ≤10。话题在编辑器里有隐藏的 `[话题]#` 文本，字数按可见文本计算。

### 2.6 AI 生成声明

发布页右侧「内容设置」→「添加内容类型声明」→ 选择「笔记含AI合成内容」。

该下拉常被页面遮罩挡住，直接点击控件无效（`elementFromPoint` 会命中 `setting-card`）。下拉选项实际已在 DOM 中，可对目标选项行直接派发点击：

```js
const row = [...document.querySelectorAll('.d-grid.d-option')]
  .find(el => el.innerText.includes('笔记含AI合成内容'));
for (const type of ['mousedown', 'mouseup', 'click']) {
  row.dispatchEvent(new MouseEvent(type, {bubbles: true, cancelable: true, view: window}));
}
```

选完后校验「内容类型声明」控件文本与预览区都显示该声明。

### 2.7 平台自动关联活动

平台可能自动关联活动并追加一个话题（实测会在 7 个标签之外多出 1 个）。这是平台行为，不是发布包内容：

- 必须向 Owner 报告多出的话题与活动名；
- 由 Owner 决定保留，还是取消关联并删除该话题；
- 不得静默把多出的话题算进已验收内容。

### 2.8 发布前预检（必须 PASS）

在页面里导出 `editor-state.json`（字段见 `scripts/publish_preflight.py` 顶部说明），至少包含：

- `title`、`body_visible_chars`、`body_has_url`
- `images`（顺序、`hash16`、`cover` 标记）
- `topics`（实际插入的话题名）
- `declaration.type`（应为「笔记含AI合成内容」）
- `ai_generated`（默认 true）
- `publish_clicked`（预检时必须为 false）

然后运行：

```bash
python3 skills/01-value-loops/media/xhs-ops-cycle/scripts/publish_preflight.py \
  --state <evidence>/editor-state.json \
  --kit <item>/publish-kit
```

预检会核对标题与 `title.txt` 一致、标题/正文/话题数量上限、图片尺寸 1080×1440、封面在首位、哈希不重复、标签覆盖、AI 声明与发布按钮未点击。全部通过才允许进入发布门。

### 2.9 发布门

- 默认：停在发布按钮，通知 Owner 自行点击。
- Owner 明确授权后：重新取一次页面快照拿发布按钮 uid，点击发布；等待发布结果页，记录内容编号与发布时间，截图存证据目录。
- 回填 `publish.json`：`status=published`、`published_at`、`note_id`、`screenshot`、`confirmed_by`；同步 `item.json` 为 `published` 且 publish 门为 `pass`。
- 跑一次工作项的 done-means 脚本，通过后才算完成。

### 2.10 发布后修订（可选）

已发布笔记的编辑页地址为 `/publish/update?id=<noteId>&noteType=normal`，与首发共用同一套编辑器。修订仍属发布动作：改完停在更新按钮，只有 Owner 对**这一篇笔记**明确授权后才点。

**改正文**：正文是 ProseMirror。直接改 DOM 会被编辑器回滚，要用 `element.editor.editorView` 派发事务：

```js
const view = document.querySelector('div.tiptap.ProseMirror').editor.editorView;
const tr = view.state.tr;
tr.insertText('新句子', from, to);
view.dispatch(tr);
```

可复用脚本：`node tools/xhs-editor-patch.mjs --match 'creator.xiaohongshu.com/publish/update' --replace '旧=>新' --insert-before '锚点=>新段落'`，默认 dry-run，加 `--confirm` 才写入；脚本不点发布/更新。

**换首图**：小红书没有「替换图片」，只能：

1. 悬停第 1 张，点 `.close-btn` 删除；
2. 用 `input[type=file][multiple]` 上传新图（新图默认追加到末尾）；
3. 用鼠标把新图对应的 `.pr[data-draggable="true"]` 拖到第 1 位；
4. 校验仍是 4 张、首图是新封面、图片序号 1–4。

**提交前核对**：标题、正文两处、AI 声明「笔记含AI合成内容」、活动关联。点 `xhs-publish-btn` 后跳到 `/publish/editSuccess`，页面提示「更新成功」；笔记管理页显示「审核中」。截图存 `note-manager-after-update.png`，并在 `publish.json` 的 `updates` 与 `item.json` 的 publish 门里回填修订时间与证据。

## 3. 常见坑

| 现象 | 原因 | 处理 |
|---|---|---|
| 上传工具报 workspace roots 拒绝 | MCP 只允许工作区内路径 | 改 base64 + `File` 注入隐藏 input |
| evaluate 参数超限 | 多张图一次性传入 | 单张一次，base64 分块拼接 |
| 图片重复 | 重复注入 input | 每次只设当前文件；16×16 哈希查重并删除 |
| 话题没变成话题卡片 | 用了 `execCommand` | 改用 `type_text` 触发建议后 Enter |
| 声明下拉点不开 | 页面遮罩拦截 | 直接点击隐藏的 `.d-grid.d-option` 行 |
| 多出一个话题 | 平台自动关联活动 | 报告 Owner，按 Owner 决定保留或取消 |
| 正文被追加 | 粘贴前未清空 | 先全选删除，再粘贴并校验首尾 |
| 发布按钮 uid 失效 | 页面重渲染 | 点击前重新取快照 |
| 直接改正文 DOM 被回滚 | 没进 ProseMirror 状态 | 用 `element.editor.editorView` 派发事务 |
| Playwright MCP 报 profile 被占用 | 独立 profile 正被别的进程使用 | 改用 `pw-cdp.mjs` 连接已登录的 9222 |
| 更新后笔记变「审核中」 | 平台重新审核 | 正常，等待；不要重复提交 |

## 4. 完成标准

- `publish_preflight.py` 输出 PASS。
- `publish.json` 回执字段完整（发布时间、内容编号、截图相对路径、确认人）。
- `item.json` 状态为 `published`，publish 门为 `pass`。
- 工作项 done-means 通过；证据文件落在持久目录。
