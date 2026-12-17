#!/usr/bin/env node
import { clickAt, connect, parseArgs, usage } from './cdp-client.mjs';

const HELP = `Usage:
  node tools/xhs-note-action.mjs --match <url-substring> --action <name> [options]

Actions:
  edit      Pencil icon; opens the note editor
  delete    Trash icon; irreversible, also requires --allow-delete
  data      View-data icon (image icon on published notes)
  person    Person icon; share/promote entry when enabled
  pin       Pin-like icon; observed on published notes
  index     Fall back to a zero-based button index; use --button-index

Options:
  --title <substring>   Pick the first note card whose title contains this text
  --card 0              Otherwise pick the card by zero-based index
  --button-index 3      Required only when --action index is used
  --confirm             Actually click. Without it the script is a dry run.
  --allow-delete        Required for the delete action
  --wait 1000           Milliseconds to wait after clicking
  --index 0             Which page to use when --match hits multiple tabs

The private-note state can show fewer buttons than the published state (for
example 3 instead of 5), so action names are safer than fixed indices.
Always dry-run first and read the printed button map.

Delete is irreversible. Prefer visibility changes; never delete without the
Owner's explicit instruction.`;

function resolveAction(args) {
  const raw = String(args.action);
  if (raw === 'index') {
    const buttonIndex = Number(args['button-index']);
    if (!Number.isInteger(buttonIndex) || buttonIndex < 0) {
      throw new Error('--action index requires --button-index <zero-based integer>');
    }
    return { kind: 'index', buttonIndex };
  }
  const allowed = new Set(['edit', 'delete', 'data', 'person', 'pin']);
  if (!allowed.has(raw)) {
    throw new Error(`Unknown --action ${JSON.stringify(raw)}. Use edit/delete/data/person/pin/index.`);
  }
  return { kind: raw, buttonIndex: null };
}

async function main() {
  const args = parseArgs();
  if (!args.match || !args.action) {
    usage([HELP]);
    return;
  }

  let action;
  try {
    action = resolveAction(args);
  } catch (error) {
    usage([error.message, '', HELP]);
    return;
  }

  const match = String(args.match);
  const title = String(args.title || '');
  const cardIndex = Number(args.card || 0);
  const session = await connect(match, { index: Number(args.index || 0) });

  try {
    const info = await session.evalExpr(`(() => {
      const text = (element) => ((element?.innerText || '').trim());
      const labelOf = (button) => {
        if (button.classList.contains('note-card__action-btn--del')) return 'delete';
        if (button.querySelector("path[d^='M16.1917']")) return 'edit';
        if (button.querySelector('img.note-card__action-btn-icon')) return 'data';
        if (button.querySelector("path[d^='M10.0001']")) return 'person';
        if (button.querySelector("path[d^='M3.95825']")) return 'pin';
        return 'unknown';
      };
      const cards = [...document.querySelectorAll('div.note-card')];
      const wantedTitle = ${JSON.stringify(title)};
      const card = wantedTitle
        ? cards.find((item) => text(item.querySelector('.note-card__title')).includes(wantedTitle))
        : cards[${cardIndex}];
      if (!card) {
        return {
          error: 'card not found',
          count: cards.length,
          titles: cards.map((item) => text(item.querySelector('.note-card__title')))
        };
      }
      const buttons = [...card.querySelectorAll('.note-card__action-btn')].map((button, index) => ({
        index,
        label: labelOf(button),
        className: typeof button.className === 'string' ? button.className : '',
        disabled: button.classList.contains('note-card__action-btn--disabled'),
        path: button.querySelector('path')?.getAttribute('d')?.slice(0, 80) || ''
      }));
      const actionKind = ${JSON.stringify(action.kind)};
      const buttonIndex = ${action.buttonIndex === null ? 'null' : action.buttonIndex};
      const targetIndex = actionKind === 'index'
        ? buttonIndex
        : buttons.findIndex((item) => item.label === actionKind && !item.disabled);
      const button = targetIndex >= 0
        ? [...card.querySelectorAll('.note-card__action-btn')][targetIndex]
        : null;
      if (!button) {
        return {
          error: 'action button not found',
          cardTitle: text(card.querySelector('.note-card__title')),
          buttons,
          requested: actionKind
        };
      }
      button.scrollIntoView({ block: 'center' });
      const rect = button.getBoundingClientRect();
      return {
        cardTitle: text(card.querySelector('.note-card__title')),
        buttons,
        requested: actionKind,
        targetIndex,
        targetLabel: buttons[targetIndex]?.label || 'unknown',
        targetDisabled: buttons[targetIndex]?.disabled || false,
        x: rect.left + rect.width / 2,
        y: rect.top + rect.height / 2,
        rect: { x: rect.x, y: rect.y, w: rect.width, h: rect.height }
      };
    })()`);

    if (!info || info.error) {
      throw new Error(JSON.stringify(info));
    }

    console.log('target', JSON.stringify(info, null, 2));
    if (info.targetDisabled) {
      throw new Error('Target button is disabled.');
    }
    if (info.targetLabel === 'delete' && args['allow-delete'] !== true) {
      throw new Error('Refusing delete without --allow-delete. Hide first; delete only on explicit Owner instruction.');
    }

    if (args.confirm !== true) {
      console.log('dry-run: add --confirm to click');
      return;
    }

    await clickAt(session.send, info.x, info.y);
    await new Promise((resolve) => setTimeout(resolve, Number(args.wait || 1000)));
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
