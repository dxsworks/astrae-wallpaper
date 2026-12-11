// GET /api/stats?days=30  (no days = everything)  ->  sums for the dashboard (site/stats.html)
import { TABLE, today, json } from '../_shared.js';

export async function onRequestGet({ request, env }) {
  const days = Math.min(Math.max(parseInt(new URL(request.url).searchParams.get('days')) || 0, 0), 3660);
  const since = days ? today(days - 1) : '0000-00-00', q = sql => env.DB.prepare(sql).bind(since);
  const [, byDay, items, models] = await env.DB.batch([
    env.DB.prepare(TABLE),
    q("SELECT day, kind, SUM(n) n FROM made WHERE role = 'all' AND day >= ? GROUP BY day, kind ORDER BY day"),
    q("SELECT role, item, SUM(n) n FROM made WHERE role != 'all' AND day >= ? GROUP BY role, item"),
    q("SELECT target, model, SUM(n) n FROM made WHERE role = 'all' AND day >= ? GROUP BY target, model"),
  ]);
  return json({ today: today(), since: days ? since : null, days: byDay.results, items: items.results, models: models.results });
}
