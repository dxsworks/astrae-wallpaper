"""Assemble the tool's composition (layout.json) into ONE .tendies wallpaper for iOS 27 (Erosion).

    python make_tendies.py iphone|ipad
        -> out/tendies/<target>/ios27/astrae_<target>.tendies  (iOS 27: Erosion)
           out/tendies/<target>/ios26/astrae_<target>.tendies  (iOS 26 and below: Nugget; same scene, older package layout)
           out/tendies/<target>/preview.jpg                    (approximate renderer)

It reuses the gyro-wallpaper project read-only: its CAML writer and packager (build.py), the character scenes
(build_all.scene, build_erin.scene_tilt, built here on our own document) and its approximate renderer (sim_caml.py).

One wallpaper, three states (all on plain layers, with the same kinds of bindings that project already uses):
  lock    pictures in up to five positions, -2 .. +2, 0 = centre = what you see holding the phone still.
          One picture = fixed. Several = lenticular: the leftmost is the base and every next one comes in from
          the right behind a band of fine lines that sweeps across the screen with left/right tilt, the way the
          switch travels over a real lenticular card (two clip windows per picture, translation only).
          A character stands alone: eyes closed at rest, tilting opens the eyes and brings the cut-in
          (that project's "tilt" wallpaper).
          The fixed text is one layer above everything of the lock screen, so the letters are never striped.
  unlock  swiping up fades the unlock entry in over the first FADE_IN of the swipe; a character then plays its
          eyes-open + cut-in exactly as in that project, and keeps moving behind the cut-in up to the end.
  home    optional picture for the home screen: comes in over the last stretch of the swipe (HOME_AT .. 1), on top
          of whatever the swipe showed. Without it the home screen keeps the end of the swipe-up entry.
  aod     always-on display: one opaque picture shown only in the sleep state.
"""
import json, os, shutil, sys
from PIL import Image, ImageEnhance, ImageFilter

GYRO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gyro')   # source/gyro, next to this folder
sys.path.insert(0, GYRO)
sys.path.insert(0, os.path.join(GYRO, 'tools'))
import build as B, build_erin as E, build_all as A, sim_caml
import make_new

HOME_AT = 0.80        # unlock progress at which the home screen picture starts to replace the swipe-up entry (full at 1)
FADE_IN = 0.10        # unlock progress at which the swipe-up entry has fully replaced the lock screen
# iOS version chosen in the tool (layout.json "os") -> package layout. ios27 = Clownfish layout for Erosion;
# ios26 = CAPlayground layout that Nugget reads (iOS 26 and below). '27.3' (and later) has no working importer.
OS_VARIANT = {'27': 'ios27', '26': 'ios26', '26.4': 'ios26', '18': 'ios26'}
RANGE = 0.31          # tilt (0..1) by which the outermost lock picture is reached. On a real iPad a tilt of 0.2
                      # already felt like "quite a lot" and 0.6 was out of reach; 0.35 switched a little late, 0.27 too fast.
SWEEP = 0.8           # share of one position's tilt stretch that the switch to the next picture takes (0.5 felt abrupt)
T_EYE, T_BAR, T_TEXT = ((round(a * RANGE, 4), round(b * RANGE, 4)) for a, b in ((0.185, 0.48), (0.48, 1), (0.815, 1)))
                      # a character alone on the lock screen: |tilt| where the eyes open, the bars come in, the lettering
                      # fades in, as shares of RANGE. The gyro project's own values (0.12-0.70) reach past what a real iPad
                      # comfortably tilts, so they are squeezed into RANGE like the lenticular (tool.html chTilt: same shares).
BAND = 0.16           # width of the sweeping band of fine lines, as a share of the canvas width


class Dev:
    """Canvas of one device in points (y up), asset scale, and the rectangle a picture from the tool fills."""
    def __init__(self, target):
        cw, ch = make_new.canvas(target)
        self.target, self.phone = target, target == 'iphone'
        if self.phone:
            self.W, self.H, self.px, self.products = B.W, B.H, B.PX, ()
            self.band = (0, 0, self.W, self.H)
        else:                 # square canvas; a landscape iPad shows its middle band, a portrait one the middle column
            S = E.IPAD_S; bh = S * ch / cw
            self.W, self.H, self.px, self.products = S, S, 1.5, E.IPAD_PRODUCTS
            self.band = (0, (S - bh) / 2, S, (S + bh) / 2)
        self.size = (round(self.W * self.px), round(self.H * self.px))

    def cover(self, im, size):
        s = max(size[0] / im.width, size[1] / im.height)
        im = im.resize((max(size[0], round(im.width * s)), max(size[1], round(im.height * s))), Image.LANCZOS)
        x, y = (im.width - size[0]) // 2, (im.height - size[1]) // 2
        return im.crop((x, y, x + size[0], y + size[1]))

    def picture(self, path):
        """A canvas-sized picture from the tool -> full-canvas asset (iPad: sharp band, blurred fill beyond it)."""
        im = Image.open(path).convert('RGB')
        x0, y0, x1, y1 = self.band
        band = self.cover(im, (round((x1 - x0) * self.px), round((y1 - y0) * self.px)))
        if band.size == self.size:
            return band
        out = ImageEnhance.Brightness(self.cover(im, self.size).filter(ImageFilter.GaussianBlur(40))).enhance(0.55)
        out.paste(band, (round(x0 * self.px), round((self.H - y1) * self.px)))
        return out

    def band_layer(self, d, name, img, **kw):
        x0, y0, x1, y1 = self.band
        return d.layer(name, x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2, img=img, **kw)


def character(dev, label):
    """A character of the gyro project on this device: geometry, card, and its flat eyes-closed / eyes-open
    canvas pictures exactly as that project cached them (so nothing is rendered or written there)."""
    infos = {i['label']: i for i in json.load(open(os.path.join(A.INFO, 'info.json'), encoding='utf-8')) if 'error' not in i}
    ph, pad, card = A.geoms(infos[label])
    g = ph if dev.phone else pad
    flats = E.flats(g, 'F', (3, 3) if dev.phone else (2, 1.5), scene_fn=lambda: A.scene(g, card, 'unlock', banner=False))
    return g, card, flats


def bounds(pos):
    """Tilt values (-1 left .. +1 right) where the lock screen switches from one filled position to the next, and
    the tilt span of one switch. Each position owns an equal stretch around its own place, so the centre (0) is
    what you see at rest, and the outermost one is reached at about RANGE."""
    wd = 2 * RANGE / (2 * max(max(abs(p) for p in pos), 1) + 1)
    return [(a + b) / 2 * wd for a, b in zip(pos, pos[1:])], SWEEP * wd


def comb(band, q, h, px=4):
    """Mask of the sweeping band (alpha only): fine vertical lines, q wide, that grow from nothing on the left to
    solid on the right over a faint ramp, so old and new picture interlace like under a lenticular lens."""
    w = round(band * px)
    im = Image.new('L', (w, 1))
    row = [round(140 * x / w) for x in range(w)]
    for x in range(w):
        c = (x // (q * px) + 0.5) * q * px / w               # centre of this line, 0..1 across the band
        if x % (q * px) >= q * px * (1 - c):
            row[x] = 255
    im.putdata(row)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.putalpha(im.resize((w, h)))
    return out


def lens(d, dev, frames, pos):
    """Leftmost entry as the base. Every next one stays put on screen behind two clip windows that slide in from
    the right with tilt (outer holder +x, inner holders -x, as build.scene_lenticular_strips moves its windows):
    a narrow band masked into fine lines, then a plain window that keeps the picture covered up to tilt +1."""
    W, H, px = dev.W, dev.H, dev.px
    kids = [d.layer('Lens 0', W, H, W / 2, H / 2, img=d.asset('lens_0.png', frames[0]))]
    if len(frames) == 1:
        return kids
    band = round(BAND * W); q = max(2, round(W / 344))
    lines_img = d.asset('lens_comb.png', comb(band, q, 8))
    bs, S = bounds(pos)
    m = (W + band) / S                                        # window speed, pt per unit tilt
    for j, b in enumerate(bs):
        t1 = b - S / 2                                        # the band enters at the right edge at this tilt
        x0 = W + m * t1                                       # left edge of the band at tilt 0
        ws = m * (1 - t1)                                     # plain window: still covers the canvas at tilt +1
        nm = f'Lens {j + 1}'
        full = d.asset(f'lens_{j + 1}.png', frames[j + 1])
        soft = d.asset(f'lens_{j + 1}_band.png', frames[j + 1].resize((frames[j + 1].width // 2, frames[j + 1].height // 2), Image.LANCZOS))

        def window(tag, left, width, img):                    # a clip window at `left` inside the holder; picture fixed on screen
            inner = d.layer(f'{nm} {tag} In', W, H, -(x0 + left) + W / 2, H / 2, kind='CATransformLayer',
                            children=[d.layer(f'{nm} {tag} Picture', W, H, W / 2, H / 2, img=img)])
            d.gyro(f'{nm} {tag} In', 'x', 'transform.translation.x', -m, m, view='Background')
            return d.layer(f'{nm} {tag} Win', width, H, left + width / 2, H / 2, clip=True, children=[inner])

        mask = d.layer(f'{nm} Comb', band, H, band / 2, H / 2, img=lines_img)      # a layer's mask sits in its own element
        lines = window('Band', 0, band, soft).replace('<sublayers>', f'<mask>{mask}</mask><sublayers>', 1)
        outer = d.layer(f'{nm} Out', band + ws, H, x0 + (band + ws) / 2, H / 2, kind='CATransformLayer',
                        children=[lines, window('Solid', band, ws, full)])
        d.gyro(f'{nm} Out', 'x', 'transform.translation.x', m, -m, view='Background')
        kids.append(outer)
    return kids


def tilt(d, dev, label):
    """build_erin.scene_tilt for this character (eyes closed at rest; tilting opens them, then the cut-in), built
    into our document: while it runs, that module's new document is ours and its closing caml() hands us the layers."""
    g, card, flats = character(dev, label)
    real_doc, real_flats, got = B.Doc, E.flats, {}
    real_t = E.T_EYE, E.T_BAR, E.T_TEXT
    B.Doc, E.flats = (lambda: d), (lambda *a, **k: flats)
    E.T_EYE, E.T_BAR, E.T_TEXT = T_EYE, T_BAR, T_TEXT
    d.caml = lambda bg, fl, **k: got.update(bg=bg) or ''
    try:
        E.scene_tilt(g, 'F', strip_w=6 if dev.phone else 16, scales=(3, 3) if dev.phone else (2, 1.5))
    finally:
        B.Doc, E.flats = real_doc, real_flats
        E.T_EYE, E.T_BAR, E.T_TEXT = real_t
        del d.caml
    return got['bg']


def cutin(d, g, card):
    """build_all.scene(g, card, 'unlock') on our document, with every part that is visible at progress 0 fading
    in over FADE_IN (dark backdrop, first frame, edge extensions) so it replaces the lock screen underneath."""
    W, H, M = g.W, g.H, A.MARGIN
    fade = E.states_for('unlock', *E.ramp(0, FADE_IN))
    reg = A.region(g, card)
    (x0, y0), (x1, y1) = g.to_canvas(reg[0], reg[1]), g.to_canvas(reg[2], reg[3])
    seq = A.sequence(g)                                        # intro frames + in-between pictures: no pause while the bars come in
    imgs = [Image.open(q[1]).convert('RGB') for q in seq]
    kids = []
    if y1 < H + M:
        kids.append(d.layer('Ext Top', x1 - x0, H + 40 - y1 + 1, (x0 + x1) / 2, (y1 - 1 + H + 40) / 2, opacity=0,
                            img=d.asset(f'{g.name}__ext_top.png', A.extension(imgs[-1], True))))
        d.state('Ext Top', 'opacity', *fade, view='Background')
    if y0 > -M:
        kids.append(d.layer('Ext Bottom', x1 - x0, y0 + 1 + 40, (x0 + x1) / 2, (y0 + 1 - 40) / 2, opacity=0,
                            img=d.asset(f'{g.name}__ext_bottom.png', A.extension(imgs[-1], False))))
        d.state('Ext Bottom', 'opacity', *fade, view='Background')
    for i, im in enumerate(imgs):
        pic = d.layer(f'Frame {i}', x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2, img=d.asset(f'{g.name}__{seq[i][0]}.png', im))
        inner = d.layer(f'Frame Fall {i}', W, H, W / 2, H / 2, children=[pic])
        outer = d.layer(f'Frame Rise {i}', W, H, W / 2, H / 2, opacity=0, children=[inner])
        rise = fade if i == 0 else E.states_for('unlock', *E.ramp(seq[i][3], seq[i][2]))
        d.state(f'Frame Rise {i}', 'opacity', *rise, view='Background')
        if i < len(imgs) - 1:
            lo, hi = E.ramp(seq[i + 1][2], seq[i + 1][2] + E.FADE)
            d.state(f'Frame Fall {i}', 'opacity', *E.states_for('unlock', 1 - lo, 1 - hi), view='Background')
        kids.append(outer)
    kids += A.tail(d, g, card, 'unlock')                       # behind the finished cut-in she keeps moving to the end of the swipe
    gyro = d.layer('Scene Gyro', W, H, W / 2, H / 2, kind='CATransformLayer', children=kids)
    d.gyro('Scene Gyro', 'x', 'transform.translation.x', -5, 5, view='Background')
    d.gyro('Scene Gyro', 'y', 'transform.translation.y', -5, 5, view='Background')
    back = d.layer('Backdrop', W, H, W / 2, H / 2, opacity=0, color=' '.join(f'{c / 255:.4f}' for c in E.DARK))
    d.state('Backdrop', 'opacity', *fade, view='Background')
    return [back, gyro] + E.cutin_bars(g, d, 'unlock', 'F') + E.cutin_overlay(g, d, 'unlock', 'F')


def assemble(target):
    if make_new.saved().get('os', {}).get(target) == '27.3':
        sys.exit('iOS 27.3 이상에는 움직이는 배경화면을 넣을 방법이 없어요 (가이드 5장: 그림 한 장으로 쓰기)')
    step = lambda i, label: print(f'STEP {i}/5 {label}', flush=True)      # progress for the tool (tool_server /status)
    step(1, '그림 준비')
    make_new.compose(target)                                   # export the pictures at canvas size + text layer
    src = f'out/compose/{target}'
    man = json.load(open(f'{src}/manifest.json', encoding='utf-8'))
    dev = Dev(target); W, H = dev.W, dev.H
    d = B.Doc()

    def still(e, closed=False):                                # an entry as one full-canvas picture
        if e['kind'] == 'character':
            return character(dev, e['id'])[2][0 if closed else 1].convert('RGB').resize(dev.size, Image.LANCZOS)
        return dev.picture(f'{src}/{e["file"]}')

    lock = man['normal']['frames']
    if not lock:
        sys.exit('잠금화면에 한 장은 넣어 주세요')
    step(2, '잠금화면 조립')
    layers = [d.layer('Base', W, H, W / 2, H / 2, color='0 0 0')]
    alone = len(lock) == 1 and lock[0]['kind'] == 'character'  # a character has the lock screen to itself
    layers += tilt(d, dev, lock[0]['id']) if alone else lens(d, dev, [still(e) for e in lock], [e['pos'] for e in lock])
    if man['text']:
        layers.append(dev.band_layer(d, 'Text', d.asset('text.png', Image.open(f'{src}/text.png').convert('RGBA'))))
    step(3, '밀어 올릴 때·꺼진 화면 조립')
    u = man['unlock']
    if u and u['kind'] == 'character':
        g, card, _ = character(dev, u['id'])
        layers += cutin(d, g, card)
    elif u:
        layers.append(d.layer('Unlock Picture', W, H, W / 2, H / 2, opacity=0, img=d.asset('unlock.png', dev.picture(f'{src}/{u["file"]}'))))
        d.state('Unlock Picture', 'opacity', *E.states_for('unlock', *E.ramp(0, FADE_IN)), view='Background')
    h = man.get('home')
    if h:
        layers.append(d.layer('Home Picture', W, H, W / 2, H / 2, opacity=0, img=d.asset('home.png', dev.picture(f'{src}/{h["file"]}'))))
        d.state('Home Picture', 'opacity', *E.states_for('unlock', *E.ramp(HOME_AT, 1)), view='Background')
    if man['aod']:                                             # a picture has the text baked in; a character gets the text layer on top
        aod = [d.layer('AOD Picture', W, H, W / 2, H / 2, img=d.asset('aod.png', still(man['aod'], closed=True)))]
        if man['text'] and man['aod']['kind'] == 'character':
            aod.append(dev.band_layer(d, 'AOD Text', 'text.png'))
        layers.append(d.layer('AOD', W, H, W / 2, H / 2, opacity=0, children=aod))
        d.state('AOD', 'opacity', 0, 0, 1, view='Background')
    caml = d.caml(layers, [], W=W, H=H)

    name = f'astrae_{target}'
    B.OUT = os.path.abspath(f'out/tendies/{target}'); B.OPTIMIZE = False
    shutil.rmtree(B.OUT, ignore_errors=True)
    ver = make_new.saved().get('os', {}).get(target)          # the iOS version picked in the tool before exporting
    variants = (OS_VARIANT[ver],) if ver in OS_VARIANT else ('ios27', 'ios26')    # not picked (command line): both
    step(4, '배경화면 파일로 묶기')
    B.package(name, d, caml, product_types=dev.products, variants=variants)
    step(5, '미리보기 그리기')
    if alone:
        tilts = [0, (T_EYE[0] + T_EYE[1]) / 2, T_BAR[0], (T_BAR[0] + T_BAR[1]) / 2, T_BAR[1]]
    else:                                                      # every lock picture at its own place + one switch half way
        bs, S = bounds([e['pos'] for e in lock]) if len(lock) > 1 else ([], 0)
        tilts = [bs[0] - S] + [b + S for b in bs] + bs[-1:] if bs else [0]
    preview(dev, name, tilts, bool(u), bool(man['aod']), bool(h))
    for v in variants:
        print('saved', f'out/tendies/{target}/{v}/{name}.tendies', flush=True)


def preview(dev, name, tilts, has_unlock, has_aod, has_home=False):
    """preview.jpg: the lock screen across the tilt, the swipe up, the AOD (drawn by the gyro project's sim_caml)."""
    top, props, par = sim_caml.load(os.path.join(B.OUT, f'{name}.main.caml'))
    sc = 0.6 if dev.phone else 0.3
    shots = [('lock', 'home', 0, t) for t in tilts]
    shots += [('lock', 'home', u, 0) for u in ((0.05, 0.3, 0.75, 1) if has_home else (0.05, 0.3, 1))] if has_unlock else [('lock', 'home', 1, 0)]
    shots += [('lock', 'sleep', 1, 0)] if has_aod else []
    out = []
    for sf, st, u, t in shots:
        im = sim_caml.render(top, props, par, os.path.join(B.OUT, 'assets'), sf, st, u, (t, 0), out_scale=sc).convert('RGB')
        x0, y0, x1, y1 = dev.band
        out.append(im.crop((round(x0 * sc), round((dev.H - y1) * sc), round(x1 * sc), round((dev.H - y0) * sc))))
    sheet = Image.new('RGB', (sum(o.width + 6 for o in out) + 6, out[0].height + 12), (30, 30, 30))
    x = 6
    for o in out:
        sheet.paste(o, (x, 6)); x += o.width + 6
    sheet.save(os.path.join(B.OUT, 'preview.jpg'), quality=88)


if __name__ == '__main__':
    a = sys.argv[1:]
    assemble(a[0])
    print('ALL DONE', flush=True)
