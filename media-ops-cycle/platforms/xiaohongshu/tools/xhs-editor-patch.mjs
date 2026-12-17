#!/usr/bin/env node
import { connectOverCDP, findPage, usage } from './pw-cdp.mjs';

const HELP = `Usage:
  node tools/xhs-editor-patch.mjs --match <url-substring> \\
    --replace 'old=>new' [--replace ...] \\
    --insert-before 'anchor=>text' [--insert-before ...] \\
    [--confirm]

Edits the ProseMirror body of an open Xiaohongshu note editor in place.
--replace swaps the first exact text match with new text.
--insert-before inserts a new paragraph before the first paragraph containing anchor.
Default is dry-run: it prints the planned changes and the resulting body text.
--confirm applies the changes in the page only; this script never clicks 发布/更新.
Saving the note still needs the Owner's explicit authorization.`;

function parseArgs(argv) {
  const args = { replaces: [], inserts: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === '--confirm') {
      args.confirm = true;
    } else if (token === '--match' || token === '--index' || token === '--port') {
      args[token.slice(2)] = argv[i + 1];
      i += 1;
    } else if (token === '--replace') {
      args.replaces.push(argv[i + 1]);
      i += 1;
    } else if (token === '--insert-before') {
      args.inserts.push(argv[i + 1]);
      i += 1;
    } else {
      throw new Error(`Unknown argument ${JSON.stringify(token)}`);
    }
  }
  return args;
}

function splitSpec(spec) {
  const index = String(spec).indexOf('=>');
  if (index < 1) throw new Error(`Spec must look like old=>new: ${JSON.stringify(spec)}`);
  const from = String(spec).slice(0, index);
  const to = String(spec).slice(index + 2);
  if (!from || !to) throw new Error(`Both sides are required: ${JSON.stringify(spec)}`);
  return { from, to };
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.match) {
    usage([HELP]);
    return;
  }
  const replacements = args.replaces.map(splitSpec);
  const insertions = args.inserts.map(splitSpec);
  if (!replacements.length && !insertions.length) {
    usage(['At least one --replace or --insert-before is required.', '', HELP]);
    return;
  }

  const { context } = await connectOverCDP({ port: Number(args.port || 9222) });
  const page = findPage(context, String(args.match), Number(args.index || 0));

  const result = await page.evaluate(
    ({ replacements: replaceList, insertions: insertList, confirm }) => {
      const element = document.querySelector('div.tiptap.ProseMirror');
      const view = element?.editor?.editorView;
      if (!view?.state) return { error: 'ProseMirror editorView not found' };

      const state = view.state;
      const ops = [];
      const missing = [];

      for (const item of replaceList) {
        let found = false;
        state.doc.descendants((node, pos) => {
          if (found) return false;
          if (!node.isText || !node.text.includes(item.from)) return undefined;
          const index = node.text.indexOf(item.from);
          ops.push({
            kind: 'replace',
            from: pos + index,
            to: pos + index + item.from.length,
            text: item.to,
            old: item.from,
          });
          found = true;
          return false;
        });
        if (!found) missing.push(item.from);
      }

      for (const item of insertList) {
        let found = false;
        state.doc.forEach((node, offset) => {
          if (found) return;
          if (node.type.name === 'paragraph' && node.textContent.includes(item.from)) {
            ops.push({ kind: 'insert', at: offset, text: item.to, anchor: item.from });
            found = true;
          }
        });
        if (!found) missing.push(item.from);
      }

      if (missing.length) return { error: 'Some anchors were not found', missing };

      ops.sort((a, b) => {
        const aPos = a.from !== undefined ? a.from : a.at;
        const bPos = b.from !== undefined ? b.from : b.at;
        return bPos - aPos;
      });

      const tr = state.tr;
      for (const op of ops) {
        if (op.kind === 'replace') {
          tr.insertText(op.text, op.from, op.to);
        } else {
          tr.insert(op.at, state.schema.node('paragraph', null, state.schema.text(op.text)));
        }
      }

      const before = state.doc.textBetween(0, state.doc.content.size, '\n');
      const after = tr.doc.textBetween(0, tr.doc.content.size, '\n');
      if (confirm) view.dispatch(tr);
      return {
        applied: confirm,
        ops,
        before: before.slice(0, 1600),
        after: after.slice(0, 1600),
      };
    },
    { replacements, insertions, confirm: args.confirm === true },
  );

  if (result.error) throw new Error(JSON.stringify(result));
  console.log(JSON.stringify(result, null, 2));
  if (!result.applied) {
    console.log('dry-run: add --confirm to apply in the page. This script never clicks 发布/更新.');
    return;
  }
  await page.waitForTimeout(600);
  const domText = await page.evaluate(
    () => (document.querySelector('div.tiptap.ProseMirror')?.innerText || '').slice(0, 1600),
  );
  console.log(JSON.stringify({ domText }, null, 2));
  console.log('Applied in the page. This script never clicks 发布/更新; saving still needs the Owner.');
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error.message);
    process.exit(1);
  });
