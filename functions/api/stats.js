// GET /api/stats?days=30  (no days = everything)  ->  sums for the dashboard (site/stats.html)
// Only for the owner: the request must carry the key set with `wrangler pages secret put STATS_KEY` in x-stats-key.
// No key set on the server = nobody gets in.
import { TABLE, COMBOS, today, json } from '../_shared.js';

async function allowed(request, env) {
  const key = env.STATS_KEY, got = request.headers.get('x-stats-key');
  if (!key || !got) return false;
  const hash = async s => new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)));
  const [a, b] = await Promise.all([hash(key), hash(got)]);
  return crypto.subtle.timingSafeEqual ? crypto.subtle.timingSafeEqual(a, b) : a.every((x, i) => x === b[i]);
}

export async function onRequestGet({ request, env }) {
  if (!await allowed(request, env)) return json({ error: 'key' }, 401);
  const days = Math.min(Math.max(parseInt(new URL(request.url).searchParams.get('days')) || 0, 0), 3660);
  const since = days ? today(days - 1) : '0000-00-00', q = sql => env.DB.prepare(sql).bind(since);
  const [, , byDay, items, models, combos] = await env.DB.batch([
    env.DB.prepare(TABLE), env.DB.prepare(COMBOS),
    q("SELECT day, kind, SUM(n) n FROM made WHERE role = 'all' AND day >= ? GROUP BY day, kind ORDER BY day"),
    q("SELECT role, item, SUM(n) n FROM made WHERE role != 'all' AND day >= ? GROUP BY role, item"),
    q("SELECT kind, target, model, SUM(n) n FROM made WHERE role = 'all' AND day >= ? GROUP BY kind, target, model"),
    q('SELECT kind, target, model, combo, SUM(n) n, MAX(day) last FROM combo WHERE day >= ? GROUP BY kind, target, model, combo ORDER BY n DESC, last DESC LIMIT 200'),
  ]);
  return json({ today: today(), since: days ? since : null, days: byDay.results, items: items.results, models: models.results, combos: combos.results });
}
