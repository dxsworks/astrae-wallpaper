"""Rough CAML renderer to check our generated wallpapers at a given unlock progress / tilt.

Supports what build.py / build_erin.py emit: CALayer / CATransformLayer, bounds, position, anchor 0.5, static
transform "scale(s, s, 1)", opacity (group opacity), backgroundColor, masksToBounds, mask (alpha), contents images, and
wallpaperPropertyGroups (lock/home/sleep, linear) + wallpaperParallaxGroups (translation, linear in tilt).
Opacity is clamped to 0..1 like Core Animation. Not a PosterBoard emulator: no blend modes, no clock.

    python tools/sim_caml.py out_erin/erin_unlock.main.caml out_erin/assets  --from lock --to home --u 0 .5 1  -o sheet.png
"""
import argparse
import re
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops

NS = "{http://www.apple.com/CoreAnimation/1.0}"


def floats(s):
    return [float(v) for v in s.split()]


def load(caml_path):
    root = ET.parse(caml_path).getroot()
    top = root.find(NS + "CALayer")
    props, par = {}, {}
    for grp, store in (("wallpaperPropertyGroups", props), ("wallpaperParallaxGroups", par)):
        g = top.find(f"{NS}style/{NS}{grp}")
        for dct in (g if g is not None else []):
            v = {c.tag[len(NS):]: c.get("value") for c in dct}
            if grp == "wallpaperPropertyGroups":
                store[(v["layerName"], v["keyPath"])] = (float(v["v_lock"]), float(v["v_home"]), float(v["v_sleep"]))
            else:
                store.setdefault(v["layerName"], []).append((v["axis"], v["keyPath"], float(v["mapMinTo"]), float(v["mapMaxTo"])))
    return top, props, par


def render(top, props, par, assets, state_from, state_to, u, tilt=(0.0, 0.0), out_scale=2):
    W, H = floats(top.get("bounds"))[2:]
    idx = {"lock": 0, "home": 1, "sleep": 2}
    cache = {}

    def val(name, kp, default):
        if (name, kp) in props:
            v = props[(name, kp)]
            return v[idx[state_from]] + (v[idx[state_to]] - v[idx[state_from]]) * u
        return default

    def img(src):
        if src not in cache:
            cache[src] = Image.open(f"{assets}/{src.split('/')[-1]}").convert("RGBA")
        return cache[src]

    def draw(el, canvas, M):
        """M = (s, tx, ty): parent-local point p -> screen (s*p + t), y up."""
        name = el.get("name")
        b = floats(el.get("bounds"))
        bw, bh = b[2], b[3]
        px, py = floats(el.get("position"))
        ax, ay = floats(el.get("anchorPoint")) if el.get("anchorPoint") else (0.5, 0.5)
        sc = 1.0
        m = re.match(r"scale\(([-\d.e]+)", el.get("transform") or "")
        if m:
            sc = float(m.group(1))
        px, py = val(name, "position.x", px), val(name, "position.y", py)
        sc = val(name, "transform.scale.xy", sc)
        op = min(1.0, max(0.0, val(name, "opacity", float(el.get("opacity", 1)))))
        tx = ty = 0.0
        for axis, kp, lo, hi in par.get(name, []):
            t = tilt[0] if axis == "x" else tilt[1]
            v = lo + (hi - lo) * (t + 1) / 2
            if kp == "opacity":
                op = min(1.0, max(0.0, v))
            elif kp.endswith(".x"):
                tx += v
            else:
                ty += v
        s0, ox, oy = M
        # local p -> parent: (px + tx) + sc*(p - anchor*bounds)
        s1 = s0 * sc
        lx, ly = px + tx - sc * ax * bw, py + ty - sc * ay * bh
        M1 = (s1, ox + s0 * lx, oy + s0 * ly)
        if op <= 0:
            return
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        x0, y0 = M1[1], M1[2]
        x1, y1 = x0 + s1 * bw, y0 + s1 * bh
        Hc = canvas.size[1]
        box = (round(x0), round(Hc - y1), round(x1), round(Hc - y0))
        if el.get("backgroundColor") and box[2] > box[0] and box[3] > box[1]:
            c = tuple(round(255 * v) for v in floats(el.get("backgroundColor"))[:3])
            layer.paste(c + (255,), box)
        ct = el.find(f"{NS}contents/{NS}CGImage")
        if ct is not None and box[2] > box[0] and box[3] > box[1]:
            im = img(ct.get("src")).resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS if out_scale >= 1.5 else Image.BILINEAR)
            layer.alpha_composite(im, (box[0], box[1])) if box[0] >= 0 and box[1] >= 0 else layer.paste(im, box[:2], im)
        subs = el.find(NS + "sublayers")
        for ch in (subs if subs is not None else []):
            draw(ch, layer, M1)
        if el.get("masksToBounds") == "1":
            mask = Image.new("L", canvas.size, 0)
            mask.paste(255, box)
            layer.putalpha(Image.composite(layer.getchannel("A"), mask, mask))
        mk = el.find(NS + "mask")
        if mk is not None and len(mk):                       # <mask><CALayer/></mask>: the mask layer's alpha, in this layer's coordinates
            m_img = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            draw(mk[0], m_img, M1)
            layer.putalpha(ImageChops.multiply(layer.getchannel("A"), m_img.getchannel("A")))
        if op < 1:
            layer.putalpha(layer.getchannel("A").point(lambda a: round(a * op)))
        canvas.alpha_composite(layer)

    canvas = Image.new("RGBA", (round(W * out_scale), round(H * out_scale)), (0, 0, 0, 255))
    draw(top, canvas, (out_scale, 0.0, 0.0))
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caml")
    ap.add_argument("assets")
    ap.add_argument("--from", dest="sf", default="lock")
    ap.add_argument("--to", dest="st", default="home")
    ap.add_argument("--u", type=float, nargs="+", default=[0, 0.5, 1])
    ap.add_argument("--tilt", type=float, nargs="+", default=[0])
    ap.add_argument("-o", default="sim.png")
    a = ap.parse_args()
    top, props, par = load(a.caml)
    shots = [render(top, props, par, a.assets, a.sf, a.st, u, (t, 0)) for u in a.u for t in a.tilt]
    w, h = shots[0].size
    sheet = Image.new("RGBA", (len(shots) * (w + 10), h), (50, 50, 50, 255))
    for i, s in enumerate(shots):
        sheet.paste(s, (i * (w + 10), 0))
    sheet.save(a.o)
    print(a.o, len(shots))


if __name__ == "__main__":
    main()
