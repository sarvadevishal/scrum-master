// Tiny reactive store — pub/sub keyed by topic.
const subs = new Map(); // topic -> Set<fn>
const state = new Map(); // topic -> value

export function get(topic) { return state.get(topic); }

export function set(topic, value) {
  state.set(topic, value);
  const fns = subs.get(topic);
  if (fns) for (const fn of fns) try { fn(value); } catch (e) { console.error(e); }
}

export function on(topic, fn) {
  if (!subs.has(topic)) subs.set(topic, new Set());
  subs.get(topic).add(fn);
  if (state.has(topic)) { try { fn(state.get(topic)); } catch (e) { console.error(e); } }
  return () => subs.get(topic)?.delete(fn);
}

export function patch(topic, partial) {
  const cur = state.get(topic) || {};
  set(topic, { ...cur, ...partial });
}
