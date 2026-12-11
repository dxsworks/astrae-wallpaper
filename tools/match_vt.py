"""Where each moving picture sits inside its portrait still (a landscape picture extended up and down) -> list.json.

    python tools/match_vt.py <dir with vt_first_<id>.png>

The PNGs are the moving pictures' first poses over their whole rectangle (the site draws them: vt.draw(v, vt.rest(v),
..., [0, 0, v.w, v.h])). SIFT features of each are matched with every candidate portrait still; the one with the most
RANSAC inliers (scale + shift) wins, preferring the still of the same number (vt16v for vt30016) when it holds.
Writes per entry: still (its landscape still, for the focus), bg (portrait still id), at = [x, y, w, h] in bg px."""
import json, os, sys, cv2, numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(HERE, 'site', 'assets')
MIN = 40                                       # inliers below this: no portrait still holds the picture


def feats(sift, im, w):
    s = w / im.shape[1]; g = cv2.cvtColor(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    k, d = sift.detectAndCompute(g, None); return s, k, d


def main(src):
    cfg = json.load(open(os.path.join(A, 'config.json'), encoding='utf-8'))
    lst = json.load(open(os.path.join(A, 'vt', 'list.json'), encoding='utf-8'))
    sift, bf = cv2.SIFT_create(4000), cv2.BFMatcher()
    stills = {a['id']: feats(sift, cv2.imread(os.path.join(A, 'art', a['id'] + '.webp')), 900)
              for a in cfg['arts'] if a.get('only') == 'iphone' and os.path.exists(os.path.join(A, 'art', a['id'] + '.webp'))}
    for e in lst:
        im = cv2.imread(os.path.join(src, f'vt_first_{e["id"]}.png')); s0, k0, d0 = feats(sift, im, 900)
        found = []
        for cid, (s1, k1, d1) in stills.items():
            good = [m for m, n in bf.knnMatch(d0, d1, k=2) if m.distance < 0.75 * n.distance]
            if len(good) < 10: continue
            p0 = np.float32([k0[m.queryIdx].pt for m in good]) / s0; p1 = np.float32([k1[m.trainIdx].pt for m in good]) / s1
            M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=4)
            if M is not None: found.append((int(inl.sum()), cid, M))
        found.sort(key=lambda f: -f[0])
        own = 'vt' + e['id'][-2:] + 'v'
        pick = next((f for f in found if f[1] == own and f[0] >= MIN), found[0] if found and found[0][0] >= MIN else None)
        e['still'] = 'vt' + e['id'][-2:]
        if not pick:
            e.pop('bg', None); e.pop('at', None); print(e['id'], 'no portrait still', found[:2]); continue
        n, cid, M = pick; sc = float(np.hypot(M[0, 0], M[1, 0])); h, w = im.shape[:2]
        e['bg'] = cid; e['at'] = [round(float(M[0, 2]), 1), round(float(M[1, 2]), 1), round(w * sc, 1), round(h * sc, 1)]
        print(e['id'], cid, n, 'inliers, rot', round(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), 2), 'at', e['at'], [(f[1], f[0]) for f in found[1:3]])
    json.dump(lst, open(os.path.join(A, 'vt', 'list.json'), 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1])
