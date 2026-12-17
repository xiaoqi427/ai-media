const DEFAULT_PORT = Number(process.env.CDP_PORT || 9222);

export { DEFAULT_PORT };

export function parseArgs(argv = process.argv.slice(2)) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (!token.startsWith('--')) {
      out._.push(token);
      continue;
    }
    const key = token.slice(2);
    const next = argv[i + 1];
    if (next !== undefined && !next.startsWith('--')) {
      out[key] = next;
      i += 1;
    } else {
      out[key] = true;
    }
  }
  return out;
}

export async function listPages(port = DEFAULT_PORT) {
  const response = await fetch(`http://127.0.0.1:${port}/json/list`);
  if (!response.ok) {
    throw new Error(`CDP list failed: ${response.status} ${response.statusText}`);
  }
  const targets = await response.json();
  return targets.filter((target) => target.type === 'page');
}

export async function connectToTarget(target) {
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  let id = 0;
  const pending = new Map();

  ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (!message.id || !pending.has(message.id)) return;
    const entry = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) {
      entry.reject(new Error(JSON.stringify(message.error)));
    } else {
      entry.resolve(message.result);
    }
  };

  await new Promise((resolve, reject) => {
    ws.onopen = resolve;
    ws.onerror = () => reject(new Error(`WebSocket failed: ${target.url}`));
  });

  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const messageId = (id += 1);
      pending.set(messageId, { resolve, reject });
      ws.send(JSON.stringify({ id: messageId, method, params }));
    });

  const evalExpr = async (expression, { awaitPromise = true } = {}) => {
    const result = await send('Runtime.evaluate', {
      expression,
      returnByValue: true,
      awaitPromise,
    });
    if (result.exceptionDetails) {
      const detail = result.exceptionDetails.exception?.description
        || result.exceptionDetails.text
        || 'Runtime.evaluate failed';
      throw new Error(detail);
    }
    return result.result?.value;
  };

  return {
    target,
    ws,
    send,
    evalExpr,
    close: () => ws.close(),
  };
}

export async function connect(match, { port = DEFAULT_PORT, index = 0 } = {}) {
  const pages = await listPages(port);
  const matches = pages.filter((page) => page.url.includes(match));
  if (!matches.length) {
    const openPages = pages.map((page) => `- ${page.title} | ${page.url}`).join('\n');
    throw new Error(`No page matching ${JSON.stringify(match)}. Open pages:\n${openPages}`);
  }
  const target = matches[index];
  if (!target) {
    throw new Error(
      `Only ${matches.length} page(s) matched ${JSON.stringify(match)}; index ${index} is out of range.`,
    );
  }
  return connectToTarget(target);
}

export async function clickAt(send, x, y) {
  await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y, button: 'none' });
  await send('Input.dispatchMouseEvent', {
    type: 'mousePressed',
    x,
    y,
    button: 'left',
    clickCount: 1,
  });
  await send('Input.dispatchMouseEvent', {
    type: 'mouseReleased',
    x,
    y,
    button: 'left',
    clickCount: 1,
  });
}

export async function clickSelector(send, evalExpr, selector) {
  const position = await evalExpr(`(() => {
    const element = document.querySelector(${JSON.stringify(selector)});
    if (!element) return { error: 'not found' };
    element.scrollIntoView({ block: 'center' });
    const rect = element.getBoundingClientRect();
    if (!rect.width || !rect.height) return { error: 'zero size' };
    return {
      x: rect.left + rect.width / 2,
      y: rect.top + rect.height / 2,
      rect: { x: rect.x, y: rect.y, w: rect.width, h: rect.height }
    };
  })()`);
  if (!position || position.error) {
    throw new Error(`clickSelector ${selector}: ${position?.error || 'no position'}`);
  }
  await clickAt(send, position.x, position.y);
  return position;
}

export async function waitFor(check, { timeout = 15000, interval = 300 } = {}) {
  const startedAt = Date.now();
  while (Date.now() - startedAt < timeout) {
    if (await check()) return true;
    await new Promise((resolve) => setTimeout(resolve, interval));
  }
  return false;
}

export function usage(lines) {
  console.error(lines.join('\n'));
  process.exitCode = 2;
}
