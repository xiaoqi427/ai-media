#!/usr/bin/env node
import { connect, parseArgs, usage } from './cdp-client.mjs';

const HELP = `Usage:
  node tools/xhs-note-cards.mjs [--match <url-substring>] [--index 0]

Reads note cards from the Xiaohongshu creator note manager and prints:
noteId, title, publish time, five stat numbers, status badges and first lines.

Default --match: creator.xiaohongshu.com/new/note-manager
This command is read-only.`;

const EXPRESSION = `(() => {
  const text = (element) => ((element?.innerText || '').trim());
  return [...document.querySelectorAll('div.note-card')].map((card) => {
    let impression = {};
    try {
      impression = JSON.parse(card.getAttribute('data-impression') || '{}');
    } catch (error) {}
    const noteId = impression?.noteTarget?.value?.noteId
      || impression?.noteTarget?.noteId
      || '';
    const lines = (card.innerText || '')
      .split('\\n')
      .map((line) => line.trim())
      .filter(Boolean);
    return {
      noteId,
      title: text(card.querySelector('.note-card__title')),
      time: text(card.querySelector('.note-card__time')),
      stats: [...card.querySelectorAll('.note-card__stat')].map(text),
      badges: lines.filter((line) => /仅自己可见|互关|审核中|已发布|未通过|审核不通过/.test(line)),
      lines: lines.slice(0, 12),
    };
  });
})()`;

async function main() {
  const args = parseArgs();
  const match = String(args.match || 'creator.xiaohongshu.com/new/note-manager');
  const session = await connect(match, { index: Number(args.index || 0) });
  try {
    const cards = await session.evalExpr(EXPRESSION);
    console.log(JSON.stringify({ url: session.target.url, count: cards.length, cards }, null, 2));
  } finally {
    session.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
