"""Check picture: the fixed text layer over a picture, with the real screen's furniture drawn on top
(rounded corners, Dynamic Island, lock-screen date/clock, flashlight/camera buttons, home indicator).
python check_preview.py [art id]   ->  out/check_iphone.jpg, out/check_ipad.jpg  (first model of each device)
Also prints where the text sits, to compare with the clock and buttons. Sizes in points, approximate.
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import make_new as m


def shot(target, art):
    W, H = (int(v) for v in next(iter(m.MODELS[target])).split('x')); phone = target == 'iphone'; pt = 3 if phone else 2
    im = Image.open(f'input/art_{art}.webp').convert('RGB')
    x, y, w, h = m.fit(None, W, H, im.width, im.height)
    c = im.resize((W, H), Image.LANCZOS, box=(x, y, x + w, y + h)).convert('RGBA')
    ov = Image.open(f'out/tool/ova_{target}_{W}x{H}.png'); a = np.asarray(ov) > 60      # plain text alpha, no shadow
    c.alpha_composite(Image.open(f'out/tool/ov_{target}_{W}x{H}.png'))

    def bb(x0, x1, y0, y1):
        ys, xs = np.nonzero(a[y0:y1, x0:x1]); return (int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max()), int(y0 + ys.max()))
    title = bb(W // 8, 7 * W // 8, H // 3, 2 * H // 3)
    left, right = bb(0, title[0] - 5, 0, H), bb(title[2] + 5, W, 0, H)
    print(target, f'{W}x{H}', 'left', left, 'right', right, 'title', title)
    d = ImageDraw.Draw(c, 'RGBA')
    if phone:
        d.rounded_rectangle((W / 2 - 63 * pt, 11 * pt, W / 2 + 63 * pt, 48 * pt), 18.5 * pt, fill=(0, 0, 0, 255))
        f1, f2 = ImageFont.truetype('malgunbd.ttf', 22 * pt), ImageFont.truetype('malgunbd.ttf', 96 * pt)
        d.text((W / 2, 100 * pt), '12월 10일 목요일', font=f1, fill=(255, 255, 255, 240), anchor='mm')
        d.text((W / 2, 170 * pt), '9:41', font=f2, fill=(255, 255, 255, 240), anchor='mm')
        for cx in (71 * pt, W - 71 * pt):
            d.ellipse((cx - 25 * pt, H - 96 * pt, cx + 25 * pt, H - 46 * pt), fill=(28, 28, 30, 130))
        print('  clock', tuple(round(v) for v in d.textbbox((W / 2, 170 * pt), '9:41', font=f2, anchor='mm')),
              'flashlight', (46 * pt, H - 96 * pt, 96 * pt, H - 46 * pt))
    k = 70 * pt * (1 if phone else 2)
    d.rounded_rectangle((W / 2 - k, H - 13 * pt, W / 2 + k, H - 8 * pt), 2.5 * pt, fill=(255, 255, 255, 230))
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, W, H), (55 if phone else 18) * pt, fill=255)
    bg = Image.new('RGBA', (W, H), (11, 17, 32, 255)); bg.paste(c, (0, 0), mask)
    out = bg.convert('RGB'); out.thumbnail((1400, 1300)); out.save(f'out/check_{target}.jpg', quality=90)


if __name__ == '__main__':
    for t in m.MODELS:
        shot(t, sys.argv[1] if len(sys.argv) > 1 else 'p26')
