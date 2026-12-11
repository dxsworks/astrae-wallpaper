"""Bring the install guide from the local tool into site/:  python tools/sync_guide.py --tool <wallpaper tool folder>

Copies guide.html and INSTALL_GUIDE.md (read only there) and rewrites the parts that describe the local Python
tool, so they describe this site instead: section 2-2/2-3 (making the file) and step 1 of section 5 (one
picture), plus the few places that name the local output folders. Everything else is the original text.
Stops if a local-only word is left over, which means the original gained a new local passage to adapt here."""
import argparse, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(HERE, 'site')

MAKE = '''### 2-2. 배경화면 파일 만들기
1. [구성 툴](./)을 열어요. 설치할 것은 없고 브라우저에서 바로 돼요.
2. 기기(아이폰 / 아이패드)와 기종을 골라요.
3. 그림이나 캐릭터를 골라 **잠금화면**, **밀어 올릴 때**, **꺼진 화면** 칸에 넣어요. 아이패드에는 꺼진 화면 칸이 없어요.
4. **미리보기**를 눌러 기울기와 밀어 올리기를 확인해요.
5. **배경화면 파일 만들기** 왼쪽에서 기기의 iOS 버전을 골라요.
   - iOS 27.0 ~ 27.2.1: **iOS 27**
   - iOS 26 이하: **iOS 26 이하**
6. **배경화면 파일 만들기**를 눌러요. `astrae_<기기>_ios27.tendies` 또는 `astrae_<기기>_ios26.tendies` 파일이 내려받아져요.

두 파일은 내용(그림과 움직임)이 같고 포장 방식만 달라요. 버전에 맞지 않는 파일은 안 들어가거나 움직임이 빠져요. 그래서 기기의 iOS 버전을 바꿨다면 버전을 다시 고르고 새로 만드세요.

파일은 브라우저 안에서 만들어지고, 구성도 그 브라우저에만 저장돼요. 내려받을 때 어떤 그림과 기종을 골랐는지만 횟수로 세고, 누가 만들었는지는 기록하지 않아요.

27.3 이상이라면 배경화면 파일을 넣을 방법이 없어요. 5장의 그림 한 장 방식을 쓰세요.

### 2-3. 툴에서 막힐 때
| 증상 | 해결 |
|---|---|
| 버튼을 눌러도 파일이 안 생겨요 | 잠금화면 칸에 한 장은 들어 있어야 해요. 기기를 바꾸면 구성도 따로예요. 아이패드용을 만들려면 기기를 아이패드로 두고 칸을 채워요 |
| 만드는 데 오래 걸려요 | 보통 몇 초예요. 그림을 여러 장 넣으면 조각이 많아져 더 걸려요. 화면 왼쪽 아래에 진행 상황이 나와요 |
| 그림이 흐려요 | 화면보다 작은 그림은 늘려서 넣어요. 많이 확대한 그림일수록 흐려져요 |
| 꺼진 화면 칸이 안 보여요 | 아이패드에는 꺼진 화면 표시(AOD)가 없어서 칸을 숨겨요. 아이폰으로 바꾸면 보여요 |
| 다른 캐릭터가 안 들어가요 | 잠금화면에 캐릭터를 넣으면 그 배경화면은 그 캐릭터 것이 돼요. 다른 캐릭터를 쓰려면 먼저 넣은 캐릭터를 빼요 |
| 구성이 사라졌어요 | 구성은 쓰던 브라우저에만 저장돼요. 다른 브라우저, 다른 기기, 사생활 보호 창에서는 보이지 않아요 |

'''
ONE = ('1. [구성 툴](./)에서 기기와 기종을 고르고, 그림을 골라 위치를 맞춘 뒤 **PNG 저장**을 눌러요. '
       '지금 보이는 화면이 기기 해상도의 그림 한 장으로 내려받아져요. 기기 테두리와 시계는 빠져요.\n')
SWAPS = [                                           # (pattern, replacement): places that name the local folders
    (r'툴에서 만든 배경화면을 아이폰', '[구성 툴](./)에서 만든 배경화면을 아이폰'),
    (r'`ios26` 폴더의 `\.tendies` 파일', '**iOS 26 이하**로 만든 `.tendies` 파일'),
    (r'`ios26`과 `ios27` 중', '**iOS 26 이하**와 **iOS 27** 중'),
    (r'`ios26` 파일부터', '**iOS 26 이하** 파일부터'),
    (r'\(`ios27`, `ios26` 모두\)', '(iOS 27용, iOS 26 이하용 모두)'),
    (r'개인 배경화면으로만 쓰세요\.', '이 사이트는 비영리 팬 제작물이에요. 개인 배경화면으로만 쓰세요.'),
    (r' 직접 해 보면서 [^\n]*(고쳐|추가해) 주세요\.', ' 버전에 따라 화면이 다를 수 있어요.'),
    (r'`ios27`', 'iOS 27용'), (r'`ios26`', 'iOS 26 이하용'),      # any other mention of the two output folders
]
LOCAL = ('python make', 'tool_server', 'localhost', 'out/', 'arts.json', 'make_new', '`ios2')


def adapt(g):
    a = g.index('### 2-2.'); b = g.index('\n---', a) + 1
    g = g[:a] + MAKE + g[b:]
    m = re.search(r'^1\. 그림 파일을 만들어요.*?(?=^2\. )', g, re.S | re.M)
    g = g[:m.start()] + ONE + g[m.end():]
    for pat, rep in SWAPS: g = re.sub(pat, rep, g)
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
    print('guide: INSTALL_GUIDE.md', len(g.split('\n')), 'lines, guide.html')


if __name__ == '__main__':
    main()
