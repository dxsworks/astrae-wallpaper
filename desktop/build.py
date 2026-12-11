"""Package the desktop program: desktop/dist/AstraeWallpaper/AstraeWallpaper.exe (+ a zip of that folder to hand out).

    python -m venv desktop/build/venv
    desktop/build/venv/Scripts/python -m pip install pyinstaller pymobiledevice3 pywebview
    desktop/build/venv/Scripts/python desktop/build.py

Build from a clean environment like that one: PyInstaller packs whatever the interpreter has installed that looks
reachable (torch, scipy, ...), and the program needs none of it.

One folder, not one file: a one-file exe unpacks the pictures (about 100 MB) to a temp folder on every start.
site/assets is not in git (DEVELOP.md), so build where the assets are, or point ASTRAE_SITE at a full site folder.
"""
import os, shutil, sys
import PyInstaller.__main__

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get('ASTRAE_SITE') or os.path.join(os.path.dirname(HERE), 'site')
if not os.path.exists(os.path.join(SITE, 'assets', 'config.json')):
    sys.exit(f'그림이 없어요: {SITE}/assets (tools/extract_assets.py로 만들거나 ASTRAE_SITE로 알려 주세요)')

PyInstaller.__main__.run([
    os.path.join(HERE, 'app.py'), '--name', 'AstraeWallpaper', '--noconfirm', '--windowed',
    '--distpath', os.path.join(HERE, 'dist'), '--workpath', os.path.join(HERE, 'build'), '--specpath', os.path.join(HERE, 'build'),
    '--add-data', f'{SITE}{os.pathsep}site',
    '--collect-data', 'pymobiledevice3', '--copy-metadata', 'pymobiledevice3',
    '--hidden-import', 'pymobiledevice3.services.installation_proxy', '--hidden-import', 'pymobiledevice3.services.house_arrest',
])
out = os.path.join(HERE, 'dist', 'AstraeWallpaper')
shutil.make_archive(out, 'zip', os.path.dirname(out), 'AstraeWallpaper')
print('saved', out + '.zip', f'{os.path.getsize(out + ".zip") / 1e6:.0f}MB')
