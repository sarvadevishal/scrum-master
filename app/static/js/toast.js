const root = () => document.getElementById('toasts');

export function toast(msg, kind = 'ok', ms = 3200) {
  const el = document.createElement('div');
  el.className = 'toast ' + kind;
  el.textContent = msg;
  root().appendChild(el);
  setTimeout(() => el.remove(), ms);
}

export function toastUndo(msg, onUndo, ms = 6000) {
  const el = document.createElement('div');
  el.className = 'toast warn';
  const span = document.createElement('span'); span.textContent = msg;
  const btn = document.createElement('button'); btn.className = 'btn small'; btn.textContent = 'Undo';
  btn.onclick = () => { try { onUndo(); } finally { el.remove(); } };
  el.append(span, btn);
  root().appendChild(el);
  setTimeout(() => el.remove(), ms);
}
