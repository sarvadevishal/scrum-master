// Global keyboard shortcuts — vim-style g-prefix + single-key actions.
import { openPalette, isOpen as paletteOpen } from './palette.js';

let gPending = false;
let gTimer = null;

function inInput(e) {
  const t = e.target;
  return t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable);
}

export function setup() {
  document.addEventListener('keydown', (e) => {
    // Palette toggle works from anywhere
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault(); openPalette(); return;
    }
    if (e.key === 'Escape') {
      document.getElementById('shortcuts-help').classList.add('hidden');
    }
    if (inInput(e) || paletteOpen()) return;

    if (e.key === '?') {
      e.preventDefault();
      document.getElementById('shortcuts-help').classList.toggle('hidden');
      return;
    }
    if (e.key === 'f') {
      document.body.classList.toggle('focus-mode');
      return;
    }
    if (e.key === 'n') { location.hash = '#/ingest'; return; }
    if (e.key === '/') {
      e.preventDefault();
      const s = document.querySelector('[data-search]');
      if (s) s.focus();
      return;
    }

    if (e.key === 'g') {
      gPending = true;
      clearTimeout(gTimer);
      gTimer = setTimeout(() => { gPending = false; }, 800);
      return;
    }
    if (gPending) {
      const map = { i: 'ingest', d: 'dashboard', r: 'reports', g: 'goals', h: 'history', s: 'settings' };
      const target = map[e.key];
      gPending = false;
      clearTimeout(gTimer);
      if (target) { e.preventDefault(); location.hash = '#/' + target; }
    }
  });

  document.getElementById('shortcuts-help').addEventListener('click', (e) => {
    if (e.target.id === 'shortcuts-help') e.target.classList.add('hidden');
  });
}
