"""Cut-in wallpapers for every character illustration (SUD) of the Astrae viewer.

Same result as build_erin.py (eyes open with the intro, then the shared Dominion cut-in), but generic: each intro
frame is one flat picture of the card instead of hand-separated layers, and the framing comes from the card
rectangle (the BG slot) and the eye position (pupil slots) found by tools/spine/render.html.

    python tools/fetch_sud.py            # sources/<label>/, sources/sud_list.json
    (browser) render.html: infoAll(labels)   -> frames/_info/info.json
    python build_all.py plan             # frames/_info/plan.json
    (browser) render.html: renderPlan()      -> frames/<label>_{ph,pad}_<i>/f0000.png
    (browser) render.html: renderPlan('mid')   -> frames/<label>_{ph,pad}_m_<i>/f0000.png   (optional: no pause while the bars come in)
    (browser) render.html: renderPlan('tail')  -> frames/<label>_{ph,pad}_t_<i>/f0000.png   (optional: movement after the cut-in)
    python build_all.py build [labels]   # out_all/<label>/ios27/*.tendies + out_all/<label>/preview.png
"""
import json
import os
import sys

from PIL import Image, ImageFilter

import build as B
import build_erin as E

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(HERE, "frames")
INFO = os.path.join(FR, "_info")
OUT_ALL = os.path.join(HERE, "out_all")
FRACS = [0, 0.15, 0.225, 0.45, 0.75]         # intro times as fractions of its length (Erin: 0 / .6 / .9 / 1.8 / 3 s)
MARGIN = 8                                   # pt of picture kept beyond the screen for the tilt parallax
MID = [(0.3375, 0.295), (0.55, 0.443), (0.65, 0.507)]   # (intro fraction, progress) of extra pictures between the last three
                                             # intro frames: she keeps moving while the bars come in instead of holding a pose
TAIL_N, TAIL_STEP = 6, 0.3                   # behind the finished cut-in the character keeps moving: this many more
                                             # pictures of the band, this many seconds apart (the idle loop follows the intro)

# eye boxes (x0, y0, x1, y1 in skeleton units) from the pupil / eye slots at intro time 3 s; None -> face bone
EYES = {
    "CH10001_SUD": (-210, -84, 247, 68), "CH10002_SUD": (-214, -96, 249, 62), "CH10004_SUD": (-116, -32, 246, 67),
    "CH10005_SUD": (-207, -96, 135, 168), "CH10006_SUD": (-164, 30, 267, 251), "CH10007_SUD": (-82, -109, 296, 191),
    "CH10008_SUD": (-172, -76, 226, 131), "CH10011_SUD": (-87, -101, 282, 130), "CH10012_SUD": (-253, -60, 322, 290),
    "CH10013_SUD": (-85, 155, 306, 267), "CH10015_SUD": (-275, -102, 249, 57), "CH10018_SUD": (-33, -12, 440, 164),
    "CH10021_SUD": (-181, 121, 194, 292), "CH10022_SUD": None, "CH10025_SUD": (-300, 9, -48, 300),
    "CH10026_SUD": (-222, 101, 125, 214), "CH10027_SUD": (176, 121, 271, 178), "CH10034_SUD": (-387, 191, 64, 359),
}


class CG:
    """One character on one device: canvas, scale k (units per pt) and the unit shown at the canvas center."""
    def __init__(self, name, W, H, k, center, eye_u, vis_half_h, product_types=()):
        self.name, self.W, self.H, self.k, self.center = name, W, H, k, center
        self.eye_u, self.vis_half_h, self.product_types = eye_u, vis_half_h, product_types

    def frame(self, state):
        return self.k, self.center

    def screen_y(self, state, uy):
        return self.H / 2 + (uy - self.center[1]) / self.k

    def to_canvas(self, ux, uy):
        return self.W / 2 + (ux - self.center[0]) / self.k, self.H / 2 + (uy - self.center[1]) / self.k

    def to_units(self, x, y):
        return self.center[0] + (x - self.W / 2) * self.k, self.center[1] + (y - self.H / 2) * self.k


def clamp(v, lo, hi):
    return v if lo > hi else max(lo, min(hi, v))


def geoms(info):
    """(phone, ipad) geometry + card rect for one character."""
    label = info["label"]
    card = info["bg"]
    if card[2] - card[0] < 3000:                 # BG slot is not the whole card here: fall back to the data bounds
        d = info["dataB"]
        card = [d[0], max(d[1], -1180), d[2], min(d[3], 1180)]
    eb = EYES.get(label)
    ex, ey = ((eb[0] + eb[2]) / 2, (eb[1] + eb[3]) / 2) if eb else info["eye"]
    ch, cw = card[3] - card[1], card[2] - card[0]
    # phone: card height = 76% of the screen, eye line 41% up from the bottom, face centered
    W, H = B.W, B.H
    k = ch / (0.763 * H)
    half = (W / 2 + MARGIN) * k
    ph = CG(f"{label}_ph", W, H, k, (clamp(ex, card[0] + half, card[2] - half), ey + 0.086 * H * k), ey, H / 2)
    # iPad: square canvas, the card fills an 11" landscape screen (and at least the canvas width)
    S = E.IPAD_S
    vis = S * 834 / 1210
    k = min(ch / (vis + 12), cw / (S + 2 * MARGIN))
    half = (S / 2 + MARGIN) * k
    pad = CG(f"{label}_pad", S, S, k, (clamp(ex, card[0] + half, card[2] - half), (card[1] + card[3]) / 2), ey, vis / 2,
             E.IPAD_PRODUCTS)
    return ph, pad, card


def region(g, card):
    """Part of the card a device shows (units), incl. the parallax margin."""
    x0, y0 = g.to_units(-MARGIN, -MARGIN)
    x1, y1 = g.to_units(g.W + MARGIN, g.H + MARGIN)
    return [round(max(x0, card[0])), round(max(y0, card[1])), round(min(x1, card[2])), round(min(y1, card[3]))]


def make_plan():
    infos = json.load(open(os.path.join(INFO, "info.json"), encoding="utf-8"))
    plan = []
    for info in infos:
        if "error" in info:
            print("skip", info["label"], info["error"])
            continue
        ph, pad, card = geoms(info)
        times = [round(f * info["dur"], 3) for f in FRACS]
        jobs = [{"out": f"{g.name}", "region": region(g, card), "scale": round(min(px / g.k, 1.0), 4), "times": times}
                for g, px in ((ph, 3), (pad, 1.5))]
        plan.append({"label": info["label"], "anim": info["intro"], "jobs": jobs})
    json.dump(plan, open(os.path.join(INFO, "plan.json"), "w"))
    for c, info in zip(plan, (i for i in infos if "error" not in i)):       # same characters, only the band, later times
        ph, pad, card = geoms(info)
        times = [round(FRACS[-1] * info["dur"] + TAIL_STEP * (k + 1), 3) for k in range(TAIL_N)]
        c["jobs"] = [dict(j, out=f"{g.name}_t", region=tail_region(g, card), times=times) for j, g in zip(c["jobs"], (ph, pad))]
    json.dump(plan, open(os.path.join(INFO, "tail.json"), "w"))
    for c, info in zip(plan, (i for i in infos if "error" not in i)):       # the whole picture again, at the in-between times
        ph, pad, card = geoms(info)
        c["jobs"] = [dict(j, out=f"{g.name}_m", region=region(g, card), times=[round(f * info["dur"], 3) for f, _ in MID])
                     for j, g in zip(c["jobs"], (ph, pad))]
    json.dump(plan, open(os.path.join(INFO, "mid.json"), "w"))
    print("plan:", len(plan), "characters")


def sequence(g, mid=True):
    """The pictures of the swipe in order: (asset tag, file, progress where it is fully shown, progress where it starts
    to appear). With the in-between pictures (render.html: renderPlan('mid')) everything after the eyes have opened
    crosses over without a pause; without them each intro frame comes in over FADE and holds, as before."""
    seq = [(f"f{i}", os.path.join(FR, f"{g.name}_{i}", "f0000.png"), u) for i, u in enumerate(E.FRAME_AT)]
    if mid and os.path.exists(os.path.join(FR, f"{g.name}_m_{len(MID) - 1}", "f0000.png")):
        seq = sorted(seq + [(f"m{i}", os.path.join(FR, f"{g.name}_m_{i}", "f0000.png"), u) for i, (_, u) in enumerate(MID)],
                     key=lambda q: q[2])
        return [q + (seq[i - 1][2] if q[2] > E.FRAME_AT[2] else q[2] - E.FADE,) for i, q in enumerate(seq)]
    return [q + (q[2] - E.FADE,) for q in seq]


def tail_region(g, card):
    """Units rectangle of the cut-in band (all that is left to see once the bars are in), a little taller for the tilt shift."""
    x0, y0, x1, y1 = region(g, card)
    yt, yb = E.band(g, "F")
    return [x0, max(y0, round(g.to_units(0, yb - 10)[1])), x1, min(y1, round(g.to_units(0, yt + 10)[1]))]


def tail(d, g, card, variant):
    """The character keeps moving behind the finished cut-in: TAIL_N more pictures of the band that cross over evenly
    from DONE to the end of the swipe (layers for the Scene Gyro group, above the last intro frame).
    Nothing when they have not been rendered (render.html: renderPlan('tail'))."""
    if not os.path.exists(os.path.join(FR, f"{g.name}_t_{TAIL_N - 1}", "f0000.png")):
        return []
    reg = tail_region(g, card)
    (x0, y0), (x1, y1) = g.to_canvas(reg[0], reg[1]), g.to_canvas(reg[2], reg[3])
    step, out = (1 - E.DONE) / TAIL_N, []
    for i in range(TAIL_N):
        im = Image.open(os.path.join(FR, f"{g.name}_t_{i}", "f0000.png")).convert("RGB")
        out.append(d.layer(f"Tail {i}", x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2, opacity=0,
                           img=d.asset(f"{g.name}__t{i}.png", im)))
        d.state(f"Tail {i}", "opacity", *E.states_for(variant, *E.ramp(E.DONE + i * step, E.DONE + (i + 1) * step)),
                view="Background")
    return out


def extension(img, top, n=48):
    """Small picture continuing the frame's edge row outward, easing to the dark backdrop (stretched by its layer)."""
    row = img.crop((0, 6, img.width, 7) if top else (0, img.height - 7, img.width, img.height - 6)).convert("RGB")
    row = row.resize((max(8, img.width // 4), 1))
    row = row.filter(ImageFilter.BoxBlur(max(4, row.width // 10)))     # smooth: no streaks from sparkle rays / lines
    out = Image.new("RGB", (row.width, n))
    dark = Image.new("RGB", row.size, E.DARK)
    for i in range(n):                                   # i = 0 at the far edge
        t = (i / (n - 1)) ** 0.6
        out.paste(Image.blend(dark, row, 0.45 + 0.55 * t), (0, i if top else n - 1 - i))
    return out


def scene(g, card, variant, banner=True):
    """Unlock / wake scene: five flat intro frames crossing over, edge extensions, then the cut-in."""
    d = B.Doc()
    W, H = g.W, g.H
    reg = region(g, card)
    (x0, y0), (x1, y1) = g.to_canvas(reg[0], reg[1]), g.to_canvas(reg[2], reg[3])
    seq = sequence(g, banner)                    # (without the cut-in the picture is also cached as a still: plain frames)
    imgs = [Image.open(q[1]).convert("RGB") for q in seq]
    kids = []
    if y1 < H + MARGIN:
        kids.append(d.layer("Ext Top", x1 - x0, H + 40 - y1 + 1, (x0 + x1) / 2, (y1 - 1 + H + 40) / 2,
                            img=d.asset(f"{g.name}__ext_top.png", extension(imgs[-1], True))))
    if y0 > -MARGIN:
        kids.append(d.layer("Ext Bottom", x1 - x0, y0 + 1 + 40, (x0 + x1) / 2, (y0 + 1 - 40) / 2,
                            img=d.asset(f"{g.name}__ext_bottom.png", extension(imgs[-1], False))))
    for i, im in enumerate(imgs):
        pic = d.layer(f"Frame {i}", x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2, img=d.asset(f"{g.name}__{seq[i][0]}.png", im))
        inner = d.layer(f"Frame Fall {i}", W, H, W / 2, H / 2, children=[pic])
        outer = d.layer(f"Frame Rise {i}", W, H, W / 2, H / 2, children=[inner])
        if i > 0:
            d.state(f"Frame Rise {i}", "opacity", *E.states_for(variant, *E.ramp(seq[i][3], seq[i][2])), view="Background")
        if i < len(imgs) - 1:
            lo, hi = E.ramp(seq[i + 1][2], seq[i + 1][2] + E.FADE)
            d.state(f"Frame Fall {i}", "opacity", *E.states_for(variant, 1 - lo, 1 - hi), view="Background")
        kids.append(outer)
    if banner:                                   # (without the cut-in the picture is also cached as a still: no tail there)
        kids += tail(d, g, card, variant)
    gyro = d.layer("Scene Gyro", W, H, W / 2, H / 2, kind="CATransformLayer", children=kids)
    d.gyro("Scene Gyro", "x", "transform.translation.x", -5, 5, view="Background")
    d.gyro("Scene Gyro", "y", "transform.translation.y", -5, 5, view="Background")
    back = d.layer("Backdrop", W, H, W / 2, H / 2, color=" ".join(f"{c / 255:.4f}" for c in E.DARK))
    extra = E.cutin_bars(g, d, variant, "F") + E.cutin_overlay(g, d, variant, "F") if banner else []
    return d, d.caml([back, gyro] + extra, [], W=W, H=H)


def preview(label, ph, pad):
    """out_all/<label>/preview.png: iPad landscape locked / finished, phone finished (approximate renderer)."""
    sys.path.insert(0, os.path.join(HERE, "tools"))
    import sim_caml
    out = []
    top, props, par = sim_caml.load(os.path.join(B.OUT, f"{label}_ipad_unlock.main.caml"))
    for u in (0, 1):
        sq = sim_caml.render(top, props, par, os.path.join(B.OUT, "assets"), "lock", "home", u, (0, 0), out_scale=0.3).convert("RGB")
        n, a = sq.width, 1210 / 834
        out.append(sq.crop((0, round((n - n / a) / 2), n, round((n + n / a) / 2))))
    top, props, par = sim_caml.load(os.path.join(B.OUT, f"{label}_unlock.main.caml"))
    for u in (0, 1):
        im = sim_caml.render(top, props, par, os.path.join(B.OUT, "assets"), "lock", "home", u, (0, 0), out_scale=0.5).convert("RGB")
        out.append(im.resize((round(im.width * out[0].height / im.height), out[0].height)))
    sheet = Image.new("RGB", (sum(o.width for o in out) + 6 * (len(out) + 1), out[0].height + 12), (45, 45, 45))
    x = 6
    for o in out:
        sheet.paste(o, (x, 6))
        x += o.width + 6
    sheet.save(os.path.join(B.OUT, "preview.png"))


def build(labels=None):
    infos = {i["label"]: i for i in json.load(open(os.path.join(INFO, "info.json"), encoding="utf-8")) if "error" not in i}
    B.OPTIMIZE = False
    for label in (labels or sorted(infos)):
        info = infos[label]
        ph, pad, card = geoms(info)
        if not os.path.exists(os.path.join(FR, f"{pad.name}_{len(FRACS) - 1}", "f0000.png")):
            print("no frames for", label)
            continue
        B.OUT = os.path.join(OUT_ALL, label)
        if os.path.exists(os.path.join(B.OUT, "preview.png")):
            print("done already:", label)
            continue
        print("==", label, flush=True)
        jobs = [
            (f"{label}_unlock", lambda: scene(ph, card, "unlock"), ()),
            (f"{label}_wake", lambda: scene(ph, card, "wake"), ()),
            (f"{label}_tilt", lambda: E.scene_tilt(ph, "F", strip_w=6, scales=(3, 3),
                                                   scene_fn=lambda: scene(ph, card, "unlock", banner=False)), ()),
            (f"{label}_ipad_unlock", lambda: scene(pad, card, "unlock"), pad.product_types),
            (f"{label}_ipad_wake", lambda: scene(pad, card, "wake"), pad.product_types),
            (f"{label}_ipad_tilt", lambda: E.scene_tilt(pad, "F", strip_w=16, scales=(2, 1.5),
                                                        scene_fn=lambda: scene(pad, card, "unlock", banner=False)),
             pad.product_types),
        ]
        for name, fn, pt in jobs:
            doc, caml = fn()
            B.package(name, doc, caml, product_types=pt, variants=("ios27",))
        preview(label, ph, pad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["plan"]:
        make_plan()
    else:
        build(sys.argv[2:] or None)
