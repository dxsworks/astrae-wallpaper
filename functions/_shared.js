// Counters of what visitors made, in D1 (binding DB). Only counts: no address, browser or person is stored.
// One row per day × kind × device × model × role × picture; role 'all' with an empty item counts the exports themselves.
export const TABLE = `CREATE TABLE IF NOT EXISTS made (
  day TEXT NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL, model TEXT NOT NULL, role TEXT NOT NULL, item TEXT NOT NULL,
  n INTEGER NOT NULL, PRIMARY KEY (day, kind, target, model, role, item))`;
export const today = (back = 0) => new Date(Date.now() + 9 * 3600e3 - back * 864e5).toISOString().slice(0, 10);   // Korean date
export const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
