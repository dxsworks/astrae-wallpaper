// Packaging: document + pictures -> .tendies (a zip of PosterBoard descriptor files), for iOS 27 or iOS 26.
// Port of gyro-wallpaper/build.py package() / ios27_fix() / write_zip(), with a binary-plist writer that follows
// Python's plistlib and a small zip writer (deflate through the browser's CompressionStream).
const enc = s => new TextEncoder().encode(s);

const INDEX_XML = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" ' +
  '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0">\n<dict>\n' +
  '  <key>rootDocument</key>\n  <string>main.caml</string>\n</dict>\n</plist>\n';
const MANIFEST = '<?xml version="1.0" encoding="UTF-8"?>\n\n<caml xmlns="http://www.apple.com/CoreAnimation/1.0">\n' +
  '  <MicaAssetManifest>\n    <modules type="NSArray"/>\n  </MicaAssetManifest>\n</caml>';

// ---------------------------------------------------------------- binary plist
export class UID { constructor(v) { this.v = v; } }
export class Real { constructor(v) { this.v = v; } }

// assets/template.json keeps plist types as tags (see tools/extract_assets.py)
export function untag(v) {
  if (Array.isArray(v)) return v.map(untag);
  if (v && typeof v === 'object') {
    if ('$$real' in v) return new Real(v.$$real);
    if ('$$uid' in v) return new UID(v.$$uid);
    if ('$$data' in v) return Uint8Array.from(atob(v.$$data), c => c.charCodeAt(0));
    return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, untag(x)]));
  }
  return v;
}

export function bplist(root) {
  const objs = [], seen = new Map();
  const key = v => typeof v === 'string' ? 's' + v : typeof v === 'number' ? 'i' + v : typeof v === 'boolean' ? 'b' + v
    : v instanceof Real ? 'r' + v.v : v instanceof UID ? 'u' + v.v : v instanceof Uint8Array ? 'd' + v.join(',') : null;
  const flatten = v => {                       // scalars are stored once; containers are listed before their members
    const k = key(v);
    if (k !== null) { if (seen.has(k)) return; seen.set(k, objs.length); } else seen.set(v, objs.length);
    objs.push(v);
    if (Array.isArray(v)) v.forEach(flatten);
    else if (k === null) { Object.keys(v).forEach(flatten); Object.values(v).forEach(flatten); }
  };
  flatten(root);
  const ref = v => seen.get(key(v) ?? v);
  const size = n => n < 1 << 8 ? 1 : n < 1 << 16 ? 2 : n < 2 ** 32 ? 4 : 8;
  const be = (n, bytes) => { const o = []; for (let i = bytes - 1; i >= 0; i--) o.push(Math.floor(n / 2 ** (8 * i)) % 256); return o; };
  const refSize = size(objs.length), out = [...enc('bplist00')], offsets = [];
  const int = n => { const s = size(n); return [0x10 | Math.log2(s), ...be(n, s)]; };
  const head = (token, n) => n < 15 ? [token | n] : [token | 0xF, ...int(n)];
  for (const v of objs) {
    offsets.push(out.length);
    if (v === false) out.push(0x08);
    else if (v === true) out.push(0x09);
    else if (typeof v === 'number') {
      if (v < 0) throw new Error('negative integers are not needed here');
      out.push(...int(v));
    } else if (v instanceof Real) { const b = new DataView(new ArrayBuffer(8)); b.setFloat64(0, v.v); out.push(0x23, ...new Uint8Array(b.buffer)); }
    else if (v instanceof UID) { const s = size(v.v); out.push(0x80 | (s - 1), ...be(v.v, s)); }
    else if (v instanceof Uint8Array) out.push(...head(0x40, v.length), ...v);
    else if (typeof v === 'string') {
      if (/^[\x00-\x7f]*$/.test(v)) out.push(...head(0x50, v.length), ...enc(v));
      else { out.push(...head(0x60, v.length)); for (let i = 0; i < v.length; i++) out.push(v.charCodeAt(i) >> 8, v.charCodeAt(i) & 255); }
    } else if (Array.isArray(v)) { out.push(...head(0xA0, v.length)); for (const x of v) out.push(...be(ref(x), refSize)); }
    else {
      const ks = Object.keys(v); out.push(...head(0xD0, ks.length));
      for (const k of ks) out.push(...be(ref(k), refSize));
      for (const k of ks) out.push(...be(ref(v[k]), refSize));
    }
  }
  const table = out.length, offSize = size(table);
  for (const o of offsets) out.push(...be(o, offSize));
  out.push(0, 0, 0, 0, 0, 0, offSize, refSize, ...be(objs.length, 8), ...be(0, 8), ...be(table, 8));
  return Uint8Array.from(out);
}

// ---------------------------------------------------------------- iOS 27 identity
// uuid.UUID(bytes=b, version=4): random-style id from 16 hash bytes
function uuid4(b) {
  b = Uint8Array.from(b); b[6] = b[6] & 0x0f | 0x40; b[8] = b[8] & 0x3f | 0x80;
  const h = [...b].map(x => x.toString(16).padStart(2, '0')).join('').toUpperCase();
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

const RENDER_CLASS = () => ({ $classname: 'PRPosterRenderingConfiguration', $classes: ['PRPosterRenderingConfiguration', 'NSObject'] });
const EFFECTS_ON = { depthEffectDisabled: false, motionEffectsDisabled: false };

const raw = f => Uint8Array.from(atob(f.b64), c => c.charCodeAt(0));
// iPads: keep the template's product types and add these
const addProducts = (wp, products) => { if (products.length) wp.productTypes = [...new Set([...(wp.productTypes || []), ...products])]; };

// iOS 26 and below (Nugget): the CAPlayground layout, the template as it is with the scene in wallpaper.ca
function ios26(tpl, caFiles, cfg, products) {
  const out = {}, wpKey = `${cfg.contents}/${cfg.wp_dir}/Wallpaper.plist`;
  for (const k in tpl) out[k] = raw(tpl[k]);
  if (products.length) { const wp = untag(tpl[wpKey].plist); addProducts(wp, products); out[wpKey] = bplist(wp); }
  for (const k in caFiles) out[`${cfg.contents}/${cfg.wp_dir}/wallpaper.ca/${k}`] = caFiles[k];
  return out;
}

// WallpaperKit only enables depth/motion for a ParameterizedCA whose bundle path contains "Clownfish", and the
// rendering configuration must switch motion effects on. Identity follows the content hash.
function ios27(tpl, caFiles, digest, cfg, products) {
  const ident = 100000 + ((digest[0] << 24 | digest[1] << 16 | digest[2] << 8 | digest[3]) >>> 0) % 900000;
  const descUuid = uuid4(digest.slice(4, 20)), galleryUuid = uuid4(digest.slice(16, 32));
  const caName = `${ident}.Clownfish_Gyro.ca`, ref = `descriptors/${cfg.ref_uuid}`, desc = `descriptors/${descUuid}`;
  const contents = `${desc}/versions/0/contents`, out = {}, plists = {};
  for (const k in tpl) {
    const to = k.replace(ref, desc);
    if (tpl[k].plist) plists[to] = untag(tpl[k].plist); else out[to] = raw(tpl[k]);
  }
  const wp = plists[`${contents}/${cfg.wp_dir}/Wallpaper.plist`];
  addProducts(wp, products);
  wp.assets.lockAndHome.default.assetFileName = caName;
  wp.identifier = ident;
  wp.wantsDeviceMotion = true;
  plists[`${contents}/com.apple.posterkit.provider.contents.userInfo`].wallpaperRepresentingIdentifier = String(ident);
  out[`${desc}/com.apple.posterkit.provider.descriptor.identifier`] = enc(String(ident));
  const meta = plists[`${desc}/com.apple.posterkit.provider.identifierURL.suggestionMetadata.plist`];
  let objs = meta.$objects;
  const gallery = objs[objs[meta.$top.root.v].suggestedGalleryItem.v];
  objs[gallery.identifier.v] = galleryUuid;
  objs[gallery.descriptorIdentifier.v] = `${ident}.DYNAMIC`;
  const opts = plists[`${contents}/.com.apple.posterkit.provider.contents.configurableOptions.plist`];
  objs = opts.$objects;
  const root = objs[opts.$top.root.v];
  if ('preferredRenderingConfiguration' in root) Object.assign(objs[root.preferredRenderingConfiguration.v], EFFECTS_ON);
  else {
    objs.push(RENDER_CLASS());
    root.preferredRenderingConfiguration = new UID(objs.length);
    objs.push({ $class: new UID(objs.length - 1), ...EFFECTS_ON });
  }
  if (!('role' in root)) { root.role = new UID(objs.length); objs.push('PRPosterRoleLockScreen'); }
  plists[`${desc}/versions/0/com.apple.posterkit.provider.instance.renderingConfiguration.plist`] = {
    $version: 100000, $archiver: 'NSKeyedArchiver', $top: { root: new UID(1) },
    $objects: ['$null', { $class: new UID(2), ...EFFECTS_ON }, RENDER_CLASS()] };
  for (const k in plists) out[k] = bplist(plists[k]);
  for (const k in caFiles) out[`${contents}/${cfg.wp_dir}/${caName}/${k}`] = caFiles[k];
  return out;
}

// ---------------------------------------------------------------- zip
const CRC = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
function crc32(b) { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
async function deflate(b) {
  if (!b.length || typeof CompressionStream === 'undefined') return null;
  try { return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new CompressionStream('deflate-raw'))).arrayBuffer()); }
  catch (e) { return null; }           // no deflate-raw here: the entry is stored as it is
}

export async function zip(files) {
  const dirs = new Set();
  for (const n in files) n.split('/').slice(0, -1).forEach((_, i, a) => dirs.add(a.slice(0, i + 1).join('/') + '/'));
  const now = new Date(), time = now.getHours() << 11 | now.getMinutes() << 5 | now.getSeconds() >> 1;
  const date = (now.getFullYear() - 1980) << 9 | (now.getMonth() + 1) << 5 | now.getDate();
  const parts = [], central = []; let offset = 0;
  const add = async (name, data, dir) => {
    const packed = dir ? null : await deflate(data), body = packed || data, nb = enc(name), crc = crc32(data);
    const h = new DataView(new ArrayBuffer(30)), c = new DataView(new ArrayBuffer(46));
    const fields = [20, 0, packed ? 8 : 0, dir ? 0 : time, dir ? 0x21 : date];     // a bare directory entry: 1980-01-01
    h.setUint32(0, 0x04034b50, true); fields.forEach((v, i) => h.setUint16(4 + 2 * i, v, true));
    h.setUint32(14, crc, true); h.setUint32(18, body.length, true); h.setUint32(22, data.length, true); h.setUint16(26, nb.length, true);
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); fields.forEach((v, i) => c.setUint16(6 + 2 * i, v, true));
    c.setUint32(16, crc, true); c.setUint32(20, body.length, true); c.setUint32(24, data.length, true); c.setUint16(28, nb.length, true);
    c.setUint32(38, dir ? 0 : 0o600 << 16, true); c.setUint32(42, offset, true);
    parts.push(h.buffer, nb, body); central.push(c.buffer, nb);
    offset += 30 + nb.length + body.length;
  };
  for (const d of [...dirs].sort()) await add(d, new Uint8Array(0), true);       // explicit folder entries, as build.py writes them
  for (const n of Object.keys(files).sort()) await add(n, files[n], false);
  const size = central.reduce((s, p) => s + p.byteLength, 0), count = central.length / 2, e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, count, true); e.setUint16(10, count, true); e.setUint32(12, size, true); e.setUint32(16, offset, true);
  return new Blob([...parts, ...central, e.buffer], { type: 'application/zip' });
}

// ---------------------------------------------------------------- package
// variant 'ios27' (importers such as Erosion) or 'ios26' (Nugget)  -> { blob, files, pngs }: the .tendies and what went into it
export async function pack(doc, caml, dev, cfg, tpl, variant = 'ios27', progress = () => {}) {
  if (!globalThis.crypto || !crypto.subtle) throw new Error('이 주소에서는 파일을 만들 수 없어요 (https 또는 localhost에서 열어 주세요)');
  const pngs = {}; let i = 0;
  for (const [name, bytes] of doc.assets) { pngs[name] = await bytes(); if (++i % 20 === 0) progress(`그림 ${i} / ${doc.assets.size}`); }
  const camlBytes = enc(caml), names = Object.keys(pngs).sort();
  // sha256(main.caml, then every picture's name and bytes in name order)
  const hashed = await new Blob([camlBytes, ...names.flatMap(k => [enc(k), pngs[k]])]).arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', hashed));
  const caFiles = { 'index.xml': enc(INDEX_XML), 'assetManifest.caml': enc(MANIFEST), 'main.caml': camlBytes };
  for (const k of names) caFiles[`assets/${k}`] = pngs[k];
  const files = variant === 'ios26' ? ios26(tpl, caFiles, cfg, dev.products) : ios27(tpl, caFiles, digest, cfg, dev.products);
  progress('압축하는 중');
  return { blob: await zip(files), files, pngs };
}
