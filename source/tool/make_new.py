"""Wallpapers with fixed text; where the picture sits comes from the position tool (tool.html -> layout.json).
Usage:
  python make_new.py overlays [target]   fixed text layers for the tool          -> out/tool/
  python make_new.py ipad [id ...]       final iPad wallpapers                   -> out/ipad_<id>.png
  python make_new.py iphone [id ...]     final iPhone wallpapers (model chosen in the tool) -> out/iphone_<id>.png
  python make_new.py compose <target>    the tool's composition (normal / swipe-up / AOD) -> out/compose/<target>/
Pictures: input/art_<id>.webp, listed in arts.json (import_folder.py). Text comes from input/poster_ref.jpg
(title, subtitle, both vertical lines) and the license line from our phone poster. The text layout depends
only on the canvas size, so it is the same on every picture.
"""
import os, sys, json, pickle, subprocess
from wallpaper_tools import *

NAVY = np.array([22, 30, 58], np.float32)     # text colour over light areas ('auto' pictures)
AUTO = {'map'}                                 # pictures whose text is navy on light / white on dark, no shadow
MODELS = dict(                                 # first entry = default
    ipad={'2752x2064': '13인치 · 프로 M4 이후', '2732x2048': '12.9·13인치 · 프로 12.9, 에어 13', '2420x1668': '11인치 · 프로 M4 이후',
          '2388x1668': '11인치 · 프로 1~4세대', '2360x1640': '10.9·11인치 · 에어 4세대 이후, 10세대 이후', '2224x1668': '10.5인치 · 에어 3세대',
          '2160x1620': '10.2인치 · 8·9세대', '2266x1488': '8.3인치 · 미니 6세대 이후', '2048x1536': '7.9인치 · 미니 5세대'},
    iphone={'1179x2556': '15 · 16 · 15 Pro', '1206x2622': '16 Pro · 17 · 17 Pro', '1290x2796': '15·16 Plus · 15 Pro Max',
            '1320x2868': '16·17 Pro Max', '1260x2736': 'Air', '1170x2532': '12 · 13 · 14 · 16e',
            '1284x2778': '12·13 Pro Max · 14 Plus', '1080x2340': '12·13 mini'})
DEFAULT_ANCHOR = dict(title='cc', right='tr', left='bl', lic='bc')


def arts():
    return json.load(open('arts.json', encoding='utf-8'))


LAYOUT = os.environ.get('WALLPAPER_LAYOUT', 'layout.json')     # another file only for trying things out


def saved():
    return json.load(open(LAYOUT, encoding='utf-8')) if os.path.exists(LAYOUT) else {}


def canvas(target):
    m = saved().get('model', {}).get(target) or next(iter(MODELS[target]))
    return tuple(int(v) for v in m.split('x'))


# ---------------------------------------------------------------- fixed text layout
def text_items(W, H, auto=False):
    """s = scale from reference-poster px, at = canvas point the anchor lands on."""
    if W > H:      # landscape (iPad): sizes relative to the 2732-wide layout from the guide
        u = W / 2732
        items = [('title', dict(s=0.95 * u, at=(W / 2, 0.4875 * H))),          # a little above the middle
                 ('right', dict(s=1.1 * u, at=(W - 65 * u, 40 * u))),          # vertical lines: 1.3x the guide's 0.85, 65 in from the sides
                 ('left', dict(s=1.1 * u, at=(65 * u, H - 260 * u))),         # and the left one raised off the bottom edge
                 ('lic', dict(s=0.76 * u, at=(W / 2, H - 45 * u), shadow=0.35))]
    else:          # portrait (iPhone): relative to the 1882-wide phone poster; clear of the lock-screen clock
        u = W / 1882
        items = [('title', dict(s=1.2547 * u, at=(W / 2, 0.5125 * H))),         # a little below the middle
                 ('right', dict(s=1.1 * u, at=(W - 90 * u, 0.23 * H))),        # 1.1x the poster size; beside the clock, ends above the title
                 ('left', dict(s=1.1 * u, at=(90 * u, 0.71 * H))),             # left one raised clear of the flashlight button
                 ('lic', dict(s=u, at=(W / 2, 0.962 * H), shadow=0.35))]
    for _, c in items:
        c.update(dict(color='auto', shadow=0.0) if auto else dict(shadow=c.get('shadow', 0.45)))
    return items


# ---------------------------------------------------------------- text layers (cached)
def text_layers():
    cache = 'out/text_layers.pkl'
    have_ai = os.path.exists('out/poster_up4.png')
    if os.path.exists(cache):
        d = pickle.load(open(cache, 'rb'))
        if d['ai'] == have_ai:
            return d
    ref = load('input/poster_ref.jpg')
    d = dict(ai=have_ai,
             title=clean_specks(extract_text(ref, (215, 875, 1290, 1205), 45), 60),
             sub=clean_specks(extract_text(ref, (918, 1208, 1282, 1266), 25), 6),
             right=clean_specks(extract_text(ref, (1340, 70, 1430, 900), 25), 15),
             left=clean_specks(extract_text(ref, (80, 1345, 240, 1795), 25), 15, keep_boxes=[(120, 1515, 152, 1548)]))
    ph = Image.open('input/poster_phone.png'); size = (ph.width * 2, ph.height * 2)
    ours = (blend_upscaled('out/poster_up4.png', 'input/poster_phone.png', size) if have_ai
            else np.asarray(ph.convert('RGB').resize(size, Image.LANCZOS)).astype(np.float32))
    d['lic'] = clean_specks(extract_text(ours, (565, 3185, 1325, 3235), 15, 45, pad=10), 2, drop_boxes=[(0, 0, 580, 3196)])
    pickle.dump(d, open(cache, 'wb'))
    return d


def anchor_pt(b, kind):
    x0, y0, x1, y1 = b; cx = (x0 + x1) / 2
    return dict(cc=(cx, (y0 + y1) / 2), tc=(cx, y0), tl=(x0, y0), tr=(x1, y0), bl=(x0, y1), br=(x1, y1), bc=(cx, y1))[kind]


def put(c, T, name, cfg, plain=False):
    if name == 'title':            # title + subtitle move together, centred on their real glyph width
        tb, sb = bbox(T['title']), bbox(T['sub'])
        b = (min(tb[0], sb[0]), tb[1], max(tb[2], sb[2]), sb[3]); layers = [T['title'], T['sub']]
    else:
        b = bbox(T[name]); layers = [T[name]]
    a = anchor_pt(b, cfg.get('anchor', DEFAULT_ANCHOR[name]))
    color, shadow = cfg.get('color', WHITE), cfg.get('shadow', 0.0)
    if plain:
        color, shadow = np.float32([255, 255, 255]), 0.0
    elif isinstance(color, str):   # 'auto': navy over light background, white over dark (per pixel, smoothed)
        lum = cv2.GaussianBlur(c.mean(2), (0, 0), 3)
        k = np.clip((lum - 110) / 40, 0, 1)[..., None]
        color = NAVY * k + WHITE * (1 - k)
    for L in layers:
        c = place(c, L, cfg['s'], a, cfg['at'], color=color, shadow=shadow)
    return c


# ---------------------------------------------------------------- picture placement
def fit(rect, W, H, iw, ih):
    """Crop rect [x, y, w, h] (source px) with the canvas aspect: keep centre and height, clamp inside the picture.
    None -> largest centred crop."""
    ar = W / H; hmax = min(ih, iw / ar)
    if not rect:
        return [(iw - hmax * ar) / 2, (ih - hmax) / 2, hmax * ar, hmax]
    x, y, w, h = rect; cx = x + w / 2
    h = min(max(h, hmax / 3), hmax); w = h * ar
    return [min(max(cx - w / 2, 0), iw - w), min(max(y, 0), ih - h), w, h]


def base(target, i):
    CW, CH = canvas(target)
    im = Image.open(f'input/art_{i}.webp').convert('RGB')
    x, y, w, h = fit(saved().get('rect', {}).get(target, {}).get(i), CW, CH, im.width, im.height)
    if w >= CW * 0.98:             # enough pixels: plain downscale
        return np.asarray(im.resize((CW, CH), Image.LANCZOS, box=(x, y, x + w, y + h))).astype(np.float32)
    # otherwise AI 4x upscale of the crop (cached), mixed 85/15 with a plain resize so texture stays natural
    r = [int(round(x)), int(round(y)), int(round(w)), int(round(h))]
    os.makedirs('out/cache', exist_ok=True)
    src, up, meta = f'out/cache/{target}_{i}.png', f'out/cache/{target}_{i}_up4.png', f'out/cache/{target}_{i}.json'
    if not (os.path.exists(up) and os.path.exists(meta) and json.load(open(meta)) == r):
        im.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])).save(src)
        print(f'  AI upscale {target} {i} {r} ...', flush=True)
        subprocess.run([sys.executable, 'upscale.py', src, up], check=True)
        json.dump(r, open(meta, 'w'))
    return blend_upscaled(up, src, (CW, CH))


def build(target, i):
    c, T = base(target, i), text_layers()
    if not text_on(target):
        return c
    for name, cfg in text_items(c.shape[1], c.shape[0], i in AUTO):
        c = put(c, T, name, cfg)
    return c


def overlays(only=None):
    """Per canvas size: ov_ = text + shadow as RGBA (exact, via black/white matting), ova_ = plain text alpha
    (the tool colours it live for 'auto' pictures)."""
    os.makedirs('out/tool', exist_ok=True); T = text_layers()
    for target, models in MODELS.items():
        for m in (models if only in (None, target) else []):
            W, H = (int(v) for v in m.split('x'))
            blk, wht, msk = np.zeros((H, W, 3), np.float32), np.full((H, W, 3), 255, np.float32), np.zeros((H, W, 3), np.float32)
            for name, cfg in text_items(W, H):
                blk, wht, msk = put(blk, T, name, cfg), put(wht, T, name, cfg), put(msk, T, name, cfg, plain=True)
            A = np.clip(1 - (wht - blk).mean(2) / 255, 0, 1)
            C = np.clip(blk / np.maximum(A, 1e-3)[..., None], 0, 255)
            Image.fromarray(np.dstack([C, A * 255]).round().astype(np.uint8), 'RGBA').save(f'out/tool/ov_{target}_{m}.png')
            Image.fromarray(np.clip(msk[..., 0], 0, 255).round().astype(np.uint8), 'L').save(f'out/tool/ova_{target}_{m}.png')
            print('overlay', target, m, flush=True)
    config()


def config():
    """out/tool/config.json: devices and pictures for tool.html."""
    json.dump(dict(models=MODELS, arts=[dict(id=i, auto=i in AUTO, **v) for i, v in arts().items()]),
              open('out/tool/config.json', 'w', encoding='utf-8'), ensure_ascii=False)


def lock_slots(a):
    """Lock-screen entries as [(position, key)], position -2..+2 with 0 = centre (what you see holding the phone
    still), negative = shown when tilted left. The tool saves five slots (None = empty); an older compact list is
    centred the same way the tool does."""
    a = list(a or [])
    if len(a) != 5:
        a = [k for k in a if k][:5]; s0 = 2 - (len(a) - 1) // 2
        a = [None] * s0 + a + [None] * (5 - s0 - len(a))
    return [(i - 2, k) for i, k in enumerate(a) if k]


def text_on(target):
    return saved().get('text', {}).get(target, True)


def compose(target):
    """Everything the gyro-wallpaper project needs to assemble ONE wallpaper from the tool's composition
    (layout.json): normal screen (1 key = fixed, 2-5 = lenticular, left tilt -> right tilt), swipe-up screen, AOD.
    A key is a picture id (exported here as PNG at the canvas size, without text: the fixed text goes on top as
    its own layer, text.png) or 'ch:<id>' = a character wallpaper that project already has (referenced, not copied)."""
    import shutil
    S = saved(); d = f'out/compose/{target}'; os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    W, H = canvas(target); text = text_on(target)
    keys = [k for _, k in lock_slots(S.get('lenticular', {}).get(target))] + [S.get('unlock', {}).get(target), S.get('aod', {}).get(target), S.get('home', {}).get(target)]
    total, done, labels = sum(1 for k in keys if k and not k.startswith('ch:')), [0], arts()

    def ref(key, name, with_text=False):
        if not key:
            return None
        if key.startswith('ch:'):
            return dict(kind='character', id=key[3:], source=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gyro', 'out_all', key[3:]).replace('\\', '/'))
        f = f'{name}_{key}.png'
        done[0] += 1; print(f'PART {done[0]}/{total} {labels.get(key, {}).get("label", key)}', flush=True)   # progress for the tool
        save(build(target, key) if with_text else base(target, key), f'{d}/{f}'); print('saved', f'{d}/{f}', flush=True)
        return dict(kind='picture', id=key, file=f, text_baked=bool(with_text and text))

    lock = [dict(ref(k, f'normal{n + 1}'), pos=p) for n, (p, k) in enumerate(lock_slots(S.get('lenticular', {}).get(target)))]
    effect = ('lenticular' if len(lock) > 1 else 'character-tilt' if lock and lock[0]['kind'] == 'character' else 'fixed' if lock else None)
    man = dict(target=target, size=[W, H], text='text.png' if text else None,
               normal=dict(effect=effect, order='pos -2 (left tilt) .. 0 (centre, at rest) .. +2 (right tilt)', frames=lock),
               unlock=ref(S.get('unlock', {}).get(target), 'unlock'),
               aod=ref(S.get('aod', {}).get(target), 'aod', with_text=True),     # None = same as the normal screen
               home=ref(S.get('home', {}).get(target), 'home'))                  # None = what the swipe up ends on
    if text:
        rest = min(lock_slots(S.get('lenticular', {}).get(target)), key=lambda e: abs(e[0]), default=(0, None))[1]
        if rest in AUTO:           # one text layer over every lock picture: coloured for the one seen at rest (as tool.html)
            lum = cv2.GaussianBlur(base(target, rest).mean(2), (0, 0), 3)
            k = np.clip((lum - 110) / 40, 0, 1)[..., None]
            a = np.asarray(Image.open(f'out/tool/ova_{target}_{W}x{H}.png')).astype(np.float32)
            Image.fromarray(np.dstack([NAVY * k + WHITE * (1 - k), a]).round().astype(np.uint8), 'RGBA').save(f'{d}/text.png')
        else:
            shutil.copy(f'out/tool/ov_{target}_{W}x{H}.png', f'{d}/text.png')
    json.dump(man, open(f'{d}/manifest.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('saved', f'{d}/manifest.json', flush=True)


if __name__ == '__main__':
    kind = sys.argv[1]
    if kind == 'overlays':
        overlays(*sys.argv[2:3]); sys.exit()
    if kind == 'compose':
        compose(sys.argv[2]); print('ALL DONE', flush=True); sys.exit()
    for i in sys.argv[2:] or [i for i, v in arts().items() if v.get('only') in (None, kind)]:
        out = build(kind, i)
        save(out, f'out/{kind}_{i}.png'); preview(out, f'out/{kind}_{i}_preview.jpg')
        print('saved', f'out/{kind}_{i}.png', out.shape[1], 'x', out.shape[0], flush=True)
    print('ALL DONE', flush=True)
