"""Moving pictures (VT*_Spine, the game's animated illustrations) from the Astrae viewer -> site/assets/vt/.

    python tools/fetch_vt.py [VT30016 ...]      (default: every VT3xxxx set in the viewer's manifest)

What lands in site/assets/vt/ (git-ignored like the rest of assets/):
    list.json                    [{"id": "vt30016", "label": "VT30016"}], in label order (tools/match_vt.py adds still/bg/at)
    <id>/skeleton.skel, .atlas   the Spine 4.2 data as the viewer serves it; atlas pages renamed to .webp
    <id>/*.webp                  atlas pages, lossy WebP q92 with alpha (the PNGs are 2048 px and 4-8 MB each)
    <id>/thumb.jpg               the viewer's own thumbnail
The site draws them itself with the Spine runtime (site/vendor/spine-webgl.min.js, the viewer's 4.2 build):
js/vt.js plays the idle loop in the preview and renders its frames when a wallpaper file is made."""
import io, json, os, re, sys, urllib.request
from PIL import Image

BASE = 'https://astrae-studio.pages.dev/viewer/'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'site', 'assets', 'vt')


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as r:
        return r.read()


def main(only):
    man = json.loads(get(BASE + 'manifest.json'))
    sets = sorted((s for s in man['spine'] if re.fullmatch(r'VT3\d{4}_Spine', s['label'])), key=lambda s: s['label'])
    if only:
        sets = [s for s in sets if s['label'].split('_')[0] in only]
    os.makedirs(OUT, exist_ok=True)
    lst = json.load(open(os.path.join(OUT, 'list.json'), encoding='utf-8')) if os.path.exists(os.path.join(OUT, 'list.json')) else []
    for s in sets:
        label = s['label'].split('_')[0]; vid = label.lower(); d = os.path.join(OUT, vid)
        os.makedirs(d, exist_ok=True)
        base = BASE + os.path.dirname(s['skeleton']) + '/'
        open(os.path.join(d, 'skeleton.skel'), 'wb').write(get(base + 'skeleton.skel'))
        atlas = get(base + 'skeleton.atlas').decode('utf-8')
        for page in re.findall(r'^(\S+)\.png\s*$', atlas, re.M):
            Image.open(io.BytesIO(get(base + page + '.png'))).save(os.path.join(d, page + '.webp'), 'WEBP', quality=92, method=6)
        open(os.path.join(d, 'skeleton.atlas'), 'w', encoding='utf-8', newline='\n').write(re.sub(r'^(\S+)\.png(\s*)$', r'\1.webp\2', atlas, flags=re.M))
        Image.open(io.BytesIO(get(BASE + s['thumbnail']))).convert('RGB').save(os.path.join(d, 'thumb.jpg'), quality=88)
        old = next((e for e in lst if e['id'] == vid), {})               # keeps what tools/match_vt.py added
        lst = [e for e in lst if e['id'] != vid] + [{**old, 'id': vid, 'label': label}]
        mb = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)) / 1e6
        print(f'{label}: {mb:.1f} MB')
    json.dump(sorted(lst, key=lambda e: e['id']), open(os.path.join(OUT, 'list.json'), 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1:])
