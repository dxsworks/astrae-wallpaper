"""Bring the install guide from the local tool into site/:  python tools/sync_guide.py --tool <wallpaper tool folder>

Copies guide.html, INSTALL_GUIDE.md and the pictures in guide/ (read only there) and rewrites the parts that
describe the local Python tool, so they describe this site instead: step 5 and the folded "툴에서 막힐 때" part
of section 2 (making the file), step 1 of section 5 (one picture), and the places that name the local output
folders. Everything else is the original text. The two pictures of the tool itself are this site's own
(site/guide/, SITE_OWN), not the local tool's (SKIP). Stops if a local-only word is left over, which means the
original gained a new local passage to adapt here."""
import argparse, os, re, shutil, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, 'site')

STEP5 = '''5. **배경화면 파일 만들기** 왼쪽에서 기기의 iOS 버전을 고르고 버튼을 눌러요. 27.0 ~ 27.2.1이면 **iOS 27.0 ~ 27.2.1**, 17 ~ 26.7이면 **iOS 17 ~ 26.7**이에요.
   ![버전 고르고 배경화면 파일 만들기](guide/export.png)

다 되면 `astrae_<기기>_ios27.tendies`(또는 `_ios26`) 파일이 다운로드 폴더에 받아져요. 보통 몇 초 걸려요.

'''
STUCK = '''<details><summary>툴에서 막힐 때</summary>

| 증상 | 해결 |
|---|---|
| 버튼을 눌러도 파일이 안 생겨요 | 잠금화면 칸에 한 장은 있어야 해요. 구성은 기기마다 따로예요. 아이패드용은 기기를 아이패드로 두고 칸을 채워요 |
| 27.3 이상이에요 | 움직이는 배경화면은 넣을 방법이 없어요 |
| 그림이 흐려요 | 화면보다 작은 그림은 늘려서 넣어요. 많이 확대한 그림일수록 흐려져요 |
| 꺼진 화면 칸이 안 보여요 | 아이패드에는 꺼진 화면 표시가 없어서 숨겨요 |
| 다른 캐릭터가 안 들어가요 | 잠금화면에 캐릭터를 넣으면 그 캐릭터 전용이 돼요. 먼저 넣은 캐릭터를 빼요 |
| 구성이 사라졌어요 | 구성은 쓰던 브라우저에만 저절로 저장돼요. 다른 브라우저, 다른 기기, 사생활 보호 창에서는 보이지 않아요 |
| 파일이 두 종류예요 | iOS 27용과 iOS 26 이하용은 포장만 달라요. 버전에 맞는 것만 들어가니 버전을 바꿨으면 다시 만들어요 |

파일은 브라우저 안에서 만들어지고 구성도 그 브라우저에만 남아요. 내려받을 때 어떤 그림과 기종을 골랐는지만 횟수로 세고, 누가 만들었는지는 기록하지 않아요.

</details>
'''
SWAPS = [                                           # (pattern, replacement): places that name the local folders
    (r'개인 배경화면으로만 쓰세요\.', '이 사이트는 비영리 팬 제작물이에요. 개인 배경화면으로만 쓰세요.'),
    (r' [^.\n]*(고쳐|추가해) 주세요\.', ' 버전에 따라 화면이 다를 수 있어요.'),
    (r'이 툴의 `ios27` 파일이', '원본 툴의 iOS 27용 파일(이 사이트가 만드는 파일과 구조가 같아요)이'),   # tested before this site
    (r' → 5장 \|', ' |'), (r' 안 되면 5장을 써요', ''), (r' \*\*미리보기\*\*로 움직임을 확인할 수 있어요\.', ''),   # no PNG / preview button here
    (r'미리보기와 같게', '툴 화면과 같게'),
    (r'`ios27`', 'iOS 27용'), (r'`ios26`', 'iOS 26 이하용'),      # the two output folders / files
]
FETCH = '방법 2. 칸이 그대로 비어 있으면 컴퓨터에서 값을 읽어 넣어요. 기기를 USB로 연결하고 잠금을 푼 뒤, PowerShell에 아래 한 줄을 붙여 넣고 실행해요.\n\n```powershell\npython -m pip install -q --disable-pip-version-check pymobiledevice3; \'PosterBoard\',\'mobilephone\' | % { @{PosterBoard=\'PosterBoard\'; mobilephone=\'Phone\'}[$_] + \': \' + (python -m pymobiledevice3 apps query com.apple.$_ | Select-String \'Application/([0-9A-F-]{36})\').Matches[0].Groups[1].Value }\n```\n\n`PosterBoard:`와 `Phone:` 두 줄이 나와요. **PosterBoard** 값만 넣으면 돼요(대문자와 `-`까지 그대로). **Phone** 값은 "one or more tweaks" 문구를 없애고 싶을 때만 넣어요. 메모로 자기에게 보내 붙여 넣으면 틀리지 않아요.\n\n| 증상 | 해결 |\n|---|---|\n| `python`을 찾을 수 없다고 나와요 | Python이 없어요. `winget install -e --id Python.Python.3.13`을 실행하고 PowerShell을 새로 연 뒤 다시 해요 |\n| `... is not on PATH` 경고가 나와요 | 무시해도 돼요 |\n| 콜론 뒤가 비어 있어요 | 기기 잠금을 풀고 "이 컴퓨터를 신뢰"를 눌렀는지 봐요. 케이블을 다시 꽂아요 |\n'     # section 3, way 2: the plain pymobiledevice3 commands (device_setup.py is the local tool's)
SITE_OWN = {'tool.jpg', 'export.png'}               # pictures of this site's screen, kept in site/guide/
SKIP = {'tool.jpg', 'export@2x.png'}                # the local tool's screen: not copied
LOCAL = ('device_setup', '툴 폴더', 'python make', 'tool_server', 'localhost', 'out/', 'arts.json', 'make_new', '`ios2', '내보내기')


def section(g, n):                                  # start and end of "## n." (up to the next "## ")
    a = g.index(f'\n## {n}.') + 1
    b = g.find('\n## ', a)
    return a, (b + 1 if b >= 0 else len(g))


def edit(g, n, pat, rep):                           # one replacement inside section n; stops if it is gone
    a, b = section(g, n)
    s, k = re.subn(pat, lambda m: rep, g[a:b], count=1, flags=re.S | re.M)
    if not k: sys.exit(f'section {n} changed shape ({pat!r} not found): adapt tools/sync_guide.py')
    return g[:a] + s + g[b:]


def adapt(g):
    g = edit(g, 2, r'^5\. .*?(?=^<details>)', STEP5)
    g = edit(g, 2, r'^<details><summary>툴에서 막힐 때</summary>.*?^</details>\n', STUCK)
    g = edit(g, 3, r'^방법 2\. .*?(?=^\n</details>)', FETCH)
    a, b = section(g, 5); g = g[:a] + g[b:]                      # one picture (PNG): this site has no PNG export
    g = g.replace('\n## 6. ', '\n## 5. ')
    for pat, rep in SWAPS: g = re.sub(pat, rep, g, flags=re.M)
    return g


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--tool', required=True); a = ap.parse_args()
    rd = lambda n: open(os.path.join(a.tool, n), encoding='utf-8').read().replace('\r', '')
    wr = lambda n, s: open(os.path.join(SITE, n), 'w', encoding='utf-8', newline='\n').write(s)
    g = adapt(rd('INSTALL_GUIDE.md'))
    left = [(w, l) for l in g.split('\n') for w in LOCAL if w in l]
    if left: sys.exit('local-only text left in the guide, adapt it in tools/sync_guide.py:\n' + '\n'.join(f'  [{w}] {l}' for w, l in left))
    h = rd('guide.html')
    if 'href="tool.html"' not in h: sys.exit('guide.html no longer links tool.html: check the header link')
    wr('INSTALL_GUIDE.md', g); wr('guide.html', h.replace('href="tool.html"', 'href="./"'))
    src, dst = os.path.join(a.tool, 'guide'), os.path.join(SITE, 'guide'); os.makedirs(dst, exist_ok=True)
    pics = [n for n in sorted(os.listdir(src)) if n not in SKIP] if os.path.isdir(src) else []
    for n in pics: shutil.copyfile(os.path.join(src, n), os.path.join(dst, n))
    print('guide: INSTALL_GUIDE.md', len(g.split('\n')), 'lines, guide.html, pictures copied:', ', '.join(pics) or 'none')
    if pics: print('  these go public: check them for an Apple ID, e-mail or device name before deploying')
    missing = [n for n in SITE_OWN if not os.path.exists(os.path.join(dst, n))]
    if missing: print('  this site\'s own pictures are missing:', ', '.join(missing))


if __name__ == '__main__':
    main()
