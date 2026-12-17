"""Remove text baked into the key-visual posters before our fixed text goes on top.
python prep_posters.py [n ...]   input/art_<n>_orig.* -> input/art_<n>.webp, out/erase_<n>.jpg (before|after strips)
Only bright, near-neutral white counts as text (top-hat + brightness + low saturation), so skin, stockings
and coloured highlights survive. Boxes are source px; tune per poster.
"""
import sys, glob
from wallpaper_tools import *

LIC = (700, 1283, 1200, 1311)                 # license line on the 1920x1349 posters
TITLE = (600, 1010, 1310, 1245)               # baked "Astrae / Oratio" + subtitle
# n: [(box, top-hat kernel, min brightness, dilate[, colour tolerance, top-hat threshold])]
JOBS = {
    11:  [((90, 420, 810, 660), 31, 215, 9)],
    101: [(LIC, 15, 140, 7, 60, 20)],
    102: [(LIC, 15, 140, 7, 60, 20)],
    104: [(LIC, 15, 140, 7, 60, 20), ('logo', TITLE), ((40, 50, 120, 495), 25, 180, 9, 50, 25)],
    107: [(LIC, 15, 90, 7, 150, 12)],   # semi-transparent license over the blue apron
    109: [(LIC, 15, 140, 7, 60, 15)],
    126: [(LIC, 15, 140, 7, 60, 20), ('logo', TITLE), ((1740, 40, 1860, 500), 25, 120, 9, 120, 20)],
}


def inpaint_mask(im, box, m):
    x0, y0, x1, y1 = box
    c = np.clip(im[y0:y1, x0:x1], 0, 255).astype(np.uint8)
    fill = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(c, cv2.COLOR_RGB2BGR), m, 7, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
    fill = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 1.5)
    mm = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5) / 255)[..., None]
    out = im.copy(); out[y0:y1, x0:x1] = c * (1 - mm) + fill * mm
    return out


def erase_logo(im, box):
    """Find the baked Astrae/Oratio lockup by matching our own title+subtitle matte (from poster_ref) over
    a range of scales, then erase exactly those glyphs, so whatever is under the letters is left alone."""
    from make_new import text_layers
    T = text_layers(); X, Y = T['title']['box']; sx, sy = T['sub']['box']
    a = T['title']['alpha'].copy(); h, w = a.shape
    sub = T['sub']['alpha']; oy, ox = sy - Y, sx - X
    big = np.zeros((max(h, oy + sub.shape[0]), max(w, ox + sub.shape[1])), np.float32)
    big[:h, :w] = a; big[oy:oy + sub.shape[0], ox:ox + sub.shape[1]] = np.maximum(big[oy:oy + sub.shape[0], ox:ox + sub.shape[1]], sub)
    x0, y0, x1, y1 = box; pad = 40
    X0, Y0 = max(x0 - pad, 0), max(y0 - pad, 0)
    g = np.clip(im[Y0:y1 + pad, X0:x1 + pad], 0, 255).min(2).astype(np.float32) / 255
    best = (-1,)
    for s in np.arange(0.50, 0.75, 0.004):
        t = cv2.resize(big, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        if t.shape[0] >= g.shape[0] or t.shape[1] >= g.shape[1]:
            continue
        r = cv2.matchTemplate(g, t, cv2.TM_CCORR_NORMED); _, v, _, loc = cv2.minMaxLoc(r)
        if v > best[0]:
            best = (v, s, loc, t)
    v, s, (lx, ly), t = best
    print(f'  logo match {v:.3f} scale {s:.3f} at {X0 + lx},{Y0 + ly}')
    M = np.zeros(g.shape, np.uint8); M[ly:ly + t.shape[0], lx:lx + t.shape[1]] = (t > 0.06) * 255
    M = cv2.dilate(M, np.ones((7, 7), np.uint8))
    return inpaint_mask(im, (X0, Y0, X0 + g.shape[1], Y0 + g.shape[0]), M)


def erase(im, box, kernel, min_bright, dilate, tol=28, thresh=30):
    x0, y0, x1, y1 = box
    c = np.clip(im[y0:y1, x0:x1], 0, 255).astype(np.uint8)
    th = cv2.morphologyEx(c.min(2), cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel, kernel)))
    neutral = (c.max(2).astype(int) - c.min(2)) < tol
    m = ((th > thresh) & (c.min(2) > min_bright) & neutral).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((dilate, dilate), np.uint8))
    fill = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(c, cv2.COLOR_RGB2BGR), m, 7, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
    fill = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 1.5)
    mm = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5) / 255)[..., None]
    out = im.copy(); out[y0:y1, x0:x1] = c * (1 - mm) + fill * mm
    return out


if __name__ == '__main__':
    for n in [int(a) for a in sys.argv[1:]] or JOBS:
        src = glob.glob(f'input/art_{n}_orig.*')[0]
        im = load(src); out = im.copy(); strips = []
        for job in JOBS[n]:
            out = erase_logo(out, job[1]) if job[0] == 'logo' else erase(out, *job)
            x0, y0, x1, y1 = job[-1] if job[0] == 'logo' else job[0]; p = 10
            a, b = im[max(y0 - p, 0):y1 + p, max(x0 - p, 0):x1 + p], out[max(y0 - p, 0):y1 + p, max(x0 - p, 0):x1 + p]
            strips.append(np.concatenate([a, np.full((a.shape[0], 6, 3), 255, np.float32), b], 1))
        Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(f'input/art_{n}.webp', lossless=True, quality=100)
        W = max(s.shape[1] for s in strips)
        sheet = np.concatenate([np.pad(s, ((0, 8), (0, W - s.shape[1]), (0, 0))) for s in strips], 0)
        Image.fromarray(np.clip(sheet, 0, 255).astype(np.uint8)).save(f'out/erase_{n}.jpg', quality=90)
        print('cleaned', n)
