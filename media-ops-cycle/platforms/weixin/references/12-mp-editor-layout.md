# 公众号编辑器排版：ProseMirror 样式注入与发布前检查

> 适用：公众号图文在 mp.weixin.qq.com 编辑器中的排版、封面、AI 声明、预览与发布交接。
> 实测：2026-12-14，个人订阅号（示例账号），Chrome。
> 边界：只操作 Owner 已登录的编辑器；不读取 Cookie/Token，不点最终「发表」。最终发表由 Owner 点击。

## 为什么单独做一层

公众号后台是 Vue + 自定义 ProseMirror 编辑器，工具栏只提供有限样式。默认正文 14px、标题与正文层级弱，长文在手机上像一堵墙。用编辑器自带的「一键排版」会套用平台模板，品牌感弱，而且会覆盖手工样式。稳定做法是：先把内容写成结构化 HTML，再通过编辑器的 `pasteHTML` 注入，让 ProseMirror 自己解析成节点与 marks。

## 编辑器结构

- 正文节点：`para`、`heading`、`list`、`listitem`、`image`、`nodeleaf`、`blockquote`。
- `para` / `heading` 的 `attrs` 里有 `tagName`、`attributes`（保存内联 `style`）、`data-layout-id`、`data-dm-class`。
- 行内 marks：`textstyle`，可带 `fontSize`、`letterSpacing`、`backgroundColor`、`color`、`fontWeight`、`fontStyle`、`textDecoration`。
- 图片在正文里常是 `nodeleaf`；首图不要删。

## 找到正文编辑器

```js
const roots = new Set();
document.querySelectorAll('*').forEach(el => {
  try { if (el.__vue__) roots.add(el.__vue__.$root); } catch (e) {}
});
const views = [];
const seen = new Set();
function walk(c) {
  if (!c || seen.has(c)) return;
  seen.add(c);
  if (c.__editorView && c.__editorView.state) views.push(c.__editorView);
  (c.$children || []).forEach(walk);
}
roots.forEach(walk);
const view = views.find(v => v.state.doc.content.size > 100);
```

页面里可能有多个编辑器（标题、摘要、正文、隐藏的工具栏）。正文编辑器的 `doc.content.size` 最大；用 `> 100` 过滤。

## 替换正文并保留首图

```js
const doc = view.state.doc;
const first = doc.firstChild;
const start = first.nodeSize;          // 保留首图
view.dispatch(view.state.tr.delete(start, doc.content.size));
const Sel = view.state.selection.constructor;
view.dispatch(view.state.tr.setSelection(Sel.atEnd(view.state.doc)));
view.pasteHTML(styledHtml);
```

要点：

- 先删「首图之后」的正文，再从文档末尾 `pasteHTML`；不要整篇删除，否则首图也没了。
- `pasteHTML` 走 ProseMirror 的解析器，内联 `style` 会进 `attributes.style` 或 `textstyle` marks。
- 注入后检查 `doc.content.size`、h2/h3 文案、首图是否还在。
- 如果注入后多出一个空段落，不要用「补一段」的方式修；直接整段替换，避免正文长度漂移。

## 样式基线（2026-12-14 实测）

| 元素 | 样式 |
|---|---|
| 正文 | 16px / 1.85，颜色 #333，字距 0.3px，段距 16px |
| h2 | 20px / 700，#111，左条 4px；红榜 #E23B2E，黑榜 #111；上距 36–40px，下距 18px |
| h3 | 17px / 700，#111，行高 1.5；上距 26px，下距 10px；序号 01–05 用红色 |
| 导语卡片 | 背景 #F7F7F7，圆角 6px，内边距 16px 18px，15px / 1.8，#555 |
| 提示条 | 背景 #F7F7F7，左边框 3px #E23B2E，内边距 12px 14px，14px / 1.75，#555 |
| 黑榜总结 | 背景 #FBF1F0，左边框 3px #E23B2E，内边距 14px 16px，15px / 1.85 |
| 分隔线 | 居中「· · ·」，#D0D0D0，字距 8px，上下 30px |
| AI 声明 | 13px / 1.7，#999，居中，上距 28px |
| 首图 | 居中，下距 24px |

这些数值是移动端阅读基线，不是唯一答案；换品牌色时只换强调色，不动字号/行距层级。

## 生成 HTML 的规则

- 每个块级元素都带内联 `style`；不要依赖 `<style>` 标签或 class，编辑器不会保留。
- 行内强调用 `<span style="...">`；不要用 `<strong>` / `<em>` 期待平台样式。
- 列表用 `<ul>` / `<ol>` + `<li>`，`li` 上带正文样式；避免空 `<li>`。
- 图片用编辑器已上传的地址；不要在外链图片上赌平台代理。
- 标题里的序号（01–05）单独包一层红色 span，不要把整个 h3 染红。
- 文末 AI 声明单独一段，13px 灰字居中；不要混在正文里。

## 封面

1. 点 `#js_cover_area` 的「拖拽或选择封面」。
2. 在图片选择器里选中 2.35:1 首图，点「下一步」。
3. 在裁剪编辑器里调整主体，点编辑器内的「确认」（不是外层「完成」）。
4. 验证：`.js_cover_preview_new` 的背景图存在；刷新后仍在。
5. `#js_cover_area` 可能仍显示「拖拽或选择封面」，不要被它骗；以预览背景图为准。

## AI 声明

1. 文章设置 → 创作来源（`.js_claim_source_desc`）。
2. 选「含AI生成内容」。
3. 点「确认」。
4. 点「预览」触发保存；关闭预览后刷新页面。
5. 复核：文章设置里显示「含AI生成内容」，页面出现「作者声明：含AI生成内容」。

注意：先声明再保存。只在预览后声明、不再保存，刷新会丢。

## 预览与发布交接

1. 点底部「预览」，用微信扫码；手机上看标题、封面、首图、字号、段距、文末声明。
2. 预览弹窗里可能出现「检测到当前文章排版可优化 / 一键排版」。不要点「一键排版」；它会覆盖手工样式。
3. 预览无误后，点底部「发表」打开确认弹窗。
4. 确认弹窗里的「群发通知」「分组通知」「定时发表」由 Owner 决定；工具不替选。
5. 最后一下「发表」由 Owner 点击。工具最多打开确认弹窗，不点最终发表。
6. 发布后回填文章链接、发布时间、群发范围、24h/7d 阅读数据。

## 常见坑

| 现象 | 原因 | 处理 |
|---|---|---|
| 标题/正文全是 14px、层级弱 | 只用了编辑器默认样式 | 按本文基线注入 HTML |
| 注入后首图消失 | 整篇删除后粘贴 | 从首图之后开始删 |
| 样式没保留 | 用了 class 或 `<style>` | 改成内联 `style` |
| 封面看起来没设置 | `#js_cover_area` 仍显示占位 | 看 `.js_cover_preview_new` 背景图 |
| AI 声明刷新后丢失 | 声明后没有再保存 | 声明后点预览保存，再刷新复核 |
| 预览里点了「一键排版」 | 平台模板覆盖 | 重新注入手工样式 |
| 正文长度对不上 | 末尾空段落/重复粘贴 | 整段替换，检查 `doc.content.size` |
| 预览二维码过期 | 停留太久 | 关掉预览重新点「预览」 |

## 验收清单

- [ ] 标题 ≤64 字，摘要 ≤120 字。
- [ ] 正文 16px / 1.85，段距 16px；h2 20px，h3 17px。
- [ ] 首图居中，正文图片不变形。
- [ ] 导语/提示条/总结框样式一致，强调色不超过 2 个。
- [ ] 文末 AI 声明存在，13px 灰字居中。
- [ ] 封面 2.35:1 已应用，刷新后仍在。
- [ ] 创作来源「含AI生成内容」刷新后仍在。
- [ ] 手机预览无错位；没有点「一键排版」。
- [ ] 发表确认弹窗由 Owner 点最后一下。
- [ ] 回执字段准备齐全。

## 相关

- `references/06-official-account.md`：公众号定位、结构、标题、摘要、菜单。
- `references/08-compliance.md`：AI、原创、转载、广告。
- `references/10-automation.md`：工具边界与半自动流程。
- `templates/checklist-article.md`：发布前检查单。
