# xhs-ops-cycle 工具脚本

这里放小红书运营中可复用的本机浏览器脚本。它们通过 Chrome DevTools Protocol（CDP，默认端口 9222）驱动一个**专用浏览器 profile**，用于只读盘点、页面核对，以及 Owner 明确授权后的少量页面操作。

原生 CDP 脚本只使用 Node 内置的 `fetch` 与 `WebSocket`，不需要安装依赖。`pw-cdp.mjs` 与 `xhs-editor-patch.mjs` 需要本机已有 Playwright：脚本会自动在 `~/.npm/_npx/*/node_modules/playwright` 里查找，也可以用 `PLAYWRIGHT_MODULE` 指定包路径。建议 Node 22 及以上。

## 前置条件

- Chrome 已用专用 profile 启动，并开放远程调试端口 9222。
- Owner 已在该 profile 中**手动完成登录**。脚本不代登录、不碰登录态。
- 操作前先用 `node tools/cdp.mjs pages` 确认目标页面存在，避免多标签页误操作。
- 页面匹配串只写域名和路径，例如 `creator.xiaohongshu.com/new/note-manager`；匹配到多个标签页时用 `--index` 选择。

## 安全边界

- **默认只读。** 所有会点击的脚本都必须显式传入 `--confirm`；不加时只打印目标和坐标，不执行点击。
- **不代登录。** 不填手机号、验证码、密码，不读取或导出 Cookie、Token、Authorization。
- **不保存凭据。** 不在脚本、配置、日志、内容文件里写账号、口令或登录态。
- **不自动互动。** 不自动点赞、评论、私信、关注；这些动作默认由 Owner 执行或明确授权。
- **发布与保存分开。** 修改可见性只是改编辑器 UI；真正保存要再点发布/更新按钮，必须对**这一篇笔记**取得 Owner 的明确授权。
- **删除不可逆。** 优先隐藏；脚本默认拒绝删除按钮，只有同时传入 `--allow-delete` 才可能点击，仍须 Owner 明确 instruction。
- **先 dry-run。** 任何点击前先不加 `--confirm` 跑一次，核对标题、按钮下标和坐标。
- **不绕过平台限制。** 页面报错、需要扫码、需要验证时停下来报告，不用其它接口或手段绕过。

## 脚本清单

| 脚本 | 作用 | 是否只读 |
|---|---|---|
| `cdp-client.mjs` | 共享 CDP 连接、参数解析、坐标点击、等待工具 | 是 |
| `cdp.mjs` | 列页面、看 URL、执行 JS、导航、截图 | 是 |
| `cdp-find-eval.mjs` | 按 URL 匹配页面并执行一段 JS 或 JS 文件 | 是 |
| `cdp-newtab.mjs` | 新开标签页，等待正文渲染并可保存正文 | 是 |
| `cdp-ax-click.mjs` | 按无障碍名称定位按钮并用坐标点击；默认 dry-run | 点击需 `--confirm` |
| `xhs-note-cards.mjs` | 读取笔记管理卡片：ID、标题、时间、数据、可见性 | 是 |
| `xhs-note-action.mjs` | 按标题或卡片下标点击笔记卡动作按钮；动作名优先；默认 dry-run | 点击需 `--confirm` |
| `xhs-edit-dump.mjs` | 读取编辑页：noteId、可见性、选项、发布按钮状态 | 是 |
| `xhs-set-visibility.mjs` | 在编辑页选择可见性选项；默认 dry-run，且不保存 | 点击需 `--confirm` |
| `pw-cdp.mjs` | Playwright over CDP：列页面、截图、执行只读 JS | 是 |
| `xhs-editor-patch.mjs` | 在笔记编辑页对正文做替换/插入；默认 dry-run | 写入需 `--confirm`，不点发布 |

## 常用流程

### 1. 只读盘点账号

```bash
node tools/cdp.mjs pages
node tools/xhs-note-cards.mjs --match creator.xiaohongshu.com/new/note-manager
```

输出里重点看 `noteId`、`title`、`time`、`stats`、`badges`。`badges` 会带出「仅自己可见」「审核中」「已发布」等状态。

要定位某篇笔记的编辑按钮，用动作名而不是固定下标：

```bash
node tools/xhs-note-action.mjs --match creator.xiaohongshu.com/new/note-manager --title 乒乓 --action edit
```

不加 `--confirm` 时只打印按钮映射和坐标；加 `--confirm` 才点击。私密或审核中的笔记可能只有 3 个按钮，固定下标会失效，所以优先用 `edit / delete / data / person / pin`。

### 2. 打开一篇笔记的编辑页

先拿到 noteId，再用导航命令打开编辑页。`--url` 填完整目标地址；这里不写死平台地址，避免脚本绑定某个环境。

```bash
node tools/cdp.mjs nav --match creator.xiaohongshu.com/new/note-manager --url '<编辑页地址>'
```

### 3. 读取编辑页状态

```bash
node tools/xhs-edit-dump.mjs --match creator.xiaohongshu.com/publish/update
```

重点看 `noteId`、`visibility`、`visibilityOptions`、`publishButton`、`publishButtonRect`。

### 4. 改可见性（先 dry-run）

```bash
node tools/xhs-set-visibility.mjs --match creator.xiaohongshu.com/publish/update --label 仅自己可见
node tools/xhs-set-visibility.mjs --match creator.xiaohongshu.com/publish/update --label 仅自己可见 --confirm
```

第二步只改 UI，不保存。保存要另点发布/更新按钮；那一步必须拿到 Owner 对这篇笔记的明确授权。

### 5. 点击没有 shadowRoot 的自定义按钮

小红书发布按钮是 `<xhs-publish-btn>`，没有可读文本，也没有 shadowRoot。用无障碍树定位，再用坐标点击：

```bash
node tools/cdp-ax-click.mjs --match creator.xiaohongshu.com/publish/update --name 发布
node tools/cdp-ax-click.mjs --match creator.xiaohongshu.com/publish/update --name 发布 --confirm
```

第一条只定位，第二条才点击。点击「发布」是发布/更新动作，授权范围要具体到这一篇笔记。

### 6. Playwright over CDP（复用已登录 Chrome）

`pw-cdp.mjs` 用 Playwright 连接同一个 9222 端口，直接复用 Owner 已登录的标签页，不新开 profile、不代登录。

```bash
node tools/pw-cdp.mjs pages
node tools/pw-cdp.mjs shot --match creator.xiaohongshu.com/new/note-manager --out /tmp/note-manager.png
node tools/pw-cdp.mjs eval --match creator.xiaohongshu.com/new/note-manager --expr 'document.title'
```

正文补丁先 dry-run，确认结果后再加 `--confirm` 写入：

```bash
node tools/xhs-editor-patch.mjs --match 'creator.xiaohongshu.com/publish/update' \
  --replace '旧句子=>新句子' \
  --insert-before '如果只能先自动化一个工位=>这张 9 工位图建议收藏，照着搭自己的流水线。'

node tools/xhs-editor-patch.mjs --match 'creator.xiaohongshu.com/publish/update' \
  --replace '旧句子=>新句子' --confirm
```

`xhs-editor-patch.mjs` 只改编辑页里的正文，不点发布/更新；保存仍要 Owner 对**这一篇笔记**明确授权。`pw-cdp.mjs` 只读，不做点击、输入或导航。

## 选择器速查（2026-12-14 实测）

### 笔记管理页

- 卡片：`div.note-card`
- noteId：`data-impression` 里的 `noteTarget.value.noteId`
- 标题：`.note-card__title`
- 时间：`.note-card__time`
- 数据：`.note-card__stat`
- 动作按钮：`.note-card__action-btn`
- 动作识别：`edit`（铅笔 path 前缀 `M16.1917`）、`delete`（`--del`）、`data`（图片图标）、`person`（人像 path 前缀 `M10.0001`）、`pin`（path 前缀 `M3.95825`）
- 公开笔记常见 5 个按钮；私密或审核中可能只有 3 个；不要依赖固定下标。

### 编辑页

- 可见性选项：`.custom-option .name`
- 当前可见性：`.d-select-description` 的最后一个非空值
- 发布按钮：`xhs-publish-btn`，属性含 `submit-text`、`submit-disabled`、`submit-loading`
- 发布按钮没有 shadowRoot、没有子节点、没有可读文本；用无障碍树 + `DOM.getBoxModel` 坐标点击。
- 正文：`div.tiptap.ProseMirror`；ProseMirror 视图在 `element.editor.editorView`，用 `view.dispatch(tr)` 改正文，直接改 DOM 可能被编辑器回滚。
- 图片列表：`.img-upload-area .pr[data-draggable="true"]`；删除单张用 `.close-btn`；追加图片用 `input[type=file][multiple]`；排序用鼠标拖拽 `.pr`。
- 发布后修订：换首图 = 删除第 1 张 → 上传新图（默认追加到末尾）→ 拖到第 1 位。提交前核对标题、4 张图、AI 声明「笔记含AI合成内容」与活动关联。
- 更新结果：点 `xhs-publish-btn` 后跳到 `/publish/editSuccess`，页面提示「更新成功」；笔记管理页显示「审核中」。

### 个人主页

- 用户信息：`.user-info`
- 自己的编辑入口：`.info-right-area`；若为空，说明当前页面没有渲染编辑入口，不要用猜测接口绕过。
- 公开主页可能因平台服务波动显示「未连接到服务器」；重试或换入口，不绕过。

## 常见问题

- **Chrome DevTools MCP 报 `browser is already running for ...chrome-profile`**：改用本目录的 raw CDP 脚本，端口 9222。
- **Playwright MCP 报 `Browser is already in use for ...mcp-chrome-*`**：不要用独立 profile，改用 `pw-cdp.mjs` 连接现有的 9222。
- **Playwright 脚本打印结果后进程不退出**：CDP 连接会挂住事件循环；脚本收尾要 `process.exit(0)`，不要用 `browser.close()` 关掉 Owner 的 Chrome。
- **`pw-cdp.mjs` 报 `Playwright not found`**：设置 `PLAYWRIGHT_MODULE=/path/to/node_modules/playwright`，或确认 `~/.npm/_npx/*/node_modules/playwright` 存在。
- **正文补丁 dry-run 没命中**：先打印 `document.querySelector('div.tiptap.ProseMirror').innerText`，确认句子完全一致（空格、标点、换行）。
- **更新后笔记变「审核中」**：正常，等平台审核；不要为了催审核重复提交。
- **按钮找不到**：先用 `cdp.mjs eval` 打印按钮的 `outerHTML` 和 `getBoundingClientRect()`；自定义元素优先用 `cdp-ax-click.mjs`。
- **多个标签页匹配同一路径**：用更长的匹配串，或加 `--index`。
- **页面提示未连接服务器 / 需要扫码**：停下来报告，不绕过。
- **数据口径不一致**：只把页面当次读数写入证据，不把不同页面、不同时间的数字硬拼成结论。

## 自我进化（每次实操后必做）

每次在真实账号或真实浏览器上完成一次操作后，结束前做一次沉淀：

1. **先判断有没有可复用资产**：CDP 脚本、页面选择器、检查单、模板、踩坑。
2. **代码放 `tools/`**：默认只读；写操作必须显式 `--confirm`；删除必须额外 `--allow-delete`。
3. **流程与平台变化放 `references/`**：选择器、页面路径、报错现象写到对应参考文件。
4. **更新 `scripts/selftest.py`**：把新文件加入必需清单，把关键红线加入断言，保证下次能被检查到。
5. **记忆只留一行**：`MEMORY.md` 记录可跨会话复用的结论；细节留在技能文件。
6. **没有可沉淀的就明说**：不要为了“有产出”硬造脚本或文档。

沉淀优先级：减少下一次操作步骤 > 防止一次事故 > 解释一个平台现象。

## 维护

- 平台 DOM 变化时，先改本目录脚本，再同步更新 `references/publish-automation.md` 与自检。
- 技能目录只放方法与工具，不放运行状态、账号数据、发布回执或截图证据；这些留在内容工作区。
- 每次改完运行技能自检；至少保证脚本能解析、只读命令能跑通、dry-run 不乱点。
