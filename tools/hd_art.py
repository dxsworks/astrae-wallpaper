"""Sharper, a little more vivid pictures for the site:  python tools/hd_art.py --tool <wallpaper tool folder> --cugan <realcugan-ncnn-vulkan folder> [ids...]

The pictures were as small as their originals (1184x832, 756x1344 ...), so a phone or iPad stretched them 2-3x and
they looked blurred. This rebuilds each one from the tool's input/:
  - phone pictures (<id>v): Gemini made them by shrinking the whole original into a 9:16 frame and painting more
    above and below, and it redrew the original part on the way (smaller, and a character's blue eyes came out red).
    So the original is put back over that part at its own size (found by SIFT matching), Gemini's picture is kept
    only for what it added, colour-matched to the original and feathered into it.
  - saturation: pale pictures (mean HSV saturation under PALE) +30%, the others +10%; a phone picture follows its
    original so the pair matches. The thumbnail gets the same.
  - size: enough to cover the largest screen it is for (iPhone 1320x2868, iPad 2752x2064), with Real-CUGAN
    (https://github.com/nihui/realcugan-ncnn-vulkan, the conservative 'pro' model: it keeps stars, glow and grain
    where the tool's ESRGAN repaints them), then a plain resize to the exact size.
config.json gets the new w/h and 'up' (new width / the width compositions were saved against), which app.js uses
to move compositions saved before. Run after extract_assets.py (which copies the small originals back)."""
import argparse, json, os, subprocess, tempfile
import cv2, numpy as np
from PIL import Image, ImageEnhance, ImageStat

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(HERE, 'site', 'assets')
SCREEN = {'iphone': (1320, 2868), 'ipad': (2752, 2064)}
PALE, FEATHER = 0.3, 48


def compose(orig, phone):
    """Gemini's 9:16 picture at the original's scale, with the original's own pixels where it shows the original."""
    A_, B = (np.asarray(im.convert('RGB')).astype(np.float32) for im in (orig, phone))
    gray = lambda x: cv2.cvtColor(x.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    sift = cv2.SIFT_create(4000)
    ka, da = sift.detectAndCompute(gray(A_), None); kb, db = sift.detectAndCompute(gray(B), None)
    m = [x for x, y in cv2.BFMatcher().knnMatch(da, db, k=2) if x.distance < 0.7 * y.distance]
    M, _ = cv2.estimateAffinePartial2D(np.float32([ka[x.queryIdx].pt for x in m]), np.float32([kb[x.trainIdx].pt for x in m]),
                                       method=cv2.RANSAC, ransacReprojThreshold=2)   # original px -> phone px
    s = float(np.hypot(M[0, 0], M[1, 0])); W, H = round(B.shape[1] / s), round(B.shape[0] / s)
    T = (np.float32([[1 / s, 0, 0], [0, 1 / s, 0], [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]]))[:2]   # original px -> canvas px
    Bc = cv2.resize(B, (W, H), interpolation=cv2.INTER_LANCZOS4)
    Ac = cv2.warpAffine(A_, T, (W, H), flags=cv2.INTER_LANCZOS4)
    inside = cv2.warpAffine(np.ones(A_.shape[:2], np.float32), T, (W, H)) > 0.999
    for c in range(3):                                  # Gemini shifted the colours a little: match them where both exist
        a, b = Ac[..., c][inside], Bc[..., c][inside]
        Bc[..., c] = (Bc[..., c] - b.mean()) * (a.std() / b.std()) + a.mean()
    rows = np.where(inside.any(1))[0]; y0, y1 = rows[0], rows[-1]; ys = np.arange(H)[:, None]
    w = (np.clip(np.minimum(ys - y0, y1 - ys) / FEATHER, 0, 1) * inside.any(1)[:, None])[..., None]   # fade in from top / bottom
    return Image.fromarray(np.clip(Ac * w + Bc * (1 - w) + 0.5, 0, 255).astype(np.uint8)), len(m)


def upscale(im, size, cugan):
    s = max(size[0] / im.width, size[1] / im.height)
    if s > 1.05:
        k, model = (2, 'models-pro') if s <= 2 else (3, 'models-pro') if s <= 3 else (4, 'models-se')
        with tempfile.TemporaryDirectory() as d:
            im.save(os.path.join(d, 'in.png'))
            subprocess.run([os.path.join(cugan, 'realcugan-ncnn-vulkan.exe'), '-i', os.path.join(d, 'in.png'), '-o', os.path.join(d, 'up.png'),
                            '-s', str(k), '-n', '-1', '-m', os.path.join(cugan, model)], check=True, capture_output=True)
            im = Image.open(os.path.join(d, 'up.png')).convert('RGB'); im.load()
    return im.resize(size, Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--tool', required=True); ap.add_argument('--cugan', required=True); ap.add_argument('ids', nargs='*')
    a = ap.parse_args()
    cp = os.path.join(A, 'config.json'); cfg = json.load(open(cp, encoding='utf-8'))
    src = lambda i: os.path.join(a.tool, 'input', f'art_{i}.webp')
    for art in cfg['arts']:
        i = art['id']
        if a.ids and i not in a.ids: continue
        base = i[:-1] if i.endswith('v') and os.path.exists(src(i[:-1])) else i
        gem = os.path.join(a.tool, 'input', 'phone', f'{base}.png')
        k = 1.3 if ImageStat.Stat(Image.open(src(base)).convert('HSV')).mean[1] / 255 < PALE else 1.1
        note = ''
        if base != i and os.path.exists(gem):
            im, n = compose(Image.open(src(base)), Image.open(gem)); note = f', original put back ({n} matches)'
        else:
            im = Image.open(src(i)).convert('RGB')
        im = ImageEnhance.Color(im).enhance(k)
        s = max(max(sw / im.width, sh / im.height) for t, (sw, sh) in SCREEN.items() if art.get('only') in (None, t))
        size = (round(im.width * s), round(im.height * s))           # down too: no bigger than needed
        w0 = art.setdefault('w0', art['w'])            # the width compositions were saved against
        out = upscale(im, size, a.cugan)
        out.save(os.path.join(A, 'art', f'{i}.webp'), quality=90, method=6)
        th = Image.open(os.path.join(a.tool, 'out', 'tool', f'th_{i}.jpg')); tw, thh = th.size
        if base != i:                                   # the old phone thumbnail shows Gemini's redrawn picture
            r = max(tw / out.width, thh / out.height); t = out.resize((round(out.width * r), round(out.height * r)), Image.LANCZOS)
            th = t.crop(((t.width - tw) // 2, (t.height - thh) // 2, (t.width - tw) // 2 + tw, (t.height - thh) // 2 + thh))
        else:
            th = ImageEnhance.Color(th.convert('RGB')).enhance(k)
        th.save(os.path.join(A, 'thumb', f'{i}.jpg'), quality=90)
        art['w'], art['h'], art['up'] = out.width, out.height, round(out.width / w0, 4)
        json.dump(cfg, open(cp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))   # after each: a stop keeps what is done
        print(f'{i}: saturation x{k}{note}, -> {out.width}x{out.height}', flush=True)


if __name__ == '__main__':
    main()
