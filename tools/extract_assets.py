"""Rebuild site/assets/ from the local wallpaper tool folder and the gyro-wallpaper project. Both are only read.

    python tools/extract_assets.py --tool <wallpaper tool folder> [--gyro C:/project/gyro-wallpaper] [--only CH10001_SUD ...]

What lands in site/assets/ (everything the site needs, nothing else):
    config.json                 devices and models, pictures, characters, constants shared with the Python tool
    art/<id>.webp               pictures, copied as they are
    thumb/<id>.jpg, thumb/ch_<id>.jpg
    text/ov_<target>_<WxH>.png  fixed text with its shadow (RGBA); text/ova_... = plain text alpha for 'auto' pictures
    template.json               the .tendies skeleton (gyro-wallpaper/template): every file as base64, and the
                                plists that packaging rewrites also as tagged JSON
    char/<id>/<ph|pad>.json     the character scenes of make_tendies.py (tilt = lock screen, cutin = swipe up) as
                                ready CAML layers + bindings, built on an empty document so the site only shifts ids
    char/<id>/*.webp            their pictures (lossy WebP q92; the site re-encodes them as PNG into the .tendies)
    char/_shared/*.webp         pictures every character uses (the torn white lines of the cut-in)
"""
import sys
sys.dont_write_bytecode = True          # never leave __pycache__ in the folders we only read
import argparse, base64, hashlib, json, os, plistlib, re, shutil, tempfile

from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'site', 'assets')
Q = 92


def jdump(obj, path, **kw):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(',', ':'), **kw)


# ---------------------------------------------------------------- pictures, thumbnails, text layers
# where the character is across a wide picture (0..1), so a phone starts on it instead of the middle: the game's
# animated illustrations (import_folder.py 'vt..'), one landscape picture for both devices
FOCUS = dict(vt02=.37, vt05=.37, vt10=.38, vt16=.55, vt27=.27, vt28=.66, vt29=.42, vt30=.45)


def pictures(tool):
    cfg = json.load(open(os.path.join(tool, 'out/tool/config.json'), encoding='utf-8'))
    for d in ('art', 'thumb', 'text'):
        shutil.rmtree(os.path.join(OUT, d), ignore_errors=True); os.makedirs(os.path.join(OUT, d))
    arts = []
    for a in cfg['arts']:
        src = os.path.join(tool, f'input/art_{a["id"]}.webp')
        if not os.path.exists(src):
            print('skip (no file)', a['id']); continue
        shutil.copy(src, os.path.join(OUT, f'art/{a["id"]}.webp'))
        shutil.copy(os.path.join(tool, f'out/tool/th_{a["id"]}.jpg'), os.path.join(OUT, f'thumb/{a["id"]}.jpg'))
        arts.append(dict(a, fx=FOCUS[a['id']]) if a['id'] in FOCUS else a)
    for target, models in cfg['models'].items():
        for m in models:
            for kind in ('ov', 'ova'):
                shutil.copy(os.path.join(tool, f'out/tool/{kind}_{target}_{m}.png'), os.path.join(OUT, f'text/{kind}_{target}_{m}.png'))
    print('pictures', len(arts))
    return cfg['models'], arts



# Android phone and tablet sizes (site/js/app.js ANDROID) are not in the tool's model list: their text layers are drawn here with
# the tool's own layout code (make_new.text_items / put, as make_new.overlays does) at those sizes.
ANDROID = (('iphone', '1080x2340'), ('iphone', '1080x2400'), ('iphone', '1080x2520'), ('ipad', '2560x1600'), ('ipad', '2400x1600'))


def android_text(tool):
    import numpy as np
    sys.path.insert(0, tool); here = os.getcwd(); os.chdir(tool)
    import make_new as M
    T = M.text_layers()
    for t, m in ANDROID:
        if os.path.exists(os.path.join(OUT, f'text/ov_{t}_{m}.png')):
            continue                                  # also an iPhone size (12·13 mini): copied from the tool already
        W, H = (int(v) for v in m.split('x'))
        blk, wht, msk = np.zeros((H, W, 3), np.float32), np.full((H, W, 3), 255, np.float32), np.zeros((H, W, 3), np.float32)
        for name, c in M.text_items(W, H):
            blk, wht, msk = M.put(blk, T, name, c), M.put(wht, T, name, c), M.put(msk, T, name, c, plain=True)
        A = np.clip(1 - (wht - blk).mean(2) / 255, 0, 1)
        C = np.clip(blk / np.maximum(A, 1e-3)[..., None], 0, 255)
        Image.fromarray(np.dstack([C, A * 255]).round().astype(np.uint8), 'RGBA').save(os.path.join(OUT, f'text/ov_{t}_{m}.png'))
        Image.fromarray(np.clip(msk[..., 0], 0, 255).round().astype(np.uint8), 'L').save(os.path.join(OUT, f'text/ova_{t}_{m}.png'))
        print('android text', m, flush=True)
    os.chdir(here)


# The Android tablet standing up (app.js 'padv', the tablet sizes turned): the phone layout (make_new.text_items portrait)
# with the scale halfway between the phone's by width and by height, as a tablet is wider than a phone; the right lines
# start a little higher so they end above the title (tab-drafts / 2026-12-14).
PADV = ('1600x2560', '1600x2400')


# Foldables (app.js FOLD): the cover screen and the main screen of each model, each a picture of its own size
# (text/ov_fold_<WxH>.png). A narrow cover takes the phone layout, a wide main (Fold8, 4:3) the tablet one; a cover or
# main between the two (0.6 .. 0.9 wide) the upright tablet's layout (padv_text): the phone layout scaled halfway
# between the screen's width and height, so the lines stand at the sides clear of the title.
FOLD = ('1248x1972', '2448x1848', '1080x2520', '2256x2504', '1968x2184', '968x2376', '1856x2160', '904x2316', '1812x2176',
        '832x2268', '1768x2208', '720x1680', '1536x2152')


def fold_text(tool):
    import numpy as np
    sys.path.insert(0, tool); here = os.getcwd(); os.chdir(tool)
    import make_new as M
    T = M.text_layers()
    for m in FOLD:
        W, H = (int(v) for v in m.split('x'))
        if W > H or W / H < 0.5:
            items = M.text_items(W, H)
        else:
            u = (W / 1882 + H / (1882 * 2400 / 1080)) / 2
            items = [('title', dict(s=1.2547 * u, at=(W / 2, 0.5125 * H), shadow=0.45)), ('right', dict(s=1.1 * u, at=(W - 90 * u, 0.19 * H), shadow=0.45)),
                     ('left', dict(s=1.1 * u, at=(90 * u, 0.71 * H), shadow=0.45)), ('lic', dict(s=u, at=(W / 2, 0.962 * H), shadow=0.35))]
        blk, wht, msk = np.zeros((H, W, 3), np.float32), np.full((H, W, 3), 255, np.float32), np.zeros((H, W, 3), np.float32)
        for name, c in items:
            blk, wht, msk = M.put(blk, T, name, c), M.put(wht, T, name, c), M.put(msk, T, name, c, plain=True)
        A = np.clip(1 - (wht - blk).mean(2) / 255, 0, 1)
        C = np.clip(blk / np.maximum(A, 1e-3)[..., None], 0, 255)
        Image.fromarray(np.dstack([C, A * 255]).round().astype(np.uint8), 'RGBA').save(os.path.join(OUT, f'text/ov_fold_{m}.png'))
        Image.fromarray(np.clip(msk[..., 0], 0, 255).round().astype(np.uint8), 'L').save(os.path.join(OUT, f'text/ova_fold_{m}.png'))
        print('fold text', m, flush=True)
    os.chdir(here)


def padv_text(tool):
    import numpy as np
    sys.path.insert(0, tool); here = os.getcwd(); os.chdir(tool)
    import make_new as M
    T = M.text_layers()
    for m in PADV:
        W, H = (int(v) for v in m.split('x'))
        u = (W / 1882 + H / (1882 * 2400 / 1080)) / 2
        items = [('title', dict(s=1.2547 * u, at=(W / 2, 0.5125 * H), shadow=0.45)), ('right', dict(s=1.1 * u, at=(W - 90 * u, 0.19 * H), shadow=0.45)),
                 ('left', dict(s=1.1 * u, at=(90 * u, 0.71 * H), shadow=0.45)), ('lic', dict(s=u, at=(W / 2, 0.962 * H), shadow=0.35))]
        blk, wht, msk = np.zeros((H, W, 3), np.float32), np.full((H, W, 3), 255, np.float32), np.zeros((H, W, 3), np.float32)
        for name, c in items:
            blk, wht, msk = M.put(blk, T, name, c), M.put(wht, T, name, c), M.put(msk, T, name, c, plain=True)
        A = np.clip(1 - (wht - blk).mean(2) / 255, 0, 1)
        C = np.clip(blk / np.maximum(A, 1e-3)[..., None], 0, 255)
        Image.fromarray(np.dstack([C, A * 255]).round().astype(np.uint8), 'RGBA').save(os.path.join(OUT, f'text/ov_padv_{m}.png'))
        Image.fromarray(np.clip(msk[..., 0], 0, 255).round().astype(np.uint8), 'L').save(os.path.join(OUT, f'text/ova_padv_{m}.png'))
        print('tablet upright text', m, flush=True)
    os.chdir(here)

# The iPad (iOS): one file for both ways up. The text layer sits on the landscape band, so its licence line floated at 85%
# of an upright screen: it is taken off there (everything below the left lines' end is only the licence), and drawn
# apart for the square below the band, which only an upright iPad shows (site/js/caml.js UP_LIC, the same numbers).
UP_LIC = (0.25, 0.935, 0.5, 0.045)


def ipad_text(tool):
    import numpy as np
    sys.path.insert(0, tool); here = os.getcwd(); os.chdir(tool)
    import make_new as M
    android = {m for t, m in ANDROID if t == 'ipad'}
    for f in sorted(os.listdir(os.path.join(OUT, 'text'))):
        m = re.fullmatch(r'ova?_ipad_(\d+x\d+)\.png', f)
        if not m or m[1] in android:
            continue
        p = os.path.join(OUT, 'text', f); a = np.array(Image.open(p)); W, H = (int(v) for v in m[1].split('x'))
        a[round(H - 150 * W / 2732):] = 0
        Image.fromarray(a).save(p)
    S = 2752; x, y, w, h = (v * S for v in UP_LIC); W, H = round(w), round(h)
    T, c = M.text_layers(), dict(s=0.72 * S / 1882, at=(W / 2, 0.962 * S - y), shadow=0.35)      # the phone's size and height on an upright iPad
    blk, wht = M.put(np.zeros((H, W, 3), np.float32), T, 'lic', c), M.put(np.full((H, W, 3), 255, np.float32), T, 'lic', c)
    A = np.clip(1 - (wht - blk).mean(2) / 255, 0, 1); C = np.clip(blk / np.maximum(A, 1e-3)[..., None], 0, 255)
    Image.fromarray(np.dstack([C, A * 255]).round().astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'text/ov_ipad_lic.png'))
    os.chdir(here)


# ---------------------------------------------------------------- .tendies skeleton
def tag(v):
    """plist value -> JSON that keeps the types a binary plist distinguishes."""
    if isinstance(v, bool) or isinstance(v, (int, str)):
        return v
    if isinstance(v, float):
        return {'$$real': v}
    if isinstance(v, bytes):
        return {'$$data': base64.b64encode(v).decode()}
    if isinstance(v, plistlib.UID):
        return {'$$uid': v.data}
    if isinstance(v, dict):
        return {k: tag(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [tag(x) for x in v]
    raise TypeError(type(v))


REWRITTEN = ('Wallpaper.plist', 'com.apple.posterkit.provider.contents.userInfo',
             'com.apple.posterkit.provider.identifierURL.suggestionMetadata.plist',
             '.com.apple.posterkit.provider.contents.configurableOptions.plist')


def template(gyro):
    root = os.path.join(gyro, 'template'); files = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), root).replace('\\', '/')
            b = open(os.path.join(d, f), 'rb').read()
            files[rel] = {'b64': base64.b64encode(b).decode(), **({'plist': tag(plistlib.loads(b))} if f in REWRITTEN else {})}
    jdump(files, os.path.join(OUT, 'template.json'))
    print('template', len(files))


# ---------------------------------------------------------------- characters
class Store:
    """Pictures of one character, saved once each (same pixels -> same file)."""
    def __init__(self, label):
        self.dir, self.label, self.seen = os.path.join(OUT, 'char', label), label, {}
        shutil.rmtree(self.dir, ignore_errors=True); os.makedirs(self.dir)
        os.makedirs(os.path.join(OUT, 'char/_shared'), exist_ok=True)

    def put(self, name, im, shared=False):
        key = hashlib.sha1(im.mode.encode() + bytes(str(im.size), 'ascii') + im.tobytes()).hexdigest()
        if key not in self.seen:
            rel = f'_shared/{name}.webp' if shared else f'{self.label}/{name}.webp'
            small = im.width * im.height < 300_000           # tiny pictures get stretched a lot: keep them exact
            im.save(os.path.join(OUT, 'char', rel), 'WEBP', lossless=True, method=6) if small else \
                im.save(os.path.join(OUT, 'char', rel), 'WEBP', quality=Q, method=6, alpha_quality=100)
            self.seen[key] = rel
        return self.seen[key]


def readonly_flats(E, sim_caml):
    """Replace build_erin.flats with one that never writes into the gyro project: its cached pictures when they
    exist, otherwise rendered into a temporary folder (returned, for the caller to remove)."""
    cache = tempfile.mkdtemp(prefix='astrae_flats_')

    def flats(g, fixed, scales, scene_fn=None):
        d0, caml = scene_fn() if scene_fn else E.scene_intro(g, 'unlock', fixed=fixed, banner=False)
        key = hashlib.sha256(caml.encode()).hexdigest()[:10]; out = []
        for u, sc in zip((0, 1), scales):
            name = f'_flat_{g.name}_{u}_{sc}_{key}.png'
            path = os.path.join(E.FR, name)
            if not os.path.exists(path):
                path = os.path.join(cache, name); tmp = os.path.join(cache, g.name)
                if not os.path.exists(path):
                    print('  rendering', name, flush=True)
                    os.makedirs(tmp, exist_ok=True)
                    for n, im in d0.assets.items():
                        im.save(os.path.join(tmp, n))
                    open(os.path.join(tmp, '_scene.caml'), 'w', encoding='utf-8').write(caml)
                    top, props, par = sim_caml.load(os.path.join(tmp, '_scene.caml'))
                    sim_caml.render(top, props, par, tmp, 'lock', 'home', u, (0, 0), out_scale=sc).convert('RGB').save(path)
            out.append(Image.open(path))
        return out
    E.flats = flats
    return cache


def characters(tool, gyro, only):
    sys.path[:0] = [tool, gyro, os.path.join(gyro, 'tools')]
    os.chdir(tool)                                            # make_new reads layout.json / arts.json from its folder
    import build as B, build_erin as E, build_all as A, sim_caml
    import make_tendies as MT
    E.BARS_FROM, E.BARS_DONE = 0.22, 0.48   # site: the cut-in's black bars come down right after the eyes open and sooner (gyro-wallpaper: 0.30, 0.60)

    cache = readonly_flats(E, sim_caml)

    names = {c['id']: c['name'] for c in json.load(open('out/tool/unlock/unlock.json', encoding='utf-8'))['chars']}
    infos = {i['label']: i for i in json.load(open(os.path.join(A.INFO, 'info.json'), encoding='utf-8')) if 'error' not in i}
    os.makedirs(os.path.join(OUT, 'thumb'), exist_ok=True)
    chars = []
    for label in sorted(names):
        if label not in infos:
            print('skip (no info)', label); continue
        chars.append(dict(id=label, name=names[label]))
        shutil.copy(f'out/tool/unlock/th_{label}.jpg', os.path.join(OUT, f'thumb/ch_{label}.jpg'))
        if only and label not in only:
            continue
        st = Store(label)
        for target, short in (('iphone', 'ph'), ('ipad', 'pad')):
            dev = MT.Dev(target)
            g, card, (closed, opened) = MT.character(dev, label)
            strip_w = 6 if dev.phone else 16
            pxo = opened.width / dev.W

            def frag(build):
                d = B.Doc(); layers = build(d); amap = {}
                for n, im in d.assets.items():
                    stem = n[:-4]
                    if '__tilt_s' in n:                       # a strip of the eyes-open picture: cut on the site
                        i = int(stem[-3:])
                        box = [round(i * strip_w * pxo), 0, round(min((i + 1) * strip_w, dev.W) * pxo), opened.height]
                        assert im.tobytes() == opened.crop(box).tobytes(), n
                        amap[n] = [st.put(f'{short}_open', opened), box]
                    else:
                        short_name = stem.split('__', 1)[1]
                        shared = 'edge' in short_name
                        amap[n] = [st.put(('edge_top' if 'top' in short_name else 'edge_bottom')
                                          if shared else f'{short}_{short_name}', im, shared)]
                return dict(n=d.n, layers=layers, parallax=d.parallax, props=d.props, assets=amap)

            out = dict(W=dev.W, H=dev.H, px=dev.px, name=g.name,
                       tilt=frag(lambda d: MT.tilt(d, dev, label)), cutin=frag(lambda d: MT.cutin(d, g, card)),
                       closed=st.put(f'{short}_tilt_closed', closed), open=st.put(f'{short}_open', opened))
            jdump(out, os.path.join(st.dir, f'{short}.json'))
        print('character', label, flush=True)
    shutil.rmtree(cache, ignore_errors=True)
    # sweep, lens_range: the site crossfades its pictures, narrower and sooner than the local tool's band sweep (MT.SWEEP, MT.RANGE). lens_range 0.24 was set with five slots; with three it put the crossfade start at tilt 0.04 (switched at a slight turn)
    return chars, dict(fade_in=MT.FADE_IN, home_at=MT.HOME_AT, range=MT.RANGE, lens_range=0.30, sweep=0.5, band=MT.BAND, ipad_s=E.IPAD_S, ipad_products=list(E.IPAD_PRODUCTS),
                       phone=[B.W, B.H, B.PX], wp_dir=B.WP_DIR, ref_uuid=B.REF_UUID, contents=B.CONTENTS)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--tool', required=True, help='folder of the local wallpaper tool (tool.html, make_new.py, ...)')
    ap.add_argument('--gyro', default=r'C:\project\gyro-wallpaper')
    ap.add_argument('--only', nargs='*', help='rebuild the scenes of these characters only')
    a = ap.parse_args()
    tool, gyro = os.path.abspath(a.tool), os.path.abspath(a.gyro)
    os.makedirs(OUT, exist_ok=True)
    models, arts = pictures(tool)
    android_text(tool)
    padv_text(tool)
    fold_text(tool)
    ipad_text(tool)
    template(gyro)
    chars, const = characters(tool, gyro, a.only)
    jdump(dict(models=models, arts=arts, chars=chars, **const), os.path.join(OUT, 'config.json'))
    files = [os.path.join(d, f) for d, _, fs in os.walk(OUT) for f in fs]
    big = max(files, key=os.path.getsize)
    print(f'assets: {len(files)} files, {sum(map(os.path.getsize, files)) / 1e6:.1f} MB, '
          f'largest {os.path.relpath(big, OUT)} {os.path.getsize(big) / 1e6:.1f} MB')
