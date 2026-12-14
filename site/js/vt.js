// Moving pictures (assets/vt/, tools/fetch_vt.py): the game's animated illustrations, drawn here with the Spine runtime.
// Their idle animation loops (it ends in the pose it starts with); a separate blink, where a set has one, plays once
// per loop. Background-only loops some sets have (tens of seconds to minutes) are left out: the background stays put.
// Source space = the illustration's background rectangle at 1 px per Spine unit, y down from its top-left, so the
// picture code places and zooms a moving picture exactly like a still one (rects, fit()).
export const FPS = 30;                    // steps a second while settling the physics (warm); the file's frames a second is app.js fps
const BLINK_AT = 0.4;                     // where in the loop the blink plays
let ctx, renderer;
const sets = new Map(), glc = document.createElement('canvas');

// one script for every set: two loading at once (centre and home) added it twice, and the second spine's textures
// no longer knew the first one's context ("s.getContext is not a function")
let rt = null;
function runtime() {
  if (window.spine) return Promise.resolve();
  return rt = rt || new Promise((ok, err) => {
    const s = document.createElement('script'); s.src = 'vendor/spine-webgl.min.js';
    s.onload = ok; s.onerror = () => { rt = null; err(new Error('애니메이션을 그리는 도구를 불러오지 못했어요')); }; document.head.append(s);
  });
}

// a set: { data, idle, blink, dur, region: [x0, y0, x1, y1] (Spine units, y up), w, h }
export function load(id) {
  if (!sets.has(id)) {
    const p = (async () => {
      await runtime();
      if (!renderer) {
        ctx = new spine.ManagedWebGLRenderingContext(glc, { alpha: true, premultipliedAlpha: false, preserveDrawingBuffer: true });
        renderer = new spine.SceneRenderer(glc, ctx, true);
      }
      const am = new spine.AssetManager(ctx, `assets/vt/${id}/`);
      am.loadBinary('skeleton.skel'); am.loadTextureAtlas('skeleton.atlas');
      await am.loadAll();
      const data = new spine.SkeletonBinary(new spine.AtlasAttachmentLoader(am.require('skeleton.atlas'))).readSkeletonData(am.require('skeleton.skel'));
      const v = { data, idle: data.findAnimation('Idle'), blink: data.findAnimation('Blink') };
      v.dur = v.idle.duration;
      v.region = region(v);
      v.w = v.region[2] - v.region[0]; v.h = v.region[3] - v.region[1];
      v.safe = safe(v);
      return v;
    })();
    p.catch(() => sets.delete(id));
    sets.set(id, p);
  }
  return sets.get(id);
}

// The picture's rectangle: draw the first pose small with a clear background and keep the rows and columns that are
// (almost) fully opaque. Slot names don't tell it reliably: some sets split the background into strips or put the
// sky in a slot of its own, and long effect lines reach far outside the picture.
function region(v) {
  const sk = new spine.Skeleton(v.data); sk.setToSetupPose();
  v.idle.apply(sk, 0, 0, true, [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn); sk.updateWorldTransform(spine.Physics.reset);
  const off = new spine.Vector2(), size = new spine.Vector2(); sk.getBounds(off, size, []);
  const s = 600 / Math.max(size.x, size.y), w = Math.round(size.x * s), h = Math.round(size.y * s);
  const px = paint(sk, w, h, off.x + size.x / 2, off.y + size.y / 2, s, true);
  const opaque = (x, y) => px[((h - 1 - y) * w + x) * 4 + 3] > 250;          // readPixels rows go bottom-up
  const run = (n, full) => {                                                 // longest stretch of indices that are full
    let best = [0, -1], a = -1;
    for (let i = 0; i <= n; i++) { if (i < n && full(i)) { if (a < 0) a = i; } else if (a >= 0) { if (i - 1 - a > best[1] - best[0]) best = [a, i - 1]; a = -1; } }
    return best;
  };
  const cover = (n, f) => { let k = 0; for (let i = 0; i < n; i++) k += f(i); return k / n; };
  const [y0, y1] = run(h, y => cover(w, x => opaque(x, y)) > 0.6);
  const [x0, x1] = run(w, x => cover(y1 - y0 + 1, i => opaque(x, y0 + i)) > 0.98);
  const [ya, yb] = run(h, y => y >= y0 && y <= y1 && cover(x1 - x0 + 1, i => opaque(x0 + i, y)) > 0.98);
  if (x1 - x0 < 20 || yb - ya < 20) return [v.data.x, v.data.y, v.data.x + v.data.width, v.data.y + v.data.height];
  const ux = x => off.x + x / s, uy = y => off.y + size.y - y / s;            // pixel edges -> Spine units (y up)
  return [ux(x0 + 1), uy(yb), ux(x1), uy(ya + 1)].map(Math.round);           // one pixel in from each side
}

// how far in from each side of the region (Spine units: left, top, right, bottom) the picture stays opaque through
// the whole loop: poses every 1/16 of it drawn small with a clear background, the deepest uncovered edge kept
function safe(v) {
  const s = 600 / Math.max(v.w, v.h), w = Math.round(v.w * s), h = Math.round(v.h * s), cx = (v.region[0] + v.region[2]) / 2, cy = (v.region[1] + v.region[3]) / 2;
  const pl = player(v), n = Math.round(v.dur * FPS), every = Math.max(1, Math.round(n / 16)), m = [0, 0, 0, 0];
  const full = (px, a, b, row, i) => { let k = 0; for (let j = a; j <= b; j++) k += px[(row ? (h - 1 - i) * w + j : (h - 1 - j) * w + i) * 4 + 3] > 250; return k / (b - a + 1) > 0.98; };
  for (let i = 0; i < n; i++) {
    if (i % every === 0) {
      const px = paint(pl.sk, w, h, cx, cy, s, true);
      let t = 0; while (t < h / 4 && !full(px, 0, w - 1, true, t)) t++;
      let b = 0; while (b < h / 4 && !full(px, 0, w - 1, true, h - 1 - b)) b++;
      let l = 0; while (l < w / 4 && !full(px, t, h - 1 - b, false, l)) l++;
      let r = 0; while (r < w / 4 && !full(px, t, h - 1 - b, false, w - 1 - r)) r++;
      [l, t, r, b].forEach((x, k) => { m[k] = Math.max(m[k], x ? (x + 1) / s : 0); });
    }
    pl.step(v.dur / n);
  }
  return m.map((x, k) => Math.min(x, 0.05 * (k % 2 ? v.h : v.w)));        // a side that opens wide (an effect, not the background) is not chased
}

// a playing copy: step(dt) moves it on (physics included), so frames taken one loop after the start repeat seamlessly
export function player(v) {
  const sk = new spine.Skeleton(v.data), st = new spine.AnimationState(new spine.AnimationStateData(v.data));
  sk.setToSetupPose(); st.setAnimation(0, v.idle.name, true);
  let time = 0;
  const pl = {
    sk,
    step(dt) {
      time += dt; st.update(dt); st.apply(sk);
      if (v.blink) {        // past its end it is applied at the end, so the eyes are surely open again
        const tb = (time % v.dur) - BLINK_AT * v.dur;
        if (tb >= 0 && tb < v.blink.duration + 0.5) v.blink.apply(sk, 0, Math.min(tb, v.blink.duration), false, [], 1, spine.MixBlend.replace, spine.MixDirection.mixIn);
      }
      sk.update(dt); sk.updateWorldTransform(spine.Physics.update);
      return pl;
    },
  };
  return pl.step(0);
}
// the loop's first pose after one loop of settling (what a still of a moving picture shows)
export const rest = v => v.rest || (v.rest = warm(v));
export function warm(v) { const pl = player(v), n = Math.round(v.dur * FPS); for (let i = 0; i < n; i++) pl.step(v.dur / n); return pl; }

// skeleton sk drawn on the shared WebGL canvas (w x h), camera at (cx, cy) Spine units, s px per unit; clear = transparent
// background and its pixels returned, else black and alpha kept at 1 (semi-transparent effects would leave holes)
function paint(sk, w, h, cx, cy, s, clear = false) {
  if (glc.width !== w || glc.height !== h) { glc.width = w; glc.height = h; }
  const gl = ctx.gl, cam = renderer.camera;
  gl.viewport(0, 0, w, h); gl.colorMask(true, true, true, true);
  gl.clearColor(0, 0, 0, clear ? 0 : 1); gl.clear(gl.COLOR_BUFFER_BIT);
  if (!clear) gl.colorMask(true, true, true, false);
  cam.position.x = cx; cam.position.y = cy; cam.zoom = 1 / s; cam.viewportWidth = w; cam.viewportHeight = h; cam.update();
  renderer.begin(); renderer.drawSkeleton(sk, false); renderer.end();
  gl.colorMask(true, true, true, true);
  if (!clear) return null;
  const px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); return px;
}

// The pose over a still that has the picture inside it (a portrait picture made by extending a landscape one up and
// down): r = [x, y, w, h] of bg shown on V, at = where the moving picture's rectangle sits in bg (bg px). Its edges
// fade into bg over FADE of its height, except edges that lie on bg's own border; sat = CSS saturate() to match bg.
// Uses V.ctx's globalAlpha.
const FADE = 0.07, mk = document.createElement('canvas');
export function drawOver(v, pl, V, r, bg, at, sat = 1) {
  V.ctx.drawImage(bg, r[0], r[1], r[2], r[3], 0, 0, V.w, V.h);
  const q = at[2] / v.w, k = V.w / r[2];                                  // bg px per Spine unit, screen px per bg px
  paint(pl.sk, V.w, V.h, v.region[0] + (r[0] + r[2] / 2 - at[0]) / q, v.region[3] - (r[1] + r[3] / 2 - at[1]) / q, k * q);
  if (mk.width !== V.w || mk.height !== V.h) { mk.width = V.w; mk.height = V.h; }
  const m = mk.getContext('2d'), x = (at[0] - r[0]) * k, y = (at[1] - r[1]) * k, w = at[2] * k, h = at[3] * k, f = FADE * h;
  const edge = [at[0] > 1, at[1] > 1, at[0] + at[2] < bg.width - 1, at[1] + at[3] < bg.height - 1];   // left, top, right, bottom
  m.globalCompositeOperation = 'copy'; m.filter = sat !== 1 ? `saturate(${sat})` : 'none';      // as vivid as bg
  m.drawImage(glc, 0, 0); m.filter = 'none'; m.globalCompositeOperation = 'destination-in';
  const band = (a, b, fa, fb, vertical) => {                              // opaque from a to b, fading out over fa / fb beyond
    const g = vertical ? m.createLinearGradient(0, 0, 0, V.h) : m.createLinearGradient(0, 0, V.w, 0), n = vertical ? V.h : V.w;
    const at01 = p => Math.min(Math.max(p / n, 0), 1);
    g.addColorStop(0, '#0000'); g.addColorStop(at01(a), '#0000'); g.addColorStop(at01(a + fa), '#000');
    g.addColorStop(at01(b - fb), '#000'); g.addColorStop(at01(b), '#0000'); g.addColorStop(1, '#0000');
    m.fillStyle = g; m.fillRect(0, 0, V.w, V.h);
  };
  band(edge[1] ? y : -1e5, edge[3] ? y + h : 1e5, edge[1] ? f : 0, edge[3] ? f : 0, true);
  band(edge[0] ? x : -1e5, edge[2] ? x + w : 1e5, edge[0] ? f : 0, edge[2] ? f : 0, false);
  V.ctx.drawImage(mk, 0, 0);
  return [x, y, w, h];
}

// The region is the first pose's; some sets move their background during the loop (VT30004 sinks by about 1% half
// way), and a frame showing the region's edge then got black rows there: an upright iPad shows the band's top edge
// mid-screen as a line (2026-12-14). Drawing keeps r inside what stays covered all loop (v.safe), shrinking a rectangle
// that reaches past that a little about its centre.
function inside(v, r) {
  const [l, t, rr, b] = v.safe, W = v.w - l - rr, H = v.h - t - b, s = Math.min(1, W / r[2], H / r[3]), w = r[2] * s, h = r[3] * s;
  return [Math.min(Math.max(r[0] + (r[2] - w) / 2, l), v.w - rr - w), Math.min(Math.max(r[1] + (r[3] - h) / 2, t), v.h - b - h), w, h];
}
// the pose of pl onto V = { ctx, w, h }, showing source rectangle r = [x, y, w, h] (r has V's aspect)
export function draw(v, pl, V, r, alpha = 1) {
  r = inside(v, r);
  paint(pl.sk, V.w, V.h, v.region[0] + r[0] + r[2] / 2, v.region[3] - r[1] - r[3] / 2, V.w / r[2]);
  V.ctx.globalAlpha = alpha; V.ctx.drawImage(glc, 0, 0); V.ctx.globalAlpha = 1;
}
