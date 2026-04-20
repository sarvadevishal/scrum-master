// Bootstrap: wire router, palette, shortcuts; load views lazily.
import * as router from './router.js';
import * as palette from './palette.js';
import * as shortcuts from './shortcuts.js';
import * as api from './api.js';

import * as ingest from './views/ingest.js';
import * as dashboard from './views/dashboard.js';
import * as reports from './views/reports.js';
import * as goals from './views/goals.js';
import * as history from './views/history.js';
import * as settings from './views/settings.js';

router.register('ingest', ingest);
router.register('dashboard', dashboard);
router.register('reports', reports);
router.register('goals', goals);
router.register('history', history);
router.register('settings', settings);

palette.setup(() => []);
shortcuts.setup();

// Mode chip in top bar
(async () => {
  try {
    const h = await api.get('/api/health');
    const chip = document.getElementById('mode-chip');
    chip.textContent = h.mode === 'ai' ? 'AI Mode' : 'Fallback Mode';
    chip.classList.add(h.mode === 'ai' ? 'ai' : 'fallback');
  } catch (e) {
    console.error(e);
  }
})();

router.start();

// Default route if nothing in hash
if (!location.hash) location.hash = '#/dashboard';
