#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
const DEFAULT_PORT = Number(process.env.CDP_PORT || 9222);

const HELP = `Usage:
  node tools/pw-cdp.mjs pages [--port 9222]
  node tools/pw-cdp.mjs shot --match <url-substring> --out <file> [--index 0]
  node tools/pw-cdp.mjs eval --match <url-substring> --expr '<expression>' [--index 0]
  node tools/pw-cdp.mjs eval --match <url-substring> --file <script.js>

Playwright over CDP. It connects to an already-running Chrome (default 9222)
and reuses the Owner's logged-in tabs. Read-only: it never clicks, types or
navigates. Set PLAYWRIGHT_MODULE to a Playwright package path when auto-detect
fails. The script does not close the browser when it exits.`;

function parseArgs(argv = process.argv.slice(3)) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (!token.startsWith('--')) {
      args._.push(token);
      continue;
    }
    const key = token.slice(2);
    const next = argv[i + 1];
    if (next && !next.startsWith('--')) {
      args[key] = next;
      i += 1;
    } else {
      args[key] = true;
    }
  }
  return args;
}

async function loadPlaywright() {
  const candidates = [];
  if (process.env.PLAYWRIGHT_MODULE) candidates.push(process.env.PLAYWRIGHT_MODULE);
  candidates.push('playwright');
  const npxRoot = path.join(os.homedir(), '.npm', '_npx');
  try {
    for (const dir of fs.readdirSync(npxRoot)) {
      const candidate = path.join(npxRoot, dir, 'node_modules', 'playwright');
      if (fs.existsSync(path.join(candidate, 'package.json'))) candidates.push(candidate);
    }
  } catch {
    // No npx cache; the other candidates may still work.
  }
  const errors = [];
  for (const candidate of candidates) {
    try {
      const resolved = require.resolve(candidate);
      try {
        return require(resolved);
      } catch {
        const module = await import(pathToFileURL(resolved).href);
        return module.default || module;
      }
    } catch (error) {
      errors.push(candidate + ': ' + error.message);
    }
  }
  throw new Error(
    'Playwright not found. Set PLAYWRIGHT_MODULE to the playwright package path.\n' +
      errors.join('\n'),
  );
}

export async function connectOverCDP({ port = DEFAULT_PORT } = {}) {
  const { chromium } = await loadPlaywright();
  const browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
  const context = browser.contexts()[0];
  if (!context) throw new Error('No browser context found.');
  return { browser, context };
}

export function findPage(context, match, index = 0) {
  const pages = context.pages().filter((page) => page.url().includes(match));
  if (!pages[index]) {
    throw new Error(
      `Page not found for ${JSON.stringify(match)} at index ${index}. Open pages:\n` +
        context.pages().map((page) => page.url()).join('\n'),
    );
  }
  return pages[index];
}

export function usage(lines = [HELP]) {
  console.log(lines.join('\n'));
}

async function main() {
  const command = process.argv[2];
  const args = parseArgs();
  const port = Number(args.port || DEFAULT_PORT);

  if (!command || command === 'help' || command === '--help') {
    usage();
    return;
  }

  if (command === 'pages') {
    const { context } = await connectOverCDP({ port });
    const pages = context.pages().map((page, index) => ({ index, title: page.title(), url: page.url() }));
    console.log(JSON.stringify(pages, null, 2));
    return;
  }

  if (!args.match) {
    usage([`--match is required for ${command}.`, '', HELP]);
    return;
  }

  const { context } = await connectOverCDP({ port });
  const page = findPage(context, String(args.match), Number(args.index || 0));

  if (command === 'shot') {
    if (!args.out) {
      usage(['--out is required for shot.', '', HELP]);
      return;
    }
    const out = path.resolve(String(args.out));
    fs.mkdirSync(path.dirname(out), { recursive: true });
    await page.screenshot({ path: out });
    console.log(JSON.stringify({ saved: out, url: page.url() }, null, 2));
    return;
  }

  if (command === 'eval') {
    const expression = args.expr
      ? String(args.expr)
      : args.file
        ? fs.readFileSync(String(args.file), 'utf8')
        : '';
    if (!expression) {
      usage(['eval requires --expr or --file.', '', HELP]);
      return;
    }
    const value = await page.evaluate(expression);
    console.log(JSON.stringify(value, null, 2));
    return;
  }

  usage([`Unknown command ${JSON.stringify(command)}.`, '', HELP]);
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname)) {
  main()
    .then(() => process.exit(0))
    .catch((error) => {
      console.error(error.message);
      process.exit(1);
    });
}
