#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
const DEFAULT_PORT = Number(process.env.CDP_PORT || 9222);
const CREATOR_ORIGIN = 'https' + '://' + 'creator.douyin.com';
const UPLOAD_URL = CREATOR_ORIGIN + '/creator-micro/content/upload';
const CDP_ORIGIN = 'http' + '://' + '127.0.0.1:' + DEFAULT_PORT;

const HELP = `Usage:
  node tools/douyin-publish.mjs open
  node tools/douyin-publish.mjs upload --file <video> --confirm [--shot out.png]
  node tools/douyin-publish.mjs setfile --selector <css> --file <path> --confirm [--shot out.png]
  node tools/douyin-publish.mjs fill --title-file <path> --desc-file <path> --confirm [--shot out.png]
  node tools/douyin-publish.mjs type --text <text> --confirm
  node tools/douyin-publish.mjs press --key <Enter|Space|Backspace> --confirm
  node tools/douyin-publish.mjs topics --desc-file <path> --topics 'a,b,c' --confirm [--shot out.png]
  node tools/douyin-publish.mjs dump [--shot out.png]

Connects to the Owner's running Chrome (default 9222) and reuses the logged-in
Douyin creator tab. Read-only unless --confirm is given. Never closes Chrome and
never stores credentials. Publishing is not automated by this tool.`;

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
    // No npx cache; other candidates may still work.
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
  throw new Error('Playwright not found. Set PLAYWRIGHT_MODULE to the playwright package path.\n' + errors.join('\n'));
}

async function connect() {
  const { chromium } = await loadPlaywright();
  const browser = await chromium.connectOverCDP(CDP_ORIGIN);
  const context = browser.contexts()[0];
  if (!context) throw new Error('No browser context found.');
  let page = context.pages().find((candidate) => candidate.url().includes('creator.douyin.com'));
  if (!page) {
    page = await context.newPage();
    await page.goto(UPLOAD_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  }
  return { browser, page };
}

async function dump(page, shot) {
  const data = await page.evaluate(() => {
    const visible = (el) => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
    const nodes = (selector) => [...document.querySelectorAll(selector)].map((el, index) => ({
      index,
      tag: el.tagName,
      type: el.getAttribute('type') || '',
      placeholder: el.getAttribute('placeholder') || el.getAttribute('data-placeholder') || '',
      accept: el.getAttribute('accept') || '',
      maxlength: el.getAttribute('maxlength') || '',
      value: (el.value || '').slice(0, 80),
      text: (el.innerText || '').trim().slice(0, 80),
      cls: String(el.className || '').slice(0, 80),
      visible: visible(el),
    }));
    return {
      url: location.href,
      title: document.title,
      inputs: nodes('input'),
      textareas: nodes('textarea'),
      editables: nodes('[contenteditable="true"]'),
      buttons: nodes('button'),
      buttonsTail: [...document.querySelectorAll('button')].slice(-12).map((el) => ({
        text: (el.innerText || '').trim().slice(0, 40),
        cls: String(el.className || '').slice(0, 60),
        disabled: !!el.disabled,
        visible: visible(el),
      })),
      body: document.body.innerText.slice(-1600),
    };
  });
  if (shot) {
    const out = path.resolve(String(shot));
    fs.mkdirSync(path.dirname(out), { recursive: true });
    await page.screenshot({ path: out, fullPage: false });
    data.shot = out;
  }
  return data;
}

async function main() {
  const command = process.argv[2];
  const args = parseArgs();
  if (!command || command === 'help' || command === '--help') {
    console.log(HELP);
    return;
  }

  const { page } = await connect();
  await page.bringToFront();

  if (command === 'open') {
    await page.goto(UPLOAD_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(3000);
    console.log(JSON.stringify(await dump(page, args.shot), null, 2));
    return;
  }

  if (command === 'dump') {
    console.log(JSON.stringify(await dump(page, args.shot), null, 2));
    return;
  }

  if (command === 'topics') {
    const descFile = args['desc-file'] && path.resolve(String(args['desc-file']));
    const topics = args.topics ? String(args.topics).split(',').map((t) => t.trim()).filter(Boolean) : [];
    if (!descFile || !fs.existsSync(descFile) || !topics.length) {
      throw new Error('Need an existing --desc-file and a comma-separated --topics.');
    }
    const desc = fs.readFileSync(descFile, 'utf8').trim();
    if (!args.confirm) {
      console.log(JSON.stringify({ dryRun: true, topics, descLength: desc.length, note: 'Add --confirm to rewrite description and add topics.' }, null, 2));
      return;
    }
    const editor = page.locator('[contenteditable="true"]:visible').first();
    await editor.click();
    await editor.fill(desc);
    await page.keyboard.press('End');
    const added = [];
    for (const topic of topics) {
      const addButton = page.getByText('#添加话题', { exact: true }).first();
      await addButton.click();
      await page.waitForTimeout(300);
      await page.keyboard.insertText(topic);
      await page.waitForTimeout(1200);
      const row = page.locator('.tag-dVUDkJ:visible').first();
      try {
        await row.waitFor({ state: 'visible', timeout: 5000 });
      } catch {
        added.push({ topic, ok: false, reason: 'no suggestion row' });
        await page.keyboard.press('Space');
        continue;
      }
      await row.click();
      await page.waitForTimeout(300);
      await page.keyboard.press('Space');
      await page.waitForTimeout(300);
      added.push({ topic, ok: true });
    }
    console.log(JSON.stringify({ added, page: await dump(page, args.shot) }, null, 2));
    return;
  }

  if (command === 'type') {
    const text = args.text && String(args.text);
    if (!text) throw new Error('Need --text.');
    if (!args.confirm) {
      console.log(JSON.stringify({ dryRun: true, text, note: 'Add --confirm to type.' }, null, 2));
      return;
    }
    await page.keyboard.insertText(text);
    await page.waitForTimeout(1500);
    console.log(JSON.stringify(await dump(page, args.shot), null, 2));
    return;
  }

  if (command === 'press') {
    const key = args.key && String(args.key);
    if (!key) throw new Error('Need --key.');
    if (!args.confirm) {
      console.log(JSON.stringify({ dryRun: true, key, note: 'Add --confirm to press.' }, null, 2));
      return;
    }
    await page.keyboard.press(key);
    await page.waitForTimeout(1500);
    console.log(JSON.stringify(await dump(page, args.shot), null, 2));
    return;
  }

  if (command === 'fill') {
    const titleFile = args['title-file'] && path.resolve(String(args['title-file']));
    const descFile = args['desc-file'] && path.resolve(String(args['desc-file']));
    if (!titleFile || !descFile || !fs.existsSync(titleFile) || !fs.existsSync(descFile)) {
      throw new Error('Need existing --title-file and --desc-file.');
    }
    const title = fs.readFileSync(titleFile, 'utf8').trim();
    const desc = fs.readFileSync(descFile, 'utf8').trim();
    if (!args.confirm) {
      console.log(JSON.stringify({ dryRun: true, title, descLength: desc.length, note: 'Add --confirm to fill.' }, null, 2));
      return;
    }
    const titleInput = page.locator('input[placeholder*="填写作品标题"]').first();
    await titleInput.waitFor({ state: 'visible', timeout: 30000 });
    await titleInput.fill(title);
    const editor = page.locator('[contenteditable="true"]:visible').first();
    await editor.click();
    await editor.fill(desc);
    await page.waitForTimeout(1000);
    await page.keyboard.press('Space');
    await page.waitForTimeout(1500);
    console.log(JSON.stringify(await dump(page, args.shot), null, 2));
    return;
  }

  if (command === 'setfile') {
    const selector = args.selector && String(args.selector);
    const file = args.file && path.resolve(String(args.file));
    if (!selector || !file || !fs.existsSync(file)) throw new Error('Need --selector and an existing --file.');
    const target = page.locator(selector).first();
    const count = await target.count();
    const accept = count ? await target.getAttribute('accept') : null;
    if (!args.confirm) {
      console.log(JSON.stringify({ dryRun: true, selector, file, count, accept, note: 'Add --confirm to set the file.' }, null, 2));
      return;
    }
    if (!count) throw new Error('No element matched ' + selector);
    await target.setInputFiles(file);
    await page.waitForTimeout(3000);
    console.log(JSON.stringify(await dump(page, args.shot), null, 2));
    return;
  }

  if (command === 'upload') {
    const file = args.file && path.resolve(String(args.file));
    if (!file || !fs.existsSync(file)) throw new Error('Missing or unreadable --file.');
    if (!args.confirm) {
      console.log(JSON.stringify({ dryRun: true, file, note: 'Add --confirm to upload.' }, null, 2));
      return;
    }
    await page.goto(UPLOAD_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(2000);
    const input = page.locator('input[type=file]').first();
    await input.waitFor({ state: 'attached', timeout: 30000 });
    await input.setInputFiles(file);
    console.log('upload started: ' + file);
    await page.waitForFunction(
      () => document.body.innerText.includes('作品简介') ||
        !!document.querySelector('input[placeholder*="标题"]'),
      null,
      { timeout: 600000 },
    );
    await page.waitForTimeout(3000);
    console.log(JSON.stringify(await dump(page, args.shot), null, 2));
    return;
  }

  throw new Error('Unknown command: ' + command);
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error.message);
    process.exit(1);
  });
