"""Where each landscape picture sits inside its phone version (assets/art/<id>.webp in <id>v.webp).

The phone versions are the landscape pictures extended up and down, the original kept whole. An upright iPad shows
the square around the landscape band, so app.js fills above and below the band from the phone version instead of the
blurred fill. Writes site/assets/vpair.json: {"g1": {"v": "g1v", "at": [x, y, w, h]}} in phone-version pixels, the
same shape as assets/vt/list.json "at" (moving pictures already have theirs there).

    python tools/match_v.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parent.parent / 'site' / 'assets' / 'art'


def grey(im, w=None, h=None):
    if w: im = im.resize((w, h), Image.LANCZOS)
    return np.asarray(im.convert('L'), np.float32)


def cost(v, a, x, y):
    h, w = a.shape
    if x < 0 or y < 0 or x + w > v.shape[1] or y + h > v.shape[0]: return 1e9
    return float(np.abs(v[y:y + h:3, x:x + w:3] - a[::3, ::3]).mean())


def match(A, V):
    # coarse, at a quarter: the width near the phone version's, any height
    q = 4; v = grey(V, V.width // q, V.height // q); best = (1e9,)
    for W in range(v.shape[1] - 12, v.shape[1] + 1):
        H = round(A.height * W / A.width); a = grey(A, W, H)
        for x in range(0, v.shape[1] - W + 1):
            for y in range(0, v.shape[0] - H + 1):
                c = cost(v, a, x, y)
                if c < best[0]: best = (c, W * q, x * q, y * q)
    # fine, at full size around it
    _, W0, x0, y0 = best; v = grey(V); best = (1e9,)
    for W in range(W0 - 6, min(W0 + 7, V.width + 1)):
        H = round(A.height * W / A.width); a = grey(A, W, H)
        for x in range(x0 - 6, x0 + 7):
            for y in range(y0 - 8, y0 + 9):
                c = cost(v, a, x, y)
                if c < best[0]: best = (c, W, x, y)
    c, W, x, y = best
    return [x, y, W, round(A.height * W / A.width)], c


def main():
    out = {}
    for p in sorted(ART.glob('*v.webp')):
        base = ART / (p.stem[:-1] + '.webp')
        if not base.exists(): continue
        at, c = match(Image.open(base), Image.open(p))
        print(base.stem, at, f'diff {c:.1f}', '' if c < 12 else '<- not the same picture, left out')
        if c < 12: out[base.stem] = {'v': p.stem, 'at': at}
    (ART.parent / 'vpair.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(len(out), 'pairs ->', ART.parent / 'vpair.json')


if __name__ == '__main__':
    main()
