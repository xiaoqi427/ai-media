#!/usr/bin/env node
import fs from 'node:fs/promises';
import { connectToTarget, DEFAULT_PORT, parseArgs, usage } from './cdp-client.mjs';

const HELP = `Usage:
  node tools/cdp-newtab.mjs <url> [out.txt] [--wait 20000]

Opens a new tab, waits for the body text to render, then prints the tab id,
final URL and character count. If out.txt is given, the body text is saved there.

This command only opens and reads a page; it does not click or submit.`;

async function main() {
  const args = parseArgs();
  const url = args._[0];
  const out = args._[1];
  if (!url) {
    usage([HELP]);
    return;
  }

  const response = await fetch(
    `http://127.0.0.1:${DEFAULT_PORT}/json/new?${encodeURIComponent(url)}`,
    { method: 'PUT' },
  );
  if (!response.ok) {
    throw new Error(`CDP new tab failed: ${response.status} ${response.statusText}`);
  }
  const target = await response.json();
  const session = await connectToTarget(target);

  try {
    const deadline = Date.now() + Number(args.wait || 20000);
    while (Date.now() < deadline) {
      const state = await session.evalExpr(
        'document.readyState + "|" + (document.body ? document.body.innerText.length : 0)',
      );
      const [readyState, length] = String(state).split('|');
      if (readyState === 'complete' && Number(length) > 200) break;
      await new Promise((resolve) => setTimeout(resolve, 500));
    }

    const text = await session.evalExpr('document.body ? document.body.innerText : ""');
    if (out) await fs.writeFile(String(out), text || '', 'utf8');
    console.log(JSON.stringify({
      targetId: target.id,
      url: target.url,
      chars: (text || '').length,
      out: out || null,
    }));
  } finally {
    session.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
