"""Tanaka Erin (CH10001_SUD) intro wallpapers: eyes closed + close-up (A) -> eyes open + full illustration (B).

Layers come from tools/spine/render.html (Spine 4.2 runtime, same as the viewer) into frames/erin_*:
  erin_bg            BG + additive bg fx + Screen_P, t=1.5, 0.35 px/unit
  erin_spark         big sparkles (P_00x), t=1.5, 0.35 px/unit
  erin_chr_full_t*   character only, 0.35 px/unit (whole character, used when zoomed out)
  erin_chr_tile_t*   character only, 0.75 px/unit, center strip that is on screen in the close-up
  erin_flatA_t*      everything, rendered straight at the close-up framing @3x (tilt version)

    python build_erin.py   -> out_erin/ios26/*.tendies, out_erin/ios27/*.tendies
"""
import math
import os

import numpy as np
from scipy import ndimage

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(HERE, "frames")
B.OUT = os.path.join(HERE, "out_erin")

# ---------------------------------------------------------------- geometry (skeleton units, y up)
BG_REG = (-1952, -1831, 2032, 1183)          # the illustration rectangle
CH_REG = (-2000, -1300, 2400, 1300)          # erin_chr_full render region
TILE_REG = (-820, -1300, 720, 1300)          # erin_chr_tile render region
SPARK_REG = (-2156, -1831, 2321, 1183)       # erin_spark render region
TIMES = [0, 0.6, 0.9, 1.8, 3]               # intro seconds: closed, closed (anticipation), just opened + eye flash, "ah" + braids swing, settled
DONE = 0.60                                  # progress where the whole thing is finished; it holds from there to 1
SNAP = 0.002                                 # width of an instant hand-over (steep opacity ramp)
FRAME_AT = [0, 0.13, 0.21, 0.38, 0.57]       # progress u at which each intro frame is fully shown
FADE = 0.04                                  # frame cross-over width in u
DARK = (22, 16, 28)

SC_U = ((BG_REG[0] + BG_REG[2]) / 2, (BG_REG[1] + BG_REG[3]) / 2)     # illustration center in units


class Geom:
    """Root canvas + the two framings. A = close-up (eyes closed), B = whole illustration (eyes open).
    k_* = skeleton units per point, *_center = unit shown at the canvas center."""
    def __init__(self, name, W, H, k_a, a_center, k_b, b_center, tile, tile_reg, fade_top, product_types=(),
                 full_b="erin_chr_full"):
        self.name, self.W, self.H = name, W, H
        self.k_a, self.a_center, self.k_b, self.b_center = k_a, a_center, k_b, b_center
        self.tile, self.tile_reg, self.fade_top, self.product_types = tile, tile_reg, fade_top, product_types
        self.full_b = full_b   # character frames used when the whole card is shown at a fixed size
        self.fill = (k_a, a_center)   # default "fill the screen" framing = the close-up
        self.vis_half_h = H / 2       # half of the canvas height the screen actually shows
        self.scene_w = (BG_REG[2] - BG_REG[0]) / k_b        # Scene group = illustration rectangle at B scale
        self.scene_h = (BG_REG[3] - BG_REG[1]) / k_b

    def local(self, ux, uy):
        """skeleton units -> Scene-local points (y up)."""
        return (ux - BG_REG[0]) / self.k_b, (uy - BG_REG[1]) / self.k_b

    def frame(self, state):
        return {"A": (self.k_a, self.a_center), "B": (self.k_b, self.b_center), "F": self.fill}[state]

    def screen_y(self, state, uy):
        """canvas y (points, up) where skeleton unit y lands in that framing."""
        k, (_, cy) = self.frame(state)
        return self.H / 2 + (uy - cy) / k

    def pos(self, state):
        """(position x, position y, scale) of the Scene group for 'A', 'B' or 'F' (card fills the screen)."""
        k, (cx, cy) = {"A": (self.k_a, self.a_center), "B": (self.k_b, self.b_center), "F": self.fill}[state]
        return self.W / 2 + (SC_U[0] - cx) / k, self.H / 2 + (SC_U[1] - cy) / k, self.k_b / k


_kb_phone = (BG_REG[2] - BG_REG[0]) / B.W
PHONE = Geom("erin", B.W, B.H, (BG_REG[3] - BG_REG[1]) / B.H, (-50, 210), _kb_phone, (SC_U[0], 58 * _kb_phone),
             "erin_chr_tile", TILE_REG, 158)
# iPad: one square canvas for both orientations (PosterBoard aspect-fills it: landscape sees the middle ~69-75% of
# the height, portrait the middle ~69-75% of the width). B = card 85% of the square wide, bottom at 16.5% height,
# so it fits the landscape band with room above it for the clock. A = illustration height = square height.
IPAD_S = 1376
_kb_ipad = (BG_REG[2] - BG_REG[0]) / (0.85 * IPAD_S)
IPAD_TILE_REG = (-1560, -1300, 1460, 1300)
IPAD_PRODUCTS = ("iPad12,1", "iPad12,2", "iPad13,16", "iPad13,17", "iPad13,18", "iPad13,19", "iPad14,1", "iPad14,2",
                 "iPad14,3", "iPad14,4", "iPad14,5", "iPad14,6", "iPad14,8", "iPad14,9", "iPad14,10", "iPad14,11",
                 "iPad15,3", "iPad15,4", "iPad15,5", "iPad15,6", "iPad15,7", "iPad15,8", "iPad16,1", "iPad16,2",
                 "iPad16,3", "iPad16,4", "iPad16,5", "iPad16,6")
IPAD = Geom("erin_ipad", IPAD_S, IPAD_S, (BG_REG[3] - BG_REG[1]) / IPAD_S, (-50, 301), _kb_ipad,
            (SC_U[0], -1185 + (IPAD_S / 2 - 0.165 * IPAD_S) * _kb_ipad), "erin_ipad_tile", IPAD_TILE_REG, 285,
            IPAD_PRODUCTS, full_b="erin_chr_full50")
# iPad "fill": the card's height = the landscape band of an 11" iPad (69% of the square), centered on the card,
# so landscape is all card (sides trimmed); portrait shows the card's middle with the top extension above it.
IPAD.vis_half_h = IPAD_S * 834 / 1210 / 2       # landscape 11": the middle 69% of the square canvas
IPAD.fill = ((1150 - -1190) / (IPAD_S * 834 / 1210 + 12), (0, -20))   # +12 pt: the 5 pt gyro drift never shows an edge


def region_layer(g, d, name, img, reg, **kw):
    """Image rendered over unit region reg -> layer in Scene-local points, cropped to its alpha."""
    x0, y0, x1, y1 = reg
    rx, ry = img.width / (x1 - x0), img.height / (y1 - y0)
    bb = img.getchannel("A").point(lambda v: 255 if v > 2 else 0).getbbox()
    img = img.crop(bb)
    ux0, ux1 = x0 + bb[0] / rx, x0 + bb[2] / rx
    uy1, uy0 = y1 - bb[1] / ry, y1 - bb[3] / ry           # image rows go down, units go up
    (lx0, ly0), (lx1, ly1) = g.local(ux0, uy0), g.local(ux1, uy1)
    return d.layer(name, lx1 - lx0, ly1 - ly0, (lx0 + lx1) / 2, (ly0 + ly1) / 2, img=d.asset(f"{g.name}__{name.lower().replace(' ', '_')}.png", img), **kw)


def ramp(u0, u1):
    """Opacity that is 0 at u<=u0 and 1 at u>=u1, as the two values PosterBoard interpolates between (u=0, u=1).
    Relies on opacity being clamped to 0..1 (verified for >1 by tendies-wallpaper-skill; <0 assumed)."""
    a = 1 / (u1 - u0)
    return -a * u0, a * (1 - u0)


def states_for(variant, at0, at1):
    """Lock / home / sleep values for a property that is at0 at progress 0 and at1 at progress 1."""
    if variant == "wake":      # screen off (sleep) = 0 -> lock = 1, home stays 1
        return at1, at1, at0
    return at0, at1, at0       # unlock: lock = 0 -> home = 1, sleep = 0


def top_fade(W, edge):
    """Screen-space cover for the close-up: the illustration ends `edge` pt from the top, fade it into DARK."""
    w, h = W * 2, (edge + 102) * 2
    g = Image.new("RGBA", (w, h), DARK + (255,))
    a = Image.new("L", (1, h))
    for y in range(h):
        t = y / 2
        a.putpixel((0, y), 255 if t < edge else max(0, round(255 * (1 - (t - edge) / 60))))
    g.putalpha(a.resize((w, h)))
    return g


EXT_U = 900   # units of made-up background above the illustration's top edge (covers the close-up up to the screen top)
EXT_SKIP = 16  # px: the rendered BG starts with a dark anti-aliased rim; the extension starts below it and covers it


def bg_extension(bg):
    """Continue the illustration background upward by stretching its top row up (no shapes, just its colors),
    easing a little darker toward the top, so the close-up fills the screen instead of ending under the clock."""
    r = bg.height / (BG_REG[3] - BG_REG[1])
    h = round(EXT_U * r)
    row = bg.crop((0, EXT_SKIP, bg.width, EXT_SKIP + 1)).convert("RGB")
    ext = row.filter(ImageFilter.BoxBlur(3)).resize((bg.width, h))
    dark = Image.new("RGB", ext.size, DARK)
    t = Image.linear_gradient("L").resize((bg.width, h)).point(lambda v: round(255 * (v / 255) ** 0.6))
    return Image.composite(ext, Image.blend(dark, ext, 0.55), t).convert("RGBA")   # exact color at the seam


CARD = (-1941, -1150, 1940, 1150)   # visible illustration card (units): outside it are bits the game hides
                                   # (braid tip / dark hair past the right edge, red rim under the bottom)


def bottom_extension(bg, chr_img):
    """Continue the card downward by stretching its bottom row (background + coat) down, easing to DARK, so a
    portrait iPad / tall screen has no empty band under the card. bg and chr_img are the 0.35 px/unit renders."""
    r = 0.35
    w = round((CARD[2] - CARD[0]) * r)
    y_u = CARD[1] + 4                                   # a row just inside the card (the coat sways down to -1154)
    row = Image.new("RGBA", (w, 1))
    row.alpha_composite(bg.crop((round((CARD[0] - BG_REG[0]) * r), round((BG_REG[3] - y_u) * r),
                                 round((CARD[0] - BG_REG[0]) * r) + w, round((BG_REG[3] - y_u) * r) + 1)))
    row.alpha_composite(chr_img.crop((round((CARD[0] - CH_REG[0]) * r), round((CH_REG[3] - y_u) * r),
                                      round((CARD[0] - CH_REG[0]) * r) + w, round((CH_REG[3] - y_u) * r) + 1)))
    h = round(EXT_U * r)
    ext = row.convert("RGB").filter(ImageFilter.BoxBlur(2)).resize((w, h))
    t = Image.linear_gradient("L").resize((w, h)).point(lambda v: round(255 * (1 - v / 255) ** 0.5))
    return Image.composite(ext, Image.blend(Image.new("RGB", ext.size, DARK), ext, 0.35), t).convert("RGBA")


BAND_ASPECT = 2000 / 525   # cut-in band width / height in the game (screenshot: 2000 px wide, lines 525 px apart)
BAND_CENTER_U = -49        # units: her eye line sits in the middle of the band
PHONE_BAND = 1.6           # phones are narrow: band this much taller than the game's proportion
BARS_FROM = 0.30       # progress where the black bars start sliding in (eyes are open by 0.21)
BARS_DONE = DONE       # ...and where they are in place (DONE here; the site brings them in sooner)


SRC = os.path.join(HERE, "sources")
DOM_R = (-1960, -640, 2040, 660)   # Battle_Dominion_frame render region (units) of frames/dominion_*, 0.5 px/unit


def unscreen(path):
    """Additive white-on-black render -> straight-alpha white (alpha = brightness)."""
    im = Image.open(path).convert("RGB")
    a = im.convert("L").point(lambda v: min(255, round(v * 1.15)))
    out = Image.new("RGBA", im.size, (250, 248, 244, 0))
    out.putalpha(a)
    return out


def dominion_lines():
    """The game's two torn white lines (top, bottom) as straight-alpha strips + their center rows."""
    lines = unscreen(os.path.join(FR, "dominion_lines_t1", "f0000.png"))
    a = np.asarray(lines.getchannel("A")).astype(float)
    rows = a.sum(axis=1)
    h = len(rows) // 2
    rt, rb = int(rows[:h].argmax()), h + int(rows[h:].argmax())
    strips = []
    for r in (rt, rb):
        band = a[max(0, r - 45):r + 45]
        nz = np.where(band.max(axis=1) > 10)[0]
        y0, y1 = max(0, r - 45) + nz[0], max(0, r - 45) + nz[-1] + 1
        strips.append((lines.crop((0, y0, lines.width, y1)), r - y0))
    return strips, rt, rb


def dominion_stars():
    """Individual white sparkles from the game frame: (sprite, center x px, center y px) in the render."""
    stars = unscreen(os.path.join(FR, "dominion_stars_t1", "f0000.png"))
    a = np.asarray(stars.getchannel("A"))
    lab, n = ndimage.label(ndimage.binary_dilation(a > 40, iterations=6))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        ys, xs = sl
        if (ys.stop - ys.start) * (xs.stop - xs.start) < 120:
            continue
        pad = 6
        box = (max(0, xs.start - pad), max(0, ys.start - pad), xs.stop + pad, ys.stop + pad)
        sub = a[ys, xs]
        cy, cx = np.unravel_index(sub.argmax(), sub.shape)            # brightest point = star center
        out.append((stars.crop(box), xs.start + cx - box[0], ys.start + cy - box[1], xs.start + cx, ys.start + cy))
    return out


PHONE_LAYOUT = os.environ.get("ERIN_PHONE_LAYOUT", "stack")   # "stack": 領地 above / 宣言 below her eyes; "row": as in game
STACK_W = 0.72          # glyph size: a kanji pair at the game's spacing would span this much of the phone width
STACK_LINE_K = 0.42     # pt per frame-render px for the torn lines and sparkles on the phone
STACK_SPAN = 0.92       # ...and the two glyphs of a row are spread to span this much of the width
GLYPHS = [(101, 381), (474, 754), (1239, 1509), (1617, 1900)]   # 領 地 宣 言 x ranges in the screenshot
STACK_GAP = 120         # pt left open around her eyes between the two rows
# kanji pairs and subtitle in reference-screenshot px (core boxes measured on the game screenshot)
PAIR_L, PAIR_R, PAIR_Y = (101, 754), (1239, 1900), (311, 603)
SUB_X, SUB_Y = (115, 1884), 651


def stack_layout(g, state):
    """Phone layout: two big rows around the eye line. Returns canvas y values (up) and scales."""
    yc = g.screen_y(state, getattr(g, "eye_u", BAND_CENTER_U))
    f2 = STACK_W * g.W / (PAIR_L[1] - PAIR_L[0])               # pt per screenshot px for the kanji
    ph = (PAIR_Y[1] - PAIR_Y[0]) * f2
    f3 = 0.90 * g.W / (SUB_X[1] - SUB_X[0])                    # subtitle spans 90% of the width
    top_c, bot_c = yc + STACK_GAP / 2 + ph / 2, yc - STACK_GAP / 2 - ph / 2
    sub_c = bot_c - ph / 2 - 30
    return dict(f2=f2, f3=f3, top_c=top_c, bot_c=bot_c, sub_c=sub_c, yt=top_c + ph / 2 + 34, yb=sub_c - 30)


def is_stack(g):
    return g.W < 600 and PHONE_LAYOUT == "stack"


def band(g, state):
    """(top y, bottom y) of the cut-in band on the canvas: the game's proportions, centered on her eyes."""
    if is_stack(g):
        L = stack_layout(g, state)
        return L["yt"], L["yb"]
    bh = g.W / BAND_ASPECT * (1.0 if g.W > 600 else PHONE_BAND)
    yc = g.screen_y(state, getattr(g, "eye_u", BAND_CENTER_U))
    return yc + bh / 2, yc - bh / 2


def cutin_bars(g, d, variant, state):
    """Black bars with the game's torn white lines as edges, sliding in from the top and bottom once the eyes are
    open and leaving a horizontal band around the face (canvas space: the picture itself never changes size)."""
    yt, yb = band(g, state)
    H, W = g.H, g.W
    strips, rt, rb = dominion_lines()
    k = (yt - yb) / (rb - rt)                          # pt per frame-render px: same frame scale as the game
    if is_stack(g):
        k = STACK_LINE_K                               # tall phone band: keep the torn line thin
    bars = []
    # start just outside what the screen shows (a landscape iPad only sees the middle band of the square canvas),
    # so the bars are already moving into view at BARS_FROM instead of crossing hidden canvas first
    vis = g.vis_half_h + 30
    for name, final_c, off_c, flip in (("Cutin Top", yt + H / 2, H / 2 + vis + H / 2, False),
                                       ("Cutin Bottom", yb - H / 2, H / 2 - vis - H / 2, True)):
        strip, center_row = strips[1 if flip else 0]
        sw, sh = strip.width * k, strip.height * k
        # the game's line center sits exactly on the bar's inner edge (local y = 0 for the top bar, H for the bottom)
        e_y = (sh / 2 - center_row * k) if not flip else H + (center_row * k - sh / 2)
        edge_img = d.asset(f"{g.name}__{name.lower().replace(' ', '_')}_edge.png", strip)

        def make(nm, cy):
            return d.layer(nm, W, H, W / 2, cy, color="0 0 0",
                           children=[d.layer(f"{nm} Edge", sw, sh, W / 2, e_y, img=edge_img)])
        # Positions can only change linearly over the whole 0..1 range, so "arrive at DONE and stay" is two bars:
        # a moving one that is shown up to DONE, and a still one at the final place that takes over from DONE.
        mover = make(f"{name} Move", final_c)
        span = BARS_DONE - BARS_FROM
        at0 = off_c + (final_c - off_c) * (0 - BARS_FROM) / span
        at1 = off_c + (final_c - off_c) * (1 - BARS_FROM) / span
        d.state(f"{name} Move", "position.y", *states_for(variant, at0, at1), view="Background")
        # hidden until just before BARS_FROM (a portrait iPad sees the whole canvas, where the bar would peek in early)
        d.state(f"{name} Move", "opacity", *states_for(variant, *ramp(BARS_FROM - 0.04, BARS_FROM)), view="Background")
        gone = d.layer(f"{name} Move Gone", W, H, W / 2, H / 2, children=[mover])
        lo, hi = ramp(BARS_DONE, BARS_DONE + SNAP)
        d.state(f"{name} Move Gone", "opacity", *states_for(variant, 1 - lo, 1 - hi), view="Background")
        still = make(name, final_c)
        d.state(name, "opacity", *states_for(variant, *ramp(BARS_DONE - SNAP, BARS_DONE)), view="Background")
        bars += [gone, still]
    return bars


TEXT_FROM = 0.55      # lettering + white sparkles fade in from here to DONE
# sources/dominion_lettering.png (tools/extract_title.py clean): the lettering laid out on the reference screenshot's
# coordinates. 1.5 px per screenshot px, covering screenshot x 0..2000, y 150..790; band line centers at y 208 / 733.
REF_W, REF_BAND, REF_Y0, LETTER_SCALE = 2000, (208, 733), 150, 1.5


def overlay_image(g, state):
    """The shared Dominion lettering + the game frame's white sparkles, in one canvas-space image that fades in at
    the end. Everything sits where the game puts it relative to the band (measured on a game screenshot)."""
    yt, yb = band(g, state)
    bh, M, s = yt - yb, 90, B.PX if g.W < 600 else 2
    OH = bh + 2 * M
    img = Image.new("RGBA", (round(g.W * s), round(OH * s)), (0, 0, 0, 0))
    yc = (yt + yb) / 2
    _, rt, rb = dominion_lines()
    lt = Image.open(os.path.join(SRC, "dominion_lettering.png"))
    row = lambda y_up: (yt + M - y_up) * s                     # canvas y (up) -> image row
    if is_stack(g):
        L = stack_layout(g, state)
        k = STACK_LINE_K
        for sprite, ox, oy, cxp, cyp in dominion_stars():     # sparkles: spread over the width, y by band fraction
            x = g.W / 2 + (cxp - 1000) * g.W / 2000 * 1.05
            y = yt - (cyp - rt) / (rb - rt) * bh
            w, h = max(1, round(sprite.width * k * s)), max(1, round(sprite.height * k * s))
            img.alpha_composite(sprite.resize((w, h), Image.LANCZOS), (round((x - ox * k) * s), round(row(y) - oy * k * s)))

        def crop(x0, x1, y0, y1):                              # screenshot px box -> piece of the lettering image
            R = LETTER_SCALE
            return lt.crop((round(x0 * R), round((y0 - REF_Y0) * R), round(x1 * R), round((y1 - REF_Y0) * R)))
        pad, f2, f3 = 46, L["f2"], L["f3"]
        # each glyph is placed on its own so a row can be spread wider than the game's letter spacing
        for (ga, gb), cy in ((GLYPHS[:2], L["top_c"]), (GLYPHS[2:], L["bot_c"])):
            mid = (ga[1] + gb[0]) / 2
            gw = ((ga[1] - ga[0]) + (gb[1] - gb[0])) / 2 * f2
            dx = (STACK_SPAN * g.W - gw) / 2                       # glyph centers sit +-dx from the screen center
            for (x0, x1), cx, (c0, c1) in ((ga, g.W / 2 - dx, (ga[0] - pad, mid)), (gb, g.W / 2 + dx, (mid, gb[1] + pad))):
                piece = crop(c0, c1, PAIR_Y[0] - 70, PAIR_Y[1] + 22)   # incl. outline + the little stars
                w, h = round(piece.width / LETTER_SCALE * f2 * s), round(piece.height / LETTER_SCALE * f2 * s)
                x = cx - ((x0 + x1) / 2 - c0) * f2
                top = cy + ((PAIR_Y[0] + PAIR_Y[1]) / 2 - (PAIR_Y[0] - 70)) * f2
                img.alpha_composite(piece.resize((w, h), Image.LANCZOS), (round(x * s), round(row(top))))
        piece = crop(SUB_X[0] - 20, SUB_X[1] + 20, SUB_Y - 24, SUB_Y + 24)
        w, h = round(piece.width / LETTER_SCALE * f3 * s), round(piece.height / LETTER_SCALE * f3 * s)
        img.alpha_composite(piece.resize((w, h), Image.LANCZOS),
                            (round((g.W / 2 - ((SUB_X[0] + SUB_X[1]) / 2 - (SUB_X[0] - 20)) * f3) * s), round(row(L["sub_c"] + 24 * f3))))
    else:
        # white sparkles: same scale and offsets from the lines as in the game frame
        k = bh / (rb - rt)
        for sprite, ox, oy, cxp, cyp in dominion_stars():
            x = g.W / 2 + (cxp - 1000) * k                     # the frame render is 2000 px wide, centered
            y = yt - (cyp - rt) * k
            w, h = max(1, round(sprite.width * k * s)), max(1, round(sprite.height * k * s))
            img.alpha_composite(sprite.resize((w, h), Image.LANCZOS), (round((x - ox * k) * s), round(row(y) - oy * k * s)))
        # lettering: screenshot x 1000 = screen center, screenshot band middle = our band middle, width = screen width
        f = g.W / REF_W                                        # pt per screenshot px
        w, h = round(lt.width / LETTER_SCALE * f * s), round(lt.height / LETTER_SCALE * f * s)
        top = yc + ((REF_BAND[0] + REF_BAND[1]) / 2 - REF_Y0) * f
        img.alpha_composite(lt.resize((w, h), Image.LANCZOS), (0, round(row(top))))
    return img, OH, yt, M


def cutin_overlay(g, d, variant, state):
    """Lettering + sparkles as one canvas-space layer that fades in (unlock / wake versions)."""
    img, OH, yt, M = overlay_image(g, state)
    lay = d.layer("Cutin Text", g.W, OH, g.W / 2, yt + M - OH / 2, img=d.asset(f"{g.name}__cutin_text.png", img))
    fade = d.layer("Cutin Text Fade", g.W, g.H, g.W / 2, g.H / 2, children=[lay])
    d.state("Cutin Text Fade", "opacity", *states_for(variant, *ramp(TEXT_FROM, DONE)), view="Background")
    holder = d.layer("Cutin Text Gyro", g.W, g.H, g.W / 2, g.H / 2, kind="CATransformLayer", children=[fade])
    d.gyro("Cutin Text Gyro", "x", "transform.translation.x", -6, 6, view="Background")
    return [holder]


def scene_intro(g, variant, fixed=None, banner=True):
    """fixed=None: close-up (A) zooms out to the whole card (B) while the eyes open.
    fixed='A' / 'B': stay at that framing the whole time, only the eyes open."""
    d = B.Doc()
    load = lambda n: Image.open(os.path.join(FR, n, "f0000.png")).convert("RGBA")
    frames = []
    for i, t in enumerate(TIMES):
        if fixed == "B":   # whole card only: one even-resolution frame (no close-up tile needed)
            kids = [region_layer(g, d, f"Erin FullB {i}", load(f"{g.full_b}_t{t}"), CH_REG)]
        else:
            kids = [region_layer(g, d, f"Erin Full {i}", load(f"erin_chr_full_t{t}"), CH_REG),
                    region_layer(g, d, f"Erin Tile {i}", load(f"{g.tile}_t{t}"), g.tile_reg)]
        inner = d.layer(f"Erin Fall {i}", g.scene_w, g.scene_h, g.scene_w / 2, g.scene_h / 2, children=kids)
        outer = d.layer(f"Erin Rise {i}", g.scene_w, g.scene_h, g.scene_w / 2, g.scene_h / 2, children=[inner])
        if i > 0:      # newer frame fades in on top of the previous one
            d.state(f"Erin Rise {i}", "opacity", *states_for(variant, *ramp(FRAME_AT[i] - FADE, FRAME_AT[i])), view="Background")
        if i < len(TIMES) - 1:   # then the old one fades out underneath, so nothing ever turns see-through
            lo, hi = ramp(FRAME_AT[i + 1], FRAME_AT[i + 1] + FADE)
            d.state(f"Erin Fall {i}", "opacity", *states_for(variant, 1 - lo, 1 - hi), view="Background")
        frames.append(outer)
    spark_img = region_layer(g, d, "Erin Spark", load("erin_spark"), SPARK_REG)
    spark = d.layer("Erin Spark Gyro", g.scene_w, g.scene_h, g.scene_w / 2, g.scene_h / 2, kind="CATransformLayer",
                    children=[spark_img])
    d.gyro("Erin Spark Gyro", "x", "transform.translation.x", -10, 10, view="Background")
    d.gyro("Erin Spark Gyro", "y", "transform.translation.y", -10, 10, view="Background")
    bg_img = load("erin_bg")
    bg = region_layer(g, d, "Erin BG", bg_img, BG_REG)
    seam_u = BG_REG[3] - EXT_SKIP * (BG_REG[3] - BG_REG[1]) / bg_img.height     # unit y of BG row EXT_SKIP
    ext = [] if fixed == "B" else [
        region_layer(g, d, "Erin BG Ext", bg_extension(bg_img), (BG_REG[0], seam_u, BG_REG[2], seam_u + EXT_U)),
        region_layer(g, d, "Erin Bottom Ext", bottom_extension(bg_img, load("erin_chr_full_t3")),
                     (CARD[0], CARD[1] - EXT_U, CARD[2], CARD[1]))]
    if fixed:
        ax, ay, asc = bx, by, bsc = g.pos(fixed)
    else:
        ax, ay, asc = g.pos("A")
        bx, by, bsc = g.pos("B")
    # clip to the card: an inner full-scene layer shifted so its coordinates stay Scene-local
    (cx0, cy0), (cx1, cy1) = g.local(CARD[0], CARD[1]), g.local(CARD[2], CARD[3])
    inner = d.layer("Erin Card Inner", g.scene_w, g.scene_h, g.scene_w / 2 - cx0, g.scene_h / 2 - cy0,
                    children=[bg] + frames + [spark])
    card = d.layer("Erin Card", cx1 - cx0, cy1 - cy0, (cx0 + cx1) / 2, (cy0 + cy1) / 2, clip=True, children=[inner])
    # static attributes = the lock-screen look (what shows before PosterBoard applies states)
    lx, ly, ls = (bx, by, bsc) if variant == "wake" else (ax, ay, asc)
    scene = d.layer("Erin Scene", g.scene_w, g.scene_h, lx, ly, transform=f"scale({ls:.4f}, {ls:.4f}, 1)",
                    children=[card] + ext)
    if not fixed:
        d.state("Erin Scene", "position.x", *states_for(variant, ax, bx), view="Background")
        d.state("Erin Scene", "position.y", *states_for(variant, ay, by), view="Background")
        d.state("Erin Scene", "transform.scale.xy", *states_for(variant, asc, bsc), view="Background")
        for n in ("Erin BG Ext", "Erin Bottom Ext"):   # zoomed out = plain card
            d.state(n, "opacity", *states_for(variant, 1, 0), view="Background")
    gyro = d.layer("Erin Scene Gyro", g.W, g.H, g.W / 2, g.H / 2, kind="CATransformLayer", children=[scene])
    d.gyro("Erin Scene Gyro", "x", "transform.translation.x", -5, 5, view="Background")
    d.gyro("Erin Scene Gyro", "y", "transform.translation.y", -5, 5, view="Background")
    back = d.layer("Erin Backdrop", g.W, g.H, g.W / 2, g.H / 2, color=" ".join(f"{c / 255:.4f}" for c in DARK))
    bars = cutin_bars(g, d, variant, fixed or "B") + cutin_overlay(g, d, variant, fixed or "B") if banner else []
    return d, d.caml([back, gyro] + bars, [], W=g.W, H=g.H)


# ---------------------------------------------------------------- tilt version
# Gyro can only move things (translation), linearly in tilt t = -1..1. Everything here is built from that:
#   eyes     lenticular strips: windows slide over slices of the eyes-open picture
#   bars     slide in; "arrive and stay" comes from clipping (the bar may keep moving, the clip shows no more)
#   letters  fade in place (tilt -> opacity: unverified on device, see scene_tilt)
# Each effect exists twice (tilt left / tilt right) so it depends on |t|.
T_EYE = (0.12, 0.30)      # |tilt| where the eyes start / finish opening
T_BAR = (0.30, 0.70)      # bars enter the screen / are in place
T_TEXT = (0.55, 0.70)     # lettering fade starts / is complete (done together with the bars)


def flats(g, fixed, scales, scene_fn=None):
    """Eyes-closed and settled eyes-open pictures of the whole canvas (the unlock scene without the cut-in,
    drawn by tools/sim_caml.py at progress 0 and 1). Cached in frames/ by content hash."""
    import hashlib
    import sys
    sys.path.insert(0, os.path.join(HERE, "tools"))
    import sim_caml
    d0, caml = scene_fn() if scene_fn else scene_intro(g, "unlock", fixed=fixed, banner=False)
    key = hashlib.sha256(caml.encode()).hexdigest()[:10]
    tmp = os.path.join(FR, "_flat_assets")
    out = []
    for u, sc in zip((0, 1), scales):
        path = os.path.join(FR, f"_flat_{g.name}_{u}_{sc}_{key}.png")
        if not os.path.exists(path):
            os.makedirs(tmp, exist_ok=True)
            for n, im in d0.assets.items():
                im.save(os.path.join(tmp, n))
            cp = os.path.join(tmp, "_scene.caml")
            with open(cp, "w", encoding="utf-8") as fh:
                fh.write(caml)
            top, props, par = sim_caml.load(cp)
            sim_caml.render(top, props, par, tmp, "lock", "home", u, (0, 0), out_scale=sc).convert("RGB").save(path)
        out.append(Image.open(path))
    return out


def scene_tilt(g, fixed="F", strip_w=6, scales=(3, 3), scene_fn=None):
    d = B.Doc()
    W, H = g.W, g.H
    closed, opened = flats(g, fixed, scales, scene_fn)
    kids = [d.layer("Tilt Closed", W, H, W / 2, H / 2, img=d.asset(f"{g.name}__tilt_closed.png", closed))]
    # ---- eyes: lenticular strips (slices never move on screen; their clip windows do)
    w = strip_w
    t1, t2 = T_EYE
    m = w / (t2 - t1)
    ww = m * (1 - t1)
    n = math.ceil(W / w)
    pxo = opened.width / W
    slices = [d.asset(f"{g.name}__tilt_s{i:03d}.png",
                      opened.crop((round(i * w * pxo), 0, round(min((i + 1) * w, W) * pxo), opened.height)))
              for i in range(n)]
    for side, sgn in (("L", 1), ("R", -1)):
        dt = lambda t: w + sgn * m * (t + sgn * t1)
        d0 = dt(0)
        for i in range(n):
            x0 = i * w
            sw = min(w, W - x0)
            nm = f"Tilt {side} {i}"
            inner = d.layer(f"{nm} In", sw, H, -d0 + sw / 2, H / 2, kind="CATransformLayer",
                            children=[d.layer(f"{nm} Slice", sw, H, sw / 2, H / 2, img=slices[i])])
            win = d.layer(f"{nm} Win", ww, H, ww / 2, H / 2, clip=True, children=[inner])
            outer = d.layer(f"{nm} Out", ww, H, x0 + d0 + ww / 2, H / 2, kind="CATransformLayer", children=[win])
            lo, hi = round(dt(-1) - d0, 3), round(dt(1) - d0, 3)
            d.gyro(f"{nm} Out", "x", "transform.translation.x", lo, hi, view="Background")
            d.gyro(f"{nm} In", "x", "transform.translation.x", -lo, -hi, view="Background")
            kids.append(outer)
    card = d.layer("Tilt Card", W, H, W / 2, H / 2, clip=True, children=kids)

    def rect(name, x0, y0, x1, y1, origin, **kw):
        """layer covering the canvas rectangle (x0, y0)-(x1, y1), inside a parent whose canvas origin is `origin`."""
        return d.layer(name, x1 - x0, y1 - y0, (x0 + x1) / 2 - origin[0], (y0 + y1) / 2 - origin[1], **kw)

    def mover(name, origin, f, children):
        """CATransformLayer bound to left/right tilt. f = (axis, translation at t=-1, translation at t=+1)."""
        axis, lo, hi = f
        lay = rect(name, 0, 0, W, H, origin, kind="CATransformLayer", children=children)
        d.gyro(name, "x", f"transform.translation.{axis}", round(lo, 3), round(hi, 3), view="Background")
        return lay

    # ---- bars
    yt, yb = band(g, fixed)
    strips, rt, rb = dominion_lines()
    k = STACK_LINE_K if is_stack(g) else (yt - yb) / (rb - rt)
    BIG = 3 * H
    b0, b1 = T_BAR
    layers = [card]
    for bn, yF, up, (strip, crow) in (("Top", yt, 1, strips[0]), ("Bottom", yb, -1, strips[1])):
        sw_, sh = strip.width * k, strip.height * k
        edge = d.asset(f"{g.name}__tilt_edge_{bn.lower()}.png", strip)
        y_edge = H / 2 + up * (g.vis_half_h + 30)                 # just outside what the screen shows
        mb = (yF - y_edge) / (b1 - b0)                             # front speed per unit tilt
        e_top, e_bot = yF + crow * k, yF + crow * k - sh           # the torn line strip around the final front
        # clip A: the black may never reach past the final front (2 pt beyond the center of the line)
        ca = (0, yF - 2, W, yF + BIG) if up > 0 else (0, yF - BIG, W, yF + 2)
        a_kids, w_layers = [], []
        for sn, sg in (("P", 1), ("N", -1)):
            tr = ("y", mb * (-sg - b1), mb * (sg - b1))            # translation = mb * (sg * t - b1): 0 when in place
            inv = ("y", -tr[1], -tr[2])
            nm = f"Bar {bn} {sn}"
            black = (0, yF, W, yF + BIG) if up > 0 else (0, yF - BIG, W, yF)
            hold = mover(f"{nm} Move", ca[:2], tr, [
                rect(f"{nm} Black", *black, (0, 0), color="0 0 0"),
                rect(f"{nm} Edge", W / 2 - sw_ / 2, e_bot, W / 2 + sw_ / 2, e_top, (0, 0), img=edge)])
            a_kids.append(hold)
            # window B: travels with the bar and uncovers a still copy of the torn line once the front arrives
            wb = (0, e_bot, W, e_bot + BIG) if up > 0 else (0, e_top - BIG, W, e_top)
            still = mover(f"{nm} Line Hold", wb[:2], inv, [
                rect(f"{nm} Line", W / 2 - sw_ / 2, e_bot, W / 2 + sw_ / 2, e_top, (0, 0), img=edge)])
            win = rect(f"{nm} Line Win", *wb, (0, 0), clip=True, children=[still])
            w_layers.append(mover(f"{nm} Line Move", (0, 0), tr, [win]))
        layers.append(rect(f"Bar {bn} Clip", *ca, (0, 0), clip=True, children=a_kids))
        layers += w_layers
    # ---- lettering + sparkles: fade in place, like the unlock version. This binds tilt to OPACITY, which the
    # editor does not offer and nobody has confirmed on a device (out/*/04_probe_opacity tests it). The layers
    # start at opacity 0, so if the binding is ignored the lettering simply never shows.
    img, OH, _, M = overlay_image(g, fixed)
    ov = d.asset(f"{g.name}__tilt_overlay.png", img)
    x0, x1 = T_TEXT
    for sn, sg in (("P", 1), ("N", -1)):                           # one copy per tilt direction: opacity ~ |t|
        nm = f"Text {sn}"
        lay = rect(nm, 0, 0, W, H, (0, 0), kind="CATransformLayer", opacity=0,
                   children=[rect(f"{nm} Image", 0, yt + M - OH, W, yt + M, (0, 0), img=ov)])
        # opacity = (sg * t - x0) / (x1 - x0), relying on clamping to 0..1 outside
        d.gyro(nm, "x", "opacity", round((-sg - x0) / (x1 - x0), 4), round((sg - x0) / (x1 - x0), 4), view="Background")
        layers.append(lay)
    return d, d.caml(layers, [], W=W, H=H)


def main():
    import shutil
    shutil.rmtree(B.OUT, ignore_errors=True)
    print("building ->", B.OUT)
    for name, fn, pt in [("erin_wake", lambda: scene_intro(PHONE, "wake", fixed="A"), ()),
                         ("erin_unlock", lambda: scene_intro(PHONE, "unlock", fixed="F"), ()),
                         ("erin_tilt", lambda: scene_tilt(PHONE, "F", strip_w=6, scales=(3, 3)), ()),
                         ("erin_ipad_tilt", lambda: scene_tilt(IPAD, "F", strip_w=16, scales=(2, 1.5)),
                          IPAD.product_types),
                         ("erin_ipad_wake", lambda: scene_intro(IPAD, "wake", fixed="A"), IPAD.product_types),
                         ("erin_ipad_unlock", lambda: scene_intro(IPAD, "unlock", fixed="F"), IPAD.product_types)]:
        doc, caml = fn()
        B.package(name, doc, caml, product_types=pt)


if __name__ == "__main__":
    main()
