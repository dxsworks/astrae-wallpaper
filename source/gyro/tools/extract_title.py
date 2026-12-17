"""Cut the shared Dominion cut-in lettering (領地宣言 / DECLARATION OF DOMINION) out of game screenshots.

The lettering is a flat off-white with a darker see-through plate around it. We keep pixels that are bright and
neutral (low saturation) inside the known text boxes; with several screenshots of the same layout the per-pixel
minimum removes anything that is only bright in one of them (sparkles, a pale face...).

    python tools/extract_title.py sources/dominion_reference.webp [more screenshots ...]
      -> sources/dominion_title.png  (領地 + 宣言, one image, transparent)
         sources/dominion_subtitle.png
"""
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

REF_W = 2000                                   # boxes below are for a 2000 px wide screenshot
REF_BAND = (208, 733)                          # y of the top / bottom torn white line centers in that screenshot
TITLE_BOXES = [(80, 270, 775, 630), (1228, 250, 1935, 630)]   # 領地 | 宣言 (her face sits in between)
SUB_BOX = (90, 626, 1915, 678)
FILL = (245, 242, 236)
PLATE = (34, 38, 40)


def score(img, lo, hi):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    lum = a.mean(axis=2)
    sat = a.max(axis=2) - a.min(axis=2)
    w = np.clip((lum - lo) / (hi - lo), 0, 1) * np.clip((42 - sat) / 18, 0, 1)
    return w


def cut(imgs, box, lo, hi, min_blob, plate_px, max_blob_h=None, crop=True, drop_edge=None):
    crops = [im.resize((REF_W, round(im.height * REF_W / im.width)), Image.LANCZOS).crop(box) for im in imgs]
    a = np.min([score(c, lo, hi) for c in crops], axis=0)
    lab, n = ndimage.label(a > 0.35)
    sizes = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
    objs = ndimage.find_objects(lab)
    ok = [i + 1 for i, (s, sl) in enumerate(zip(sizes, objs))
          if s >= min_blob and (max_blob_h is None or (sl[0].stop - sl[0].start <= max_blob_h
                                                         and sl[0].start >= 2 and sl[0].stop <= a.shape[0] - 2))]
    if drop_edge == "left":   # e.g. her ear poking into the 宣言 box from the left
        ok = [i for i in ok if objs[i - 1][1].start > 1]
    keep = np.isin(lab, ok)
    keep = ndimage.binary_dilation(keep, iterations=2)          # keep the soft edge around kept blobs
    a = a * keep
    alpha = Image.fromarray((a * 255).astype(np.uint8))
    plate = alpha.filter(ImageFilter.MaxFilter(plate_px * 2 + 1)).filter(ImageFilter.GaussianBlur(plate_px * 0.4))
    out = Image.new("RGBA", alpha.size, PLATE + (0,))
    out.putalpha(plate.point(lambda v: round(v * 0.55)))
    fill = Image.new("RGBA", alpha.size, FILL + (0,))
    fill.putalpha(alpha)
    out.alpha_composite(fill)
    return out.crop(out.getchannel("A").getbbox()) if crop else out


def main(paths):
    imgs = [Image.open(p) for p in paths]
    # one image for both groups, keeping their spacing from the screenshot
    x0, y0 = TITLE_BOXES[0][0], min(b[1] for b in TITLE_BOXES)
    x1, y1 = TITLE_BOXES[1][2], max(b[3] for b in TITLE_BOXES)
    title = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    for i, b in enumerate(TITLE_BOXES):
        part = cut(imgs, b, 175, 228, 1500, 9, crop=False, drop_edge="left" if i else None)
        title.alpha_composite(part, (b[0] - x0, b[1] - y0))
        part.crop(part.getchannel("A").getbbox()).save(f"sources/dominion_title_{'LR'[i]}.png")
    title.save("sources/dominion_title.png")            # uncropped: top-left = (TITLE_BOXES[0][0], min y)
    cut(imgs, SUB_BOX, 150, 215, 40, 4, max_blob_h=40, crop=False).save("sources/dominion_subtitle.png")  # at SUB_BOX
    print("ok", len(imgs), "screenshot(s)")


# ---- clean lettering image (sources/dominion_title_clean.png, 2170x725 on black) -> game layout ----
JI_SPLIT = 732   # clean-image x inside 地: left of it the 土|也 dividing line and triangle hole, right of it 也's own slit
EXTRA_SPARKLE = [(289, 315, 40, 119), (352, 381, 40, 119), (315, 352, 40, 98)]   # y0, y1, x0, x1 in the clean image
SUB_ROWS = (490, 600)                          # rows holding the DECLARATION OF DOMINION line
# glyph boxes measured in the clean image (x0, x1, y0, y1) and in the reference screenshot (x0, x1, bottom)
CLEAN_GLYPHS = [(81, 391, 165, 466), (522, 829, 164, 460), (1337, 1619, 140, 450), (1767, 2094, 135, 455)]
REF_GLYPHS = [(101, 381, 603), (474, 754, 597), (1239, 1509, 595), (1617, 1900, 593)]
# subtitle letters D E C L A R A T I O N / O F / D O M I N I O N: x ranges in the clean image, centers in the game
CLEAN_LETTERS = [(175, 199), (261, 280), (342, 365), (428, 446), (505, 531), (591, 613), (671, 697), (752, 773),
                 (829, 835), (893, 919), (976, 1000), (1131, 1159), (1221, 1239), (1370, 1394), (1458, 1484),
                 (1547, 1579), (1644, 1650), (1714, 1738), (1803, 1809), (1874, 1900), (1963, 1986)]
REF_LETTER_CENTERS = [124, 199.5, 274.5, 349.5, 425, 503, 578, 652.5, 721.5, 792, 870.5, 1073, 1148.5,
                      1348, 1424.5, 1505, 1579.5, 1652, 1724, 1795, 1873]
CLEAN_SUB_Y, REF_SUB_Y = 538.5, 651                          # letter row centers
REF_SEPARATORS = [(967, 982, 642, 658), (1242, 1257, 642, 658)]   # the small stars around "OF" in the screenshot
SX, SY = 0.90, 0.967                           # clean -> reference px (the redraw is ~7% wider per glyph)
REF_Y0, REF_Y1, OUT_SCALE = 150, 790, 1.5      # rows of the reference kept in the output, output px per ref px


def style_clean(path, rim_px=12, fill_alpha=0.95, plate_alpha=0.36, line_alpha=0.7):
    """White glyphs on black -> RGBA in the game's look: slightly see-through off-white fill, an even translucent
    GRAY plate around the glyphs with a thin lighter outline, sparkles as white glow (brightness = alpha)."""
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    lum = rgb.mean(axis=2)
    white = lum >= 140
    lab, n = ndimage.label(white)                              # drop tiny bright specks off the rim highlights
    sizes = ndimage.sum(white, lab, range(1, n + 1))
    white = np.isin(lab, [i + 1 for i, sz in enumerate(sizes) if sz >= 80])
    # the redraw adds a glowing sparkle at the left end of the first glyph's lower stroke that the game does not
    # have: clear its rays (rectangles measured on the mask), leaving the stroke itself (rows 315..351, x >= 98)
    for y0, y1, x0, x1 in EXTRA_SPARKLE:
        white[y0:y1, x0:x1] = False
    rows = np.arange(rgb.shape[0])[:, None]
    sub = np.broadcast_to(rows >= SUB_ROWS[0], white.shape)
    # kanji and subtitle get their rims separately, so nothing from one row bleeds a plate into the other
    dist = np.where(sub, ndimage.distance_transform_edt(~(white & sub)), ndimage.distance_transform_edt(~(white & ~sub)))
    rim = rim_px
    near = dist <= 60
    wa = np.clip((lum - 60) / 140, 0, 1) * (dist <= 2)         # fill incl. its anti-aliased edge
    # kanji: fill the tiny gray cracks/pinholes the "metallic" redraw has inside the strokes (enclosed dark
    # specks under 260 px), without touching real shapes such as the star cut into the first glyph
    k = white & ~sub
    k[SUB_ROWS[0] - 22:SUB_ROWS[0]] = False                    # ray tips of the subtitle's end sparkles
    cl, cn = ndimage.label(k)                                  # drop thin slivers (rim highlights of the redraw):
    thick = np.unique(cl[ndimage.binary_erosion(k, iterations=3)])   # keep components with a part >= ~7 px thick
    k = np.isin(cl, thick[thick > 0])
    hl, hn = ndimage.label(~k)
    hs = ndimage.sum(~k, hl, range(1, hn + 1))
    k = k | np.isin(hl, [i + 1 for i, v in enumerate(hs) if v < 260])
    # the redraw's edges are rough: smooth the outline (blur + re-threshold) instead of patching it up piecemeal
    sq = np.ones((3, 3), bool)
    k = ndimage.binary_closing(k, structure=sq, iterations=1)  # hairline cracks only: strokes stay separate
    # second glyph (地): the redraw splits 土 from 也 with an inner line and a triangular hole the game's glyph
    # does not have -> merge them. 也's own vertical slit (right of JI_SPLIT) is part of the character and stays.
    g0, g1 = (CLEAN_GLYPHS[0][1] + CLEAN_GLYPHS[1][0]) // 2, JI_SPLIT
    cell = ndimage.binary_closing(np.pad(k[:, g0:g1], 24), structure=sq, iterations=8)[24:-24, 24:-24]
    k[:, g0:g1] = cell
    hl2, hn2 = ndimage.label(~k)                               # enclosed holes left of JI_SPLIT (the triangle)
    for i, sl in enumerate(ndimage.find_objects(hl2)):
        cx = (sl[1].start + sl[1].stop) / 2
        if g0 < cx < g1 and sl[0].start > 0 and sl[1].start > g0 and (hl2[sl] == i + 1).sum() < 4000:
            k[sl] |= hl2[sl] == i + 1
    k = ndimage.gaussian_filter(k.astype(np.float32), 2.2) > 0.5
    hl, hn = ndimage.label(~k)
    hs = ndimage.sum(~k, hl, range(1, hn + 1))
    k = k | np.isin(hl, [i + 1 for i, v in enumerate(hs) if v < 260])
    solid = ndimage.gaussian_filter(k.astype(np.float32), 0.8)
    wa = np.where(sub, wa, np.clip(solid * 1.15, 0, 1))
    glow_ok = ndimage.distance_transform_edt(~k) > 60
    dist = np.where(sub, dist, ndimage.distance_transform_edt(~k))          # rim follows the repaired shape
    plate = np.clip(rim + 0.5 - dist, 0, 1) * ~sub             # the subtitle line has no rim at all
    line = np.clip(1.3 - np.abs(dist - rim), 0, 1) * ~sub      # thin outline along the plate's outer edge
    glow = np.clip(lum / 235, 0, 1) * ~near * ~sub * 0   # no free glow left: all sparkles are part of k

    def layer(color, a):
        im = Image.new("RGBA", (rgb.shape[1], rgb.shape[0]), color + (0,))
        im.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)))
        return im
    res = layer((14, 16, 20), plate * plate_alpha)             # dark see-through plate: gaps between strokes stay dark
    res.alpha_composite(layer((196, 200, 206), line * line_alpha))   # thin gray outline, as in the game
    res.alpha_composite(layer((247, 244, 239), wa * np.where(sub, 0.97, fill_alpha)))
    res.alpha_composite(layer((250, 248, 244), glow))
    return res


def from_clean(path="sources/dominion_title_clean.png", out="sources/dominion_lettering.png"):
    """Lay the styled glyphs out exactly where the game has them (reference screenshot coordinates).
    Output: OUT_SCALE px per reference px, covering reference x 0..2000, y REF_Y0..REF_Y1."""
    st = style_clean(path)
    R = OUT_SCALE
    canvas = Image.new("RGBA", (round(REF_W * R), round((REF_Y1 - REF_Y0) * R)), (0, 0, 0, 0))
    cuts = [0] + [(CLEAN_GLYPHS[i][1] + CLEAN_GLYPHS[i + 1][0]) // 2 for i in range(3)] + [st.width]
    for i, ((cx0, cx1, cy0, cy1), (rx0, rx1, rbot)) in enumerate(zip(CLEAN_GLYPHS, REF_GLYPHS)):
        cell = st.crop((cuts[i], 0, cuts[i + 1], SUB_ROWS[0] - 4))
        cell = cell.resize((round(cell.width * SX * R), round(cell.height * SY * R)), Image.LANCZOS)
        # glyph center x and bottom land on the reference's
        x = ((rx0 + rx1) / 2 - ((cx0 + cx1) / 2 - cuts[i]) * SX) * R
        y = (rbot - REF_Y0 - cy1 * SY) * R
        canvas.alpha_composite(cell, (round(x), round(y)))
    # subtitle: the redraw's letter spacing differs from the game's, so every letter goes to its own game position
    k = 28 / 29                                                 # letter height: reference / clean
    for (lx0, lx1), rc in zip(CLEAN_LETTERS, REF_LETTER_CENTERS):
        cell = st.crop((lx0 - 12, SUB_ROWS[0], lx1 + 12, SUB_ROWS[1]))
        cell = cell.resize((round(cell.width * k * R), round(cell.height * k * R)), Image.LANCZOS)
        canvas.alpha_composite(cell, (round((rc - (lx1 - lx0 + 24) / 2 * k) * R),
                                      round((REF_SUB_Y - REF_Y0 - (CLEAN_SUB_Y - SUB_ROWS[0]) * k) * R)))
    # the two small separator stars only exist in the game: lift them from the screenshot (brightness = alpha)
    ref = np.asarray(Image.open("sources/dominion_reference.webp").convert("RGB")).astype(np.float32)
    for x0, x1, y0, y1 in REF_SEPARATORS:
        lum = ref[y0 - 3:y1 + 3, x0 - 3:x1 + 3].mean(axis=2)
        star = Image.new("RGBA", (lum.shape[1], lum.shape[0]), (247, 244, 239, 0))
        star.putalpha(Image.fromarray((np.clip((lum - 110) / 110, 0, 1) * 242).astype(np.uint8)))
        star = star.resize((round(star.width * R), round(star.height * R)), Image.LANCZOS)
        canvas.alpha_composite(star, (round((x0 - 3) * R), round((y0 - 3 - REF_Y0) * R)))
    canvas.save(out)
    return canvas


# ---- the user's own cut-out of the game lettering (sources/dominion_cutout_user.webp, RGBA 1941x512) ----
# measured against the reference screenshot: ref_x = 1.013 * x + 2.4, ref_y = 1.003 * y + 214.7
CUT_SX, CUT_BX, CUT_SY, CUT_BY = 1.013, 2.4, 1.003, 214.7
CUT_SUB_ROWS = (418, 453)                      # the DECLARATION OF DOMINION letters
CUT_D_BOX = (107, 133)                         # x range of the first "D" (it touches a frame sparkle)
CUT_TOP_STAR = (1285, 1362, 0, 59)             # frame sparkle above 宣 (x0, x1, y0, y1): the frame draws its own
CUT_TOP_STAR2 = (1285, 1333, 0, 95)            # ...its lower ray, left of 宣's own star
CUT_OUTLINE_PX = 11                            # distance of the thin outline from the glyph edge
CUT_WATERMARK = (1700, 1941, 394, 419)         # faint generator watermark star under 言


def from_cutout(path="sources/dominion_cutout_user.webp", out="sources/dominion_lettering.png",
                fill_alpha=1.0, sub_alpha=0.90, plate_alpha=0.20, line_gain=1.0, fill_white=0.5):
    """Keep only the lettering (kanji + their own little stars + outline, subtitle letters and separators), drop
    the frame sparkles and the generator watermark, add the game's dark see-through plate inside the outline,
    and lay it out on reference-screenshot coordinates (same output format as from_clean)."""
    im = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    rgb, al = im[..., :3], im[..., 3] / 255
    H, W = al.shape
    keep = np.zeros_like(al, bool)
    # kanji zone: everything above the subtitle except the frame sparkle over 宣 and the watermark under 言
    kz = np.zeros_like(keep)
    kz[:CUT_SUB_ROWS[0] - 20] = True
    x0, x1, y0, y1 = CUT_TOP_STAR
    al[y0:y1, x0:x1] = 0                                                       # frame sparkle over 宣
    x0, x1, y0, y1 = CUT_TOP_STAR2
    al[y0:y1, x0:x1] = 0
    x0, x1, y0, y1 = CUT_WATERMARK
    al[y0:y1, x0:x1] = 0                                                       # generator watermark under 言
    lab, n = ndimage.label(al > 0.12)
    for i, sl in enumerate(ndimage.find_objects(lab)):
        comp = lab[sl] == i + 1
        ys, xs = sl
        if ys.start < CUT_SUB_ROWS[0] - 28:                                    # kanji, their stars and outlines
            if comp.sum() >= 150:                                              # (not stray specks)
                keep[sl] |= comp
        elif ys.start >= CUT_SUB_ROWS[0] - 2 and ys.stop <= CUT_SUB_ROWS[1] + 2:   # a subtitle letter / separator
            keep[sl] |= comp
    keep[CUT_SUB_ROWS[0]:CUT_SUB_ROWS[1], CUT_D_BOX[0]:CUT_D_BOX[1]] |= al[CUT_SUB_ROWS[0]:CUT_SUB_ROWS[1],
                                                                          CUT_D_BOX[0]:CUT_D_BOX[1]] > 0.12
    keep = ndimage.binary_dilation(keep, iterations=2)                         # keep the soft edges
    keep[CUT_SUB_ROWS[1] + 2:] = False
    keep[CUT_SUB_ROWS[0] - 20:CUT_SUB_ROWS[0] - 2] = False                     # nothing lives between kanji and subtitle
    a_keep = al * keep
    glyph = (a_keep > 0.85) & (rgb.mean(axis=2) > 200)                         # opaque white = glyph fill
    gsoft = np.clip(ndimage.gaussian_filter(ndimage.binary_dilation(glyph, iterations=1).astype(np.float32), 0.7) * 1.2, 0, 1)
    # kanji fill uses fill_alpha, the subtitle letters (rows below the kanji zone) use sub_alpha
    a_out = np.where(gsoft > 0.5, a_keep * fill_alpha, np.clip(a_keep * line_gain, 0, 1))
    a_out = np.where(kz, a_out, a_keep * sub_alpha)            # whole subtitle row (letters + separators)
    # dark see-through plate between the glyph and its outline (the outline sits 10-13 px out from the glyph)
    gd = ndimage.distance_transform_edt(~(glyph & kz))
    plate = np.clip(CUT_OUTLINE_PX + 0.5 - gd, 0, 1) * kz
    a_out[(gd > 2.5) & (gd < CUT_OUTLINE_PX - 2.5) & kz] = 0      # nothing light lives between glyph and outline

    def rgba(color, a):
        o = Image.new("RGBA", (W, H), tuple(color) + (0,))
        o.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)))
        return o
    res = rgba((14, 16, 20), plate * plate_alpha)
    # glyph fill color: the cut-out's off-white (241, 240, 236) pushed toward pure white by fill_white (0..1)
    rgb = np.where((gsoft > 0.5)[..., None], rgb + (255 - rgb) * fill_white, rgb)
    top = Image.fromarray(np.dstack([rgb, np.clip(a_out, 0, 1) * 255]).astype(np.uint8), "RGBA")
    res.alpha_composite(top)
    R = OUT_SCALE
    canvas = Image.new("RGBA", (round(REF_W * R), round((REF_Y1 - REF_Y0) * R)), (0, 0, 0, 0))
    res = res.resize((round(W * CUT_SX * R), round(H * CUT_SY * R)), Image.LANCZOS)
    canvas.alpha_composite(res, (round(CUT_BX * R), round((CUT_BY - REF_Y0) * R)))
    canvas.save(out)
    return canvas


if __name__ == "__main__":
    if sys.argv[1:2] == ["clean"]:
        from_clean()
    elif sys.argv[1:2] == ["cutout"]:
        from_cutout()
    else:
        main(sys.argv[1:] or ["sources/dominion_reference.webp"])
