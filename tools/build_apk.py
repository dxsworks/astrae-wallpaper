"""Build the Android app and put it where the site serves it.

    python tools/build_apk.py           -> site/android/astrae-wallpaper.apk  (release, signed with the fixed key)
    python tools/build_apk.py --debug   -> the same file, signed with this PC's debug key (for trying it out only)

Offline, with this PC's Gradle cache (C:/Android/gradle) and SDK (C:/Android/sdk). The release key is read from that
Gradle home's gradle.properties (ASTRAE_STORE_FILE ...; DEVELOP.md "Android 앱").
"""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADLE_HOME = os.environ.get('GRADLE_USER_HOME', r'C:\Android\gradle')
SDK = os.environ.get('ANDROID_HOME', r'C:\Android\sdk')
OUT = os.path.join(ROOT, 'site', 'android', 'astrae-wallpaper.apk')


def main(debug):
    proj = os.path.join(ROOT, 'android')
    props = os.path.join(GRADLE_HOME, 'gradle.properties')
    if not debug and not re.search(r'^ASTRAE_STORE_FILE=', open(props, encoding='utf-8').read() if os.path.exists(props) else '', re.M):
        sys.exit(f'no release key in {props} (DEVELOP.md "Android 앱"), or build a try-out APK with --debug')
    with open(os.path.join(proj, 'local.properties'), 'w', encoding='ascii') as f:      # not in git: this PC's SDK
        f.write('sdk.dir=' + SDK.replace('\\', '\\\\').replace(':', '\\:') + '\n')
    kind = 'debug' if debug else 'release'
    r = subprocess.run([os.path.join(proj, 'gradlew.bat' if os.name == 'nt' else 'gradlew'), '-p', proj,
                        f':app:assemble{kind.title()}', '--offline', '-q', '--console=plain'],
                       env=dict(os.environ, GRADLE_USER_HOME=GRADLE_HOME))
    if r.returncode:
        sys.exit(r.returncode)
    built = os.path.join(proj, 'app', 'build', 'outputs', 'apk', kind, f'app-{kind}.apk')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shutil.copyfile(built, OUT)
    # what the app compares itself with to offer an update (MainActivity.checkUpdate)
    gradle = open(os.path.join(proj, 'app', 'build.gradle'), encoding='utf-8').read()
    code, name = re.search(r'versionCode (\d+)', gradle).group(1), re.search(r"versionName '([^']+)'", gradle).group(1)
    with open(os.path.join(os.path.dirname(OUT), 'version.json'), 'w', encoding='utf-8') as f:
        f.write(f'{{"code": {code}, "name": "{name}", "apk": "{os.path.basename(OUT)}"}}\n')
    print(f'saved {os.path.relpath(OUT, ROOT)} ({kind}, {os.path.getsize(OUT) / 1e6:.1f}MB)')


if __name__ == '__main__':
    main('--debug' in sys.argv[1:])
