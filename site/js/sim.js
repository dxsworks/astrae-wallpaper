// Rough CAML renderer on a 2D canvas: a port of gyro-wallpaper/tools/sim_caml.py.
// Draws what build.py / make_tendies.py emit: CALayer / CATransformLayer with bounds, position (anchor 0.5),
// static "scale(s, s, 1)", group opacity, backgroundColor, masksToBounds, contents images, lock/home/sleep states
// (linear in the swipe progress u) and tilt bindings (linear in tilt -1..1). Not a PosterBoard emulator.
const NS = 'http://www.apple.com/CoreAnimation/1.0';
const nums = s => (s || '').split(' ').map(Number);
const clamp = v => Math.min(1, Math.max(0, v));

function node(el) {
  const b = nums(el.getAttribute('bounds')), p = nums(el.getAttribute('position'));
  const m = /scale\(([-\d.e]+)/.exec(el.getAttribute('transform') || ''), kids = [...el.children];
  const ct = kids.find(e => e.localName === 'contents'), sub = kids.find(e => e.localName === 'sublayers');
  const bg = el.getAttribute('backgroundColor');
  return {
    name: el.getAttribute('name'), w: b[2], h: b[3], x: p[0], y: p[1], sc: m ? +m[1] : 1,
    op: +(el.getAttribute('opacity') ?? 1), clip: el.getAttribute('masksToBounds') === '1',
    color: bg ? `rgb(${nums(bg).slice(0, 3).map(v => Math.round(v * 255)).join(',')})` : null,
    img: ct ? ct.firstElementChild.getAttribute('src').split('/').pop() : null,
    kids: sub ? [...sub.children].map(node) : [],
  };
}

// layer strings (as Doc.layer returns them) -> drawable trees
export function parseLayers(xml) {
  const doc = new DOMParser().parseFromString(`<r xmlns="${NS}">${xml.join('')}</r>`, 'application/xml');
  return [...doc.documentElement.children].map(node);
}

// props: [layer, keyPath, lock, home, sleep, view], parallax: [layer, axis, keyPath, lo, hi, view]
export function bindings(props, parallax) {
  const P = new Map(), G = new Map();
  for (const [n, kp, lock, home, sleep] of props) P.set(n + '\n' + kp, [lock, home, sleep]);
  for (const [n, axis, kp, lo, hi] of parallax) (G.get(n) || G.set(n, []).get(n)).push([axis, kp, lo, hi]);
  return { props: P, par: G };
}

// a whole main.caml -> { W, H, layers, bind } (used to look at what the site itself assembled)
export function parseCaml(text) {
  const root = new DOMParser().parseFromString(text, 'application/xml').documentElement.firstElementChild;
  const style = [...root.children].find(e => e.localName === 'style'), groups = {};
  for (const grp of style.children)
    groups[grp.localName] = [...grp.children].map(d => Object.fromEntries([...d.children].map(c => [c.localName, c.getAttribute('value')])));
  const top = node(root);
  return {
    W: top.w, H: top.h, layers: top.kids,
    bind: bindings((groups.wallpaperPropertyGroups || []).map(v => [v.layerName, v.keyPath, +v.v_lock, +v.v_home, +v.v_sleep]),
      (groups.wallpaperParallaxGroups || []).map(v => [v.layerName, v.axis, v.keyPath, +v.mapMinTo, +v.mapMaxTo])),
  };
}

const pool = [];
function scratch(w, h) {
  const c = pool.pop() || document.createElement('canvas');
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } else c.getContext('2d').clearRect(0, 0, w, h);
  return c;
}

// o: { H: root height in pt, s: px per pt, ox, oy: canvas px of the root's top-left corner,
//      from, to: 'lock' | 'home' | 'sleep', u: progress between them, tilt: [x, y] }
// image(name) -> { img, crop: [x0, y0, x1, y1] | undefined } or null
export function render(ctx, layers, bind, image, o) {
  const idx = { lock: 0, home: 1, sleep: 2 }, a = idx[o.from || 'lock'], b = idx[o.to || 'home'], u = o.u || 0, tilt = o.tilt || [0, 0];
  const bottom = o.oy + o.H * o.s, cw = ctx.canvas.width, chh = ctx.canvas.height;
  const val = (n, kp, d) => { const v = bind.props.get(n + '\n' + kp); return v ? v[a] + (v[b] - v[a]) * u : d; };

  function draw(L, ctx, s0, ox, oy) {          // parent-local point p -> s0 * p + (ox, oy), y up
    const px = val(L.name, 'position.x', L.x), py = val(L.name, 'position.y', L.y), sc = val(L.name, 'transform.scale.xy', L.sc);
    let op = clamp(val(L.name, 'opacity', L.op)), tx = 0, ty = 0;
    for (const [axis, kp, lo, hi] of bind.par.get(L.name) || []) {
      const v = lo + (hi - lo) * ((axis === 'x' ? tilt[0] : tilt[1]) + 1) / 2;
      if (kp === 'opacity') op = clamp(v); else if (kp.endsWith('.x')) tx += v; else ty += v;
    }
    if (op <= 0) return;
    const s1 = s0 * sc, x0 = ox + s0 * (px + tx - sc * L.w / 2), y0 = oy + s0 * (py + ty - sc * L.h / 2);
    const bx = Math.round(o.ox + x0), bx1 = Math.round(o.ox + x0 + s1 * L.w), by = Math.round(bottom - y0 - s1 * L.h), by1 = Math.round(bottom - y0);
    const bw = bx1 - bx, bh = by1 - by, off = bx1 <= 0 || by1 <= 0 || bx >= cw || by >= chh;
    if (L.clip && (off || bw <= 0 || bh <= 0)) return;
    let c = ctx, group = null;
    if (op < 1 && L.kids.length) { group = scratch(cw, chh); c = group.getContext('2d'); c.imageSmoothingQuality = 'high'; }
    else c.globalAlpha = op;
    if (bw > 0 && bh > 0 && !off) {
      if (L.color) { c.fillStyle = L.color; c.fillRect(bx, by, bw, bh); }
      const im = L.img && image(L.img);
      if (im) im.crop ? c.drawImage(im.img, im.crop[0], im.crop[1], im.crop[2] - im.crop[0], im.crop[3] - im.crop[1], bx, by, bw, bh)
                      : c.drawImage(im.img, bx, by, bw, bh);
    }
    c.globalAlpha = 1;
    if (L.kids.length) {
      if (L.clip) { c.save(); c.beginPath(); c.rect(bx, by, bw, bh); c.clip(); }
      for (const k of L.kids) draw(k, c, s1, x0, y0);
      if (L.clip) c.restore();
    }
    if (group) { ctx.globalAlpha = op; ctx.drawImage(group, 0, 0); ctx.globalAlpha = 1; pool.push(group); }
  }
  for (const L of layers) draw(L, ctx, o.s, 0, 0);
}
