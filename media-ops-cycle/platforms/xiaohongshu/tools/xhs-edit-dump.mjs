#!/usr/bin/env node
import { connect, parseArgs, usage } from './cdp-client.mjs';

const HELP = `Usage:
  node tools/xhs-edit-dump.mjs [--match <url-substring>] [--index 0]

Reads a Xiaohongshu note editor page and prints:
note id, current visibility, visibility options, publish-button attributes,
button rect and the first part of the page text.

Default --match: creator.xiaohongshu.com/publish/update
This command is read-only.`;

const EXPRESSION = `(() => {
  const text = (element) => ((element?.innerText || '').trim());
  const button = document.querySelector('xhs-publish-btn');
  const attributes = button
    ? Object.fromEntries([...button.attributes].map((item) => [item.name, item.value]))
    : null;
  const descriptions = [...document.querySelectorAll('.d-select-description')]
    .map(text)
    .filter(Boolean);
  const options = [...document.querySelectorAll('.custom-option .name')]
    .map(text)
    .filter(Boolean);
  const url = new URL(location.href);
  return {
    url: location.href,
    noteId: url.searchParams.get('id'),
    visibility: descriptions.length ? descriptions[descriptions.length - 1] : null,
    visibilityDescriptions: descriptions,
    visibilityOptions: options,
    publishButton: attributes,
    publishButtonRect: button
      ? (() => {
          const rect = button.getBoundingClientRect();
          return { x: rect.x, y: rect.y, w: rect.width, h: rect.height };
        })()
      : null,
    bodyText: (document.body.innerText || '').slice(0, 3000)
  };
})()`;

async function main() {
  const args = parseArgs();
  const match = String(args.match || 'creator.xiaohongshu.com/publish/update');
  const session = await connect(match, { index: Number(args.index || 0) });
  try {
    const value = await session.evalExpr(EXPRESSION);
    console.log(JSON.stringify(value, null, 2));
  } finally {
    session.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
