"""Bring the curated pictures from input/source into the tool: input/art_<id>.webp + arts.json.
python import_folder.py [id ...]
Posters (1920x1349) have the license line baked in; it is erased (prep_posters.erase) and a before/after
strip goes to out/erase_<id>.jpg. Left out on purpose: poster_phone.png (text source, not a wallpaper) and
'별빛 아래 벚꽃과 세 소녀.png' (replaced by the Gemini version, g9). ONLY limits a picture to one device.
"""
import json, os, sys
from PIL import Image
from wallpaper_tools import np, load
from prep_posters import erase, LIC

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'input', 'source')
G = 'Gemini_Generated_Image_'
P = 'astrae-oratio-wallpaper-'
STD = (LIC, 15, 140, 7, 60, 20)            # license erase that worked on posters 01/02
# id: (file, button label, erase jobs)
ARTS = {
    'g1':    (G + '2dhfd12dhfd12dhf (1)_no-watermark.png', '타워 위 소녀', []),
    'g2':    (G + '2dhfd12dhfd12dhf (2)_no-watermark.png', '빌딩 사이 비행', []),
    'g3':    (G + '2dhfd12dhfd12dhf_no-watermark.png', '기모노·타워', []),
    'g4':    (G + 'l1v3r9l1v3r9l1v3_no-watermark.png', '옆얼굴·도시', []),
    'g5':    (G + 'qdkicfqdkicfqdki (1)_no-watermark.png', '세로·기모노', []),
    'g6':    (G + 'qdkicfqdkicfqdki (2)_no-watermark.png', '세로·옆얼굴', []),
    'g7':    (G + 'qdkicfqdkicfqdki_no-watermark.png', '기모노 미소', []),
    'g8':    (G + 'xkh3i4xkh3i4xkh3_no-watermark.png', '벚꽃·검은 차', []),
    'map':   ('art_1.webp', '지도', []),
    'hero7': ('art_original.webp', '야경 비행', []),
    'p01':   (P + '01-01.jpg', '누운 세 명', [STD]),
    'p02':   (P + '02-01.jpg', '철망·헬멧', [STD]),
    'p03':   (P + '03-01.jpg', '캠코더', [STD]),
    'p07':   (P + '07-01.jpg', '트럭', [(LIC, 15, 90, 7, 150, 12)]),
    'p09':   (P + '09-01.jpg', '볼록거울', [(LIC, 15, 140, 7, 60, 15)]),
    'p15':   (P + '15-01.jpg', '카페', [STD]),
    'p17':   (P + '17-01.jpg', '흑백 액션', [STD]),
    'p23':   (P + '23-01.jpg', '야경 낙하', [STD]),
    'p26':   (P + '26-01.jpg', '차·도쿄타워', [STD]),
    'g9':    (G + 'ubx9n0ubx9n0ubx9_no-watermark.png', '벚꽃 공원', []),
    'game':  ('활기찬 애니메이션 게임룸 파티.png', '게임룸', []),
    # the game's animated illustrations (Spine sets VT300xx of the Astrae viewer), one still of the idle loop each, rendered
    # in gyro-wallpaper (tools/spine/render.html; world rects in frames/vt_art/regions.json). One picture for both devices.
    'vt02':  ('VT30002.png', '벚꽃 등굣길', []),
    'vt05':  ('VT30005.png', '푸른 불빛', []),
    'vt10':  ('VT30010.png', '별에 손 뻗기', []),
    'vt15':  ('VT30015.png', '집무실', []),
    'vt16':  ('VT30016.png', '햇살 옆얼굴', []),
    'vt26':  ('VT30026.png', '야경·안개', []),
    'vt27':  ('VT30027.png', '황혼의 거리', []),
    'vt28':  ('VT30028.png', '전철 창가', []),
    'vt29':  ('VT30029.png', '밤하늘·기모노', []),
    'vt30':  ('VT30030.png', '벚꽃 하늘', []),
}
ONLY = {'g4': 'ipad', 'g7': 'ipad', 'g5': 'iphone', 'g6': 'iphone'}     # landscape pair -> iPad, portrait pair -> iPhone

PHONE = 'input/phone'       # <id>.png = 9:16 version of picture <id> for the phone (Gemini, extended up and down, watermark removed)


def entries():
    """id -> (path, label, erase jobs, device). A picture with a phone version shows that one ('<id>v') on the
    iPhone and keeps the original for the iPad; an original that was phone-only is replaced by it."""
    phone = {f[:-4] for f in os.listdir(PHONE) if f.endswith('.png')} if os.path.isdir(PHONE) else set()
    out = {}
    for i, (f, label, jobs) in ARTS.items():
        only = ONLY.get(i)
        if i in phone:
            if only != 'iphone':
                out[i] = (os.path.join(SRC, f), label, jobs, 'ipad')
            out[i + 'v'] = (os.path.join(PHONE, i + '.png'), label, [], 'iphone')
        else:
            out[i] = (os.path.join(SRC, f), label, jobs, only)
    return out


if __name__ == '__main__':
    E = entries()
    ids = sys.argv[1:] or list(E)
    for i in ids:
        path, label, jobs, _ = E[i]
        im = load(path); out = im.copy(); strips = []
        for job in jobs:
            out = erase(out, *job)
            x0, y0, x1, y1 = job[0]; p = 10
            strips.append(np.concatenate([im[y0 - p:y1 + p, x0 - p:x1 + p], out[y0 - p:y1 + p, x0 - p:x1 + p]], 0))
        Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(f'input/art_{i}.webp', lossless=True, quality=100)
        if strips:
            Image.fromarray(np.clip(np.concatenate(strips, 0), 0, 255).astype(np.uint8)).save(f'out/erase_{i}.jpg', quality=90)
        print('imported', i, out.shape[1], 'x', out.shape[0], flush=True)
        os.makedirs('out/tool', exist_ok=True)
        # a phone version's tile shows its original picture, so the characters stay recognisable in the list
        th = load(os.path.join(SRC, ARTS[i[:-1]][0])) if path.startswith(PHONE) else out
        th = Image.fromarray(np.clip(th, 0, 255).astype(np.uint8)); th.thumbnail((240, 240)); th.save(f'out/tool/th_{i}.jpg', quality=85)
    meta = {}
    for i, (_, label, _, only) in E.items():
        w, h = Image.open(f'input/art_{i}.webp').size; meta[i] = dict(label=label, w=w, h=h, only=only)
    json.dump(meta, open('arts.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    import make_new
    make_new.config()                       # the tool's picture list
