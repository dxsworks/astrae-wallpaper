// CAML writer and the composition -> one wallpaper document.
// Ports of gyro-wallpaper/build.py (Doc) and the local tool's make_tendies.py (Dev, bounds, comb, lens, assemble).
// Numbers are formatted the way Python does, so the same composition gives the same main.caml text.
const COMMON = 'allowsEdgeAntialiasing="1" allowsGroupOpacity="1" contentsFormat="RGBA8" cornerCurve="circular"';

// Python's round(): ties go to the even neighbour
export const pyRound = x => { const r = Math.round(x); return r - x === 0.5 && r % 2 ? r - 1 : r; };

// Python's f"{v:g}"
export function g(v) {
  if (v === 0) return Object.is(v, -0) ? '-0' : '0';
  let [m, e] = v.toExponential(5).split('e'); e = +e;
  if (e < -4 || e >= 6) return (m.includes('.') ? m.replace(/\.?0+$/, '') : m) + 'e' + (e < 0 ? '-' : '+') + String(Math.abs(e)).padStart(2, '0');
  const s = v.toFixed(Math.max(0, 5 - e));
  return s.includes('.') ? s.replace(/\.?0+$/, '') : s;
}

export class Doc {
  constructor() { this.n = 0; this.parallax = []; this.props = []; this.assets = new Map(); }

  // bytes: () => Promise<Uint8Array> (PNG), made only when the file is packaged
  asset(name, bytes) { this.assets.set(name, bytes); return name; }

  layer(name, w, h, x, y, { kind = 'CALayer', img, z = 0, transform, color, opacity = 1, radius = 0, clip = false, children = [], lid } = {}) {
    this.n += 1;
    const a = [`id="${lid || 'L' + this.n}"`, `name="${name}"`, `bounds="0 0 ${g(w)} ${g(h)}"`, `position="${g(x)} ${g(y)}"`,
      `zPosition="${g(z)}"`, `opacity="${g(opacity)}"`];
    if (transform) a.push(`transform="${transform}"`);
    if (color) a.push(`backgroundColor="${color}"`);
    if (radius) a.push(`cornerRadius="${g(radius)}"`);
    if (clip) a.push('masksToBounds="1"');
    a.push(COMMON);
    const inner = [];
    if (img) inner.push(`<contents><CGImage src="assets/${img}"/></contents>`);
    if (children.length) inner.push('<sublayers>\n' + children.join('\n') + '\n</sublayers>');
    const head = `<${kind} ${a.join(' ')}`;
    return inner.length ? `${head}>` + inner.join('') + `</${kind}>` : head + '/>';
  }

  gyro(layer, axis, keyPath, lo, hi, view = 'Floating') { this.parallax.push([layer, axis, keyPath, lo, hi, view]); }

  // lock / home / sleep values; iOS interpolates them linearly with the unlock swipe
  state(layer, keyPath, lock, home, sleep, view = 'Floating') { this.props.push([layer, keyPath, lock, home, sleep, view]); }

  // layers + bindings built by Python on an empty document (assets/char/<id>/*.json): only the ids move
  splice(frag, bytes) {
    const off = this.n;
    this.n += frag.n;
    this.parallax.push(...frag.parallax); this.props.push(...frag.props);
    for (const name in frag.assets) this.asset(name, bytes(name));
    return frag.layers.map(s => s.replace(/(<\w+ id="L)(\d+)"/g, (_, a, k) => `${a}${+k + off}"`));
  }

  caml(bg, fl, W, H) {
    const num = (tag, v) => Number.isInteger(v) ? `<${tag} type="integer" value="${v === 0 ? 0 : v}"/>` : `<${tag} type="real" value="${v.toFixed(5)}"/>`;
    const dicts = this.parallax.map(([ln, ax, kp, lo, hi, view]) => '<NSDictionary>' +
      `<axis type="string" value="${ax}"/><image type="string" value="null"/>` +
      `<keyPath type="string" value="${kp}"/><layerName type="string" value="${ln}"/>` +
      `${num('mapMaxTo', hi)}${num('mapMinTo', lo)}` +
      `<title type="string" value="Gyro"/><view type="string" value="${view}"/>` +
      '</NSDictionary>\n').join('');
    const props = this.props.map(([ln, kp, lk, h, sl, view]) => '<NSDictionary>' +
      `<image type="null"/><keyPath type="string" value="${kp}"/><layerName type="string" value="${ln}"/>` +
      `<v_home type="real" value="${g(h)}"/><v_lock type="real" value="${g(lk)}"/><v_sleep type="real" value="${g(sl)}"/>` +
      `<view type="string" value="${view}"/>` +
      '</NSDictionary>\n').join('');
    const back = this.layer('BACKGROUND', W, H, W / 2, H / 2, { children: bg, lid: 'background' });
    const float = this.layer('FLOATING', W, H, W / 2, H / 2, { children: fl, lid: 'floating' });
    return '<?xml version="1.0" encoding="UTF-8"?>\n' +
      '<caml xmlns="http://www.apple.com/CoreAnimation/1.0">\n' +
      `<CALayer id="root" name="Root Layer" bounds="0 0 ${g(W)} ${g(H)}" position="${g(W / 2)} ${g(H / 2)}" ` +
      `zPosition="0" geometryFlipped="0" opacity="1" backgroundColor="0 0 0" ${COMMON}>\n` +
      '<style>\n' +
      '<wallpaperBackgroundAssetNames type="NSArray"/>\n' +
      '<wallpaperFloatingAssetNames type="NSArray"/>\n' +
      `<wallpaperParallaxGroups type="NSArray">\n${dicts}</wallpaperParallaxGroups>\n` +
      `<wallpaperPropertyGroups type="NSArray">\n${props}</wallpaperPropertyGroups>\n` +
      '</style>\n' +
      `<sublayers>\n${back}\n${float}\n</sublayers>\n<modules/>\n</CALayer>\n</caml>\n`;
  }
}

// ---------------------------------------------------------------- pictures
export function canvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
const ctx2d = c => { const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; return x; };
export const png = c => () => new Promise((ok, err) => c.toBlob(b => b ? b.arrayBuffer().then(a => ok(new Uint8Array(a))) : err(new Error('PNG로 바꾸지 못했어요')), 'image/png'));

function crop(src, x0, y0, x1, y1) {
  const c = canvas(x1 - x0, y1 - y0); ctx2d(c).drawImage(src, x0, y0, x1 - x0, y1 - y0, 0, 0, x1 - x0, y1 - y0); return c;
}

// centre crop that fills size (PIL: resize so it covers, then crop the middle)
function cover(im, [w, h]) {
  const s = Math.max(w / im.width, h / im.height), rw = Math.max(w, pyRound(im.width * s)), rh = Math.max(h, pyRound(im.height * s));
  const c = canvas(w, h); ctx2d(c).drawImage(im, -Math.floor((rw - w) / 2), -Math.floor((rh - h) / 2), rw, rh); return c;
}

function blurred(im, size) {          // soft, darker fill beyond the picture (GaussianBlur(40) + brightness 0.55)
  const [w, h] = size, c = canvas(w, h), x = ctx2d(c), pad = 120, fill = cover(im, size);
  const big = canvas(w + 2 * pad, h + 2 * pad), b = ctx2d(big);       // edge pixels repeated outward, so the blur has no dark rim
  b.drawImage(fill, 0, 0, w, 1, pad, 0, w, pad); b.drawImage(fill, 0, h - 1, w, 1, pad, h + pad, w, pad);
  b.drawImage(fill, 0, 0, 1, h, 0, pad, pad, h); b.drawImage(fill, w - 1, 0, 1, h, w + pad, pad, pad, h);
  b.drawImage(fill, pad, pad);
  if ('filter' in x) { x.filter = 'blur(40px)'; x.drawImage(big, -pad, -pad); x.filter = 'none'; }
  else {                              // no canvas filters: shrink far down and stretch back
    const t = canvas(Math.ceil(big.width / 32), Math.ceil(big.height / 32)); ctx2d(t).drawImage(big, 0, 0, t.width, t.height);
    x.drawImage(t, -pad, -pad, big.width, big.height);
  }
  x.fillStyle = 'rgba(0,0,0,.45)'; x.fillRect(0, 0, ...size);
  return c;
}

// Canvas of one device in points (y up), asset scale, and the rectangle a picture from the tool fills
export class Dev {
  constructor(target, model, cfg) {
    const [cw, ch] = model.split('x').map(Number);
    this.target = target; this.phone = target === 'iphone';
    if (this.phone) {
      [this.W, this.H, this.px] = cfg.phone; this.products = [];
      this.band = [0, 0, this.W, this.H];
    } else {          // square canvas; a landscape iPad shows its middle band, a portrait one the middle column
      const S = cfg.ipad_s, bh = S * ch / cw;
      this.W = this.H = S; this.px = 1.5; this.products = cfg.ipad_products;
      this.band = [0, (S - bh) / 2, S, (S + bh) / 2];
    }
    this.size = [pyRound(this.W * this.px), pyRound(this.H * this.px)];
  }

  // a canvas-sized picture from the tool -> full-canvas asset (iPad: sharp band, blurred fill beyond it)
  picture(im) {
    const [x0, y0, x1, y1] = this.band, bs = [pyRound((x1 - x0) * this.px), pyRound((y1 - y0) * this.px)];
    const band = cover(im, bs);
    if (bs[0] === this.size[0] && bs[1] === this.size[1]) return band;
    const out = blurred(im, this.size);
    ctx2d(out).drawImage(band, pyRound(x0 * this.px), pyRound((this.H - y1) * this.px));
    return out;
  }

  resize(im) { const c = canvas(...this.size); ctx2d(c).drawImage(im, 0, 0, ...this.size); return c; }

  bandLayer(d, name, img, o = {}) {
    const [x0, y0, x1, y1] = this.band;
    return d.layer(name, x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2, { img, ...o });
  }
}

// opacity that is 0 at u <= u0 and 1 at u >= u1, as the two values iOS interpolates between (u = 0, u = 1): build_erin.ramp
export function ramp(u0, u1) { const a = 1 / (u1 - u0); return [-a * u0, a * (1 - u0)]; }

// Tilt values (-1 left .. +1 right) where the lock screen switches from one filled position to the next, and the tilt
// span of one switch. Each position owns an equal stretch around its own place, so the centre (0) is what you see at
// rest, and the outermost one is reached at about cfg.range.
export function bounds(pos, cfg) {
  const wd = 2 * cfg.range / (2 * Math.max(...pos.map(Math.abs), 1) + 1);
  return [pos.slice(1).map((b, i) => (pos[i] + b) / 2 * wd), cfg.sweep * wd];
}

// Mask of the sweeping band (alpha only): fine vertical lines, q wide, that grow from nothing on the left to solid on
// the right over a faint ramp, so old and new picture interlace like under a lenticular lens (make_tendies.comb)
export function comb(band, q, h, px = 4) {
  const w = pyRound(band * px), Q = q * px, c = canvas(w, h), x = c.getContext('2d'), im = x.createImageData(w, h);
  for (let i = 0; i < w; i++) {
    const mid = (Math.floor(i / Q) + 0.5) * Q / w;                   // centre of this line, 0..1 across the band
    const a = i % Q >= Q * (1 - mid) ? 255 : pyRound(140 * i / w);
    for (let y = 0; y < h; y++) im.data[(y * w + i) * 4 + 3] = a;
  }
  x.putImageData(im, 0, 0);
  return c;
}

function half(im) { const c = canvas(Math.floor(im.width / 2), Math.floor(im.height / 2)); ctx2d(c).drawImage(im, 0, 0, c.width, c.height); return c; }

// Leftmost entry as the base. Every next one stays put on screen behind two clip windows that slide in from the right
// with tilt (outer holder +x, inner holders -x): a narrow band masked into fine lines, then a plain window that keeps
// the picture covered up to tilt +1 (make_tendies.lens)
export function lens(d, dev, frames, pos, cfg) {
  const { W, H } = dev;
  const kids = [d.layer('Lens 0', W, H, W / 2, H / 2, { img: d.asset('lens_0.png', png(frames[0])) })];
  if (frames.length === 1) return kids;
  const band = pyRound(cfg.band * W), q = Math.max(2, pyRound(W / 344));
  const linesImg = d.asset('lens_comb.png', png(comb(band, q, 8)));
  const [bs, S] = bounds(pos, cfg), m = (W + band) / S;              // window speed, pt per unit tilt
  bs.forEach((b, j) => {
    const t1 = b - S / 2;                                              // the band enters at the right edge at this tilt
    const x0 = W + m * t1;                                             // left edge of the band at tilt 0
    const ws = m * (1 - t1);                                           // plain window: still covers the canvas at tilt +1
    const nm = `Lens ${j + 1}`, f = frames[j + 1];
    const full = d.asset(`lens_${j + 1}.png`, png(f)), soft = d.asset(`lens_${j + 1}_band.png`, png(half(f)));
    const win = (tag, left, width, img) => {                          // a clip window at `left` inside the holder; picture fixed on screen
      const inner = d.layer(`${nm} ${tag} In`, W, H, -(x0 + left) + W / 2, H / 2, { kind: 'CATransformLayer',
        children: [d.layer(`${nm} ${tag} Picture`, W, H, W / 2, H / 2, { img })] });
      d.gyro(`${nm} ${tag} In`, 'x', 'transform.translation.x', -m, m, 'Background');
      return d.layer(`${nm} ${tag} Win`, width, H, left + width / 2, H / 2, { clip: true, children: [inner] });
    };
    const mask = d.layer(`${nm} Comb`, band, H, band / 2, H / 2, { img: linesImg });     // a layer's mask sits in its own element
    const lines = win('Band', 0, band, soft).replace('<sublayers>', () => `<mask>${mask}</mask><sublayers>`);
    const outer = d.layer(`${nm} Out`, band + ws, H, x0 + (band + ws) / 2, H / 2, { kind: 'CATransformLayer',
      children: [lines, win('Solid', band, ws, full)] });
    d.gyro(`${nm} Out`, 'x', 'transform.translation.x', m, -m, 'Background');
    kids.push(outer);
  });
  return kids;
}

const isCh = k => k.startsWith('ch:');

// The composition of one device as one document. One wallpaper, three states:
//   lock    pictures in up to five positions (one = fixed, several = lenticular), or one character alone (tilt)
//   unlock  swiping up fades the unlock entry in over the first fade_in of the swipe; a character plays its cut-in
//   home    optional picture for the home screen: comes in over the last stretch of the swipe (home_at .. 1)
//   aod     always-on display: one opaque picture shown only in the sleep state
// src: { cfg, target, model, lock: [{ pos, k }], unlock, home, aod, text,
//        picture(key, withText) -> canvas at the model's size, character(id) -> { j, image(file) }, textPng() -> bytes }
export async function assemble(src) {
  const { cfg } = src, dev = new Dev(src.target, src.model, cfg), { W, H } = dev, d = new Doc();
  const charBytes = (C, frag) => name => async () => {
    const [file, box] = frag.assets[name], im = C.image(file);
    return png(box ? crop(im, ...box) : crop(im, 0, 0, im.naturalWidth, im.naturalHeight))();
  };
  const still = async (k, closed = false, withText = false) => {          // an entry as one full-canvas picture
    if (!isCh(k)) return dev.picture(await src.picture(k, withText));
    const C = await src.character(k.slice(3));
    return dev.resize(C.image(closed ? C.j.closed : C.j.open));
  };
  const lock = src.lock;
  if (!lock.length) throw new Error('잠금화면에 한 장은 넣어 주세요');
  let layers = [d.layer('Base', W, H, W / 2, H / 2, { color: '0 0 0' })];
  if (lock.length === 1 && isCh(lock[0].k)) {                            // a character has the lock screen to itself
    const C = await src.character(lock[0].k.slice(3));
    layers = layers.concat(d.splice(C.j.tilt, charBytes(C, C.j.tilt)));
  } else {
    const frames = [];
    for (const e of lock) frames.push(await still(e.k));
    layers = layers.concat(lens(d, dev, frames, lock.map(e => e.pos), cfg));
  }
  if (src.text) layers.push(dev.bandLayer(d, 'Text', d.asset('text.png', src.textPng)));
  const fade = ramp(0, cfg.fade_in);
  if (src.unlock && isCh(src.unlock)) {
    const C = await src.character(src.unlock.slice(3));
    layers = layers.concat(d.splice(C.j.cutin, charBytes(C, C.j.cutin)));
  } else if (src.unlock) {
    layers.push(d.layer('Unlock Picture', W, H, W / 2, H / 2, { opacity: 0, img: d.asset('unlock.png', png(await still(src.unlock))) }));
    d.state('Unlock Picture', 'opacity', fade[0], fade[1], fade[0], 'Background');
  }
  if (src.home) {                                                       // pictures only
    layers.push(d.layer('Home Picture', W, H, W / 2, H / 2, { opacity: 0, img: d.asset('home.png', png(await still(src.home))) }));
    const [lo, hi] = ramp(cfg.home_at, 1);
    d.state('Home Picture', 'opacity', lo, hi, lo, 'Background');
  }
  if (src.aod) {
    layers.push(d.layer('AOD', W, H, W / 2, H / 2, { opacity: 0, img: d.asset('aod.png', png(await still(src.aod, true, true))) }));
    d.state('AOD', 'opacity', 0, 0, 1, 'Background');
  }
  return { doc: d, dev, caml: d.caml(layers, [], W, H) };
}
