// Hash router — #/tab/params → mount view
const routes = {};
let current = null;

export function register(name, view) { routes[name] = view; }

export async function navigate(hash) {
  const h = hash || location.hash || '#/dashboard';
  const parts = h.replace(/^#\/?/, '').split('/');
  const name = parts[0] || 'dashboard';
  const params = parts.slice(1);

  // Highlight tab
  document.querySelectorAll('.tab').forEach(t =>
    t.classList.toggle('active', t.dataset.tab === name));

  const view = routes[name] || routes['dashboard'];
  const container = document.getElementById('view');
  if (current?.unmount) { try { current.unmount(); } catch (e) { console.error(e); } }
  container.innerHTML = '<div class="loading">Loading…</div>';
  try {
    current = await view.mount(container, params);
  } catch (e) {
    console.error(e);
    container.innerHTML = `<div class="card"><h3>Error</h3><p>${e.message}</p></div>`;
  }
}

export function start() {
  window.addEventListener('hashchange', () => navigate());
  navigate();
}
