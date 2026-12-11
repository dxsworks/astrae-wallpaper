// POST /api/made  { kind, target, model, roles: { lock: [id...], unlock: [id], aod: [id], png: [id] } }
// The page sends this after an export. Ids are checked for shape only; the dashboard ignores ids it does not know.
import { TABLE, today } from '../_shared.js';

const KIND = ['png', 'ios27', 'ios26'], TARGET = ['iphone', 'ipad'], ROLE = ['lock', 'unlock', 'aod', 'png'];
const ID = /^(ch:)?\w{1,40}$/, MODEL = /^\d{3,5}x\d{3,5}$/;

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
  const add = env.DB.prepare('INSERT INTO made VALUES (?, ?, ?, ?, ?, ?, 1) ON CONFLICT DO UPDATE SET n = n + 1');
  await env.DB.batch([env.DB.prepare(TABLE), ...rows.map(([role, item]) => add.bind(today(), j.kind, j.target, j.model, role, item))]);
  return new Response(null, { status: 204 });
}
