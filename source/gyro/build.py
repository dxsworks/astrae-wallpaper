"""Gyro test wallpapers (.tendies) for iOS 26 + Nugget.

Format: CAPlayground-style ParameterizedCA (single wallpaper.ca, gyro in root <style> wallpaperParallaxGroups).
Metadata in template/ comes from CAPlayground's "Gyro Parallax 3D" community wallpaper (descriptor format,
Nugget randomizes UUIDs on apply).

    python build.py            -> out/*.tendies, out/assets/*.png
"""
import hashlib
import math
import os
import plistlib
import uuid
import zipfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "template")
OUT = os.path.join(HERE, "out")
WP_DIR = "7400.WWDC_2022-390w-844h@3x~iphone.wallpaper"   # must match template Wallpaper.plist / userInfo

# Canvas: CAPlayground phone canvas in points, geometryFlipped=0 -> y axis points UP (y=0 is the bottom edge).
W, H = 390, 844
PX = 3                                   # @3x assets
CARD_W, CARD_H = 280, 380
CARD_X, CARD_Y = W / 2, 350              # card center; 494 pt from top -> top edge ~304 pt, below the clock

# ---------------------------------------------------------------- tunables (see README "값 정리")
LENS_W = 4                               # lenticular strip width (pt). smaller = finer lines, more layers
LENS_SWITCH = 1 / 3                      # side image starts appearing at |tilt| = this (0..1)
LENS_SPAN = 0.25                         # ...and fully replaces the middle image LENS_SPAN later
SHEEN_RANGE = 220                        # holographic sheen band travel (pt)
FADE_EDGE, FADE_SPAN = 0.2, 0.25         # opacity version: side image starts at |tilt|=0.2, full at 0.45
HOME_SCALE, HOME_DROP = 0.78, 90          # swipe up to unlock: card shrinks to this and drops this many pt
HOME_DIM, SLEEP_DIM = 0.4, 0.6           # backdrop darkening on home screen / always-on (sleep)
SLIDE_RANGE = 340                        # Plan B: front image travels +-340 pt at full tilt
FEATHER = 60                             # Plan B: soft edge width (pt) on the sliding image

COMMON = 'allowsEdgeAntialiasing="1" allowsGroupOpacity="1" contentsFormat="RGBA8" cornerCurve="circular"'


# ================================================================= images
def font(size):
    for f in ("C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m


def gradient(w, h, top, bottom):
    g = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / (h - 1)
        g.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return g.resize((w, h))


def card_test(letter, color):
    """Solid test face with a big letter (step 2: red A / blue B)."""
    w, h = CARD_W * PX, CARD_H * PX
    img = Image.new("RGBA", (w, h), color + (255,))
    d = ImageDraw.Draw(img)
    f = font(int(h * 0.55))
    d.text((w / 2, h / 2), letter, font=f, fill="white", anchor="mm")
    img.putalpha(rounded_mask(w, h, 36 * PX))
    return img


def card_character(expr, top, bottom, width=CARD_W, rounded=True):
    """Original placeholder mascot (round cat-ish blob) with three expressions. Drawn 2x then downsampled."""
    s = 2
    w, h = width * PX * s, CARD_H * PX * s
    u = CARD_W * PX * s                         # size the mascot by card width, not canvas width
    img = gradient(w, h, top, bottom).convert("RGBA")
    d = ImageDraw.Draw(img)
    # soft background dots
    dots = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for fx, fy, fr in [(.15, .12, .06), (.85, .2, .04), (.1, .8, .05), (.88, .75, .07), (.5, .07, .03)]:
        ImageDraw.Draw(dots).ellipse((fx * w - fr * u, fy * h - fr * u, fx * w + fr * u, fy * h + fr * u),
                                     fill=(255, 255, 255, 70))
    img.alpha_composite(dots)
    cx, cy = w / 2, h * 0.58
    bw, bh = u * 0.62, u * 0.56
    body, line = (255, 250, 240), (60, 45, 60)
    lw = int(u * 0.012)
    # shadow
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((cx - bw * .45, cy + bh * .42, cx + bw * .45, cy + bh * .58), fill=(0, 0, 0, 60))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(u * .02)))
    # ears
    for sx in (-1, 1):
        ex = cx + sx * bw * 0.30
        d.polygon([(ex - bw * .16, cy - bh * .30), (ex + sx * bw * .06, cy - bh * .72), (ex + bw * .16, cy - bh * .30)],
                  fill=body, outline=line, width=lw)
        d.polygon([(ex - bw * .08, cy - bh * .36), (ex + sx * bw * .04, cy - bh * .60), (ex + bw * .08, cy - bh * .36)],
                  fill=(255, 190, 200))
    d.ellipse((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), fill=body, outline=line, width=lw)
    # cheeks
    for sx in (-1, 1):
        x = cx + sx * bw * 0.30
        d.ellipse((x - bw * .07, cy + bh * .05, x + bw * .07, cy + bh * .15), fill=(255, 170, 185))
    ey, ex, er = cy - bh * 0.06, bw * 0.17, bw * 0.045

    def dot(x, r=er):
        d.ellipse((x - r, ey - r, x + r, ey + r), fill=line)
        d.ellipse((x - r * .2, ey - r * .7, x + r * .35, ey - r * .15), fill="white")

    if expr == "smile":
        dot(cx - ex); dot(cx + ex)
        d.arc((cx - bw * .09, cy + bh * .02, cx + bw * .09, cy + bh * .16), 20, 160, fill=line, width=lw)
    elif expr == "wink":
        dot(cx - ex)
        d.arc((cx + ex - er * 1.4, ey - er * 1.2, cx + ex + er * 1.4, ey + er * 1.2), 200, 340, fill=line, width=lw)
        d.chord((cx - bw * .08, cy + bh * .02, cx + bw * .08, cy + bh * .2), 0, 180, fill=(200, 70, 90), outline=line, width=lw)
        # sparkle
        sx, sy, r = cx + bw * 0.55, cy - bh * 0.55, u * 0.05
        d.polygon([(sx, sy - r), (sx + r * .25, sy - r * .25), (sx + r, sy), (sx + r * .25, sy + r * .25),
                   (sx, sy + r), (sx - r * .25, sy + r * .25), (sx - r, sy), (sx - r * .25, sy - r * .25)], fill=(255, 240, 120))
    elif expr == "surprise":
        dot(cx - ex, er * 1.5); dot(cx + ex, er * 1.5)
        d.ellipse((cx - bw * .05, cy + bh * .06, cx + bw * .05, cy + bh * .2), fill=(120, 40, 60), outline=line, width=lw)
        for i in range(3):  # "!" marks
            x = cx - bw * 0.55 + i * u * 0.035
            d.line((x, cy - bh * .75 + i * 10, x + u * .01, cy - bh * .55), fill=line, width=lw)
    img = img.resize((w // s, h // s), Image.LANCZOS)
    if rounded:
        img.putalpha(rounded_mask(*img.size, 36 * PX))
    return img


def feather_sides(img, feather_px):
    """Fade alpha to 0 over feather_px on the left and right edges (Plan B soft reveal edge)."""
    a = img.getchannel("A")
    w, h = img.size
    ramp = Image.new("L", (w, 1))
    for x in range(w):
        ramp.putpixel((x, 0), round(255 * min(1, x / feather_px, (w - 1 - x) / feather_px)))
    a = Image.composite(a, Image.new("L", (w, h), 0), ramp.resize((w, h)))
    out = img.copy()
    out.putalpha(a)
    return out


def backdrop(top, bottom):
    return gradient(W * 2, H * 2, top, bottom)   # smooth gradient, @2x is plenty


# ================================================================= CAML
class Doc:
    def __init__(self):
        self.n, self.parallax, self.props, self.assets = 0, [], [], {}

    def asset(self, name, img):
        self.assets[name] = img
        return name

    def layer(self, name, w, h, x, y, *, kind="CALayer", img=None, z=0, transform=None, color=None,
              opacity=1, radius=0, clip=False, children=(), lid=None):
        self.n += 1
        a = [f'id="{lid or f"L{self.n}"}"', f'name="{name}"', f'bounds="0 0 {w:g} {h:g}"', f'position="{x:g} {y:g}"',
             f'zPosition="{z:g}"', f'opacity="{opacity:g}"']
        if transform:
            a.append(f'transform="{transform}"')
        if color:
            a.append(f'backgroundColor="{color}"')
        if radius:
            a.append(f'cornerRadius="{radius:g}"')
        if clip:
            a.append('masksToBounds="1"')
        a.append(COMMON)
        inner = []
        if img:
            inner.append(f'<contents><CGImage src="assets/{img}"/></contents>')
        if children:
            inner.append("<sublayers>\n" + "\n".join(children) + "\n</sublayers>")
        head = f'<{kind} {" ".join(a)}'
        return f"{head}>" + "".join(inner) + f"</{kind}>" if inner else head + "/>"

    def gyro(self, layer_name, axis, key_path, lo, hi, view="Floating"):
        self.parallax.append((layer_name, axis, key_path, lo, hi, view))

    def state(self, layer_name, key_path, lock, home, sleep, view="Floating"):
        """Lock / Home / Sleep values; iOS interpolates them linearly with the unlock swipe (wallpaperPropertyGroups).
        Keep these on a different layer from any gyro binding (nest them)."""
        self.props.append((layer_name, key_path, lock, home, sleep, view))

    def caml(self, bg_children, fl_children, W=W, H=H):   # W, H: root canvas (default phone 390x844)
        def num(tag, v):
            t, s = ("integer", str(int(v))) if float(v).is_integer() else ("real", f"{v:.5f}")
            return f'<{tag} type="{t}" value="{s}"/>'
        dicts = "".join(
            "<NSDictionary>"
            f'<axis type="string" value="{ax}"/><image type="string" value="null"/>'
            f'<keyPath type="string" value="{kp}"/><layerName type="string" value="{ln}"/>'
            f'{num("mapMaxTo", hi)}{num("mapMinTo", lo)}'
            f'<title type="string" value="Gyro"/><view type="string" value="{view}"/>'
            "</NSDictionary>\n" for ln, ax, kp, lo, hi, view in self.parallax)
        props = "".join(
            "<NSDictionary>"
            f'<image type="null"/><keyPath type="string" value="{kp}"/><layerName type="string" value="{ln}"/>'
            f'<v_home type="real" value="{h:g}"/><v_lock type="real" value="{lk:g}"/><v_sleep type="real" value="{sl:g}"/>'
            f'<view type="string" value="{view}"/>'
            "</NSDictionary>\n" for ln, kp, lk, h, sl, view in self.props)
        bg = self.layer("BACKGROUND", W, H, W / 2, H / 2, children=bg_children, lid="background")
        fl = self.layer("FLOATING", W, H, W / 2, H / 2, children=fl_children, lid="floating")
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<caml xmlns="http://www.apple.com/CoreAnimation/1.0">\n'
                f'<CALayer id="root" name="Root Layer" bounds="0 0 {W:g} {H:g}" position="{W / 2:g} {H / 2:g}" '
                f'zPosition="0" geometryFlipped="0" opacity="1" backgroundColor="0 0 0" {COMMON}>\n'
                "<style>\n"
                '<wallpaperBackgroundAssetNames type="NSArray"/>\n'
                '<wallpaperFloatingAssetNames type="NSArray"/>\n'
                f'<wallpaperParallaxGroups type="NSArray">\n{dicts}</wallpaperParallaxGroups>\n'
                f'<wallpaperPropertyGroups type="NSArray">\n{props}</wallpaperPropertyGroups>\n'
                "</style>\n"
                f"<sublayers>\n{bg}\n{fl}\n</sublayers>\n<modules/>\n</CALayer>\n</caml>\n")


INDEX_XML = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
             '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0">\n<dict>\n'
             '  <key>rootDocument</key>\n  <string>main.caml</string>\n</dict>\n</plist>\n')
MANIFEST = ('<?xml version="1.0" encoding="UTF-8"?>\n\n<caml xmlns="http://www.apple.com/CoreAnimation/1.0">\n'
            '  <MicaAssetManifest>\n    <modules type="NSArray"/>\n  </MicaAssetManifest>\n</caml>')


REF_UUID = "99990000-0000-0000-0000-000000000000"   # descriptor folder name in template/
CONTENTS = f"descriptors/{REF_UUID}/versions/0/contents"
RENDER_CLASS = {"$classname": "PRPosterRenderingConfiguration", "$classes": ["PRPosterRenderingConfiguration", "NSObject"]}
EFFECTS_ON = {"depthEffectDisabled": False, "motionEffectsDisabled": False}


def binplist(v):
    return plistlib.dumps(v, fmt=plistlib.FMT_BINARY, sort_keys=False)


def ios27_fix(files, ca_files, digest):
    """iOS 27 variant, ported from tendies-wallpaper-skill (MIT) tendies_kit.package(), device-verified there:
    WallpaperKit only enables depth/motion for a ParameterizedCA whose bundle path contains "Clownfish", and
    the rendering configuration must switch motion effects on. Identity follows the content hash."""
    ident = 100000 + int.from_bytes(digest[:4], "big") % 900000
    desc_uuid = str(uuid.UUID(bytes=digest[4:20], version=4)).upper()
    gallery_uuid = str(uuid.UUID(bytes=digest[16:32], version=4)).upper()
    ca_name = f"{ident}.Clownfish_Gyro.ca"
    out = {}
    for k, v in files.items():
        out[k.replace(f"descriptors/{REF_UUID}", f"descriptors/{desc_uuid}")] = v
    desc = f"descriptors/{desc_uuid}"
    contents = f"{desc}/versions/0/contents"
    wp_path = f"{contents}/{WP_DIR}/Wallpaper.plist"
    wp = plistlib.loads(out[wp_path])
    wp["assets"]["lockAndHome"]["default"]["assetFileName"] = ca_name
    wp["identifier"] = ident
    wp["wantsDeviceMotion"] = True
    out[wp_path] = binplist(wp)
    ui_path = f"{contents}/com.apple.posterkit.provider.contents.userInfo"
    ui = plistlib.loads(out[ui_path])
    ui["wallpaperRepresentingIdentifier"] = str(ident)
    out[ui_path] = binplist(ui)
    out[f"{desc}/com.apple.posterkit.provider.descriptor.identifier"] = str(ident).encode()
    meta_path = f"{desc}/com.apple.posterkit.provider.identifierURL.suggestionMetadata.plist"
    meta = plistlib.loads(out[meta_path])
    objs = meta["$objects"]
    gallery = objs[objs[meta["$top"]["root"].data]["suggestedGalleryItem"].data]
    objs[gallery["identifier"].data] = gallery_uuid
    objs[gallery["descriptorIdentifier"].data] = f"{ident}.DYNAMIC"
    out[meta_path] = binplist(meta)
    opt_path = f"{contents}/.com.apple.posterkit.provider.contents.configurableOptions.plist"
    opts = plistlib.loads(out[opt_path])
    objs = opts["$objects"]
    root = objs[opts["$top"]["root"].data]
    if "preferredRenderingConfiguration" in root:
        objs[root["preferredRenderingConfiguration"].data].update(EFFECTS_ON)
    else:
        objs.append(dict(RENDER_CLASS))
        root["preferredRenderingConfiguration"] = plistlib.UID(len(objs))
        objs.append({"$class": plistlib.UID(len(objs) - 1), **EFFECTS_ON})
    if "role" not in root:
        root["role"] = plistlib.UID(len(objs))
        objs.append("PRPosterRoleLockScreen")
    out[opt_path] = binplist(opts)
    out[f"{desc}/versions/0/com.apple.posterkit.provider.instance.renderingConfiguration.plist"] = binplist({
        "$version": 100000, "$archiver": "NSKeyedArchiver", "$top": {"root": plistlib.UID(1)},
        "$objects": ["$null", {"$class": plistlib.UID(2), **EFFECTS_ON}, dict(RENDER_CLASS)]})
    for k, v in ca_files.items():
        out[f"{contents}/{WP_DIR}/{ca_name}/{k}"] = v
    return out


def write_zip(path, files):
    dirs = {"/".join(n.split("/")[:i]) + "/" for n in files for i in range(1, n.count("/") + 1)}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for d in sorted(dirs):                     # explicit dir entries (Nugget counts descriptors/X/)
            z.writestr(zipfile.ZipInfo(d), b"")
        for n in sorted(files):
            z.writestr(n, files[n])


OPTIMIZE = True   # PNG optimize pass (slow on big pictures; batch builds turn it off)


def package(name, doc, caml, product_types=(), variants=("ios26", "ios27")):
    """Writes out/ios26/<name>.tendies (CAPlayground format, for Nugget) and out/ios27/<name>.tendies
    (same scene + Clownfish fix, for iOS 27 importers such as Erosion)."""
    adir = os.path.join(OUT, "assets")
    os.makedirs(adir, exist_ok=True)
    pngs = {}
    for an, img in doc.assets.items():
        img.save(os.path.join(adir, an), optimize=OPTIMIZE)
        with open(os.path.join(adir, an), "rb") as fh:
            pngs[an] = fh.read()
    tpl = {}
    for root, _, fs in os.walk(TEMPLATE):
        for f in fs:
            rel = os.path.relpath(os.path.join(root, f), TEMPLATE).replace("\\", "/")
            with open(os.path.join(root, f), "rb") as fh:
                tpl[rel] = fh.read()
    ca_files = {"index.xml": INDEX_XML.encode(), "assetManifest.caml": MANIFEST.encode(),
                "main.caml": caml.encode("utf-8"), **{f"assets/{k}": v for k, v in pngs.items()}}
    h = hashlib.sha256(caml.encode("utf-8"))
    for k in sorted(pngs):
        h.update(k.encode()); h.update(pngs[k])
    for variant in variants:
        os.makedirs(os.path.join(OUT, variant), exist_ok=True)
        t = dict(tpl)
        if product_types:   # e.g. iPads: keep the template's types and add these (whether PosterBoard filters is unknown)
            wp_key = f"{CONTENTS}/{WP_DIR}/Wallpaper.plist"
            wp = plistlib.loads(t[wp_key])
            wp["productTypes"] = list(dict.fromkeys(wp.get("productTypes", []) + list(product_types)))
            t[wp_key] = binplist(wp)
        if variant == "ios26":
            files = dict(t, **{f"{CONTENTS}/{WP_DIR}/wallpaper.ca/{k}": v for k, v in ca_files.items()})
        else:
            files = ios27_fix(t, ca_files, h.digest())
        write_zip(os.path.join(OUT, variant, f"{name}.tendies"), files)
    with open(os.path.join(OUT, f"{name}.main.caml"), "w", encoding="utf-8") as fh:
        fh.write(caml)                            # readable copy for inspection
    print(f"  {name}  layers={doc.n}  gyro={len(doc.parallax)}  states={len(doc.props)}  assets={len(doc.assets)}")


# ================================================================= scenes
CHAR = {  # expression -> gradient
    "smile": ((255, 214, 170), (255, 150, 140)),
    "wink": ((170, 220, 255), (140, 150, 255)),
    "surprise": ((200, 245, 190), (110, 200, 170)),
}


def bg_layer(doc, top, bottom):
    return doc.layer("Backdrop", W, H, W / 2, H / 2, img=doc.asset("backdrop.png", backdrop(top, bottom)))


def scene_gyro_check():
    """01: known-good binding (transform.translation on a CATransformLayer) -> verifies the pipeline itself."""
    d = Doc()
    a = d.asset("char_smile.png", card_character("smile", *CHAR["smile"]))
    card = d.layer("Check Card", CARD_W, CARD_H, CARD_X, CARD_Y, kind="CATransformLayer",
                   children=[d.layer("Check Face", CARD_W, CARD_H, CARD_W / 2, CARD_H / 2, img=a)])
    d.gyro("Check Card", "x", "transform.translation.x", -40, 40)
    d.gyro("Check Card", "y", "transform.translation.y", -40, 40)
    return d, d.caml([bg_layer(d, (40, 40, 70), (15, 15, 30))], [card])


LENS_ARTS = [("wink", "left"), ("smile", "center"), ("surprise", "right")]   # tilt left / rest / tilt right


def lens_arts():
    return [card_character(e, *CHAR[e], rounded=False) for e, _ in LENS_ARTS]


def sheen(d):
    """Diagonal light band sliding with tilt (the shine you see on lenticular / holo cards)."""
    bw = CARD_W * 2
    band = Image.new("RGBA", (bw * PX // 2, CARD_H * PX // 2), (0, 0, 0, 0))
    g = Image.new("L", (bw * PX // 2, 1))
    for x in range(g.width):
        t = abs(x / (g.width - 1) - 0.5) * 2          # 0 at center, 1 at edges
        g.putpixel((x, 0), round(110 * max(0.0, 1 - t / 0.18) ** 2))
    band.putalpha(g.resize(band.size))
    band = band.rotate(-18, resample=Image.BICUBIC, expand=False)
    img = d.asset("sheen.png", band)
    holder = d.layer("Sheen Holder", bw, CARD_H, CARD_W / 2, CARD_H / 2, kind="CATransformLayer",
                     children=[d.layer("Sheen", bw, CARD_H, bw / 2, CARD_H / 2, img=img)])
    d.gyro("Sheen Holder", "x", "transform.translation.x", -SHEEN_RANGE, SHEEN_RANGE)
    return holder


def with_unlock(d, card, bg_top, bg_bottom):
    """Wrap a card (built at its own center) in a Stage that changes with the unlock swipe, plus a backdrop dimmer.
    Stage carries only states; gyro stays on the layers inside."""
    stage = d.layer("Unlock Stage", CARD_W, CARD_H, CARD_X, CARD_Y, children=[card])
    d.state("Unlock Stage", "position.y", CARD_Y, CARD_Y - HOME_DROP, CARD_Y)
    d.state("Unlock Stage", "transform.scale.xy", 1, HOME_SCALE, 1)
    dim = d.layer("Unlock Dim", W, H, W / 2, H / 2, color="0 0 0", opacity=0)
    d.state("Unlock Dim", "opacity", 0, HOME_DIM, SLEEP_DIM, view="Background")
    return d.caml([bg_layer(d, bg_top, bg_bottom), dim], [stage])


def scene_lenticular_strips():
    """Lenticular with translation only (bindings already proven on device).
    Base = full center image. Left/right images are cut into LENS_W-wide vertical slices that never move on
    screen; each slice sits in a narrow clipping window that slides with tilt (outer holder +d, inner holder -d
    so the picture stays put while the window moves). When the windows slide over their slices the whole card
    flips to that picture; mid-switch every strip is partly old / partly new -> lenticular striped ghosting."""
    d = Doc()
    w = LENS_W
    t1, t2 = LENS_SWITCH, LENS_SWITCH + LENS_SPAN     # side image starts at |tilt|=t1, fully shown at t2
    m = w / (t2 - t1)                                 # window speed (pt per unit tilt)
    ww = m * (1 - t1)                                 # window width: keeps full cover from t2 to the end
    arts = lens_arts()
    n = math.ceil(CARD_W / w)
    kids = [d.layer("Lens Center", CARD_W, CARD_H, CARD_W / 2, CARD_H / 2, img=d.asset("lens_center.png", arts[1]))]
    for side, art, sgn in (("L", arts[0], 1), ("R", arts[2], -1)):
        # window left edge offset from its slice: d(t) = w + sgn*m*(t + sgn*t1) -> 0 (full) .. >= w (none)
        dt = lambda t: w + sgn * m * (t + sgn * t1)
        d0 = dt(0)
        for i in range(n):
            x0 = i * w
            sw = min(w, CARD_W - x0)
            img = d.asset(f"lens_{side}{i:03d}.png", art.crop((x0 * PX, 0, (x0 + sw) * PX, CARD_H * PX)))
            nm = f"Lens {side} {i}"
            inner = d.layer(f"{nm} In", sw, CARD_H, -d0 + sw / 2, CARD_H / 2, kind="CATransformLayer",
                            children=[d.layer(f"{nm} Slice", sw, CARD_H, sw / 2, CARD_H / 2, img=img)])
            win = d.layer(f"{nm} Win", ww, CARD_H, ww / 2, CARD_H / 2, clip=True, children=[inner])
            outer = d.layer(f"{nm} Out", ww, CARD_H, x0 + d0 + ww / 2, CARD_H / 2, kind="CATransformLayer",
                            children=[win])
            lo, hi = round(dt(-1) - d0, 3), round(dt(1) - d0, 3)
            d.gyro(f"{nm} Out", "x", "transform.translation.x", lo, hi)
            d.gyro(f"{nm} In", "x", "transform.translation.x", -lo, -hi)
            kids.append(outer)
    card = d.layer("Lens Card", CARD_W, CARD_H, CARD_W / 2, CARD_H / 2, radius=36, clip=True, color="0 0 0",
                   children=kids + [sheen(d)])
    return d, with_unlock(d, card, (30, 28, 48), (10, 10, 20))


def scene_lenticular_fade():
    """Same three images stacked; side images' opacity bound to tilt with steep, clamped ramps.
    Needs gyro->opacity to work on device (04 tells). Values beyond 0..1 rely on clamping."""
    d = Doc()
    arts = lens_arts()
    k = 1 / FADE_SPAN
    lo_hi = {  # opacity(t) = k * (|t| - FADE_EDGE) on its side; give PosterBoard the values at t=-1 and t=+1
        "left": (k * (1 - FADE_EDGE), -k * (1 + FADE_EDGE)),
        "right": (-k * (1 + FADE_EDGE), k * (1 - FADE_EDGE)),
    }
    kids = [d.layer("Fade Center", CARD_W, CARD_H, CARD_W / 2, CARD_H / 2, img=d.asset("lens_center.png", arts[1]))]
    for (expr, side), art in zip(LENS_ARTS, arts):
        if side == "center":
            continue
        name = f"Fade {side.title()} Holder"
        kids.append(d.layer(name, CARD_W, CARD_H, CARD_W / 2, CARD_H / 2, kind="CATransformLayer", opacity=0,
                            children=[d.layer(f"Fade {side.title()}", CARD_W, CARD_H, CARD_W / 2, CARD_H / 2,
                                              img=d.asset(f"lens_{side}.png", art))]))
        d.gyro(name, "x", "opacity", *lo_hi[side])
    card = d.layer("Fade Card", CARD_W, CARD_H, CARD_W / 2, CARD_H / 2, radius=36, clip=True, color="0 0 0",
                   children=kids + [sheen(d)])
    return d, with_unlock(d, card, (30, 28, 48), (10, 10, 20))


def scene_opacity_probe():
    """04: does gyro accept keyPath=opacity? red card below, blue card above with opacity bound to tilt x (0..1)."""
    d = Doc()
    r = d.asset("test_red_A.png", card_test("A", (220, 50, 60)))
    b = d.asset("test_blue_B.png", card_test("B", (40, 90, 220)))
    red = d.layer("Probe Red", CARD_W, CARD_H, CARD_X, CARD_Y, img=r)
    blue = d.layer("Probe Blue Holder", CARD_W, CARD_H, CARD_X, CARD_Y, kind="CATransformLayer",
                   children=[d.layer("Probe Blue", CARD_W, CARD_H, CARD_W / 2, CARD_H / 2, img=b)])
    d.gyro("Probe Blue Holder", "x", "opacity", 0, 1)
    return d, d.caml([bg_layer(d, (30, 30, 50), (10, 10, 20))], [red, blue])


def scene_slide():
    """07 (Plan B): back image fixed in a clipped frame; front image (soft left/right edges) slides out with tilt x."""
    d = Doc()
    fw = CARD_W + 2 * FEATHER                    # wider than the frame so the feather sits outside at rest
    front = card_character("smile", *CHAR["smile"], width=fw, rounded=False)
    f = d.asset("slide_front.png", feather_sides(front, FEATHER * PX))
    bw, bh = CARD_W + 40, CARD_H
    b = d.asset("slide_back.png", card_character("wink", *CHAR["wink"], width=bw, rounded=False))
    back = d.layer("Slide Back Holder", bw, bh, CARD_W / 2, CARD_H / 2, kind="CATransformLayer",
                   children=[d.layer("Slide Back", bw, bh, bw / 2, bh / 2, img=b)])
    slider = d.layer("Slide Front Holder", fw, CARD_H, CARD_W / 2, CARD_H / 2, kind="CATransformLayer",
                     children=[d.layer("Slide Front", fw, CARD_H, fw / 2, CARD_H / 2, img=f)])
    frame = d.layer("Slide Frame", CARD_W, CARD_H, CARD_X, CARD_Y, radius=36, clip=True, color="0 0 0",
                    children=[back, slider])
    d.gyro("Slide Front Holder", "x", "transform.translation.x", -SLIDE_RANGE, SLIDE_RANGE)
    d.gyro("Slide Back Holder", "x", "transform.translation.x", 20, -20)   # slight counter-motion for depth
    return d, d.caml([bg_layer(d, (30, 30, 50), (10, 10, 20))], [frame])


def main():
    builds = [
        ("01_gyro_check", scene_gyro_check),
        ("02_lenticular_strips", scene_lenticular_strips),
        ("03_lenticular_fade", scene_lenticular_fade),
        ("04_probe_opacity", scene_opacity_probe),
        ("05_planB_slide_character", scene_slide),
    ]
    import shutil
    shutil.rmtree(OUT, ignore_errors=True)        # out/ is fully generated
    print("building ->", OUT)
    for name, fn in builds:
        doc, caml = fn()
        package(name, doc, caml)
    write_preview()


def write_preview():
    """out/preview.html: preview.html with the PNGs inlined (works from a file:// snapshot too)."""
    import base64, json
    adir = os.path.join(OUT, "assets")
    data = {f: "data:image/png;base64," + base64.b64encode(open(os.path.join(adir, f), "rb").read()).decode()
            for f in sorted(os.listdir(adir)) if not f[5:6] in ("L", "R") or not f.startswith("lens_")}   # strip films: preview redraws them
    src = open(os.path.join(HERE, "preview.html"), encoding="utf-8").read()
    out = src.replace("const ASSETS = {}; /*ASSETS*/", "const ASSETS = " + json.dumps(data) + ";")
    with open(os.path.join(OUT, "preview.html"), "w", encoding="utf-8") as fh:
        fh.write(out)
    print("  preview.html")


if __name__ == "__main__":
    main()
