"""Sharper list tiles:  python tools/sharp_thumbs.py

The tiles were 240 px wide (characters 111) and an iPhone draws a tile at about 250-340 device pixels, so they looked
blurred. This makes them twice as big from what the site already has at full size:
  - pictures: the whole full-size picture (assets/art/<id>.webp), as the old tile showed it. A phone picture (<id>v)
    shows its original (<id>.webp). The two tall-only pictures had a tile cut from the tall picture: the same cut.
    The full-size pictures already carry hd_art.py's saturation, so the tile matches them.
  - characters: the finished cut-in frame the tool rendered (out/tool/unlock/iphone_<id>_18.jpg, as import_unlock.py
    took it), now 480 tall instead of 240.
Moving pictures' tiles (assets/vt/<id>/thumb.jpg) are 480 already."""
import argparse, json, os
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(HERE, 'site', 'assets')
SIDE = 480
CUT = {'g5v': 217 / 240, 'g6v': 235 / 240}      # tall-only pictures: tile = width x width*2/3 from this far down (in widths)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tool', default=os.path.join(HERE, 'source', 'tool'))
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(A, 'config.json'), encoding='utf-8'))
    for art in cfg['arts']:
        i = art['id']
        base = i[:-1] if i.endswith('v') and os.path.exists(os.path.join(A, 'art', i[:-1] + '.webp')) else i
        im = Image.open(os.path.join(A, 'art', base + '.webp')).convert('RGB')
        if i in CUT:
            y = round(CUT[i] * im.width); im = im.crop((0, y, im.width, y + round(im.width * 2 / 3)))
        im.thumbnail((SIDE, SIDE), Image.LANCZOS)
        im.save(os.path.join(A, 'thumb', i + '.jpg'), quality=85)
        print(i, im.size, flush=True)
    for c in cfg['chars']:
        im = Image.open(os.path.join(a.tool, 'out', 'tool', 'unlock', f"iphone_{c['id']}_18.jpg")).convert('RGB')
        im.thumbnail((SIDE, SIDE), Image.LANCZOS)
        im.save(os.path.join(A, 'thumb', f"ch_{c['id']}.jpg"), quality=85)
        print('ch', c['id'], im.size, flush=True)


if __name__ == '__main__':
    main()
