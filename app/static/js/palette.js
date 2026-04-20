// Cmd/Ctrl-K command palette — fuzzy search over commands.
import { navigate } from './router.js';

const COMMANDS = [
  { id: 'go-ingest', label: 'Go to Ingest', hint: 'g i', action: () => (location.hash = '#/ingest') },
  { id: 'go-dash', label: 'Go to Dashboard', hint: 'g d', action: () => (location.hash = '#/dashboard') },
  { id: 'go-reports', label: 'Go to Reports', hint: 'g r', action: () => (location.hash = '#/reports') },
  { id: 'go-goals', label: 'Go to Goals 2026', hint: 'g g', action: () => (location.hash = '#/goals') },
  { id: 'go-history', label: 'Go to History', hint: 'g h', action: () => (location.hash = '#/history') },
  { id: 'go-settings', label: 'Go to Settings', hint: 'g s', action: () => (location.hash = '#/settings') },
  { id: 'new-ingest', label: 'New ingest', hint: 'n', action: () => (location.hash = '#/ingest') },
  { id: 'focus', label: 'Toggle focus mode', hint: 'f',
    action: () => document.body.classList.toggle('focus-mode') },
  { id: 'help', label: 'Show keyboard shortcuts', hint: '?',
    action: () => document.getElementById('shortcuts-help').classList.remove('hidden') },
];

function score(q, text) {
  if (!q) return 1;
  q = q.toLowerCase(); text = text.toLowerCase();
  let qi = 0;
  for (const ch of text) { if (ch === q[qi]) qi++; if (qi >= q.length) break; }
  return qi === q.length ? (q.length / text.length) : 0;
}

let open = false;
let sel = 0;
let filtered = COMMANDS;

function render(list) {
  filtered = list;
  const ul = document.getElementById('palette-results');
  ul.innerHTML = '';
  list.forEach((c, i) => {
    const li = document.createElement('li');
    if (i === sel) li.classList.add('sel');
    li.innerHTML = `<span>${c.label}</span><span class="hint">${c.hint || ''}</span>`;
    li.onclick = () => { close(); c.action(); };
    ul.appendChild(li);
  });
}

export function openPalette() {
  open = true; sel = 0;
  const p = document.getElementById('palette');
  p.classList.remove('hidden');
  const input = document.getElementById('palette-input');
  input.value = ''; input.focus();
  render(COMMANDS);
}

export function close() {
  open = false;
  document.getElementById('palette').classList.add('hidden');
}

export function setup(extraCommandsProvider) {
  const input = document.getElementById('palette-input');
  document.getElementById('palette').addEventListener('click', (e) => {
    if (e.target.id === 'palette') close();
  });
  input.addEventListener('input', () => {
    const q = input.value.trim();
    let all = COMMANDS.slice();
    if (extraCommandsProvider) all = all.concat(extraCommandsProvider(q));
    const scored = all.map(c => ({ c, s: score(q, c.label) }))
      .filter(x => x.s > 0 || !q).sort((a, b) => b.s - a.s);
    sel = 0;
    render(scored.map(x => x.c).slice(0, 20));
  });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { e.preventDefault(); close(); }
    if (e.key === 'ArrowDown') { e.preventDefault(); sel = Math.min(sel + 1, filtered.length - 1); render(filtered); }
    if (e.key === 'ArrowUp') { e.preventDefault(); sel = Math.max(sel - 1, 0); render(filtered); }
    if (e.key === 'Enter') {
      e.preventDefault();
      const c = filtered[sel];
      if (c) { close(); c.action(); }
    }
  });
  document.getElementById('btn-palette').onclick = openPalette;
}

export function isOpen() { return open; }
