// POST /api/made  { kind, target, model, roles: { lock: [id...], unlock: [id], aod: [id], home: [id] }, combo }
//   combo: { lock: [3 slots, id or null, left tilt .. right tilt], unlock: id|null, aod: id|null, home?: id, text: bool, q?: 1|0.85|0.667 }
//   (home only when used; q, the moving pictures' quality, only when one is in a wallpaper file. Counts restarted 2026-12-12)
// The page sends this after an export. Ids are checked for shape only; the dashboard ignores ids it does not know.
import { TABLE, COMBOS, today } from '../_shared.js';

const KIND = ['ios27', 'ios26', 'android'], TARGET = ['iphone', 'ipad'], ROLE = ['lock', 'unlock', 'aod', 'home'], Q = [1, 0.85, 0.667];
const ID = /^(ch:)?\w{1,40}$/, MODEL = /^\d{3,5}x\d{3,5}$/;
const id = v => typeof v === 'string' && ID.test(v), slot = v => v === null || id(v);

function canonical(kind, c) {                  // the composition re-written in one fixed shape, or null if it is not one
  if (!c || typeof c !== 'object' || typeof c.text !== 'boolean') return null;
  const ok = Array.isArray(c.lock) && c.lock.length === 3 && c.lock.every(slot) && c.lock.some(Boolean) && slot(c.unlock ?? null) && slot(c.aod ?? null) && slot(c.home ?? null)
    && (c.q === undefined || Q.includes(c.q));
  return ok ? JSON.stringify({ lock: c.lock, unlock: c.unlock ?? null, aod: c.aod ?? null, ...(c.home ? { home: c.home } : {}), text: c.text, ...(c.q ? { q: c.q } : {}) }) : null;
}

export async function onRequestPost({ request, env }) {
  const bad = () => new Response(null, { status: 400 });
  if (new URL(request.headers.get('origin') || 'x:/').host !== new URL(request.url).host) return bad();   // only this site's own page
  let j; try { j = JSON.parse((await request.text()).slice(0, 2000)); } catch (e) { return bad(); }
  if (!j || !KIND.includes(j.kind) || !TARGET.includes(j.target) || !MODEL.test(j.model) || typeof j.roles !== 'object' || !j.roles) return bad();
  const rows = [['all', '']];
  for (const role of ROLE) {
    const ids = Array.isArray(j.roles[role]) ? [...new Set(j.roles[role])].slice(0, 5) : [];
    if (!ids.every(id => typeof id === 'string' && ID.test(id))) return bad();
    rows.push(...ids.map(id => [role, id]));
  }
  const combo = canonical(j.kind, j.combo); if (!combo) return bad();
  const add = env.DB.prepare('INSERT INTO made VALUES (?, ?, ?, ?, ?, ?, 1) ON CONFLICT DO UPDATE SET n = n + 1');
  await env.DB.batch([env.DB.prepare(TABLE), env.DB.prepare(COMBOS), ...rows.map(([role, item]) => add.bind(today(), j.kind, j.target, j.model, role, item)),
    env.DB.prepare('INSERT INTO combo VALUES (?, ?, ?, ?, ?, 1) ON CONFLICT DO UPDATE SET n = n + 1').bind(today(), j.kind, j.target, j.model, combo)]);
  return new Response(null, { status: 204 });
}
