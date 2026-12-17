"""Do everything a computer can do to get an exported wallpaper onto an iPhone/iPad that is connected by USB.

    python device_setup.py

Checks the connection and the iOS version, shows the Developer Mode switch, finds Erosion, reads the container
names Erosion asks for (Settings -> Container Hashes; installation_proxy reports them, Erosion itself cannot always
find them). What is left are taps on the device; they are printed at the end. Moving the .tendies file to the
device, signing/installing Erosion (Impactor, Apple ID) and everything inside Erosion are done by hand.
"""
import json, re, subprocess, sys, time

def pmd(*args):
    """Run a pymobiledevice3 command -> (parsed JSON or None, all text it printed)."""
    r = subprocess.run([sys.executable, '-m', 'pymobiledevice3', *args],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        return json.loads(r.stdout), r.stdout + r.stderr
    except ValueError:
        return None, r.stdout + r.stderr


def container(bundle):
    m = re.search(r'/Application/([0-9A-Fa-f-]{36})', pmd('apps', 'query', bundle)[1])
    return m.group(1) if m else None


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    try:
        import pymobiledevice3  # noqa: F401
    except ImportError:
        print('pymobiledevice3를 설치해요 (처음 한 번만)...')
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pymobiledevice3'], check=True)

    for _ in range(4):                                   # a device that was just plugged in takes a few seconds to show up
        info, out = pmd('lockdown', 'info')
        if info or 'not connected' not in out:
            break
        time.sleep(3)
    if not info:
        if 'not connected' in out:
            sys.exit('기기가 안 보여요. 케이블로 연결하고 잠금을 풀어 주세요. (윈도우는 iTunes나 Apple Devices 앱이 필요해요)')
        if re.search('pair|trust', out, re.I):
            sys.exit('기기 화면에서 "이 컴퓨터를 신뢰하겠습니까?"에 신뢰를 누르고 다시 실행해 주세요.')
        sys.exit('기기 정보를 읽지 못했어요:\n' + '\n'.join(out.strip().splitlines()[-2:]))
    kind, ver = info.get('ProductType', ''), info.get('ProductVersion', '')
    target = 'ipad' if kind.startswith('iPad') else 'iphone'
    v = tuple(int(x) for x in re.findall(r'\d+', ver)[:2]) + (0, 0)
    print(f'1. 기기: {info.get("DeviceName", "")} ({kind}, iOS {ver})')
    if v[:2] >= (27, 3):
        sys.exit('   iOS 27.3 이상은 움직이는 배경화면을 넣을 방법이 없어요. 가이드 5장(그림 한 장)을 보세요.')
    if v[0] < 27:
        sys.exit('   iOS 26 이하는 Nugget으로 넣어요. 가이드 4장을 보세요. 이 스크립트가 할 일은 없어요.')

    status = pmd('amfi', 'developer-mode-status')[1].strip().lower()
    if 'true' in status:
        print('2. 개발자 모드: 켜져 있어요')
    else:
        pmd('amfi', 'reveal-developer-mode')
        print('2. 개발자 모드: 꺼져 있어요. 설정 → 개인정보 보호 및 보안 → 개발자 모드 스위치를 보이게 해 뒀어요 (Erosion 설치 뒤에 켜요)')

    apps = pmd('apps', 'list', '--type', 'User')[0] or {}
    erosion = next((b for b, a in apps.items() if 'erosion' in (b + str(a.get('CFBundleDisplayName', ''))).lower()), None)
    print(f'3. Erosion: {"설치돼 있어요 (" + erosion + ")" if erosion else "없어요. 가이드 3장대로 Impactor로 먼저 설치하고 다시 실행해 주세요"}')

    pb, phone = container('com.apple.PosterBoard'), container('com.apple.mobilephone')
    if not pb:
        sys.exit('4. PosterBoard 값을 읽지 못했어요. 기기 잠금을 풀고 다시 실행해 주세요.')
    print(f'4. Container Hashes 값\n     PosterBoard  {pb}\n     Phone        {phone or "(못 읽음, 비워 둬도 돼요)"}')
    copy = ['clip'] if sys.platform == 'win32' else ['pbcopy'] if sys.platform == 'darwin' else None
    if copy:
        subprocess.run(copy, input=pb, text=True, shell=sys.platform == 'win32')
        print('   PosterBoard 값은 이 컴퓨터 클립보드에도 복사했어요')

    print('\n남은 일 (기기에서 손으로 해요)')
    steps = [] if erosion else ['Impactor로 Erosion 설치 → 개발자 신뢰 → 개발자 모드 켜기 (가이드 3장), 그다음 이 스크립트를 다시 실행']
    if erosion:
        steps += ['위 PosterBoard 값을 메모나 메신저로 기기에 보내기',
                  'Erosion → 톱니바퀴(Settings) → Container Hashes → PosterBoard 칸에 붙여 넣기',
                  f'내보낸 astrae_{target}.tendies를 기기로 옮기기 (iCloud Drive 등)',
                  'Tweaks → Custom Wallpapers → Import .tendies',
                  '생긴 카드를 눌러 테두리 켜기 → Apply → Continue',
                  '앱 전환 화면에서 PosterBoard를 위로 밀어 끄기',
                  '잠금화면 길게 누르기 → + → 컬렉션에서 고르기']
    for i, s in enumerate(steps, 1):
        print(f'  {i}. {s}')


if __name__ == '__main__':
    main()
