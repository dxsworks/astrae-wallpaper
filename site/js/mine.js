// Your own pictures: kept in this browser only (IndexedDB), never uploaded. Each is re-encoded as a JPEG at most MAX px
// on its long side (which also bakes in the photo's rotation and turns HEIC into something every browser opens), plus a thumbnail.
const DB = 'astrae-wallpaper', STORE = 'mine', MAX = 4000;     // 4000x4000 stays under iOS Safari's canvas limit

function db() {
  return new Promise((ok, err) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(STORE, { keyPath: 'id' });
    r.onsuccess = () => ok(r.result); r.onerror = () => err(r.error);
  });
}
async function tx(mode, fn) {
  const t = (await db()).transaction(STORE, mode), q = fn(t.objectStore(STORE));
  return new Promise((ok, err) => { t.oncomplete = () => ok(q.result); t.onerror = () => err(t.error); });
}
export const list = () => tx('readonly', s => s.getAll()).catch(() => []);
export const remove = id => tx('readwrite', s => s.delete(id)).catch(() => {});

function jpeg(img, max, q) {
  const s = Math.min(1, max / Math.max(img.width, img.height)), c = document.createElement('canvas');
  c.width = Math.round(img.width * s); c.height = Math.round(img.height * s);
  const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, c.width, c.height);
  return new Promise(ok => c.toBlob(b => ok({ b, w: c.width, h: c.height }), 'image/jpeg', q));
}
// a picked file -> { id, blob, thumb, w, h, kept }; kept = false when the browser would not store it (it lasts until reload)
export async function add(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((ok, err) => { const i = new Image(); i.onload = () => ok(i); i.onerror = err; i.src = url; })
      .catch(() => { throw new Error('이 사진은 열 수 없어요. JPG나 PNG로 넣어 주세요'); });
    const big = await jpeg(img, MAX, 0.92), small = await jpeg(img, 360, 0.85);
    const p = { id: 'my' + Date.now().toString(36), blob: big.b, thumb: small.b, w: big.w, h: big.h };
    p.kept = await tx('readwrite', s => s.put(p)).then(() => true, () => false);
    return p;
  } finally { URL.revokeObjectURL(url); }
}
