#!/usr/bin/env node
import fs from 'node:fs/promises';
import { connect, parseArgs, usage } from './cdp-client.mjs';

const HELP = `Usage:
  node tools/cdp-find-eval.mjs '<url-substring>' '<js-expression>'
  node tools/cdp-find-eval.mjs '<url-substring>' --file script.js [--index 0]

Examples:
  node tools/cdp-find-eval.mjs creator.xiaohongshu.com/new/note-manager 'document.title'
  node tools/cdp-find-eval.mjs creator.xiaohongshu.com/publish/update --file /tmp/dump.js

This command only evaluates JavaScript; it does not click or submit.`;

async function main() {
  const args = parseArgs();
  const match = args._[0];
  const inlineExpression = args._[1];

  if (!match || (!inlineExpression && !args.file)) {
    usage([HELP]);
    return;
  }

  const expression = args.file
    ? await fs.readFile(String(args.file), 'utf8')
    : inlineExpression;
  const session = await connect(match, { index: Number(args.index || 0) });
  try {
    const value = await session.evalExpr(expression);
    console.log(JSON.stringify(value, null, 2));
  } finally {
    session.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
