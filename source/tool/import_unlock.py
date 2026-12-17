"""Preview frames of the swipe-to-unlock character wallpapers made in the gyro-wallpaper project, for tool.html.
python import_unlock.py [CH10001_SUD ...]   ->  out/tool/unlock/<target>_<id>_<k>.jpg, th_<id>.jpg, unlock.json
Reads only: that project's unlock scene of each character (build_all.scene) is built into a temporary folder and
drawn with its own approximate renderer (tools/sim_caml.py) at the unlock progress values in US. Nothing is written there.
"""
import json, os, sys, tempfile
from PIL import Image

GYRO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gyro')   # source/gyro, next to this folder
sys.path.insert(0, GYRO)
sys.path.insert(0, os.path.join(GYRO, 'tools'))
import sim_caml, build_all as A

US = [i / 30 for i in range(31)]             # unlock progress; the cut-in is complete at 0.6, the character moves on to 1
NAMES = {'CH10001': '타나카 에린', 'CH10002': '안나 M. 바텐베르크', 'CH10004': '엔류 코요미', 'CH10005': '카가미하라 하루',
         'CH10006': '후지와라 리리아', 'CH10007': '아키츠 아키나', 'CH10008': '아사쿠라 마이', 'CH10011': '미츠코에 루나',
         'CH10012': '케이코우 마요이', 'CH10013': '시라누이 렌', 'CH10015': '시그리드 울브헤른', 'CH10018': '인형',
         'CH10021': '노와타리 시온', 'CH10022': '나가타니 카논', 'CH10025': '타카라베 치카게', 'CH10026': '하이바라 노노',
         'CH10027': '하나모리 모아', 'CH10034': '나츠메 소우카'}
OUT = 'out/tool/unlock'

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    root = os.path.join(GYRO, 'out_all')
    ids = sys.argv[1:] or sorted(d for d in os.listdir(root) if d.startswith('CH'))
    infos = {i['label']: i for i in json.load(open(os.path.join(A.INFO, 'info.json'), encoding='utf-8')) if 'error' not in i}
    for ch in ids:
        ph, pad, card = A.geoms(infos[ch])
        for target, g in (('iphone', ph), ('ipad', pad)):
            tmp = tempfile.TemporaryDirectory()
            d, caml = A.scene(g, card, 'unlock')
            open(os.path.join(tmp.name, 'main.caml'), 'w', encoding='utf-8').write(caml)
            for an, img in d.assets.items():
                img.save(os.path.join(tmp.name, an), compress_level=1)
            top, props, par = sim_caml.load(os.path.join(tmp.name, 'main.caml'))
            for k, u in enumerate(US):
                im = sim_caml.render(top, props, par, tmp.name, 'lock', 'home', u, (0, 0), out_scale=1.5).convert('RGB')
                if target == 'ipad':           # square canvas: a landscape iPad shows the centre 4:3 band
                    w, h = im.size; bh = round(w * 3 / 4)
                    im = im.crop((0, (h - bh) // 2, w, (h - bh) // 2 + bh)).resize((1366, 1024), Image.LANCZOS)
                im.save(f'{OUT}/{target}_{ch}_{k}.jpg', quality=85)
                if target == 'iphone' and k == 18:      # thumbnail: the finished cut-in (0.6)
                    t = im.copy(); t.thumbnail((240, 240)); t.save(f'{OUT}/th_{ch}.jpg', quality=85)
        print('unlock frames', ch, flush=True)
    have = sorted(f[3:-4] for f in os.listdir(OUT) if f.startswith('th_'))
    json.dump(dict(us=US, source=root.replace('\\', '/'), chars=[dict(id=c, name=NAMES.get(c.split('_')[0], c)) for c in have]),
              open(f'{OUT}/unlock.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
