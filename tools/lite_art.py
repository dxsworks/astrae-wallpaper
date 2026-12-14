"""Preview-size pictures:  python tools/lite_art.py

The site drew its preview from the full pictures (assets/art/<id>.webp, about 2900 px wide, 0.3-0.6 MB each), which a
phone's preview needs only a quarter of. This writes each at half size to assets/art_s/<id>.webp and the full sizes to
assets/art_s/sizes.json; the preview loads those first and the full one only when it is drawn bigger than the half
holds (a big view, zoomed in) and for the files it makes. Run it again after adding or changing a picture."""
import json, os
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(HERE, 'site', 'assets')


def main():
    os.makedirs(os.path.join(A, 'art_s'), exist_ok=True)
    sizes, before, after = {}, 0, 0
    for f in sorted(os.listdir(os.path.join(A, 'art'))):
        if not f.endswith('.webp'):
            continue
        i, src = f[:-5], os.path.join(A, 'art', f)
        im = Image.open(src)
        sizes[i] = list(im.size)
        out = os.path.join(A, 'art_s', f)
        im.resize((round(im.width / 2), round(im.height / 2)), Image.LANCZOS).save(out, 'WEBP', quality=86, method=6)
        before += os.path.getsize(src); after += os.path.getsize(out)
    json.dump(sizes, open(os.path.join(A, 'art_s', 'sizes.json'), 'w'), separators=(',', ':'))
    print(f'{len(sizes)} pictures: {before / 1e6:.1f} MB -> {after / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
