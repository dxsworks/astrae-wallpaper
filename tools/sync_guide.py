"""Bring the install guide from the local tool into site/:  python tools/sync_guide.py

Copies guide.html, INSTALL_GUIDE.md and the pictures in guide/ (read only there) and rewrites the parts that
describe the local Python tool, so they describe this site instead: step 5 and the folded "툴에서 막힐 때" part
of section 2 (making the file), step 1 of section 5 (one picture), and the places that name the local output
folders. Everything else is the original text. The two pictures of the tool itself are this site's own
(site/guide/, SITE_OWN), not the local tool's (SKIP). Stops if a local-only word is left over, which means the
original gained a new local passage to adapt here."""
import argparse, os, re, shutil, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, 'site')

STEP5 = '''   ![잠금화면 3칸과 밀어 올릴 때를 채운 화면](guide/site-make@2x.jpg)
5. iOS 버전을 고르고 **배경화면 파일 만들기**를 눌러요. 몇 초 뒤 `.tendies` 파일이 다운로드 폴더에 받아져요.
   ![버전 고르고 배경화면 파일 만들기](guide/site-export@2x.png)

'''
STUCK = '''<details><summary>툴에서 막힐 때</summary>

| 증상 | 해결 |
|---|---|
| 파일이 안 생겨요 | 잠금화면 칸에 한 장은 넣어요. 구성은 기기마다 따로예요 |
| 다른 영지선언이 안 들어가요 | 잠금화면에 영지선언이 이미 있으면 먼저 빼요 |
| 구성이 사라졌어요 | 구성은 쓰던 브라우저에만 저장돼요 |

파일은 브라우저 안에서 만들어져요. 어떤 그림과 기종을 골랐는지만 횟수로 세고, 누가 만들었는지는 기록하지 않아요.

</details>
'''
SWAPS = [                                           # (pattern, replacement): places that name the local folders
    (r'개인 배경화면으로만 쓰세요\.', '이 사이트는 비영리 팬 제작물이에요. 개인 배경화면으로만 쓰세요.'),
    (r' [^.\n]*(고쳐|추가해) 주세요\.', ' 버전에 따라 화면이 다를 수 있어요.'),
    (r'이 툴의 `ios27` 파일이', '원본 툴의 iOS 27용 파일(이 사이트가 만드는 파일과 구조가 같아요)이'),   # tested before this site
    (r' → 5장 \|', ' |'), (r' 안 되면 5장을 써요', ''), (r' \*\*미리보기\*\*로 움직임을 확인할 수 있어요\.', ''),   # no PNG / preview button here
    (r'미리보기와 같게', '툴 화면과 같게'),
    (r'\*\*잠금화면\*\* 5칸', '**잠금화면** 3칸'),                  # the site has three lock slots, the local tool five
    (r'`ios27`', 'iOS 27용'), (r'`ios26`', 'iOS 26 이하용'),      # the two output folders / files
]
# guide.html gets a button per way of putting the wallpaper on (?doc=erosion | nugget | android), written here, not synced:
# erosion and nugget are INSTALL_GUIDE.md without the other's section, android is the site's own ANDROID_GUIDE.md
WAYS_JS = r"""// ?doc=erosion | nugget | android: one way of putting the wallpaper on, picked with the buttons under the header
// (tools/sync_guide.py). erosion and nugget are INSTALL_GUIDE.md without the other's section; android is ANDROID_GUIDE.md.
const WAYS = { erosion: ['Erosion', 'iOS 27', 'iOS 26'], nugget: ['Nugget', 'iOS 26 이하', 'iOS 27'], android: ['Android 앱', 'Android 8 이상'] };   // name, for whom, the other way's section
const WAY = WAYS[new URLSearchParams(location.search).get('doc')] ? new URLSearchParams(location.search).get('doc') : 'erosion';
const DOC = WAY === 'android' ? 'ANDROID_GUIDE.md' : 'INSTALL_GUIDE.md';
function only(md) {               // drop the other iOS way, number the sections again, leave out the "→ n장" the buttons replace
  const drop = WAYS[WAY][2];
  if (!drop) return md;
  let n = 0;
  return md.replace(/\r/g, '').split(/(?=^## )/m).filter(s => !/^## \d+\. /.test(s) || !s.replace(/^## \d+\. /, '').startsWith(drop))
    .join('').replace(/^## \d+\. /gm, () => `## ${++n}. `).replace(/ → \d장/g, '');
}
document.getElementById('ways').innerHTML = Object.entries(WAYS).map(([k, [t, who]]) =>
  `<a href="?doc=${k}"${k === WAY ? ' aria-current="page"' : ''}><b>${t}</b><small>${who}</small></a>`).join('');
"""
WAYS_CSS = """  #ways { max-width: 800px; margin: 24px auto 0; padding: 0 24px; display: flex; gap: 8px; }
  #ways a { flex: 1; min-width: 0; text-align: center; padding: 8px 6px; border-radius: var(--r); background: var(--card); border: 1px solid var(--muted); color: var(--fg-2); text-decoration: none; font-size: 15px; line-height: 1.4; word-break: keep-all; }
  #ways b { display: block; font-weight: 600; } #ways small { display: block; font-size: 12px; }
  #ways a:hover { color: var(--fg); } #ways a[aria-current] { background: var(--muted); border-color: var(--accent); color: var(--fg); }
  #ways + main { padding-top: 16px; }
"""
WAYS_PATCH = [
    ("fetch('INSTALL_GUIDE.md?t=' + Date.now())", "fetch(DOC + '?t=' + Date.now())"),
    ("'가이드 파일(INSTALL_GUIDE.md)을 불러오지 못했어요.'", "'가이드 파일(' + DOC + ')을 불러오지 못했어요.'"),
    ("doc.innerHTML = render(md);", "doc.innerHTML = render(only(md));"),
    ("const figure = (alt, src) =>", WAYS_JS + "const figure = (alt, src) =>"),
    ('<main id="doc">', '<nav id="ways" aria-label="넣는 방법"></nav>\n<main id="doc">'),
    ("</style>", WAYS_CSS + "</style>"),
]
SITE_OWN = {'site-make@2x.jpg', 'site-export@2x.png'}   # pictures of this site's screen, kept in site/guide/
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
    a, b = section(g, 5); g = g[:a] + g[b:]                      # one picture (PNG): this site has no PNG export
    g = g.replace('\n## 6. ', '\n## 5. ')
    for pat, rep in SWAPS: g = re.sub(pat, rep, g, flags=re.M)
    return g


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--tool', default=os.path.join(HERE, 'source', 'tool')); a = ap.parse_args()
    rd = lambda n: open(os.path.join(a.tool, n), encoding='utf-8').read().replace('\r', '')
    wr = lambda n, s: open(os.path.join(SITE, n), 'w', encoding='utf-8', newline='\n').write(s)
    g = adapt(rd('INSTALL_GUIDE.md'))
    left = [(w, l) for l in g.split('\n') for w in LOCAL if w in l]
    if left: sys.exit('local-only text left in the guide, adapt it in tools/sync_guide.py:\n' + '\n'.join(f'  [{w}] {l}' for w, l in left))
    h = rd('guide.html')
    if 'href="tool.html"' not in h: sys.exit('guide.html no longer links tool.html: check the header link')
    for old, new in WAYS_PATCH:
        if old not in h: sys.exit(f'guide.html changed, the buttons for each way no longer fit: {old}')
        h = h.replace(old, new)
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
