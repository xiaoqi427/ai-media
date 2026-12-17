#!/usr/bin/env node
import fs from 'node:fs/promises';
import { connect, listPages, parseArgs, usage } from './cdp-client.mjs';

const HELP = `Usage:
  node tools/cdp.mjs pages
  node tools/cdp.mjs url   --match <url-substring> [--index 0]
  node tools/cdp.mjs eval  --match <url-substring> (--expr '<js>' | --file script.js)
  node tools/cdp.mjs nav   --match <url-substring> --url <target-url>
  node tools/cdp.mjs shot  --match <url-substring> --file out.png

Notes:
  - Requires Chrome started with remote debugging on port 9222.
  - Only pages whose URL contains --match are candidates; use --index for duplicates.
  - This command never clicks or submits anything.`;

async function main() {
  const args = parseArgs();
  const command = args._[0] || 'pages';

  if (command === 'pages') {
    const pages = await listPages();
    console.log(JSON.stringify(pages.map((page) => ({ title: page.title, url: page.url })), null, 2));
    return;
  }

  if (!args.match) {
    usage([`Missing --match <url-substring>`, '', HELP]);
    return;
  }

  const session = await connect(args.match, { index: Number(args.index || 0) });
  try {
    if (command === 'url') {
      console.log(JSON.stringify({ title: session.target.title, url: session.target.url }, null, 2));
      return;
    }

    if (command === 'eval') {
      const expression = args.file
        ? await fs.readFile(String(args.file), 'utf8')
        : args.expr;
      if (!expression) {
        usage([`Missing --expr or --file`, '', HELP]);
        return;
      }
      const value = await session.evalExpr(String(expression));
      console.log(JSON.stringify(value, null, 2));
      return;
    }

    if (command === 'nav') {
      if (!args.url) {
        usage([`Missing --url`, '', HELP]);
        return;
      }
      const result = await session.send('Page.navigate', { url: String(args.url) });
      console.log(JSON.stringify(result));
      return;
    }

    if (command === 'shot') {
      if (!args.file) {
        usage([`Missing --file`, '', HELP]);
        return;
      }
      const result = await session.send('Page.captureScreenshot', { format: 'png' });
      await fs.writeFile(String(args.file), Buffer.from(result.data, 'base64'));
      console.log(`saved ${args.file}`);
      return;
    }

    usage([`Unknown command: ${command}`, '', HELP]);
  } finally {
    session.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
