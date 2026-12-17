#!/usr/bin/env node
import { connect, parseArgs, usage } from './cdp-client.mjs';

const HELP = `Usage:
  node tools/xhs-set-visibility.mjs --match <url-substring> --label <option> [--confirm]

Options:
  --label 仅自己可见     Visibility option text to select (required)
  --confirm             Actually click the option. Without it the script is a dry run.
  --index 0             Which page to use when --match hits multiple tabs

This script only changes the editor's UI state. It does NOT save the note.
Saving requires clicking the publish/update button, which is a separate action
and needs the Owner's explicit authorization for that specific note.

Typical read-only check first:
  node tools/xhs-edit-dump.mjs --match creator.xiaohongshu.com/publish/update
Then:
  node tools/xhs-set-visibility.mjs --match creator.xiaohongshu.com/publish/update --label 仅自己可见 --confirm`;

async function main() {
  const args = parseArgs();
  if (!args.match || !args.label) {
    usage([HELP]);
    return;
  }

  const match = String(args.match);
  const label = String(args.label);
  const session = await connect(match, { index: Number(args.index || 0) });

  try {
    const info = await session.evalExpr(`(() => {
      const text = (element) => ((element?.innerText || '').trim());
      const options = [...document.querySelectorAll('.custom-option .name')]
        .map(text)
        .filter(Boolean);
      const target = [...document.querySelectorAll('.custom-option .name')]
        .find((element) => text(element) === ${JSON.stringify(label)});
      if (!target) return { error: 'option not found', options };
      const option = target.closest('.custom-option');
      option.scrollIntoView({ block: 'center' });
      const rect = option.getBoundingClientRect();
      return {
        options,
        x: rect.left + rect.width / 2,
        y: rect.top + rect.height / 2,
        rect: { x: rect.x, y: rect.y, w: rect.width, h: rect.height }
      };
    })()`);

    if (!info || info.error) {
      throw new Error(JSON.stringify(info));
    }

    console.log('options', JSON.stringify(info.options));
    if (args.confirm !== true) {
      console.log('dry-run: add --confirm to select this option');
      return;
    }

    const result = await session.evalExpr(`(async () => {
      const text = (element) => ((element?.innerText || '').trim());
      const target = [...document.querySelectorAll('.custom-option .name')]
        .find((element) => text(element) === ${JSON.stringify(label)});
      if (!target) return { error: 'option not found' };
      target.closest('.custom-option').click();
      await new Promise((resolve) => setTimeout(resolve, 600));
      const descriptions = [...document.querySelectorAll('.d-select-description')]
        .map(text)
        .filter(Boolean);
      return {
        visibility: descriptions.length ? descriptions[descriptions.length - 1] : null,
        bodyTail: (document.body.innerText || '').slice(-500)
      };
    })()`);

    console.log(JSON.stringify(result, null, 2));
    console.log('UI state changed only. The note is not saved until the publish/update button is clicked with explicit authorization.');
  } finally {
    session.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
