// The screen: choose pictures / characters, place them, compose lock / swipe-up / home / AOD, preview, export.
import { parseLayers, bindings, render, parseCaml } from './sim.js';
import { Dev, assemble, canvas, png, smooth, TIMING, SOFT, VEIL, veil, UP_LIC, matched, melt } from './caml.js';
import { pack, zip } from './tendies.js';
import * as mine from './mine.js';
import * as vt from './vt.js';

const NAVY = [22, 30, 58], WHITE = [247, 249, 251], NAMES = { iphone: '아이폰', ipad: '아이패드', android: '안드로이드', androidpad: '태블릿' };
const CH_OPEN = 0.3;       // character as a still picture: eyes open, cut-in bands not in yet
const KEY = 'astrae-wallpaper:v1';
// the chip on the picture saying it can be moved, until it first is (then never again in this browser)
const HINT = 'astrae-wallpaper:moved';
let moved = (() => { try { return !!localStorage.getItem(HINT); } catch (e) { return false; } })();
const PLUS = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';
const CLOSE = '<i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></i>';
let cfg, tpl, target = 'iphone', art, ch = null, playing = false, aodView = false, chrome = true, busy = false;
// everything below is per device. A "key" is a picture id, or 'ch:<id>' for a character.
let model = {}, rects = { ipad: {}, iphone: {}, padv: {}, foldc: {}, foldm: {}, foldw: {} };            // rects[ck()][art] = [x, y, w, h] in source px (only pictures you moved)
// lock screen: three positions, [1] = centre (seen holding the phone still), [0] = tilted left, [2] = tilted right; null = empty.
// (Five felt greedy on an iPhone: iOS eases the tilt back to centre when you hold still, so the ends were hard to keep.)
// One picture = fixed, several = they change with the tilt. A character takes the centre and stands alone.
const lens = { ipad: Array(3).fill(null), iphone: Array(3).fill(null), padv: Array(3).fill(null), foldc: Array(3).fill(null), foldm: Array(3).fill(null), foldw: Array(3).fill(null) };
const unlock = { ipad: null, iphone: null, padv: null, foldc: null, foldm: null, foldw: null };                  // key shown while swiping up, or null = not used
const aod = { ipad: null, iphone: null, padv: null, foldc: null, foldm: null, foldw: null };                     // key for the always-on display, or null = same as the lock screen
const home = { ipad: null, iphone: null, padv: null, foldc: null, foldm: null, foldw: null };                    // picture for the home screen (comes in at the end of the swipe), or null
const lite = { ipad: '0.85', iphone: '1', android: '1', androidpad: '0.85' };                   // moving pictures' frame size (상 1, 중 0.85, 하 2/3): full size ran an iPad wallpaper out of memory (JetsamEvent)
const fps = { ipad: '15', iphone: '30', android: '30', androidpad: '15' };      // moving pictures' frames a second, per device; 30 = twice the file (12s at 30, 360 frames, played on an iPhone)
const fk = () => fd ? 'android' : pv ? 'androidpad' : mt();         // the upright tablet shares the tablet's 화질 and fps, a foldable the phone's
// Android phones get their own sizes (the picture is made at the phone's size; the app fills the screen with it and cuts
// what is over). ppi only sets the preview's real size next to the others.
// By ratio only: a phone with a higher resolution (QHD+) draws the 1080 picture a little bigger, and most of them ship at FHD+.
// Android tablets: most are 16:10, some 3:2 (landscape like the iPad sizes).
const ANDROID = { android: { '1080x2340': '19.5:9', '1080x2400': '20:9', '1080x2520': '21:9' }, androidpad: { '2560x1600': '16:10', '2400x1600': '3:2' }, padv: { '1600x2560': '16:10', '1600x2400': '3:2' } };
const PPI = { '1080x2340': 411, '1080x2400': 393, '1080x2520': 397, '2560x1600': 274, '2400x1600': 258, '1600x2560': 274, '1600x2400': 258 };
// The tablet tab seen upright (pv): a composition of its own from the phone pictures, kept as 'padv' and drawn with the
// iPhone's rules (target 'iphone'). The app shows it whenever the tablet stands; lying down, the landscape one.
let pv = false;
// Foldables (Galaxy Z Fold), picked in the Android tab's list: model -> [name, cover screen, main screen, their inches].
// One file holds both screens, each a composition of its own, both filled by hand: 'foldc' the cover (the phone's
// pictures and rules), the main 'foldm', or 'foldw' where it is wider than tall (Fold8: the tablet's pictures and rules,
// target 'ipad'). fd = the one on screen ('c' cover / 'm' main), '' = not a foldable. Text layers: extract_assets.fold_text.
const FOLD = { f8: ['Z 폴드8', '1248x1972', '2448x1848', 5.5, 7.6], f8u: ['Z 폴드8 울트라', '1080x2520', '2256x2504', 6.5, 8], f7: ['Z 폴드7', '1080x2520', '1968x2184', 6.5, 8],
  f6: ['Z 폴드6', '968x2376', '1856x2160', 6.3, 7.6], f5: ['Z 폴드4 · 5', '904x2316', '1812x2176', 6.2, 7.6], f3: ['Z 폴드2 · 3', '832x2268', '1768x2208', 6.2, 7.6], f1: ['폴드 (1세대)', '720x1680', '1536x2152', 4.6, 7.3] };
let fd = '', fold = { on: false, side: 'c', model: 'f8' };       // fold: the Android tab's choice, kept while you are on another tab
const wideMain = () => { const [w, h] = FOLD[fold.model][2].split('x'); return +w > +h; };
const foldKey = s => s === 'c' ? 'foldc' : wideMain() ? 'foldw' : 'foldm';
function toFold(s) {                   // onto a side of the foldable ('' = off it)
  fd = s; [, model.foldc, model.foldm] = FOLD[fold.model];
  if (s) { fold.side = s; target = s === 'm' && wideMain() ? 'ipad' : 'iphone'; }
}
// a device with two screens to fill (tablet lying / standing, foldable closed / open): the second one, its key and name
const two = () => !!fd || pv || mt() === 'androidpad', up = () => fd ? fd === 'm' : pv;
const sideKey = v => fd ? foldKey(v ? 'm' : 'c') : v ? 'padv' : 'ipad', sideName = v => fd ? (v ? '펼친' : '접은') : v ? '세로' : '가로';
const both = () => fd ? '폴드는 접은 화면과 펼친 화면을' : '태블릿은 가로와 세로를';
const tk = () => fd ? 'fold' : pv ? 'padv' : target;           // whose text layers
const ck = () => fd ? foldKey(fd) : pv ? 'padv' : target;                        // whose composition the slots, positions and switches belong to
const flip = s => s.split('x').reverse().join('x');
let andr = false;                                              // the Android tabs: the iPhone's / iPad's composition as the Android app's file
const mt = () => fd ? 'fold' + fd : pv ? 'padv' : AND() ? (target === 'iphone' ? 'android' : 'androidpad') : target;       // the tab: whose model list, frame size, frames a second
const models = () => fd ? { [model.foldc]: 1, [model.foldm]: 1 } : ANDROID[mt()] || cfg.models[target];
const text = { ipad: {}, iphone: {}, padv: {}, foldc: {}, foldm: {}, foldw: {} };                        // title and lines per picture: key -> false when turned off
const imgs = {}, ovs = {}, chars = new Map(), $ = id => document.getElementById(id);
const cv = $('cv'), view = c => ({ ctx: c.getContext('2d', { willReadFrequently: true }), w: c.width, h: c.height });
const load = src => new Promise((ok, err) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => err(new Error(src + ' 을(를) 불러오지 못했어요')); i.src = src; });
const size = () => model[mt()].split('x').map(Number);
// The preview loads each picture at half size first (assets/art_s, tools/lite_art.py): its width/height are set to the
// full picture's so every position stays in full-size pixels, and blit() scales the cut to the pixels it really has.
// The full one comes when the preview is drawn bigger than the half holds, and always for the files (hi).
let liteSizes = {}, hi = false;
const blit = (x, im, sx, sy, sw, sh, ...d) => { const f = (im.naturalWidth || im.width) / im.width; x.drawImage(im, sx * f, sy * f, sw * f, sh * f, ...d); };
const isLite = im => im && im.naturalWidth && im.naturalWidth < im.width;
const sharpening = new Set();
function sharpen(k) {
  if (sharpening.has(k)) return; sharpening.add(k);
  load(`assets/art/${k}.webp`).then(im => { if (isLite(imgs[k])) { imgs[k] = im; show(); } }, () => {}).finally(() => sharpening.delete(k));
}
const isCh = k => typeof k === 'string' && k.startsWith('ch:');
const cur = () => ch ? 'ch:' + ch : art;                      // what the canvas shows now
const artOf = k => cfg.arts.find(a => a.id === k);
const nameOf = k => !k ? '' : isCh(k) ? (cfg.chars.find(c => c.id === k.slice(3)) || {}).name || k : (artOf(k) || {}).label || k;
const thumbOf = k => isCh(k) ? `assets/thumb/ch_${k.slice(3)}.jpg` : (artOf(k) || {}).thumb || `assets/thumb/${k}.jpg`;
const chOf = k => isCh(k) ? k.slice(3) : null;
const C = k => chars.get(target + chOf(k)).data;              // a loaded character on this device
const filled = () => lens[ck()].map((k, i) => k && { k, p: i - 1 }).filter(Boolean);       // p = position, -1 .. +1
const on = k => text[ck()][k] !== false;                    // this picture carries the title and lines
// every lock picture has it on: one text layer above the lock screen that stays put; otherwise each picture carries its own
const fixedText = () => { const F = filled(); return F.length ? F.every(f => on(f.k)) : on(cur()); };
const baked = k => !fixedText() && on(k);
const resting = () => filled().sort((a, b) => Math.abs(a.p) - Math.abs(b.p))[0];             // the entry seen at rest
// Once a character is on the lock screen the whole wallpaper belongs to that character: no other one anywhere.
function clash(k, toNormal) {
  const c = chOf(k); if (!c) return false;
  const others = keys => keys.map(chOf).some(x => x && x !== c);
  return toNormal ? others([...lens[ck()], unlock[ck()], aod[ck()]]) : others(lens[ck()]);
}
const here = a => !a.only || a.only === target;               // some pictures are for one device only
const known = k => isCh(k) ? cfg.chars.some(c => c.id === k.slice(3)) : cfg.arts.some(a => a.id === k);

// ---- the composition lives in this browser
function save() {
  try { localStorage.setItem(KEY, JSON.stringify({ rv: 2, target, pv, fd, fold, model, rect: rects, lenticular: lens, unlock, aod, home, text, lite, fps, android: andr, file: $('ios').value })); } catch (e) {}
}
// Android: a live wallpaper app (android/) that loads a composition file. Lock screen and home screen only: Android does
// not tell a wallpaper how far the swipe up has gone, and draws its own always-on display.
const AND = () => andr;
const HAS_AOD = () => target === 'iphone' && !AND();          // iPads have no always-on display: no AOD slot or preview there
function restore() {
  let j; try { j = JSON.parse(localStorage.getItem(KEY)); } catch (e) {}
  if (!j) return;
  if (j.target in cfg.models) target = j.target;
  if ([...$('ios').options].some(o => o.value === j.file)) $('ios').value = j.file;
  if (j.android || j.file === 'android') andr = true;           // Android was a file choice before it was a tab
  for (const t in cfg.models) {
    if (j.model && j.model[t] in cfg.models[t]) model[t] = j.model[t];
    for (const [id, r] of Object.entries((j.rect || {})[t] || {})) if (known(id) && Array.isArray(r) && r.length === 4 && r.every(Number.isFinite)) rects[t][id] = j.rv === 2 || isCh(id) ? r : r.map(v => v * (artOf(id).up || 1));   // saved before the pictures got bigger (hd_art.py)
    const L = ((j.lenticular || {})[t] || []).map(k => k && known(k) ? k : null);
    if (L.length === 3) lens[t] = L;
    else if (L.length === 5) lens[t] = [L[1] || L[0], L[2], L[3] || L[4]];     // saved with five slots: the inner picture of each side, else the outer
    lens[t] = lens[t].map((k, i) => i !== 1 && k && (artOf(k) || {}).vt ? null : k);   // moving pictures only in the centre (side ones ran out of memory on an iPhone)
    for (const [o, v] of [[unlock, (j.unlock || {})[t]], [aod, (j.aod || {})[t]], [home, (j.home || {})[t]]]) o[t] = v && known(v) ? v : null;
    if (isCh(home[t])) home[t] = null;
    if ((artOf(aod[t]) || {}).vt) aod[t] = null;                // the always-on display is one still picture
    const T = (j.text || {})[t];
    if (T === false) { for (const k of [...lens[t], aod[t]]) if (k) text[t][k] = false; }      // saved when it was one switch for all (braces: the else below was the inner if's)
    else if (T && typeof T === 'object') for (const k in T) if (T[k] === false && known(k)) text[t][k] = false;
    aod.ipad = null;
    const q = { 0.5: '0.667', 0.8: '0.85' }[(j.lite || {})[t]] || (j.lite || {})[t];      // 하 was 1/2 at first, 중 0.8
    if (['1', '0.85', '0.667'].includes(q)) lite[t] = q;
  }
  for (const P of ['padv', 'foldc', 'foldm', 'foldw']) {
    const ok = k => k && known(k) ? k : null;
    for (const [id, r] of Object.entries((j.rect || {})[P] || {})) if (known(id) && Array.isArray(r) && r.length === 4 && r.every(Number.isFinite)) rects[P][id] = r;
    const L = ((j.lenticular || {})[P] || []).map(ok);
    if (L.length === 3) lens[P] = L.map((k, i) => i !== 1 && k && (artOf(k) || {}).vt ? null : k);
    home[P] = isCh((j.home || {})[P]) ? null : ok((j.home || {})[P]);
    for (const k in (j.text || {})[P] || {}) if (j.text[P][k] === false && known(k)) text[P][k] = false;
  }
  if (j.pv && andr && target === 'iphone') pv = true;
  if (j.fold && j.fold.model in FOLD) fold = { on: !!j.fold.on, side: j.fold.side === 'm' ? 'm' : 'c', model: j.fold.model };
  if (j.fd && andr && fold.on && !pv) toFold(fold.side);
  for (const t in fps) if (['15', '30'].includes((j.fps || {})[t])) fps[t] = j.fps[t];
  for (const t in ANDROID) {
    if (['1', '0.85', '0.667'].includes((j.lite || {})[t])) lite[t] = j.lite[t];
    if (j.model && j.model[t] in ANDROID[t]) model[t] = j.model[t];
  }
}
const changed = () => { save(); show(); };

async function init() {
  cfg = await (await fetch('assets/config.json')).json();
  for (const t in cfg.models) model[t] = Object.keys(cfg.models[t])[0];
  for (const t in ANDROID) model[t] = Object.keys(ANDROID[t])[0];
  for (const p of await mine.list()) cfg.arts.push(own(p));
  // moving pictures (vt.js): placed like pictures, loop in the preview and in the wallpaper file
  // On a phone, where a still has a portrait version that holds the landscape picture (bg, extended up and down), the
  // moving picture plays inside that still at `at` (tools/match_vt.py); the landscape one stays for the iPad.
  for (const v of await fetch('assets/vt/list.json').then(r => r.ok ? r.json() : [], () => []))
    if (v.bg && artOf(v.bg)) cfg.arts.push(
      { id: v.id, label: v.label, vt: v.id, thumb: `assets/vt/${v.id}/thumb.jpg`, only: 'ipad', fx: (artOf(v.still) || {}).fx, vbg: v.bg, vat: v.at, vsat: v.sat },
      { id: v.id + 'v', label: v.label, vt: v.id, bg: v.bg, at: v.at, sat: v.sat, thumb: `assets/thumb/${v.bg}.jpg`, only: 'iphone' });
    else cfg.arts.push({ id: v.id, label: v.label, vt: v.id, thumb: `assets/vt/${v.id}/thumb.jpg`, fx: (artOf(v.still) || {}).fx });
  [vpair, liteSizes] = await Promise.all(['assets/vpair.json', 'assets/art_s/sizes.json'].map(u => fetch(u).then(r => r.ok ? r.json() : {}, () => ({}))));
  restore();
  model.padv = flip(model.androidpad); toFold(fd);
  art = cfg.arts.find(here).id;
  arts();
  $('targets').innerHTML = [...['iphone', 'ipad'].filter(t => t in cfg.models), 'android', 'androidpad'].map(t => `<button data-t="${t}">${NAMES[t]}</button>`).join('');
  document.querySelectorAll('[data-t]').forEach(b => b.onclick = () => { stop(); const t = b.dataset.t; andr = t.startsWith('android'); pv = false; target = { android: 'iphone', androidpad: 'ipad' }[t] || t; toFold(t === 'android' && fold.on ? fold.side : ''); aodView = false; if (!here(artOf(art))) art = cfg.arts.find(here).id; changed(); });
  if (cfg.chars.length) {
    $('charBox').hidden = false;
    $('chars').innerHTML = cfg.chars.map(c => `<button data-c="${c.id}" title="${c.name}"><img src="assets/thumb/ch_${c.id}.jpg" alt="${c.name}" loading="lazy"></button>`).join('');
    document.querySelectorAll('[data-c]').forEach(b => b.onclick = () => { stop(); ch = ch === b.dataset.c ? null : b.dataset.c; $('swipe').value = 1; show(); });
  }
  await show();
}

// ---- your own pictures (mine.js): + first, then yours (newest first), then the site's
const own = p => ({ id: p.id, label: '내 사진', auto: true, mine: true, src: URL.createObjectURL(p.blob), thumb: URL.createObjectURL(p.thumb) });
function arts() {
  const btn = a => `<button data-a="${a.id}" title="${a.label}"><img src="${thumbOf(a.id)}" alt="${a.label}" loading="lazy">` +
    (a.mine ? `<i class="del" data-del="${a.id}" role="button" tabindex="0" title="내 사진 지우기" aria-label="내 사진 지우기">${CLOSE.slice(3, -4)}</i>` : '') + '</button>';
  $('arts').innerHTML = `<button id="addArt" class="add" title="내 사진 넣기 · 이 브라우저에만 저장돼요" aria-label="내 사진 넣기">${PLUS}</button>` +
    [...cfg.arts.filter(a => a.mine).reverse(), ...cfg.arts.filter(a => !a.mine && !a.vt)].map(btn).join('');
  $('vts').innerHTML = cfg.arts.filter(a => a.vt).map(btn).join(''); $('vtBox').hidden = !$('vts').children.length;
  $('addArt').onclick = () => $('file').click();
  document.querySelectorAll('[data-a]').forEach(b => b.onclick = () => { stop(); ch = null; art = b.dataset.a; show(); });
  document.querySelectorAll('[data-del]').forEach(b => b.onclick = b.onkeydown = e => {
    if (e.type === 'keydown' && e.key !== 'Enter' && e.key !== ' ') return;
    e.stopPropagation(); e.preventDefault(); drop(b.dataset.del);
  });
}
function drop(id) {          // take one of your pictures out of the list and out of every slot
  if (!confirm('이 사진을 목록과 구성에서 지울까요?')) return;
  const a = artOf(id); cfg.arts.splice(cfg.arts.indexOf(a), 1); URL.revokeObjectURL(a.src); URL.revokeObjectURL(a.thumb); delete imgs[id];
  for (const t in rects) {
    delete rects[t][id]; delete text[t][id]; lens[t] = lens[t].map(k => k === id ? null : k);
    for (const o of [unlock, aod, home]) if (o[t] === id) o[t] = null;
  }
  if (art === id) art = cfg.arts.find(here).id;
  mine.remove(id); arts(); changed();
}
$('file').onchange = async e => {
  const files = [...e.target.files]; e.target.value = '';
  for (const f of files) {
    try {
      status('사진 불러오는 중...', true);
      const p = await mine.add(f); cfg.arts.push(own(p)); stop(); ch = null; art = p.id;
      status(p.kept ? '' : '사진을 이 브라우저에 저장하지 못했어요. 새로고침하면 사라져요');
    } catch (err) { status(err.message); }
  }
  arts(); show();
};

// one tile = one place in the composition: empty (+ puts what is on screen there) or filled (click removes it)
function tile(k, attr, mid) {       // mid = the centre position of the lock screen
  return k ? `<button class="tile full${mid ? ' mid' : ''}" ${attr} title="${nameOf(k)} · 누르면 빠져요" aria-label="${nameOf(k)} 빼기"><img src="${thumbOf(k)}" alt="">${CLOSE}</button>`
           : `<button class="tile${mid ? ' mid' : ''}" ${attr} title="지금 보는 것 넣기" aria-label="지금 보는 것 넣기">${PLUS}</button>`;
}
// the tablet's other side next to this one, to see both: its lock pictures and home, small; a press goes there
function other(up) {
  const key = sideKey(up), L = lens[key], n = L.filter(Boolean).length, s = sideName(up);
  const mini = (k, mid) => `<span class="tile${mid ? ' mid' : ''}${k ? ' full' : ''}">${k ? `<img src="${thumbOf(k)}" alt="">` : ''}</span>`;
  return `<button class="other ${up ? 'after' : 'before'}" data-go="${up ? 'v' : 'h'}" title="${n ? `${s} 화면: ${L.filter(Boolean).map(nameOf).join(', ')}` : `${s} 화면: 비어 있음. ${both()} 둘 다 채워야 파일을 만들 수 있어요`} · 누르면 ${s} 화면으로 가요">` +
    `<div class="rl" data-short="${s}">${s} 화면<span>${n ? `그림 ${n}장` : '비어 있음'}</span></div>` +
    `<div class="tiles">${L.map((k, i) => mini(k, i === 1)).join('')}<i class="osep"></i>${mini(home[key])}</div></button>`;
}
function marks() {
  document.querySelectorAll('[data-t]').forEach(b => b.classList.toggle('on', b.dataset.t === (fd ? 'android' : pv ? 'androidpad' : mt())));
  $('orient').hidden = !two(); $('copyO').hidden = !two() || !!fd; $('orient').title = `${both()} 둘 다 채워야 파일을 만들 수 있어요`;
  $('orient').querySelectorAll('button').forEach(b => { const v = b.dataset.o === 'v'; b.classList.toggle('on', v === up()); b.textContent = fd ? sideName(v) + ' 화면' : sideName(v); });
  $('copyO').textContent = pv ? '가로 설정 불러오기' : '세로 설정 불러오기'; $('copyO').title = pv ? '가로 화면의 그림·위치·문구를 세로로 가져와요(핸드폰 그림으로 바꿔서)' : '세로 화면의 그림·위치·문구를 가로로 가져와요';
  document.querySelectorAll('[data-a]').forEach(b => {
    b.classList.toggle('on', !ch && b.dataset.a === art);
    b.hidden = !here(artOf(b.dataset.a));
    const has = b.dataset.a in rects[ck()], dot = b.querySelector('.dot');
    if (has && !dot) b.insertAdjacentHTML('beforeend', '<span class="dot" title="위치를 맞춘 그림"></span>'); if (!has && dot) dot.remove();
  });
  document.querySelectorAll('[data-c]').forEach(b => b.classList.toggle('on', b.dataset.c === ch));
  const ms = fd ? ANDROID.android : models(), phoneTab = !!fd || mt() === 'android';      // the Android tab's list ends in 폴드, which opens the list of foldables beside it
  $('model').hidden = Object.keys(ms).length < 2;
  $('model').innerHTML = Object.entries(ms).map(([k, v]) => `<option value="${k}" ${!fd && k === model[mt()] ? 'selected' : ''} title="${k.replace('x', '×')}">${v}</option>`).join('') +
    (phoneTab ? `<option value="fold" ${fd ? 'selected' : ''} title="갤럭시 Z 폴드: 접은 화면과 펼친 화면을 따로 꾸며요">폴드</option>` : '');
  $('fold').hidden = !fd;
  $('fold').innerHTML = Object.entries(FOLD).map(([k, v]) => `<option value="${k}" ${k === fold.model ? 'selected' : ''} title="접은 화면 ${v[1].replace('x', '×')} · 펼친 화면 ${v[2].replace('x', '×')}">${v[0]}</option>`).join('');
  $('charName').textContent = ch ? nameOf('ch:' + ch) : '';
  // composition
  const L = lens[ck()], F = L.filter(Boolean), own = chOf(F.find(isCh));     // own = the character that has the lock screen
  document.querySelectorAll('[data-c]').forEach(b => { b.classList.toggle('off', !!own && b.dataset.c !== own); });
  $('textOn').checked = on(cur());
  $('howto').hidden = F.length > 0;
  $('howto').textContent = two() ? `그림을 고르고 + 칸을 누르면 들어가요. ${both()} 둘 다 채워야 해요` : '그림을 고르고 + 칸을 누르면 들어가요';                              // until the lock screen has a picture: how to put one in
  const moving = [...F, home[ck()], cur()].some(k => k && (artOf(k) || {}).vt);
  $('lite').hidden = !moving; $('lite').value = lite[fk()];
  $('fps').hidden = !moving; $('fps').value = fps[fk()];
  const how = !F.length ? '비어 있음' : own ? '영지선언 · 기울이면 눈을 떠요' :F.length === 1 ? '그림 1장 · 고정' : `그림 ${F.length}장 · 기울이면 바뀌어요`;
  const tab = two(), side = tab ? sideName(up()) + ' ' : '';
  $('roles').innerHTML = (tab && up() ? other(false) : '') +
    `<div><div class="rl" data-short="${side}잠금">${side}잠금화면<span>${how}</span></div><div class="tiles" title="왼쪽으로 기울였을 때 ← 가운데 → 오른쪽으로 기울였을 때">` +
    L.map((k, i) => k ? tile(k, `data-s="${i}"`, i === 1) : own ? '<span class="tile ghost"></span>' : tile(null, `data-add="${i}"`, i === 1)).join('') +
    `</div></div>` +
    (AND() ? '' : `<div><div class="rl" data-short="밀어 올림">밀어 올릴 때</div><div class="tiles" title="${unlock[ck()] ? nameOf(unlock[ck()]) : '안 씀'}">${tile(unlock[ck()], 'data-role="unlock"')}</div></div>`) +
    `<div><div class="rl" data-short="${side}홈">${side}홈 화면${home[ck()] ? '' : `<span>${AND() ? '잠금화면 가운데 그림' : unlock[ck()] ? '밀어 올릴 때 그대로' : '잠금화면 그대로'}</span>`}</div><div class="tiles" title="${home[ck()] ? nameOf(home[ck()]) : AND() ? '비워 두면 잠금화면 가운데 그림이 홈 화면에 나와요' : '비워 두면 앞의 화면이 홈 화면에 그대로 남아요'}">${tile(home[ck()], 'data-role="home"')}</div></div>` +
    (HAS_AOD() ? `<div><div class="rl" data-short="AOD">꺼진 화면 (AOD)</div><div class="tiles" title="${aod[ck()] ? nameOf(aod[ck()]) : '잠금화면과 같게'}">${tile(aod[ck()], 'data-role="aod"')}</div></div>` : '') +
    (tab && !up() ? other(true) : '');
  document.querySelectorAll('[data-go]').forEach(b => b.onclick = () => $('orient').querySelector(`[data-o="${b.dataset.go}"]`).click());
  document.querySelectorAll('[data-s]').forEach(b => b.onclick = () => { L[+b.dataset.s] = null; changed(); });
  document.querySelectorAll('[data-add]').forEach(b => b.onclick = () => {
    const k = cur();
    if (L.includes(k)) return status('이미 잠금화면에 들어 있어요');
    if (isCh(k)) {       // a character goes to the centre and has the lock screen to itself
      if (F.length) return status('영지선언은 잠금화면을 혼자 써요. 잠금화면 칸을 먼저 비워 주세요');
      if (clash(k, true)) return status('밀어 올릴 때·꺼진 화면에 다른 영지선언이 있어요. 먼저 빼 주세요');
      L[1] = k;
    } else if (+b.dataset.add !== 1 && (artOf(k) || {}).vt) return status('애니메이션은 잠금화면 가운데 칸과 홈 화면에만 넣을 수 있어요');
    else L[+b.dataset.add] = k;
    status(''); changed();
  });
  document.querySelectorAll('[data-role]').forEach(b => b.onclick = () => {
    const o = { aod, unlock, home }[b.dataset.role];
    if (!o[ck()] && o === home && isCh(cur())) return status('홈 화면에는 일러스트와 애니메이션만 넣을 수 있어요');
    if (!o[ck()] && o === aod && (artOf(cur()) || {}).vt) return status('애니메이션은 꺼진 화면(AOD)에 넣을 수 없어요. 꺼진 화면에서는 움직이지 않아요');
    if (!o[ck()] && o === unlock && (artOf(cur()) || {}).vt) return status('애니메이션은 밀어 올릴 때 칸에 넣을 수 없어요. 잠금화면 가운데 칸과 홈 화면에서 움직여요');
    if (!o[ck()] && clash(cur(), false)) return status('잠금화면에 영지선언이 있으면 다른 영지선언은 넣을 수 없어요');
    o[ck()] = o[ck()] ? null : cur(); status(''); changed();
  });
  // which view controls apply to what is on screen
  const edit = !ch && !playing;
  $('zoomBox').hidden = $('reset').hidden = !edit; $('textBox').hidden = playing;
  if (!HAS_AOD()) aodView = false;
  $('swipeBox').hidden = !(playing ? (unlock[ck()] && !AND() || home[ck()]) && !aodView : ch);
  $('swipeLabel').textContent = playing ? (AND() ? '잠금 해제' : '밀어 올리기') : '컷인 진행';
  $('guide').href = 'guide.html?doc=' + (AND() ? 'android' : { ios27: 'erosion', ios26: 'nugget' }[$('ios').value]);
  $('ios').hidden = AND(); document.body.dataset.file = AND() ? 'android' : $('ios').value;      // device.js reads which file
  $('tendies').title = AND() ? '잠금화면·홈 화면 구성을 Android 앱이 읽는 구성 파일(.zip)로 받아요' : '잠금화면·밀어 올릴 때·꺼진 화면 구성을 효과가 들어간 배경화면 파일(.tendies)로 받아요';
  $('tiltBox').hidden = !(playing && !aodView && (F.length > 1 || own));
  $('aodView').hidden = !playing || !HAS_AOD(); $('aodView').classList.toggle('on', aodView);
  $('chrome').classList.toggle('on', chrome); cv.classList.toggle('device', chrome);
  cv.classList.toggle('fixed', !edit);
  $('hint').hidden = !edit || moved;
  $('tendies').disabled = busy; $('tendies').textContent = busy ? '만드는 중...' : '배경화면 파일 만들기';
  $('what').textContent = playing ? (aodView ? '미리보기 · 꺼진 화면' : '미리보기 · 잠금화면') : '';
}

// ---- loading
// A character on this device: its scenes (assets/char/<id>/<ph|pad>.json) and their pictures
function character(id) {
  const key = target + id;
  if (!chars.has(key)) {
    const e = { data: null };
    e.ready = (async () => {
      const j = await (await fetch(`assets/char/${id}/${target === 'iphone' ? 'ph' : 'pad'}.json`)).json();
      j.android = smooth(j, cfg, TIMING.android);                      // eyes and cut-in timed apart for Android (caml.js)
      j.tilt = smooth(j, cfg);
      const files = new Set([j.closed, j.open, ...[j.tilt, j.cutin].flatMap(f => Object.values(f.assets).map(a => a[0]))]);
      const im = new Map(await Promise.all([...files].map(async f => [f, await load('assets/char/' + f)])));
      const scene = f => ({ layers: parseLayers(f.layers), bind: bindings(f.props, f.parallax),
        image: n => { const a = f.assets[n]; return a ? { img: im.get(a[0]), crop: a[1] } : null; } });
      return e.data = { j, image: f => im.get(f), tilt: scene(j.tilt), android: scene(j.android), cutin: scene(j.cutin) };
    })();
    e.ready.catch(() => chars.delete(key));
    chars.set(key, e);
  }
  return chars.get(key).ready;
}
const pend = new Map();
function need(k) {           // load whatever a key needs to be drawn (once: a hover may have started it)
  if (!k) return;
  const key = hi + k; if (!pend.has(key)) pend.set(key, need1(k).finally(() => pend.delete(key)));
  return pend.get(key);
}
async function need1(k) {
  if (isCh(k)) await character(k.slice(3));
  else if (!imgs[k] || hi && isLite(imgs[k])) {
    const a = artOf(k) || {};
    if (a.bg) { const [v, im] = await Promise.all([vt.load(a.vt), load(`assets/art/${a.bg}.webp`)]); imgs[k] = { width: im.width, height: im.height, vt: v, bg: im, at: a.at, sat: a.sat }; }
    else if (a.vt) { const v = await vt.load(a.vt); imgs[k] = { width: v.w, height: v.h, vt: v }; }      // size is all fit() needs
    else if (!a.src && !hi && liteSizes[k]) { const im = await load(`assets/art_s/${k}.webp`); [im.width, im.height] = liteSizes[k]; if (!imgs[k]) imgs[k] = im; }
    else imgs[k] = await load(a.src || `assets/art/${k}.webp`);
  }
}
const ovUrl = kind => `assets/text/${kind}_${tk()}_${model[mt()]}.png?2`;      // ?2: drawn anew 2026-12-16 (kept a day by browsers); padv: the tablet standing up (extract_assets.padv_text)

// iPad: the square around the landscape band, from the picture's phone version (it holds the picture whole: `at` is
// where, tools/match_v.py; moving pictures have theirs in vt/list.json). Follows the picture's position and zoom.
let vpair = {};
async function fillOf(k, dev) {
  const a = artOf(k) || {}, m = a.vt ? a.vbg && { v: a.vbg, at: a.vat, sat: a.vsat } : vpair[k];
  if (!m || !dev.band || !(dev.band[1] > 0)) return null;
  await Promise.all([need(k), need(m.v)]);
  const B = imgs[m.v], [x, y, w] = R(k), h = R(k)[3], f = m.at[2] / imgs[k].width, side = w * f;
  const cx = m.at[0] + (x + w / 2) * f, cy = m.at[1] + (y + h / 2) * f, S = dev.size[0], cx2 = canvas(S, S).getContext('2d'); let c = cx2.canvas;
  // narrower than the upright screen (VT30002's): it would stand as a box between blurred sides; all blurred then
  const half = side * (dev.band[3] - dev.band[1]) / dev.H / 2; if (cx - half < -side * 0.01 || cx + half > B.width + side * 0.01) return null;
  cx2.imageSmoothingQuality = 'high';
  // the phone version of a moving picture is as vivid as the moving picture drawn saturate(sat) (vt.drawOver); the
  // band here is the plain moving picture, so the fill comes down to it
  if (m.sat && m.sat !== 1) cx2.filter = `saturate(${1 / m.sat})`;
  blit(cx2, B, cx - side / 2, cy - side / 2, side, side, 0, 0, S, S); cx2.filter = 'none';
  // where the phone version ends a little short of the top or bottom, its last rows mirrored and soft, not a dark bar
  const pxs = S / side, top = Math.ceil((side / 2 - cy) * pxs) + 1, bot = Math.floor((B.height - cy + side / 2) * pxs) - 1;
  for (const [y, g, up] of [[top, top, true], [bot, S - bot, false]]) {
    if (g < 2 || g > S * 0.16) continue;
    const t = canvas(S, g), tx = t.getContext('2d'); tx.translate(0, g); tx.scale(1, -1);
    tx.filter = `blur(${Math.min(g / 4, S * 0.006)}px)`; tx.drawImage(c, 0, up ? y : y - g, S, g, 0, 0, S, g);
    tx.filter = 'none'; tx.globalCompositeOperation = 'destination-over'; tx.drawImage(c, 0, up ? y : y - g, S, g, 0, 0, S, g);
    cx2.drawImage(t, 0, up ? 0 : y);
  }
  // the picture itself often reaches past the band (always when zoomed in): those rows from it, sharper than the phone
  // version, which is matched to it where it really ends
  if (!a.vt) {
    const f = S / w, t = (w / 2 - h / 2 - y) * f, y0 = Math.max(0, Math.round(t)), y1 = Math.min(S, Math.round(t + imgs[k].height * f)), core = canvas(S, y1 - y0), cc = core.getContext('2d');
    cc.imageSmoothingQuality = 'high'; blit(cc, imgs[k], x, (y0 - t) / f, w, (y1 - y0) / f, 0, 0, S, y1 - y0);
    c = matched(c, core, [S, S], y0); c.getContext('2d').drawImage(melt(core, S, y0 > 0, y1 < S), 0, y0);
  }
  return c;
}
// the licence line for an upright iPad, below the band (caml.js UP_LIC); the landscape text layer has none
let licIm; const lic = async () => target === 'ipad' && !AND() ? licIm ||= await load('assets/text/ov_ipad_lic.png') : null;
let token = 0;
async function show() {
  const my = ++token; marks();
  const k = tk() + model[mt()];
  const keys = [art, cur(), ...lens[ck()], unlock[ck()], aod[ck()], home[ck()]];
  try {
    if (!ovs[k]) ovs[k] = { ov: await load(ovUrl('ov')), ova: await load(ovUrl('ova')), masks: {} };
    if (keys.some(q => q && (isCh(q) ? !(chars.get(target + chOf(q)) || {}).data : !imgs[q]))) status('불러오는 중...', true);
    await Promise.all(keys.map(need));
  } catch (e) { return status(e.message); }
  if (my !== token) return;
  if (loading) status('');
  // characters are heavy (each ~100 MB decoded): keep only the ones on screen or in the composition
  const keep = new Set(keys.filter(isCh).map(q => target + chOf(q)));
  for (const q of chars.keys()) if (!keep.has(q)) chars.delete(q);
  pixels(); draw(); play();
}
// a moving picture on the screen plays while it is there (the editing view shows what is picked)
let ticking = 0;
function tick(now) {
  const v = (imgs[cur()] || {}).vt;
  if (!v || !editing()) { ticking = 0; return; }
  (v.live = v.live || vt.player(v)).step(Math.min((now - ticking) / 1000, 0.1)); ticking = now;
  draw(); requestAnimationFrame(tick);
}
function play() { if (!ticking && (imgs[cur()] || {}).vt) { ticking = performance.now(); requestAnimationFrame(tick); } }

// Show each model at its real size next to the others: the biggest of the family fills the space, smaller screens
// are smaller in the same ratio. Inches = pixels / ppi (iPhone 460, iPad 264, iPad mini 326).
function realSize() {
  const inch = k => { const [w, h] = k.split('x').map(Number), d = fd ? Math.hypot(w, h) / FOLD[fold.model][k === model.foldc ? 3 : 4] : AND() ? PPI[k] : target === 'iphone' ? 460 : ['2266x1488', '2048x1536'].includes(k) ? 326 : 264; return [w / d, h / d]; };
  cv.style.width = cv.style.height = '100000px'; const b = cv.getBoundingClientRect();      // the CSS max sizes = the space
  // big view: this model alone fills the window
  const s = Math.min(...(isBig() ? [model[mt()]] : Object.keys(models())).map(k => { const [w, h] = inch(k); return Math.min(b.width / w, b.height / h); }));
  const [w, h] = inch(model[mt()]); cv.style.width = w * s + 'px'; cv.style.height = h * s + 'px';
}
// The canvas holds exactly the screen pixels it covers (CSS size x devicePixelRatio, at most the file's own size).
// A bigger canvas shrunk on screen came out soft on phones, the clock too, and only looked right when pinched in.
function pixels() {
  realSize(); const [W, H] = size(), p = Math.min(1, parseFloat(cv.style.width) * devicePixelRatio / W), w = Math.round(W * p);
  if (cv.width === w) return false; cv.width = w; cv.height = Math.round(H * p); return true;
}
addEventListener('resize', () => art && pixels() && show());      // show, not draw: a picture being switched to may not be loaded yet

// same rule as make_new.fit: keep centre and height, force the canvas aspect, stay inside the picture
function fit(r, id = art) {
  const [W, H] = size(), im = imgs[id], ar = W / H, hMax = Math.min(im.height, im.width / ar);
  if (!r) {             // not moved yet: centred, or around the picture's own focus (fx, 0..1 across: where the character is in a wide picture)
    const w = hMax * ar, fx = (artOf(id) || {}).fx ?? 0.5;
    return [Math.min(Math.max(fx * im.width - w / 2, 0), im.width - w), (im.height - hMax) / 2, w, hMax];
  }
  const cx = r[0] + r[2] / 2, h = Math.min(Math.max(r[3], hMax / 3), hMax), w = h * ar;
  return [Math.min(Math.max(cx - w / 2, 0), im.width - w), Math.min(Math.max(r[1], 0), im.height - h), w, h];
}
const R = (id = art) => fit(rects[ck()][id], id);
function setR(r) { rects[ck()][art] = fit(r).map(v => Math.round(v * 10) / 10); save(); marks(); draw(); }
const hMax = () => { const [W, H] = size(), im = imgs[art]; return Math.min(im.height, im.width * H / W); };

// ---- drawing. V = { ctx, w, h }: the preview canvas, or a full-size one when exporting
// where a character scene (points, y up) sits on V: its visible band covers the canvas
function sceneAt(V, j) {
  const [x0, y0, x1, y1] = new Dev(target, model[mt()], cfg).band, s = Math.max(V.w / (x1 - x0), V.h / (y1 - y0));
  return { H: j.H, s, ox: (V.w - j.W * s) / 2, oy: (V.h - j.H * s) / 2 };
}
function flat(V, c, closed) {            // the character's eyes-closed / eyes-open still
  const o = sceneAt(V, c.j); V.ctx.drawImage(c.image(closed ? c.j.closed : c.j.open), o.ox, o.oy, c.j.W * o.s, c.j.H * o.s);
}
const cutin = (V, c, u) => render(V.ctx, c.cutin.layers, c.cutin.bind, c.cutin.image, { ...sceneAt(V, c.j), u });
const tilted = (V, c, t) => render(V.ctx, c.tilt.layers, c.tilt.bind, c.tilt.image, { ...sceneAt(V, c.j), tilt: [t, 0] });
// a moving picture's frames in the file against the preview's size: the device's asset scale times the chosen quality
const lowAt = () => AND() ? +lite[fk()] : +lite[target] * Math.min(1, new Dev(target, model[mt()], cfg).size[0] / cv.width);
let lowV; const low = (w, h) => lowV && lowV.w === w && lowV.h === h ? lowV : (lowV = view(canvas(w, h)));
function still(V, k, closed = false, alpha = 1) {      // a picture at its saved position, or a character's still
  V.ctx.globalAlpha = alpha;
  if (isCh(k)) flat(V, C(k), closed);
  else if (imgs[k].vt) {                                // a file gets the loop's first pose
    const I = imgs[k], v = I.vt, pl = V.ctx.canvas === cv && v.live || vt.rest(v), f = V.ctx.canvas === cv ? lowAt() : 1;
    const S = f < 1 && low(Math.round(V.w * f), Math.round(V.h * f));    // the preview at the size the file's frames get
    if (I.bg) {
      const [x, y, w, h] = vt.drawOver(v, pl, V, R(k), I.bg, I.at, I.sat);
      if (S) { vt.drawOver(v, pl, S, R(k), I.bg, I.at, I.sat); V.ctx.drawImage(S.ctx.canvas, x * f, y * f, w * f, h * f, x, y, w, h); }
    } else if (S) { S.ctx.clearRect(0, 0, S.w, S.h); vt.draw(v, pl, S, R(k)); V.ctx.drawImage(S.ctx.canvas, 0, 0, V.w, V.h); }
    else vt.draw(v, pl, V, R(k), alpha);
  }
  else {
    const im = imgs[k], r = R(k);
    if (isLite(im) && V.ctx.canvas === cv && V.w > r[2] * im.naturalWidth / im.width) sharpen(k);
    blit(V.ctx, im, r[0], r[1], r[2], r[3], 0, 0, V.w, V.h);
  }
  V.ctx.globalAlpha = 1;
}
function mask(o, w, h) {                 // plain text alpha at this size (kept for the preview size only)
  if (o.masks.w === w && o.masks.h === h) return o.masks.m;
  const c = canvas(w, h), x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(o.ova, 0, 0, w, h);
  const d = x.getImageData(0, 0, w, h).data, m = new Uint8Array(w * h);
  for (let i = 0; i < m.length; i++) m[i] = d[i * 4];
  if (w === cv.width && h === cv.height) o.masks = { w, h, m };
  return m;
}
// fixed text baked into picture k; 'auto' pictures get navy over light / white over dark and no shadow
function words(V, k) {
  const o = ovs[tk() + model[mt()]];
  if (!k || isCh(k) || !artOf(k).auto) return V.ctx.drawImage(o.ov, 0, 0, V.w, V.h);
  const id = V.ctx.getImageData(0, 0, V.w, V.h), d = id.data, m = mask(o, V.w, V.h);
  for (let i = 0; i < m.length; i++) {
    if (!m[i]) continue;
    const a = m[i] / 255, p = i * 4, lum = (d[p] + d[p + 1] + d[p + 2]) / 3, t = Math.min(Math.max((lum - 110) / 40, 0), 1);
    for (let c = 0; c < 3; c++) d[p + c] = d[p + c] * (1 - a) + (NAVY[c] * t + WHITE[c] * (1 - t)) * a;
  }
  V.ctx.putImageData(id, 0, 0);
}
function pic(V, k) { still(V, k); if (baked(k)) words(V, k); }      // a lock picture, with its text when it carries its own
// the AOD veil (caml.js veil) for what V shows in the sleep state, only for pictures white where the clock sits (on the
// others it showed as a dark band): how light it is behind the date and clock (the 75th percentile of luminance over
// that box), brought down to DARK
const DARK = 90, VEILED = new Set(['map', 'vt10v']);      // 지도, 별에 손 뻗기 (also as the still a moving one plays in)
function veilOn(V, k) {
  if (!k || !(VEILED.has(k) || VEILED.has((artOf(k) || {}).bg))) return 0;
  const pt = V.w / (size()[0] / 3), x0 = Math.round(70 * pt), y0 = Math.round(80 * pt);
  const d = V.ctx.getImageData(x0, y0, V.w - 2 * x0, Math.round(135 * pt)).data, L = [];
  for (let i = 0; i < d.length; i += 4 * 7) L.push(0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]);
  L.sort((a, b) => a - b);
  const a = Math.min(Math.max(1 - DARK / Math.max(L[Math.floor(L.length * 0.75)], 1), 0), 0.75);
  if (a < 0.1) return 0;
  V.ctx.drawImage(veil(a), 0, 0, V.w, VEIL * pt); return a;
}
function lockScreen(V, t) {    // the lock screen at tilt t (-1 left .. +1 right), as the wallpaper file does it
  const F = filled(), n = F.length, ctx = V.ctx;
  if (!n) return isCh(cur()) ? (flat(V, C(cur()), true), cutin(V, C(cur()), CH_OPEN)) : still(V, cur());
  if (n === 1) return isCh(F[0].k) ? tilted(V, C(F[0].k), t * cfg.range) : still(V, F[0].k);    // a character: eyes closed at rest, tilting opens them, then the cut-in (done by cfg.range, the slider's end)
  // same switch points and span as caml.js bounds() / lens(), so this is what the wallpaper file does: the next entry
  // sweeps in from the right behind a soft edge. The slider's two ends stand for the tilt that reaches the outermost picture.
  const wd = 2 / (2 * Math.max(...F.map(f => Math.abs(f.p)), 1) + 1), S = cfg.sweep * wd, B = F.slice(1).map((f, j) => (F[j].p + f.p) / 2 * wd);
  pic(V, F[0].k);
  const bw = SOFT * cfg.band * V.w;
  B.forEach((b, j) => {
    const a = Math.min(Math.max((t - b + S / 2) / S, 0), 1);
    if (a >= 1) return pic(V, F[j + 1].k);
    if (!a) return;
    const o = view(canvas(V.w, V.h)), x0 = V.w - a * (V.w + bw), g = o.ctx.createLinearGradient(x0, 0, x0 + bw, 0);
    pic(o, F[j + 1].k); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, '#000');
    o.ctx.globalCompositeOperation = 'destination-in'; o.ctx.fillStyle = g; o.ctx.fillRect(0, 0, V.w, V.h); ctx.drawImage(o.ctx.canvas, 0, 0);
  });
}
// S = { playing, aodView, p: swipe / cut-in progress, tilt, chrome, preview: on the screen, not an export }
function paint(V, S) {
  const ctx = V.ctx; ctx.imageSmoothingQuality = 'high';
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, V.w, V.h);
  if (S.playing && S.aodView) {       // iOS dims the always-on display itself; the dark veil only hints at that
    const k = aod[ck()];
    if (k) { still(V, k, true); if (!isCh(k) && on(k)) words(V, k); }           // its own opaque picture (text baked into pictures)
    else { lockScreen(V, 0); if (fixedText()) words(V, null); }                          // none: the lock screen as it rests
    S.veil = veilOn(V, k || (resting() || {}).k || cur());
    if (S.preview) { ctx.fillStyle = 'rgba(0,0,0,.45)'; ctx.fillRect(0, 0, V.w, V.h); }
  } else if (S.playing) {
    lockScreen(V, S.tilt); if (fixedText()) words(V, null);                              // the text is one layer above the lock screen
    const k = AND() ? null : unlock[ck()];          // swiping up: the unlock entry fades in over the first fade_in of the swipe
    if (k && S.p > 0) isCh(k) ? cutin(V, C(k), S.p) : still(V, k, false, Math.min(S.p / cfg.fade_in, 1));
    if (AND()) { if (home[ck()] && S.p > 0) still(V, home[ck()], false, S.p); }      // Android: the home picture fades in once unlocked
    else if (home[ck()] && S.p > cfg.home_at) still(V, home[ck()], false, (S.p - cfg.home_at) / (1 - cfg.home_at));   // the end of the swipe: home screen
  } else if (ch) { flat(V, C('ch:' + ch), true); cutin(V, C('ch:' + ch), S.p); }
  else { still(V, art); if (on(art)) words(V, art); }
  if (S.chrome) device(V, S);
}
const state = () => ({ playing, aodView, p: +$('swipe').value, tilt: +$('tilt').value, chrome, preview: true });
function draw() {
  paint(view(cv), state());
  const z = hMax() / R()[3];
  $('zoom').value = z; $('zv').textContent = z.toFixed(2) + '×'; $('sv').textContent = Math.round(+$('swipe').value * 100) + '%';
}

// What the real screen adds, for the preview only (never in the exported pictures): rounded screen corners,
// Dynamic Island (notch on the 12-14), lock-screen date/clock, flashlight/camera buttons, home indicator.
// Sizes are in points (px / 3 on iPhone, px / 2 on iPad), from the 393x852pt iPhone 15 Pro lock screen and an
// iPad Air 11 (iPadOS 27) lock screen; approximate. iPads with a home button (OLD) have square corners and no bar.
const OLD = [2224, 2160, 2048];
function device(V, S) {
  const [W, H0] = size(), phone = target === 'iphone', main = fd === 'm', and = mt() === 'android' || pv || !!fd, old = !phone && OLD.includes(W), k = main ? W / (W > H0 ? 1040 : 840) : pv ? 2 : and ? W / 393 : phone ? 3 : 2, pt = V.w / (W / k), w = V.w, h = V.h, cx = w / 2, ctx = V.ctx;
  const box = (x, y, bw, bh, r) => { ctx.beginPath(); ctx.roundRect(x, y, bw, bh, r); ctx.fill(); };
  const lock = !S.playing || S.aodView ? 1 : AND() ? 1 - S.p : unlock[ck()] ? 1 - Math.min(S.p / 0.15, 1) : home[ck()] ?1 - Math.max(0, (S.p - cfg.home_at) / (1 - cfg.home_at)) : 1;      // lock-screen items leave as you swipe up
  if (lock > 0) {
    const now = new Date(), T = and ? { d: 18, dy: 200, t: 88, ty: 140, w: 400 } : phone ? { d: 22, dy: 100, t: 96, ty: 170 } : { d: 24, dy: 78, t: 126, ty: 152 };      // Android (One UI): date under a thinner clock
    ctx.globalAlpha = lock * (S.playing && S.aodView ? 0.6 : 0.95); ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = `600 ${T.d * pt}px system-ui, sans-serif`;
    const md = now.toLocaleDateString('ko-KR', { month: 'long', day: 'numeric' }), wd = now.toLocaleDateString('ko-KR', { weekday: phone ? 'long' : 'short' });
    ctx.fillText(phone ? `${md} ${wd}` : `${md} (${wd})`, cx, T.dy * pt);
    ctx.font = `${T.w || 600} ${T.t * pt}px system-ui, sans-serif`;
    ctx.fillText(now.toLocaleTimeString('ko-KR', { hour: 'numeric', minute: '2-digit', hour12: false }), cx, T.ty * pt);
    if (phone && !(S.playing && S.aodView)) {
      ctx.globalAlpha = lock * 0.5; ctx.fillStyle = '#1c1c1e';
      for (const x of [71 * pt, w - 71 * pt]) { ctx.beginPath(); ctx.arc(x, h - 71 * pt, 25 * pt, 0, Math.PI * 2); ctx.fill(); }
    }
    ctx.globalAlpha = 1;
  }
  if (main) {                            // a foldable open: the camera hole on the right half, the crease down the middle
    ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(w * 0.76, 24 * pt, 6 * pt, 0, Math.PI * 2); ctx.fill();
    const c = 16 * pt, g = ctx.createLinearGradient(cx - c, 0, cx + c, 0);
    for (const [at, col] of [[0, 'rgba(0,0,0,0)'], [0.4, 'rgba(0,0,0,.14)'], [0.5, 'rgba(255,255,255,.10)'], [0.6, 'rgba(0,0,0,.14)'], [1, 'rgba(0,0,0,0)']]) g.addColorStop(at, col);
    ctx.fillStyle = g; ctx.fillRect(cx - c, 0, 2 * c, h);
  } else if (phone) {
    ctx.fillStyle = '#000';
    if (and) { ctx.beginPath(); ctx.arc(cx, 24 * pt, 6 * pt, 0, Math.PI * 2); ctx.fill(); }      // Android: a camera hole
    else if (W === 1170) box(cx - 81 * pt, -20 * pt, 162 * pt, 53 * pt, 20 * pt);      // notch
    else box(cx - 63 * pt, 11 * pt, 126 * pt, 37 * pt, 18.5 * pt);                 // Dynamic Island
  }
  if (!old) { ctx.globalAlpha = 0.9; ctx.fillStyle = '#fff'; box(cx - 70 * pt * (phone ? 1 : 2), h - 13 * pt, 140 * pt * (phone ? 1 : 2), 5 * pt, 2.5 * pt); ctx.globalAlpha = 1; }
  ctx.globalCompositeOperation = 'destination-in'; ctx.fillStyle = '#000'; box(0, 0, w, h, (main ? 34 : and ? 40 : phone ? 55 : old ? 0 : 18) * pt); ctx.globalCompositeOperation = 'source-over';
}

// ---- moving the picture (only while a picture is on screen): drag, wheel, two fingers, arrow keys
let drag = null, pinch = null;
const editing = () => !ch && !playing;
$('hint').textContent = matchMedia('(pointer: coarse)').matches ? '끌어서 옮기기 · 두 손가락으로 확대' : '끌어서 옮기기 · 휠로 확대';
function used() { if (moved) return; moved = true; $('hint').hidden = true; try { localStorage.setItem(HINT, '1'); } catch (e) {} }
const touches = new Map();
const spread = () => { const [a, b] = [...touches.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
cv.onpointerdown = e => {
  if (!editing()) return;
  touches.set(e.pointerId, { x: e.clientX, y: e.clientY }); cv.setPointerCapture(e.pointerId);
  if (touches.size === 2) { drag = null; pinch = spread(); }
  else if (touches.size === 1) { drag = { x: e.clientX, y: e.clientY, r: R() }; cv.classList.add('drag'); }
};
cv.onpointermove = e => {
  if (playing && !aodView) { const b = cv.getBoundingClientRect(); $('tilt').value = (e.clientX - b.left) / b.width * 2 - 1; return draw(); }
  if (touches.has(e.pointerId)) touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pinch && touches.size === 2) {              // zoom by how far the fingers spread, about the point between them
    const p = spread(), b = cv.getBoundingClientRect();
    zoomAt(hMax() / R()[3] * p.d / pinch.d, (p.x - b.left) / b.width, (p.y - b.top) / b.height); pinch = p; return used();
  }
  if (!drag) return; const s = drag.r[2] / cv.getBoundingClientRect().width; setR([drag.r[0] - (e.clientX - drag.x) * s, drag.r[1] - (e.clientY - drag.y) * s, drag.r[2], drag.r[3]]); used();
};
cv.onpointerup = cv.onpointercancel = e => { touches.delete(e.pointerId); if (touches.size < 2) pinch = null; drag = null; cv.classList.remove('drag'); };
function zoomAt(z, fx = 0.5, fy = 0.5) {   // keep the point at (fx, fy) of the canvas where it is
  const r = R(), [W, H] = size(), h = hMax() / Math.min(Math.max(z, 1), 3), w = h * W / H;
  setR([r[0] + (r[2] - w) * fx, r[1] + (r[3] - h) * fy, w, h]);
}
cv.onwheel = e => { e.preventDefault(); if (!editing()) return; const b = cv.getBoundingClientRect(); zoomAt(hMax() / R()[3] * Math.exp(-e.deltaY * 0.0015), (e.clientX - b.left) / b.width, (e.clientY - b.top) / b.height); used(); };
$('zoom').oninput = e => { zoomAt(+e.target.value); used(); };
$('swipe').oninput = $('tilt').oninput = draw;
$('reset').onclick = () => { delete rects[ck()][art]; save(); marks(); draw(); };
$('chrome').onclick = () => { chrome = !chrome; marks(); draw(); };
$('model').onchange = e => {
  const v = e.target.value; stop();
  if (v === 'fold') { fold.on = true; toFold(fold.side); }
  else { if (fd) { fold.on = false; toFold(''); target = 'iphone'; } model[mt()] = v; if (mt() === 'padv') model.androidpad = flip(v); if (mt() === 'androidpad') model.padv = flip(v); }
  if (!here(artOf(art))) art = cfg.arts.find(here).id; changed();
};
$('fold').onchange = e => { stop(); fold.model = e.target.value; toFold(fd); if (!here(artOf(art))) art = cfg.arts.find(here).id; changed(); };
// onto the other way up / the other screen; done once it is drawn
function toSide(v) { stop(); if (fd) toFold(v ? 'm' : 'c'); else { pv = v; target = pv ? 'iphone' : 'ipad'; } aodView = false; if (!here(artOf(art))) art = cfg.arts.find(here).id; save(); return show(); }
$('orient').querySelectorAll('button').forEach(b => b.onclick = () => toSide(b.dataset.o === 'v'));
// The tablet's other side's composition into this one: each picture as its twin here (g1 <-> g1v, vt30004 <-> vt30004v;
// your own and characters as they are), a moved one placed where the automatic upright set would show it (the band's
// square: as wide as the landscape crop, the upright screen's middle) and back. Pictures with no twin are left out.
const L2V = () => { const [w, h] = model.androidpad.split('x').map(Number); return w / h; };      // the tablet's long side / short side
function twin(k, up) {
  if (!k || isCh(k)) return k;
  const a = artOf(k) || {}; if (!a.only) return k;
  const t = up ? k + 'v' : k.endsWith('v') ? k.slice(0, -1) : null;
  return t && artOf(t) && artOf(t).only === (up ? 'iphone' : 'ipad') ? t : null;
}
const atOf = k => { const a = artOf(k) || {}; return a.vt ? a.vat : (vpair[k] || {}).at; };      // landscape k inside its phone version
function twinRect(k, r, up) {          // k = the landscape picture; r is in its pixels going up, in its phone version's coming back
  const at = atOf(k); if (!at) return null;
  const f = at[2] / imgs[k].width;
  if (up) {                               // landscape [x, y, w, h] -> the square's middle column, in the phone version
    const cx = at[0] + (r[0] + r[2] / 2) * f, cy = at[1] + (r[1] + r[3] / 2) * f, side = r[2] * f;
    return [cx - side / L2V() / 2, cy - side / 2, side / L2V(), side];
  }
  const cx = (r[0] + r[2] / 2 - at[0]) / f, cy = (r[1] + r[3] / 2 - at[1]) / f, side = r[3] / f;
  return [cx - side / 2, cy - side / L2V() / 2, side, side / L2V()];
}
$('copyO').onclick = async () => {
  const up = pv, from = up ? 'ipad' : 'padv', to = up ? 'padv' : 'ipad';
  if ((lens[to].some(Boolean) || home[to]) && !confirm(`지금 ${up ? '세로' : '가로'} 화면 구성을 ${up ? '가로' : '세로'} 설정으로 바꿀까요?`)) return;
  const keys = [...lens[from], home[from]].filter(Boolean), skip = [];
  await Promise.all(keys.flatMap(k => [need(k), need(twin(k, up))]));
  const map = k => { const t = twin(k, up); if (k && !t) skip.push(nameOf(k)); return t; };
  lens[to] = lens[from].map(map); home[to] = isCh(home[from]) ? null : map(home[from]);
  for (const k of keys) {
    const t = twin(k, up); if (!t || isCh(k)) continue;
    if (text[from][k] === false) text[to][t] = false; else delete text[to][t];
    const r = rects[from][k], m = r && twinRect(up ? k : t, r, up);
    if (m) { const save = [pv, target]; pv = up; target = up ? 'iphone' : 'ipad'; rects[to][t] = fit(m, t).map(v => Math.round(v * 10) / 10); [pv, target] = save; } else delete rects[to][t];
  }
  changed(); status(skip.length ? `${[...new Set(skip)].join(', ')}은(는) ${up ? '세로' : '가로'}용 그림이 없어서 빼고 가져왔어요` : `${up ? '가로' : '세로'} 설정을 가져왔어요`);
};
// big view: the preview fills the window; the button, Esc or a tap beside the picture closes it
const isBig = () => document.body.classList.contains('full');
const big = on => { document.body.classList.toggle('full', on); $('full').setAttribute('aria-pressed', on); $('full').title = $('full').ariaLabel = on ? '닫기' : '크게 보기 (Esc로 닫기)'; show(); };
$('full').onclick = () => big(!isBig());
document.querySelector('main').addEventListener('click', e => { if (isBig() && e.target === e.currentTarget) big(false); });
addEventListener('keydown', e => {
  if (e.key === 'Escape' && isBig()) return big(false);
  const s = e.shiftKey ? 10 : 1, d = { ArrowLeft: [-s, 0], ArrowRight: [s, 0], ArrowUp: [0, -s], ArrowDown: [0, s] }[e.key];
  if (!d || !editing() || e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
  e.preventDefault(); const r = R(); setR([r[0] + d[0], r[1] + d[1], r[2], r[3]]); used();
});

// ---- composition preview
function stop() { playing = aodView = false; $('swipe').value = 0; }
$('lite').onchange = e => { lite[fk()] = e.target.value; changed(); };
$('fps').onchange = e => { fps[fk()] = e.target.value; changed(); };
$('textOn').onchange = e => { const k = cur(); if (e.target.checked) delete text[ck()][k]; else text[ck()][k] = false; save(); draw(); };
$('aodView').onclick = () => { aodView = !aodView; show(); };

// ---- exporting
let loading = false;
let hide;
function status(t, isLoading = false) {          // a finished message leaves by itself
  $('status').textContent = t; $('status').hidden = !t; loading = isLoading;
  clearTimeout(hide); if (t && !isLoading && !busy) hide = setTimeout(() => status(''), 6000);
}
function download(blob, name) {
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}
async function working(fn) {
  if (busy) return; busy = true; marks();
  let said;
  try { said = await fn(); } catch (e) { console.error(e); said = '실패: ' + e.message; }
  busy = false; marks(); status(said || '');
}
// what is on screen as one picture at the device's resolution, without the device frame
function picture() {
  const c = canvas(...size()); paint(view(c), { ...state(), chrome: false, preview: false }); return c;
}
// anonymous count of what was made (functions/api/made.js): which pictures in which slot, nothing about the person
function count(kind, roles) {
  const pub = k => k && (artOf(k) || {}).mine ? 'mine' : k;      // your own pictures are counted as 'mine', nothing more
  const tx = fixedText() || filled().some(f => on(f.k));          // any text at all
  roles = Object.fromEntries(Object.entries(roles).map(([r, a]) => [r, a.map(pub)]));
  const anim = [...filled().map(f => f.k), home[ck()]].some(k => k && (artOf(k) || {}).vt);
  const combo = kind === 'android' ? { lock: lens[ck()].map(pub), unlock: null, aod: null, ...(roles.home.length ? { home: roles.home[0] } : {}), text: tx, ...(anim ? { q: +lite[fk()] } : {}) }
    : { lock: lens[ck()].map(pub), unlock: pub(unlock[ck()]), aod: pub(aod[ck()]), ...(home[ck()] ? { home: pub(home[ck()]) } : {}), text: tx, ...(anim ? { q: +lite[target] } : {}) };
  // the device as the stats know it: on an Android tablet one file holds both ways up, so standing it up (pv) counts as
  // the same tablet and model (model.padv is always model.androidpad turned). A foldable is a phone, told apart by its
  // main screen's size (a cover is as big as a plain phone's screen)
  fetch('api/made', { method: 'POST', keepalive: true, body: JSON.stringify({ kind, target: fd ? 'iphone' : pv ? 'ipad' : target, model: fd ? model.foldm : pv ? model.androidpad : model[mt()], roles, combo }) }).catch(() => {});
}
// a moving picture on the lock screen as its loop: JPEG frames at the screen's size (fps a second), taken one loop
// after the start so physics has settled and the last frame runs into the first; first = frame 0 at the model's size
async function frames_(k, dev, withText, q = 1) {
  if (!(artOf(k) || {}).vt) return null;
  await need(k);
  const I = imgs[k], v = I.vt, n = Math.round(v.dur * +fps[fk()]), pl = vt.warm(v), V = view(canvas(...size())), r = R(k), out = [];
  // inside a still (bg): frames hold only the moving picture's rectangle on screen, already blended into the still,
  // so they sit seamlessly on a still of the whole screen; rect = that rectangle as fractions of the screen
  let first, rect, crop;
  for (let i = 0; i < n; i++) {
    let pic = V.ctx.canvas;
    if (I.bg) {
      const [x, y, w, h] = vt.drawOver(v, pl, V, r, I.bg, I.at, I.sat); if (withText) words(V, k);
      if (!i) {
        const x0 = Math.max(0, Math.floor(x)), y0 = Math.max(0, Math.floor(y)), x1 = Math.min(V.w, Math.ceil(x + w)), y1 = Math.min(V.h, Math.ceil(y + h));
        rect = [x0 / V.w, y0 / V.h, (x1 - x0) / V.w, (y1 - y0) / V.h];
        const s = dev.size[0] / V.w * q; crop = [x0, y0, x1 - x0, y1 - y0, Math.round((x1 - x0) * s), Math.round((y1 - y0) * s)];
      }
      pic = canvas(crop[4], crop[5]); pic.getContext('2d').drawImage(V.ctx.canvas, crop[0], crop[1], crop[2], crop[3], 0, 0, crop[4], crop[5]);
    } else { vt.draw(v, pl, V, r); if (withText) words(V, k); pic = dev.bandPicture(pic); if (q < 1) pic = shrink(pic, q); }
    if (!i) { first = canvas(V.w, V.h); first.getContext('2d').drawImage(V.ctx.canvas, 0, 0); first.fill = await fillOf(k, dev); if (withText) first.lic = await lic(); }
    const b = await new Promise(ok => pic.toBlob(ok, 'image/jpeg', 0.88));
    out.push(new Uint8Array(await b.arrayBuffer())); pl.step(v.dur / n);
    if (i % 10 === 0) status(`만드는 중... 애니메이션 ${i} / ${n}`);
  }
  return { frames: out, dur: v.dur, first, rect };
}
function shrink(im, q) { const c = canvas(Math.round(im.width * q), Math.round(im.height * q)), x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(im, 0, 0, c.width, c.height); return c; }
// the composition of this device as one .tendies wallpaper (caml.js assemble + tendies.js pack)
async function aodVeil() {           // the veil's darkness for this composition's sleep state, or 0 (no AOD on iPad and Android)
  if (!HAS_AOD()) return 0;
  for (const k of [...filled().map(f => f.k), aod[ck()]]) if (k) await need(k);
  const S = { playing: true, aodView: true, p: 0, tilt: 0, chrome: false, preview: false };
  paint(view(canvas(...size())), S); return S.veil;
}
async function build_(variant = $('ios').value) {
  const F = filled();
  if (!F.length) throw new Error('잠금화면에 한 장은 넣어 주세요');
  status('만드는 중...');
  tpl = tpl || await (await fetch('assets/template.json')).json();
  const made = await assemble({
    cfg, target, model: model[mt()], lock: F.map(f => ({ pos: f.p, k: f.k, text: baked(f.k) })), unlock: unlock[ck()], home: home[ck()], aod: aod[ck()],
    text: fixedText(), aodText: !!aod[ck()] && on(aod[ck()]), veil: await aodVeil(),
    picture: async (k, withText) => { await need(k); const V = view(canvas(...size())); V.ctx.imageSmoothingQuality = 'high'; still(V, k); if (withText) words(V, k); V.ctx.canvas.fill = await fillOf(k, new Dev(target, model[mt()], cfg)); if (withText) V.ctx.canvas.lic = await lic(); return V.ctx.canvas; },
    animated: (k, dev, withText) => frames_(k, dev, withText, +lite[target]),
    character: async id => { await need('ch:' + id); return C('ch:' + id); },
    textPng: async () => new Uint8Array(await (await fetch(ovUrl('ov'))).arrayBuffer()),
    licPng: await lic() && (async () => new Uint8Array(await (await fetch(licIm.src)).arrayBuffer())),
  });
  return { ...made, ...await pack(made.doc, made.caml, made.dev, cfg, tpl, variant, t => status('만드는 중... ' + t)) };
}
// the composition of this device as the Android app's composition file: manifest.json (the shape of the local tool's
// make_new.compose) + one PNG per lock picture, the text layer and the home picture. A character on the lock screen
// goes in as its tilt scene (the layer tree sim.js draws, with its tilt bindings) and the pictures it cuts from.
// The tablet's file holds both, each filled by hand: lying down (the iPad-like composition) and standing up (manifest "portrait", its files named v_...). The app picks by the screen's shape each time it is drawn.
async function android_() {
  const done = async s => { status('압축하는 중...'); return { blob: await zip(s.files), F: s.F, home: s.home }; };
  if (fd) {                              // a foldable: the main screen, and the cover as "portrait" (the app takes the one nearer the screen's shape)
    const was = fd;
    try {
      toFold('m'); const open = await androidSet('');
      toFold('c'); const shut = await androidSet('v_');
      Object.assign(open.files, shut.files); open.files['manifest.json'] = new TextEncoder().encode(JSON.stringify({ ...open.manifest, portrait: shut.manifest }, null, 1));
      const on = was === 'c' ? shut : open; return done({ files: open.files, F: on.F, home: on.home });
    } finally { toFold(was); }
  }
  if (!(AND() && (pv || target === 'ipad'))) return done(await androidSet(''));
  const was = [pv, target], to = v => { pv = v; target = v ? 'iphone' : 'ipad'; };
  try {
    to(false); const lie = await androidSet('');
    to(true); const up = await androidSet('v_');
    Object.assign(lie.files, up.files); lie.files['manifest.json'] = new TextEncoder().encode(JSON.stringify({ ...lie.manifest, portrait: up.manifest }, null, 1));
    return done(lie);
  } finally { [pv, target] = was; }
}
// the files always from the full pictures
const withFull = async (f, a) => { hi = true; try { return await f(...a); } finally { hi = false; } };
const build = (...a) => withFull(build_, a), android = (...a) => withFull(android_, a);
async function androidSet(pre) {
  const all = filled(), own = all.find(f => isCh(f.k)), F = all.filter(f => !isCh(f.k));
  if (!all.length) throw new Error('잠금화면에 그림을 한 장은 넣어 주세요');
  status('만드는 중...');
  const files = {}, pic = async (k, name, withText) => { await need(k); const V = view(canvas(...size())); V.ctx.imageSmoothingQuality = 'high'; still(V, k); if (withText) words(V, k); files[pre + name] = await png(V.ctx.canvas)(); return pre + name; };
  let character = null;
  if (own) {
    await need(own.k);
    const c = C(own.k), j = c.j, images = {}, got = {};
    const tree = L => ({ n: L.name, w: L.w, h: L.h, x: L.x, y: L.y, ...(L.sc !== 1 ? { sc: L.sc } : {}), ...(L.op !== 1 ? { op: L.op } : {}),
      ...(L.clip ? { clip: 1 } : {}), ...(L.color ? { color: L.color.match(/\d+/g).map(Number) } : {}), ...(L.img ? { img: L.img } : {}),
      ...(c.android.bind.par.has(L.name) ? { par: c.android.bind.par.get(L.name) } : {}), ...(L.kids.length ? { kids: L.kids.map(tree) } : {}) });
    for (const [name, [file, crop]] of Object.entries(j.android.assets)) {
      const f = 'ch_' + file.replace(/\//g, '_');
      if (!got[f]) got[f] = files[f] = new Uint8Array(await (await fetch('assets/char/' + file)).arrayBuffer());
      images[name] = crop ? [f, crop] : [f];
    }
    character = { id: chOf(own.k), W: j.W, H: j.H, band: new Dev(target, model[mt()], cfg).band, range: cfg.range, layers: c.android.layers.map(tree), images };
  }
  const frames = [], whole = { size: size(), bandPicture: c => c };      // Android takes pictures at the model's size
  for (const [n, f] of F.entries()) {
    const e = { kind: 'picture', id: f.k, file: await pic(f.k, `normal${n + 1}_${f.k}.png`, baked(f.k)), pos: f.p }, m = await frames_(f.k, whole, baked(f.k), +lite[fk()]);
    if (m) {           // a moving picture: its loop as JPEGs over rect (fractions of the picture), still = its first frame
      e.anim = { dur: m.dur, rect: m.rect || [0, 0, 1, 1], files: m.frames.map((b, i) => (files[`${pre}normal${n + 1}_${f.k}_${String(i).padStart(3, '0')}.jpg`] = b, `${pre}normal${n + 1}_${f.k}_${String(i).padStart(3, '0')}.jpg`)) };
      files[e.file] = await png(m.first)();
    }
    frames.push(e);
  }
  let h = null;
  if (home[ck()] && !isCh(home[ck()])) {
    const k = home[ck()], m = await frames_(k, whole, false, +lite[fk()]);
    h = { kind: 'picture', id: k, file: await pic(k, `home_${k}.png`) };
    if (m) {
      h.anim = { dur: m.dur, rect: m.rect || [0, 0, 1, 1], files: m.frames.map((b, i) => (files[`${pre}home_${k}_${String(i).padStart(3, '0')}.jpg`] = b, `${pre}home_${k}_${String(i).padStart(3, '0')}.jpg`)) };
      files[h.file] = await png(m.first)();
    }
  }
  if (fixedText()) files[pre + 'text.png'] = new Uint8Array(await (await fetch(ovUrl('ov'))).arrayBuffer());
  const manifest = { target, size: size(), text: fixedText() ? pre + 'text.png' : null,
    normal: { effect: character ? 'character' : frames.length > 1 ? 'lenticular' : 'fixed', order: 'pos -1 (left tilt) .. 0 (centre, at rest) .. +1 (right tilt)', frames, character }, home: h };
  files['manifest.json'] = new TextEncoder().encode(JSON.stringify(manifest, null, 1));
  return { files, manifest, F: all, home: h && h.id };
}
$('ios').onchange = () => { aodView = false; save(); show(); };
$('tendies').onclick = async () => {
  const tab = two(), lack = tab && lens[ck()][1] && !lens[sideKey(!up())][1];
  if (lack) await toSide(!up());       // a tablet needs both ways up, a foldable both screens: go to the one that lacks its centre
  if (!lens[ck()][1]) {                    // an empty centre: holding the phone still shows two pictures split down the middle
    status(tab ? `${sideName(up())} 화면의 가운데 칸에 그림을 넣어 주세요. ${both()} 둘 다 채워야 만들 수 있어요` : '가운데 칸에 그림을 넣어 주세요. 폰을 똑바로 들었을 때 보이는 그림이에요');
    const t = document.querySelector('.tile.mid');
    if (t) { t.classList.remove('need'); void t.offsetWidth; t.classList.add('need'); }
    return;
  }
  make();
};
const make = () => working(async () => {
  if (AND()) {
    const out = await android();
    download(out.blob, `astrae_${fd ? 'fold' : pv ? 'ipad' : target}_android.zip`);
    document.dispatchEvent(new Event('astrae:made'));                // device.js: how to load it in the app
    count('android', { lock: out.F.map(f => f.k), home: [out.home].filter(Boolean) });
    return `구성 파일을 저장했어요 · ${(out.blob.size / 1e6).toFixed(1)}MB`;
  }
  const out = await build();
  download(out.blob, `astrae_${target}_${$('ios').value}.tendies`);
  document.dispatchEvent(new Event('astrae:made'));                  // device.js: what to do with the file next
  count($('ios').value, { lock: filled().map(f => f.k), unlock: [unlock[ck()]].filter(Boolean), aod: [aod[ck()]].filter(Boolean), home: [home[ck()]].filter(Boolean) });
  return `배경화면 파일을 저장했어요 · ${(out.blob.size / 1e6).toFixed(1)}MB`;
});

// start loading a picture or character as soon as a finger lands on it or the mouse rests on it
let warmT;
document.addEventListener('pointerover', e => {
  clearTimeout(warmT); const b = e.target.closest('[data-a],[data-c]'); if (!b) return;
  warmT = setTimeout(() => need(b.dataset.a || 'ch:' + b.dataset.c)?.catch(() => {}), e.pointerType === 'mouse' ? 120 : 0);
});
new ResizeObserver(() => document.documentElement.style.setProperty('--top', $('topbar').offsetHeight + 'px')).observe($('topbar'));
new ResizeObserver(() => document.documentElement.style.setProperty('--foot', document.querySelector('footer').offsetHeight + 'px')).observe(document.querySelector('footer'));
// for checking the result against the Python tool (DEVELOP.md "확인"): the assembled file, its layout, a rendering of its CAML
window.astrae = {
  build, android, picture,
  // the upright iPad's view of the picture on screen as the file holds it (the square's middle column), fill or not
  // t: a moving picture's frame t seconds in over its still (as the file layers them); withText: the text layer on the band
  async upright(fill = true, t = null, withText = false) {
    const k = cur(), dev = new Dev(target, model[mt()], cfg), V = view(canvas(...size())); await need(k); still(V, k); if (fill) V.ctx.canvas.fill = await fillOf(k, dev);
    const sq = dev.picture(V.ctx.canvas), sx = sq.getContext('2d'), I = imgs[k], [x0, y0, x1, y1] = dev.band, at = [x0 * dev.px, (dev.H - y1) * dev.px, (x1 - x0) * dev.px, (y1 - y0) * dev.px];
    if (t !== null && I.vt && !I.bg) {
      const ed = dev.edges(sq), pl = vt.warm(I.vt); pl.step(t); const F = view(canvas(...size())); vt.draw(I.vt, pl, F, R(k)); sx.drawImage(dev.bandPicture(F.ctx.canvas), at[0], at[1], at[2], at[3]);
      for (const [e, y] of ed) sx.drawImage(e, 0, (dev.H - y) * dev.px - e.height / 2);
    }
    const o = ovs[tk() + model[mt()]]; if (withText && o) { sx.drawImage(o.ov, ...at); sx.drawImage(await lic(), ...UP_LIC.map(v => v * sq.width)); }
    const cw = Math.round(sq.width * (dev.band[3] - dev.band[1]) / dev.H), c = canvas(cw, sq.height); c.getContext('2d').drawImage(sq, -(sq.width - cw) / 2, 0); return c; },
  layout: () => JSON.parse(localStorage.getItem(KEY)),
  simulate(caml, images, o) {            // draw a main.caml with the site's renderer: images = name -> <img> / canvas
    const s = parseCaml(caml), c = canvas(Math.round(s.W * o.scale), Math.round(s.H * o.scale)), x = c.getContext('2d');
    render(x, s.layers, s.bind, n => images[n] ? { img: images[n] } : null, { H: s.H, s: o.scale, ox: 0, oy: 0, ...o });
    return c;
  },
};
init();
