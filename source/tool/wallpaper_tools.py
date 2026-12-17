"""Astrae Oratio wallpaper kit — reusable helpers.

All functions work on float32 RGB numpy arrays (0..255).
"""
import cv2
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
WHITE = np.array([247, 249, 251], np.float32)  # title/tagline text colour


def load(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.float32)


def save(arr, path):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path)


# ---------------------------------------------------------------- upscale blend
def blend_upscaled(ai_path, orig_path, size, ai_weight=0.85):
    """Mix the AI-upscaled image with a plain Lanczos upscale so texture stays natural."""
    ai = Image.open(ai_path).convert('RGB').resize(size, Image.LANCZOS)
    lz = Image.open(orig_path).convert('RGB').resize(size, Image.LANCZOS)
    return np.asarray(ai).astype(np.float32) * ai_weight + np.asarray(lz).astype(np.float32) * (1 - ai_weight)


# ---------------------------------------------------------------- registration
def register(src, dst, src_box=None, ratio=0.75, thresh=4.0):
    """Similarity transform (scale+rotation+shift) mapping src pixels onto dst, via SIFT + RANSAC.
    src_box=(x0,y0,x1,y1) limits keypoints to one region (e.g. one character)."""
    sift = cv2.SIFT_create(20000, contrastThreshold=0.02)
    g1 = cv2.cvtColor(np.clip(src, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    g2 = cv2.cvtColor(np.clip(dst, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    m1 = None
    if src_box:
        m1 = np.zeros_like(g1); x0, y0, x1, y1 = src_box; m1[y0:y1, x0:x1] = 255
    k1, d1 = sift.detectAndCompute(g1, m1)
    k2, d2 = sift.detectAndCompute(g2, None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < ratio * b.distance]
    p1 = np.float32([k1[a.queryIdx].pt for a in good]); p2 = np.float32([k2[a.trainIdx].pt for a in good])
    A, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=thresh, maxIters=20000)
    print(f'matches={len(good)} inliers={int(inl.sum())} scale={np.hypot(A[0,0], A[1,0]):.4f}')
    return A


def scale_affine(A, k):
    """Adapt a transform found at 1x to a canvas that is k times larger."""
    return A.astype(np.float64) * k  # dst is k x larger, src unchanged


def color_match(src, ref, mask, strength=0.7):
    """Shift src's Lab mean/std toward ref's, measured on mask. strength 0..1."""
    ls = cv2.cvtColor(np.clip(src, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    lr = cv2.cvtColor(np.clip(ref, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    for c in range(3):
        ms, ss = ls[..., c][mask].mean(), ls[..., c][mask].std()
        mr, sr = lr[..., c][mask].mean(), lr[..., c][mask].std()
        ls[..., c] = ls[..., c] * (1 - strength) + ((ls[..., c] - ms) * (sr / ss) + mr) * strength
    return cv2.cvtColor(np.clip(ls, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)


def vertical_feather(h, w, top, bottom, k=1.0, blur=3):
    """Alpha that ramps 0->1 over top=(y0,y1) and 1->0 over bottom=(y0,y1). Coords in 1x px, k = canvas scale."""
    y = np.arange(h, dtype=np.float32)[:, None] / k
    a = np.clip((y - top[0]) / (top[1] - top[0]), 0, 1) * np.clip((bottom[1] - y) / (bottom[1] - bottom[0]), 0, 1)
    a = np.repeat(a, w, 1)
    return cv2.GaussianBlur(a, (0, 0), blur)


# ---------------------------------------------------------------- text
def extract_text(img, box, kernel=25, thresh=40, min_bright=120, color=WHITE, pad=30):
    """Pull light text out of img inside box=(x0,y0,x1,y1) as an alpha matte.
    kernel: top-hat size, bigger than the thickest stroke (title ~45, small Korean ~21-25, license ~11-15).
    Returns dict(alpha, box=(X0,Y0)) — alpha is in img pixel coords starting at (X0,Y0)."""
    H, W, _ = img.shape
    x0, y0, x1, y1 = box
    X0, Y0, X1, Y1 = max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, W), min(y1 + pad, H)
    crop = img[Y0:Y1, X0:X1]; c8 = np.clip(crop, 0, 255).astype(np.uint8)
    th = cv2.morphologyEx(c8[..., 0], cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel, kernel)))
    inside = np.zeros(th.shape, bool); inside[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = True
    core = (th > thresh) & inside & (crop.min(2) > min_bright)
    m = cv2.dilate(core.astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
    bg = cv2.inpaint(cv2.cvtColor(c8, cv2.COLOR_RGB2BGR), m, 5, cv2.INPAINT_TELEA)
    bg = cv2.cvtColor(bg, cv2.COLOR_BGR2RGB).astype(np.float32)
    d = color - bg
    a = np.clip(((crop - bg) * d).sum(2) / np.maximum((d * d).sum(2), 1), 0, 1) * (m > 0)
    return dict(alpha=a.astype(np.float32), box=(X0, Y0))


def clean_specks(layer, min_area=15, keep_boxes=(), drop_boxes=()):
    """Remove stray stars/dots. keep_boxes protect tiny glyphs (e.g. ruby '꿈'); drop_boxes force-remove.
    Boxes are in source-image coords."""
    a = layer['alpha']; X0, Y0 = layer['box']
    num, lab, st, _ = cv2.connectedComponentsWithStats((a > 0.25).astype(np.uint8), connectivity=8)
    keep = np.zeros(num, bool)
    inside = lambda b, x, y: b[0] <= x <= b[2] and b[1] <= y <= b[3]
    for i in range(1, num):
        x, y, w, h, ar = st[i]; cx, cy = X0 + x + w / 2, Y0 + y + h / 2
        if any(inside(b, cx, cy) for b in drop_boxes):
            continue
        keep[i] = ar >= min_area or any(inside(b, cx, cy) for b in keep_boxes)
    layer['alpha'] = a * cv2.dilate(keep[lab].astype(np.uint8), np.ones((5, 5), np.uint8))
    return layer


def bbox(layer, th=0.3):
    """Tight bounding box of the glyphs, in source-image coords."""
    X0, Y0 = layer['box']; ys, xs = np.nonzero(layer['alpha'] > th)
    return X0 + xs.min(), Y0 + ys.min(), X0 + xs.max() + 1, Y0 + ys.max() + 1


def place(canvas, layer, s, anchor, target, color=WHITE, shadow=0.0):
    """Scale layer by s and paint it so source point `anchor` lands on canvas point `target`.
    shadow 0..1 adds a soft dark glow for legibility over bright city lights."""
    H, W, _ = canvas.shape; X0, Y0 = layer['box']
    M = np.float32([[s, 0, target[0] - (anchor[0] - X0) * s], [0, s, target[1] - (anchor[1] - Y0) * s]])
    a = np.clip(cv2.warpAffine(layer['alpha'], M, (W, H), flags=cv2.INTER_LANCZOS4), 0, 1)
    if shadow:
        sh = cv2.GaussianBlur(a, (0, 0), 6 * s + 2) * shadow
        canvas = canvas * (1 - sh[..., None]) + np.array([10, 15, 45], np.float32) * sh[..., None]
    return canvas * (1 - a[..., None]) + color * a[..., None]


def erase_text(img, box, detect_on=None, kernel=25, thresh=40, min_bright=110, dilate=13):
    """Remove old light text inside box by inpainting. Detect on a cleaner source (detect_on) when the
    area also contains clouds, so the clouds are not cut. Returns a new image."""
    out = img.copy(); x0, y0, x1, y1 = box
    c = np.clip(out[y0:y1, x0:x1], 0, 255).astype(np.uint8)
    src = c if detect_on is None else np.clip(detect_on[y0:y1, x0:x1], 0, 255).astype(np.uint8)
    th = cv2.morphologyEx(src[..., 0], cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel, kernel)))
    m = cv2.dilate(((th > thresh) & (src.min(2) > min_bright)).astype(np.uint8) * 255, np.ones((dilate, dilate), np.uint8))
    fill = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(c, cv2.COLOR_RGB2BGR), m, 7, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
    fill = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 2)
    mm = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2) / 255)[..., None]
    out[y0:y1, x0:x1] = c * (1 - mm) + fill * mm
    return out


def preview(arr, path, max_side=1400):
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); im.thumbnail((max_side, max_side), Image.LANCZOS); im.save(path)
