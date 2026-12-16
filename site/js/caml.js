// CAML writer and the composition -> one wallpaper document.
// Ports of gyro-wallpaper/build.py (Doc) and the local tool's make_tendies.py (Dev, bounds, lens, assemble); the lock-screen switch is a soft sweep here.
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

  layer(name, w, h, x, y, { kind = 'CALayer', img, z = 0, transform, color, opacity = 1, radius = 0, clip = false, children = [], lid, anim } = {}) {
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
    if (anim) inner.push(loop(anim));
    if (children.length) inner.push('<sublayers>\n' + children.join('\n') + '\n</sublayers>');
    const head = `<${kind} ${a.join(' ')}`;
    return inner.length ? `${head}>` + inner.join('') + `</${kind}>` : head + '/>';
  }

  // a moving picture's frames, the first again at the end so the loop runs on without a jump
  frames(prefix, f) {
    const names = f.frames.map((b, i) => this.asset(`${prefix}_${String(i).padStart(3, '0')}.jpg`, async () => b));
    return { srcs: [...names, names[0]], dur: f.dur };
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
export const jpg = c => () => new Promise((ok, err) => c.toBlob(b => b ? b.arrayBuffer().then(a => ok(new Uint8Array(a))) : err(new Error('JPEG로 바꾸지 못했어요')), 'image/jpeg', 0.9));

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

// The fill (a phone version: the same picture saved again, but its extension may differ in colour, haze and scale)
// brought to the band where they meet. Along each seam, D(x) = the band's last rows minus the fill's first rows beyond
// it, smoothed along x; its mean is added all the way out, fading, and the rest over NEAR of the band's height, so
// colour and haze run on across the seam. Where the fill truly carries on, D is ~0 and nothing changes. (2026-12-16)
const NEAR = 0.16;
export function matched(fill, band, size, top) {
  const [W, H] = size, bh = band.height, k = Math.max(4, Math.round(bh * 0.015)), c = canvas(W, H), x = ctx2d(c), b = ctx2d(band);
  x.drawImage(fill, 0, 0, W, H);
  const cols = (cx, y) => {                                // mean colour of k rows at each x; null where the fill has none
    const d = cx.getImageData(0, y, W, k).data, o = new Float32Array(W * 3);
    for (let i = 0; i < W; i++) for (let j = 0; j < k; j++) { const p = (j * W + i) * 4; if (d[p + 3] < 250) return null; for (let q = 0; q < 3; q++) o[i * 3 + q] += d[p + q] / k; }
    return o;
  };
  const r = Math.round(W * 0.02), smooth = a => {          // three box passes along x, ends held
    for (let n = 0; n < 3; n++) { const o = new Float32Array(a.length); for (let q = 0; q < 3; q++) { const at = i => a[Math.min(Math.max(i, 0), W - 1) * 3 + q]; let s = 0; for (let i = -r; i <= r; i++) s += at(i); for (let i = 0; i < W; i++) { o[i * 3 + q] = s / (2 * r + 1); s += at(i + r + 1) - at(i - r); } } a = o; }
    return a;
  };
  const ease = t => { t = Math.min(Math.max(t, 0), 1); return 1 - t * t * (3 - 2 * t); };
  for (const [by, fy, y0, y1] of [[0, top - k, 0, top], [bh - k, top + bh, top + bh, H]]) {
    if (y1 - y0 <= k) continue;
    const B = cols(b, by), F = cols(x, fy); if (!B || !F) continue;
    const D = smooth(B.map((v, i) => v - F[i])), m = [0, 0, 0]; D.forEach((v, i) => m[i % 3] += v / W);
    const e = 2 * k, n = y1 - y0, yy = y0 ? y0 - e : 0, id = x.getImageData(0, yy, W, n + e), d = id.data;      // e: also under the band's fading rows
    for (let j = 0; j < n + e; j++) {
      const t = y0 ? j - e : n - 1 - j, far = ease(t / n), near = ease(t / (NEAR * bh));
      for (let i = 0; i < W; i++) for (let q = 0; q < 3; q++) d[(j * W + i) * 4 + q] += m[q] * far + (D[i * 3 + q] - m[q]) * near;
    }
    x.putImageData(id, 0, yy);
  }
  return c;
}

// a picture's top and bottom rows going clear over 1.5% of height h, so no line shows where it meets the fill below it
export function melt(band, h, up = true, down = true) {
  const { width: w, height: H } = band, e = Math.round(h * 0.015) / H, m = canvas(w, H), x = ctx2d(m), g = x.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, up ? 'rgba(0,0,0,0)' : '#000'); g.addColorStop(e, '#000'); g.addColorStop(1 - e, '#000'); g.addColorStop(1, down ? 'rgba(0,0,0,0)' : '#000');
  x.drawImage(band, 0, 0); x.globalCompositeOperation = 'destination-in'; x.fillStyle = g; x.fillRect(0, 0, w, H);
  return m;
}

// The licence line an upright iPad shows at its bottom: in the square, below the landscape band, so a landscape iPad
// never shows it ([x, y, w, h] as fractions of the square, y from the top; extract_assets.ipad_text draws it)
export const UP_LIC = [0.25, 0.935, 0.5, 0.045];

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

  // a canvas-sized picture from the tool -> full-canvas asset (iPad: sharp band, blurred fill beyond it). im.fill, when
  // the picture has a phone version (app.js fillOf), is the square around the band from that version: an upright iPad
  // then shows the picture carrying on above and below; rows it does not reach keep the blurred fill
  picture(im) {
    const [x0, y0, x1, y1] = this.band, bs = [pyRound((x1 - x0) * this.px), pyRound((y1 - y0) * this.px)];
    let band = cover(im, bs);
    if (bs[0] === this.size[0] && bs[1] === this.size[1]) return band;
    const out = blurred(im, this.size), x = ctx2d(out);
    if (im.fill) {
      x.drawImage(matched(im.fill, band, this.size, pyRound((this.H - y1) * this.px)), 0, 0, ...this.size);
      // the band's top and bottom rows fade into the fill (the same picture, re-saved), so no line shows where they meet
      band = melt(band, bs[1]);
    }
    x.drawImage(band, pyRound(x0 * this.px), pyRound((this.H - y1) * this.px));
    if (im.lic) x.drawImage(im.lic, ...UP_LIC.map((v, i) => v * this.size[i % 2]));          // text baked into this picture
    return out;
  }

  // A moving picture's band (frames with hard edges) over its still: strips just inside the band's top and bottom,
  // from that still (whose band edge already fades into the fill), going clear over EDGE_FADE of the band's height, so
  // the moving band melts into the rows above and below instead of meeting them at a line. [canvas, centre y (pt)]
  edges(still) {
    const [, y0, , y1] = this.band, top = pyRound((this.H - y1) * this.px), bot = pyRound((this.H - y0) * this.px), e = Math.round((bot - top) * EDGE_FADE);
    return [[top, 1], [bot - e, 0]].map(([y, solidAtTop]) => {
      const c = canvas(this.size[0], e), x = ctx2d(c), g = x.createLinearGradient(0, 0, 0, e);
      x.drawImage(still, 0, y, this.size[0], e, 0, 0, this.size[0], e);
      g.addColorStop(0, solidAtTop ? '#000' : 'rgba(0,0,0,0)'); g.addColorStop(1, solidAtTop ? 'rgba(0,0,0,0)' : '#000');
      x.globalCompositeOperation = 'destination-in'; x.fillStyle = g; x.fillRect(0, 0, this.size[0], e);
      return [c, this.H - (y + e / 2) / this.px];
    });
  }

  resize(im) { const c = canvas(...this.size); ctx2d(c).drawImage(im, 0, 0, ...this.size); return c; }

  // a canvas-sized picture -> the sharp band alone, at asset scale (a moving picture's frames)
  bandPicture(im) { const [x0, y0, x1, y1] = this.band; return cover(im, [pyRound((x1 - x0) * this.px), pyRound((y1 - y0) * this.px)]); }

  bandLayer(d, name, img, o = {}) {
    const [x0, y0, x1, y1] = this.band;
    return d.layer(name, x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2, { img, ...o });
  }
}

// opacity that is 0 at u <= u0 and 1 at u >= u1, as the two values iOS interpolates between (u = 0, u = 1): build_erin.ramp
export function ramp(u0, u1) { const a = 1 / (u1 - u0); return [-a * u0, a * (1 - u0)]; }

// Tilt values (-1 left .. +1 right) where the lock screen switches from one filled position to the next, and the tilt
// span of one switch. Each position owns an equal stretch around its own place, so the centre (0) is what you see at
// rest, and the outermost one is reached at about cfg.lens_range (pictures come sooner than a character's cut-in at cfg.range).
export function bounds(pos, cfg) {
  const wd = 2 * (cfg.lens_range || cfg.range) / (2 * Math.max(...pos.map(Math.abs), 1) + 1);
  return [pos.slice(1).map((b, i) => (pos[i] + b) / 2 * wd), cfg.sweep * wd];
}

// contents stepping through frames forever (what CAPlayground writes for a video layer; plays on iOS 27)
const loop = ({ srcs, dur }) => '<animations><animation type="CAKeyframeAnimation" calculationMode="linear" keyPath="contents" ' +
  `beginTime="1e-100" duration="${g(dur)}" removedOnCompletion="0" repeatCount="inf" repeatDuration="0" speed="1" timeOffset="0" autoreverses="0">` +
  '<values>' + srcs.map(n => `<CGImage src="assets/${n}"/>`).join('') + '</values></animation></animations>';

// An entry as layers covering the canvas: a still picture (canvas), or a moving one (app.js frames_(): the frames are
// the sharp band only, or inside a still only its rectangle; on iPad a still of its first frame with the blurred fill
// sits behind). Assets are named after prefix.
function entry(d, dev, nm, f, prefix) {
  const { W, H } = dev;
  if (!f.frames) return [d.layer(nm, W, H, W / 2, H / 2, { img: d.asset(`${prefix}.png`, png(f)) })];
  const anim = d.frames(prefix, f), still = [];
  if (f.rect) {                                                      // inside a still: that still, the frames on their rectangle
    const [x0, y0, x1, y1] = dev.band, bw = x1 - x0, bh = y1 - y0, [rx, ry, rw, rh] = f.rect;
    return [d.layer(`${nm} Still`, W, H, W / 2, H / 2, { img: d.asset(`${prefix}.jpg`, jpg(dev.picture(f.first))) }),
      d.layer(nm, rw * bw, rh * bh, x0 + (rx + rw / 2) * bw, y1 - (ry + rh / 2) * bh, { img: anim.srcs[0], anim })];      // layer y runs up
  }
  let edges = [];
  if (dev.band[1] > 0) {
    const base = dev.picture(f.first);
    still.push(d.layer(`${nm} Fill`, W, H, W / 2, H / 2, { img: d.asset(`${prefix}.jpg`, jpg(base)) }));
    edges = dev.edges(base).map(([c, y], i) => d.layer(`${nm} Edge${i}`, W, c.height / dev.px, W / 2, y, { img: d.asset(`${prefix}_e${i}.png`, png(c)) }));
  }
  return [...still, dev.bandLayer(d, nm, anim.srcs[0], { anim }), ...edges];
}

// Soft sweep: the leftmost entry as the base; every next one comes in from the right edge behind a soft edge (clear ->
// solid over bw) while the tilt goes over the switch span. A window carries it: the window moves with the tilt, the
// picture inside moves back by as much, so it stays put on screen (make_tendies.py's striped sweep). The soft edge is
// STEPS thin windows of rising opacity: a layer mask (an alpha gradient) showed a hard edge on an iPhone (2026-12-12).
export function lens(d, dev, frames, pos, cfg) {
  const { W, H } = dev;
  // entry j as layers covering the canvas: a still picture, or a moving one (frames: the sharp band only; on iPad a
  // still of its first frame with the blurred fill sits behind)
  const pics = (nm, j) => entry(d, dev, nm, frames[j], `lens_${j}`);
  // the soft edge's thin windows show a moving picture's first frame: a loop in every window (17 per picture) was too
  // much for an iPhone (2026-12-12); the edge is on screen only while the switch runs, the solid window keeps the loop
  const still = (nm, j) => frames[j].frames ? [d.layer(nm, W, H, W / 2, H / 2, { img: d.asset(`lens_${j}.jpg`, jpg(dev.picture(frames[j].first))) })] : pics(nm, j);
  const kids = pics('Lens 0', 0);
  if (frames.length === 1) return kids;
  const bw = SOFT * cfg.band * W;
  const [bs, S] = bounds(pos, cfg), m = (W + bw) / S;                // window speed, pt per unit tilt
  bs.forEach((b, j) => {
    const t1 = b - S / 2;                                              // the edge enters at the right side at this tilt
    const x0 = W + m * t1;                                             // left side of the window at tilt 0
    const ws = m * (1 - t1);                                           // solid part: still covers the canvas at tilt +1
    const nm = `Lens ${j + 1}`;
    const win = (tag, left, width, opacity = 1) => {                   // a clip window at `left` inside the holder; picture fixed on screen
      const inner = d.layer(`${nm} ${tag} In`, W, H, -(x0 + left) + W / 2, H / 2, { kind: 'CATransformLayer',
        children: (tag === 'Solid' ? pics : still)(`${nm} ${tag} Picture`, j + 1) });
      d.gyro(`${nm} ${tag} In`, 'x', 'transform.translation.x', -m, m, 'Background');
      return d.layer(`${nm} ${tag} Win`, width, H, left + width / 2, H / 2, { clip: true, opacity, children: [inner] });
    };
    // window i runs from step i to the solid part, so neighbours never share an edge (no hairline gaps); stacked, they
    // cover (i + 0.5) / STEPS of step i: c = 1 - (1 - a0)(1 - a1)..(1 - ai)
    const sw = bw / STEPS, c = i => (i + 0.5) / STEPS;
    const soft = Array.from({ length: STEPS }, (_, i) => win(`Soft ${i}`, i * sw, bw - i * sw, i ? 1 - (1 - c(i)) / (1 - c(i - 1)) : c(0)));
    const outer = d.layer(`${nm} Out`, bw + ws, H, x0 + (bw + ws) / 2, H / 2, { kind: 'CATransformLayer',
      children: [...soft, win('Solid', bw, ws)] });
    d.gyro(`${nm} Out`, 'x', 'transform.translation.x', m, -m, 'Background');
    kids.push(outer);
  });
  return kids;
}
// A character's lock screen as make_tendies.py builds it (assets/char/<id>/*.json tilt), changed on the site (2026-12-12,
// picked in char-drafts.html): the eyes-open picture fades in over the whole screen on either side, over FADE of tilt
// around T.eyes (not through 6pt strips; over the pictures' whole switch, 0.05..0.15, both eyes showed too long), and the
// cut-in's black bars come down right after it, BARS_SPEED times as fast, done at tilt T.done (was cfg.range).
// Tuned apart on phones (2026-12-12): with eyes 0.06 / done 0.14 an iPhone went too fast (0.1 / 0.2 still too), an
// Android phone a little too slow at 0.1 / 0.2. Android's numbers are scene tilt too; the app stretches them as it does the pictures' (RANGE).
export const FADE = 0.04, BARS_SPEED = 2.6, TIMING = { ios: { eyes: 0.14, done: 0.24 }, android: { eyes: 0.08, done: 0.17 } };
export function smooth(j, cfg, T = TIMING.ios) {
  const f = j.tilt, d = new Doc(), { W, H } = j, a = T.eyes - FADE / 2, S = FADE;
  d.n = f.n;                                                            // new ids after the fragment's
  const open = s => {                                                   // opacity 0 at s * tilt <= a, 1 at >= a + S
    d.gyro(`Tilt Open ${s}`, 'x', 'opacity', (-s - a) / S, (s - a) / S, 'Background');
    return d.layer(`Tilt Open ${s}`, W, H, W / 2, H / 2, { img: 'tilt_open.png', opacity: 0 });
  };
  const card = d.layer('Tilt Card', W, H, W / 2, H / 2, { clip: true,
    children: [d.layer('Tilt Closed', W, H, W / 2, H / 2, { img: 'tilt_closed.png' }), open(1), open(-1)] });
  const at = (lo, hi, t) => lo + (hi - lo) * (t + 1) / 2;
  const bars = f.parallax.filter(p => !p[0].startsWith('Tilt ')).map(([n, ax, kp, lo, hi, v]) => {
    const s = / P( |$)/.test(n) ? 1 : -1, u = t => s * (cfg.range + BARS_SPEED * (s * t - T.done));   // N: the mirror of P
    return [n, ax, kp, at(lo, hi, u(-1)), at(lo, hi, u(1)), v];
  });
  const assets = { 'tilt_open.png': [j.open], 'tilt_closed.png': [j.closed] };
  for (const n in f.assets) if (!/__tilt_(s\d+|closed)\.png$/.test(n)) assets[n] = f.assets[n];
  // the bars keep moving past done, BARS_SPEED times as far as they used to: their black and their edge's window run out
  // (at tilt ~0.76 on an iPhone the picture showed again). Four times as long, away from the band, they hold to tilt 1.
  const long = L => L.replace(/(name="Bar (Top|Bottom) [PN] (?:Black|Line Win)" bounds="0 0 [\d.]+ )([\d.]+)(" position="[\d.-]+ )([\d.-]+)/g,
    (_, a, side, h, b, y) => `${a}${g(4 * h)}${b}${g(+y + (side === 'Top' ? 1.5 : -1.5) * h)}`);
  return { n: d.n, layers: [card, ...f.layers.slice(1).map(long)], parallax: [...d.parallax, ...bars], props: f.props, assets };
}
// AOD veil: iOS draws the always-on clock white, so a light picture behind it buries it. In the sleep state only, the
// top of the screen darkens from the edge down and fades back to the picture below the clock, like a sky at dusk
// (2026-12-12). VEIL = its height in points from the top of an iPhone screen; a = darkness at the top.
export const VEIL = 340;
export function veil(a) {
  const c = canvas(4, 256), x = c.getContext('2d'), g = x.createLinearGradient(0, 0, 0, 256);
  for (let i = 0; i <= 16; i++) {                          // a down to the clock's bottom (~45%), then a smooth fade to clear
    const t = Math.min(Math.max((i / 16 - 0.45) / 0.55, 0), 1);
    g.addColorStop(i / 16, `rgba(0,0,0,${(a * (1 - t * t * (3 - 2 * t))).toFixed(4)})`);
  }
  x.fillStyle = g; x.fillRect(0, 0, 4, 256); return c;
}
const EDGE_FADE = 0.05;
export const SOFT = 1.6, STEPS = 16;            // soft edge width = SOFT * cfg.band * screen width (tilt-drafts.html "부드러운 쓸기")

const isCh = k => k.startsWith('ch:');

// The composition of one device as one document. One wallpaper, three states:
//   lock    pictures in up to five positions (one = fixed, several = lenticular), or one character alone (tilt)
//   unlock  swiping up fades the unlock entry in over the first fade_in of the swipe; a character plays its cut-in
//   home    optional picture for the home screen: comes in over the last stretch of the swipe (home_at .. 1)
//   aod     always-on display: one opaque picture shown only in the sleep state
// src: { cfg, target, model, lock: [{ pos, k, text: bake the text into this picture }], unlock, home, aod,
//        text: one fixed text layer above the lock screen, aodText: bake the text into the aod picture,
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
    for (const e of lock) frames.push((src.animated && await src.animated(e.k, dev, e.text)) || await still(e.k, false, e.text));
    layers = layers.concat(lens(d, dev, frames, lock.map(e => e.pos), cfg));
  }
  if (src.text) layers.push(dev.bandLayer(d, 'Text', d.asset('text.png', src.textPng)));
  if (src.text && src.licPng) {
    const [x, y, w, h] = UP_LIC;                                        // layer y runs up
    layers.push(d.layer('Text Upright', w * W, h * H, (x + w / 2) * W, (1 - y - h / 2) * H, { img: d.asset('text_up.png', src.licPng) }));
  }
  const fade = ramp(0, cfg.fade_in);
  if (src.unlock && isCh(src.unlock)) {
    const C = await src.character(src.unlock.slice(3));
    layers = layers.concat(d.splice(C.j.cutin, charBytes(C, C.j.cutin)));
  } else if (src.unlock) {
    layers.push(d.layer('Unlock Picture', W, H, W / 2, H / 2, { opacity: 0, img: d.asset('unlock.png', png(await still(src.unlock))) }));
    d.state('Unlock Picture', 'opacity', fade[0], fade[1], fade[0], 'Background');
  }
  if (src.home) {                                                       // pictures only; a moving one keeps moving
    const f = (src.animated && await src.animated(src.home, dev)) || await still(src.home);
    layers.push(d.layer('Home Picture', W, H, W / 2, H / 2, { opacity: 0, children: entry(d, dev, 'Home', f, 'home') }));
    const [lo, hi] = ramp(cfg.home_at, 1);
    d.state('Home Picture', 'opacity', lo, hi, lo, 'Background');
  }
  if (src.aod) {
    layers.push(d.layer('AOD', W, H, W / 2, H / 2, { opacity: 0, img: d.asset('aod.png', png(await still(src.aod, true, src.aodText))) }));
    d.state('AOD', 'opacity', 0, 0, 1, 'Background');
  }
  if (src.veil) {                                                       // layer y runs up: the top of the screen is H
    layers.push(d.layer('AOD Veil', W, VEIL, W / 2, H - VEIL / 2, { opacity: 0, img: d.asset('aod_veil.png', png(veil(src.veil))) }));
    d.state('AOD Veil', 'opacity', 0, 0, 1, 'Background');
  }
  return { doc: d, dev, caml: d.caml(layers, [], W, H) };
}
