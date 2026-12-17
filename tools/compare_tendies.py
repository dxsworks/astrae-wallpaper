"""Check a .tendies the site assembled against what the Python tool makes for the same composition.

    python tools/compare_tendies.py --js out/astrae_iphone.tendies --layout out/layout.json

--js and --layout come from the page (see DEVELOP.md "확인"): window.astrae.build() and window.astrae.layout().
Nothing is written into the tool folder or the gyro project; the Python reference is built in a temporary folder.

Three checks:
  1. packaging   the page's main.caml + PNG bytes go through gyro-wallpaper/build.py (ios27_fix, or the ios26 layout):
                 every file of the page's zip must be byte-identical to that (names, plists, identity from the hash)
  2. document    make_tendies.assemble() for the same layout: main.caml must be the same text
  3. pictures    same asset names and pixel sizes; the mean pixel difference is reported (the page resamples with the
                 browser and ships characters as lossy WebP, the reference skips the AI upscale: small differences
                 are expected, a different size or a large difference is not)
"""
import sys
sys.dont_write_bytecode = True
import argparse, hashlib, io, json, os, plistlib, re, shutil, tempfile, zipfile

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_assets import readonly_flats


def unzip(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def ca_part(files):
    """-> (prefix of the .ca bundle, {name inside it: bytes})"""
    main = next(n for n in files if n.endswith('/main.caml'))
    pre = main[:-len('main.caml')]
    return pre, {n[len(pre):]: b for n, b in files.items() if n.startswith(pre) and not n.endswith('/')}


def diff(a, b):
    a, b = (np.asarray(Image.open(io.BytesIO(x)).convert('RGBA')).astype(np.float32) for x in (a, b))
    if a.shape != b.shape:
        return None
    pa, pb = (x[..., :3] * x[..., 3:] / 255 for x in (a, b))            # premultiplied: hidden pixels do not count
    return max(float(np.abs(pa - pb).mean()), float(np.abs(a[..., 3] - b[..., 3]).mean()))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'source')
    ap.add_argument('--tool', default=os.path.join(src, 'tool')); ap.add_argument('--gyro', default=os.path.join(src, 'gyro'))
    ap.add_argument('--js', required=True); ap.add_argument('--layout', required=True)
    ap.add_argument('--keep', help='folder to copy both sets of pictures into (page_*.png / python_*.png) for the worst differences')
    a = ap.parse_args()
    tool, gyro, js_path = os.path.abspath(a.tool), os.path.abspath(a.gyro), os.path.abspath(a.js)
    a.keep = a.keep and os.path.abspath(a.keep)
    layout = json.load(open(a.layout, encoding='utf-8'))
    target = layout['target']
    js = unzip(js_path)
    js_pre, js_ca = ca_part(js)
    ok = True

    def check(name, good, detail=''):
        global ok
        ok &= bool(good)
        print(f'  {"ok  " if good else "FAIL"} {name}{" · " + detail if detail else ""}')

    sys.path[:0] = [tool, gyro, os.path.join(gyro, 'tools')]
    import build as B, build_erin as E, sim_caml

    # ---- 1. packaging
    print('1. packaging (same main.caml + PNG bytes through build.py)')
    tpl = {}
    for root, _, fs in os.walk(B.TEMPLATE):
        for f in fs:
            tpl[os.path.relpath(os.path.join(root, f), B.TEMPLATE).replace('\\', '/')] = open(os.path.join(root, f), 'rb').read()
    if target == 'ipad':
        k = f'{B.CONTENTS}/{B.WP_DIR}/Wallpaper.plist'; wp = plistlib.loads(tpl[k])
        wp['productTypes'] = list(dict.fromkeys(wp.get('productTypes', []) + list(E.IPAD_PRODUCTS))); tpl[k] = B.binplist(wp)
    pngs = {n[len('assets/'):]: b for n, b in js_ca.items() if n.startswith('assets/')}
    h = hashlib.sha256(js_ca['main.caml'])
    for k in sorted(pngs):
        h.update(k.encode()); h.update(pngs[k])
    variant = 'ios26' if '/wallpaper.ca/' in js_pre else 'ios27'
    ref = (B.ios27_fix(tpl, js_ca, h.digest()) if variant == 'ios27'
           else dict(tpl, **{f'{B.CONTENTS}/{B.WP_DIR}/wallpaper.ca/{k}': v for k, v in js_ca.items()}))
    js_files = {n: b for n, b in js.items() if not n.endswith('/')}
    check('file names', set(ref) == set(js_files), f'{len(js_files)} files' if set(ref) == set(js_files)
          else f'only python {sorted(set(ref) - set(js_files))[:3]} only page {sorted(set(js_files) - set(ref))[:3]}')
    same = [n for n in ref if js_files.get(n) == ref[n]]
    other = [n for n in ref if n in js_files and js_files[n] != ref[n]]
    check('file bytes', not other, f'{len(same)} identical' + (f', differ: {[n.split("/")[-1] for n in other]}' if other else ''))
    for n in other:                                                   # a plist may differ in bytes but not in content
        try:
            check('  content of ' + n.split('/')[-1], plistlib.loads(js_files[n]) == plistlib.loads(ref[n]))
        except Exception as e:
            check('  content of ' + n.split('/')[-1], False, str(e))
    dirs = {'/'.join(n.split('/')[:i]) + '/' for n in ref for i in range(1, n.count('/') + 1)}
    check('folder entries', dirs == {n for n in js if n.endswith('/')}, f'{len(dirs)} folders')
    with zipfile.ZipFile(js_path) as z:
        check('zip reads clean', z.testzip() is None)

    # ---- 2 and 3. the Python tool's own result for this layout, built in a temporary folder
    print('2. document (make_tendies.assemble for the same layout)')
    work = tempfile.mkdtemp(prefix='astrae_ref_')
    cache = None
    try:
        keys = {k for k in [*layout['lenticular'][target], layout['unlock'][target], layout['aod'][target], layout.get('home', {}).get(target)] if k and not k.startswith('ch:')}
        os.makedirs(f'{work}/input'); os.makedirs(f'{work}/out/tool')
        for k in keys:
            shutil.copy(f'{tool}/input/art_{k}.webp', f'{work}/input')
        shutil.copy(f'{tool}/arts.json', work)
        shutil.copy(f'{tool}/out/tool/ov_{target}_{layout["model"][target]}.png', f'{work}/out/tool')
        if os.path.exists(f'{tool}/out/text_layers.pkl'):               # the cached text layers (else make_new would rebuild them)
            shutil.copy(f'{tool}/out/text_layers.pkl', f'{work}/out')
            if os.path.exists(f'{tool}/out/poster_up4.png'):
                open(f'{work}/out/poster_up4.png', 'wb').close()        # only its presence is looked at
        json.dump(layout, open(f'{work}/layout.json', 'w', encoding='utf-8'))
        os.chdir(work)
        import make_new as MN, make_tendies as MT
        cache = readonly_flats(E, sim_caml)

        def base(target, i):            # make_new.base without the AI upscale (that step is left out of the site)
            CW, CH = MN.canvas(target); im = Image.open(f'input/art_{i}.webp').convert('RGB')
            x, y, w, h = MN.fit(MN.saved().get('rect', {}).get(target, {}).get(i), CW, CH, im.width, im.height)
            return np.asarray(im.resize((CW, CH), Image.LANCZOS, box=(x, y, x + w, y + h))).astype(np.float32)
        MN.base = base
        MT.preview = lambda *a, **k: None
        MT.assemble(target)
        py_path = f'{work}/out/tendies/{target}/{variant}/astrae_{target}.tendies'
        py = unzip(py_path)
        _, py_ca = ca_part(py)
        jc, pc = js_ca['main.caml'].decode(), py_ca['main.caml'].decode()
        if jc == pc:
            check('main.caml', True, f'identical, {len(jc)} characters, {jc.count(" id=")} layers')
        else:
            i = next((i for i, (x, y) in enumerate(zip(jc, pc)) if x != y), min(len(jc), len(pc)))
            check('main.caml', False, f'first difference at {i}:\n      page   ...{jc[max(0, i - 80):i + 80]!r}\n      python ...{pc[max(0, i - 80):i + 80]!r}')
        strip = lambda files: sorted(re.sub(r'descriptors/[0-9A-F-]+/', 'descriptors/*/', re.sub(r'/\d+\.Clownfish', '/*.Clownfish', n)) for n in files)
        check('zip entries (ids aside)', strip(js) == strip(py), f'{len(js)} entries')

        print('3. pictures')
        ja = {n: b for n, b in js_ca.items() if n.startswith('assets/')}; pa = {n: b for n, b in py_ca.items() if n.startswith('assets/')}
        check('asset names', set(ja) == set(pa), f'{len(ja)} pictures')
        worst, sizes = [], []
        for n in sorted(set(ja) & set(pa)):
            d = diff(ja[n], pa[n])
            (sizes if d is None else worst).append((d, n))
        check('pixel sizes', not sizes, ', '.join(n for _, n in sizes[:5]))
        worst.sort(reverse=True)
        if worst:
            check('pixels (mean difference, 0-255)', worst[0][0] < 6, 'largest: ' + ', '.join(f'{n[7:]} {d:.2f}' for d, n in worst[:4]))
        if a.keep:
            os.makedirs(a.keep, exist_ok=True)
            for d, n in worst[:3]:
                for who, src in (('page', ja), ('python', pa)):
                    open(os.path.join(a.keep, f'{who}_{os.path.basename(n)}'), 'wb').write(src[n])
        print(f'   size: page {os.path.getsize(js_path) / 1e6:.1f} MB, python {os.path.getsize(py_path) / 1e6:.1f} MB ({variant})')
    finally:
        os.chdir(tool)
        shutil.rmtree(work, ignore_errors=True)
        if cache:
            shutil.rmtree(cache, ignore_errors=True)
    print('RESULT:', 'same structure' if ok else 'DIFFERENT')
    sys.exit(0 if ok else 1)
