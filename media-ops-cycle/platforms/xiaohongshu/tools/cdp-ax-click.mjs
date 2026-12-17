#!/usr/bin/env node
import { clickAt, connect, parseArgs, usage } from './cdp-client.mjs';

const HELP = `Usage:
  node tools/cdp-ax-click.mjs --match <url-substring> --name <accessible-name> [options]

Options:
  --role button       Accessibility role to match (default: button)
  --match-index 0     Which matching node to use (default: 0)
  --index 0           Which page to use when --match hits multiple tabs
  --wait 1500         Milliseconds to wait after clicking
  --confirm           Actually click. Without it the script is a dry run.

This is the fallback for custom elements such as <xhs-publish-btn> that have no
shadowRoot and no readable text. It finds the node in the accessibility tree and
clicks its box-model center with Input.dispatchMouseEvent.

Clicking 发布 is a publish/update action. Use --confirm only after the Owner has
explicitly authorized that specific action.`;

async function main() {
  const args = parseArgs();
  if (!args.match || !args.name) {
    usage([HELP]);
    return;
  }

  const session = await connect(String(args.match), { index: Number(args.index || 0) });
  try {
    await session.send('Accessibility.enable');
    const tree = await session.send('Accessibility.getFullAXTree');
    const role = String(args.role || 'button');
    const needle = String(args.name);
    const matches = (tree.nodes || [])
      .filter((node) => (node.role?.value || '') === role && (node.name?.value || '').includes(needle))
      .map((node) => ({
        nodeId: node.nodeId,
        backendDOMNodeId: node.backendDOMNodeId,
        role: node.role?.value || '',
        name: node.name?.value || '',
      }));

    console.log('matches', JSON.stringify(matches, null, 2));
    if (!matches.length) {
      throw new Error(`No ${role} matched accessible name ${JSON.stringify(needle)}.`);
    }

    const target = matches[Number(args['match-index'] || 0)] || matches[0];
    let box;
    try {
      box = await session.send('DOM.getBoxModel', {
        backendNodeId: target.backendDOMNodeId,
      });
    } catch (error) {
      throw new Error(`DOM.getBoxModel failed: ${error.message}`);
    }

    const quad = box.model.content;
    const x = (quad[0] + quad[2] + quad[4] + quad[6]) / 4;
    const y = (quad[1] + quad[3] + quad[5] + quad[7]) / 4;
    console.log('target', JSON.stringify({ x, y, box: quad }));

    if (args.confirm !== true) {
      console.log('dry-run: add --confirm to click');
      return;
    }

    await clickAt(session.send, x, y);
    await new Promise((resolve) => setTimeout(resolve, Number(args.wait || 1500)));
    const after = await session.evalExpr(
      '({url: location.href, text: (document.body.innerText || "").slice(-1200)})',
    );
    console.log(JSON.stringify(after, null, 2));
  } finally {
    session.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
