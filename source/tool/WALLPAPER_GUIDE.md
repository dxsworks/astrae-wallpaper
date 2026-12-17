# Astrae Oratio 배경화면 작업 가이드 (Claude Code용)

이 문서 하나로 Claude Code에서 같은 작업을 다시 할 수 있어요.
새 사진으로 할 때는 **1장 → 2장 순서로 따라 하고**, 막히면 **5장(문제 해결)** 을 보세요.
필요한 코드는 전부 **7장**에 들어 있어요. 거기 있는 세 파일을 그대로 저장해서 쓰면 돼요.

> 이 문서는 처음 포스터 한 장을 고친 작업 기록이에요. 지금 배경화면은 구성 툴(`tool.html`, `make_new.py`, `make_tendies.py`)로 만들고, 기기에 넣는 법은 `INSTALL_GUIDE.md`에 있어요. 원본 그림은 `input/source`에 있어요(`art_original.webp`는 툴에서 `art_hero7.webp`). `input/`에는 툴이 쓰는 그림(`art_<id>.webp`, 목록은 `arts.json`)과 글씨를 뽑는 `poster_phone.png`, `poster_ref.jpg`가 있어요.

---

## 0. 이번에 한 작업 요약

| 단계 | 한 일 | 결과 |
|---|---|---|
| 1 | 휴대폰 포스터 AI 업스케일 (2배) | 941×1672 → 1882×3344 |
| 2 | 깨진 캐릭터를 원본 일러스트에서 가져와 교체 | SIFT 정렬 + 색 맞춤 + 위아래 블렌딩 |
| 3 | 기존 글씨(제목·부제목·세로 문구) 지우기 | inpaint |
| 4 | 깨끗한 레퍼런스 포스터에서 글씨 추출 후 다시 배치 | 오타도 같이 수정됨 (오라리오→오라티오, 그래는→그대는) |
| 5 | 아이패드 가로 버전 (2732×2048) | 원본 일러스트 업스케일 + 글씨 재배치 |

최종 결정 사항 (다음에도 그대로 적용할 규칙):

- 라이선스 문구(`©Dynamis One Licensed to NC Corporation...`)는 **우리 포스터 위치(맨 아래 가운데)** 유지
- 제목 크기는 줄이지 않기. 캐릭터와 **약간 겹치는 건 OK, 최대한 안 겹치게**
- "사람의 꿈은…" 문구는 **오른쪽**, "그러니 그대는…" 문구는 **왼쪽**
- 제목과 라이선스는 **실제 글자 폭 기준으로 가운데 정렬**
- 도시 불빛 위의 세로 문구에는 옅은 그림자(0.4)

---

## 1. 준비물

### 1-1. 이미지 3종

| 이름(예시) | 역할 | 이번 작업 파일 |
|---|---|---|
| `poster_phone.png` | 고칠 대상 (세로 휴대폰 포스터) | 941×1672 |
| `art_original.webp` | 캐릭터·배경 원본 일러스트 (깨끗한 고화질) | 2104×1480 가로 |
| `poster_ref.jpg` | 글씨가 깨끗한 레퍼런스 포스터 (글씨 추출용) | 1500×2134 |

> 원본 일러스트는 공식 사이트 이미지가 가장 좋아요. 예:
> `https://assets.playnccdn.com/static-astra/8th-f7491bf876b4e8b8db3327b9/v1.10.29/img/main/hero/hero-slide-pc-7.webp`
> 로컬 Claude Code에서는 `curl -L -o art_original.webp "<URL>"`로 바로 받을 수 있어요 (클라우드 환경에선 막혀 있었음).

### 1-2. 환경

```bash
python3 -m pip install torch opencv-python-headless pillow numpy
mkdir -p models
curl -L -o models/anime.pth https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth
```

- 업스케일 모델: **RealESRGAN_x4plus_anime_6B** (애니 그림 전용, 18MB)
- CPU로도 돌아가요. 2104×1480 이미지 4배 업스케일 ≈ 6~7분 (GPU면 수십 초)

### 1-3. 폴더 구조 (권장)

```
wallpaper/
├─ models/anime.pth
├─ upscale.py              ← 7-1
├─ wallpaper_tools.py      ← 7-2
├─ make_ipad.py            ← 7-3
├─ input/  (이미지 3종)
└─ out/
```

---

## 2. Claude Code에 이렇게 요청하기

폴더에서 `claude`를 실행한 뒤 아래를 붙여 넣고, 파일명만 바꿔 주세요.

```text
WALLPAPER_GUIDE.md를 읽고 그대로 작업해줘.
- 고칠 포스터: input/poster_phone.png
- 캐릭터 원본 일러스트: input/art_original.webp
- 글씨 레퍼런스 포스터: input/poster_ref.jpg
만들 것: (1) 휴대폰 세로 버전 (2) 아이패드 가로 2732x2048 버전
규칙은 가이드 0장의 '최종 결정 사항'을 따르고,
단계마다 미리보기 이미지를 out/에 저장해서 직접 확인하면서 진행해줘.
좌표(box)는 이번 사진 기준이니 새 사진에서는 다시 재서 써줘.
```

> **중요:** 3장의 좌표값은 이번 사진 기준이에요. 새 사진은 구도가 다르니 Claude가 **미리보기 크롭을 보면서 좌표를 다시 재야** 해요. 코드 흐름과 파라미터 성격은 그대로 써도 돼요.

---

## 3. 휴대폰 버전 작업 순서

좌표 표기: `1x` = 원본 포스터 픽셀, `2x` = 업스케일 캔버스 픽셀 (k=2).

### Step 1. 업스케일

```bash
python3 upscale.py input/poster_phone.png out/poster_up4.png   # 4배 결과
```

```python
from wallpaper_tools import *
base = blend_upscaled('out/poster_up4.png', 'input/poster_phone.png', (1882, 3344), ai_weight=0.85)
```

- 4배로 올린 뒤 **2배 크기로 축소**해서 써요 (더 선명함).
- AI 85% + 일반 확대 15% 섞기. 100% AI면 도시 야경이 유화처럼 뭉개져요.

### Step 2. 캐릭터 교체 (원본 일러스트 → 포스터)

1. **정렬:** `A = register(art, poster)` → 원본 일러스트를 포스터 위에 맞추는 변환 (이번: scale≈0.48, 회전≈0.8°)
   - 캐릭터마다 따로 맞추고 싶으면 `src_box`로 영역 지정. 이번엔 전체 한 번에 맞춘 게 제일 자연스러웠어요.
2. **2배 캔버스로 변환:** `A2 = scale_affine(A, 2)` → `cv2.warpAffine(art, A2, (W, H), flags=cv2.INTER_CUBIC)`
3. **색 맞춤:** `color_match(warp, base, overlap_mask, 0.7)` (포스터 톤 70%)
4. **블렌딩:** `vertical_feather(H, W, top=(712, 775), bottom=(1355, 1398), k=2)`
   - 위쪽 경계는 **지평선 위 하늘**에서 섞어야 해요. 도시 위에서 섞으면 지평선이 두 줄로 보여요.
   - 아래쪽 경계는 캐릭터 발(이번엔 핑크 머리 신발 y≈1345) **아래**로.
5. `base = warp * a + base * (1 - a)` (`a`는 footprint(일러스트가 덮는 영역)와 곱한 값)

### Step 3. 기존 글씨 지우기

```python
base = erase_text(base, (838*2, 125*2, 888*2, 660*2), detect_on=upscaled_poster, thresh=40, min_bright=110, dilate=13)  # 오른쪽 세로 문구
base = erase_text(base, (25*2, 1230*2, 105*2, 1540*2), thresh=14, min_bright=55, dilate=9)                             # 왼쪽 세로 문구
```

- 제목 영역은 글씨 마스크를 만들어 `cv2.inpaint`로 지움 (Step 2 전에 해두면 편해요).
- 구름 위 글씨는 `detect_on`(업스케일한 원래 포스터)으로 **엄격하게** 검출해야 구름이 직선으로 잘리지 않아요.

### Step 4. 레퍼런스 포스터에서 글씨 추출

```python
ref = load('input/poster_ref.jpg')
title = clean_specks(extract_text(ref, (215, 875, 1290, 1205), kernel=45), 60)
sub   = clean_specks(extract_text(ref, (918, 1208, 1282, 1266), kernel=25), 6)
right = clean_specks(extract_text(ref, (1340, 70, 1430, 900), kernel=25), 15)
left  = clean_specks(extract_text(ref, (80, 1345, 240, 1795), kernel=25), 15,
                     keep_boxes=[(120, 1515, 152, 1548)])   # 작은 루비 '꿈' 보호
```

| 요소 | box (레퍼런스 px) | kernel | min_area | 비고 |
|---|---|---|---|---|
| 제목 Astrae/Oratio | 215,875,1290,1205 | 45 | 60 | 사선·별 장식 포함 |
| 부제목 아스트라에+오라티오 | 918,1208,1282,1266 | 25 | 6 | box 좁으면 '아'의 ㅇ이 잘림 |
| 오른쪽 세로 문구 | 1340,70,1430,900 | 25 | 15 | 맨 위 가로선 포함 |
| 왼쪽 세로 문구 | 80,1345,240,1795 | 25 | 15 | '꿈' 보호 박스 필요 |
| 라이선스 | 우리 포스터(2x) 540,3175,1350,3255 | 15 | 2 | 레퍼런스 쪽은 기모노 위라 지저분 → 우리 것 사용 |

- `kernel`은 **가장 두꺼운 획보다 크게**. `min_area`는 별(점) 제거용.
- 라이선스처럼 i의 점·마침표가 작은 글씨는 `min_area`를 2~3으로 낮추고, 잡티는 `drop_boxes`로 직접 제거.

### Step 5. 배치 (휴대폰)

```python
s = 1882 / 1500   # 레퍼런스 폭 → 우리 폭
UP = -40          # 부제목이 지팡이에 닿지 않게 전체를 위로 (2x px)
for L in (title, sub, right):
    X0, Y0 = L['box']
    base = place(base, L, s, (X0, Y0), (X0 * s, Y0 * s + UP))
# 왼쪽 문구: 레퍼런스 위치를 그대로 두면 금발 캐릭터 위에 겹쳐서 x=10, y=765(1x)로 조정
base = place(base, left, s, (80, 1345), (10 * 2, 765 * 2))
```

---

## 4. 아이패드 버전 작업 순서 (가로 2732×2048)

> 한 번에 돌리려면 7-3의 `make_ipad.py`를 쓰면 돼요. 아래는 그 안에서 하는 일이에요.

1. 원본 일러스트 4배 업스케일: `python3 upscale.py input/art_original.webp out/art_up4.png`
2. 4:3으로 자르기: 원본 폭 2104 중 **1973px**만 사용. `cropx`로 시작점 조정
   - 이번엔 `cropx=131`(오른쪽 끝까지). 오른쪽 위에 세로 문구 자리를 만들려고 그림을 왼쪽으로 민 것. 대신 금발 망토 끝이 살짝 잘림.
3. 2732×2048로 축소, AI 85% + 일반 확대 15%
4. 글씨 배치

| 요소 | 배율 | 기준점 → 위치 | 비고 |
|---|---|---|---|
| 제목+부제목 | 0.95 | 글자 bbox 가로 중앙 → (1366, 55) | 크기 줄이지 말 것 |
| 오른쪽 문구 | 0.85 | 오른쪽 위(1430,70) → (2702, 40) | 그림자 0.4 |
| 왼쪽 문구 | 0.85 | 왼쪽 아래(80,1795) → (30, 1928) | 그림자 0.4 |
| 라이선스 | 0.76 | 글자 bbox 가운데 아래 → (1366, 2003) | 그림자 0.35 |

```python
tb, sb = bbox(title), bbox(sub)
bcx = (min(tb[0], sb[0]) + max(tb[2], sb[2])) / 2      # 실제 글자 폭 기준 중앙
c = place(c, title, 0.95, (bcx, tb[1]), (CW / 2, 55))
c = place(c, sub,   0.95, (bcx, tb[1]), (CW / 2, 55))   # 같은 변환 → 제목과의 상대 위치 유지
c = place(c, right, 0.85, (1430, 70), (CW - 30, 40), shadow=0.4)
c = place(c, left,  0.85, (80, 1795), (30, CH - 120), shadow=0.4)
lb = bbox(lic)
c = place(c, lic, 0.76, ((lb[0] + lb[2]) / 2, lb[3]), (CW / 2, CH - 45), shadow=0.35)
```

---

## 5. 이번에 생긴 문제와 해결법

| 증상 | 원인 | 해결 |
|---|---|---|
| 지팡이 옆에 가로 빛줄기가 떠 있음 | 제목을 키울 때 마스크에 지평선 빛이 같이 잡혀 확대됨 | 제목 레이어에서 지평선 근처 영역 제외 |
| 지평선이 두 줄 | 블렌딩 경계가 도시 위 | 경계를 지평선 위 하늘로 올림 |
| 구름이 세로 직선으로 잘림 | 글씨 지울 때 구름까지 마스크에 포함 | 원래 포스터에서 엄격한 기준으로 검출, 박스는 글씨 열만 |
| 지운 자리에 글씨 잔상 | 글씨 주변 빛번짐이 남음 | 마스크 팽창(dilate) 9→13 |
| 부제목이 '가스트라에'로 보임 | 추출 box가 좁아 'ㅇ' 잘림 | box 왼쪽 여유 늘리기 |
| 'Dynamıs', 마침표 사라짐 | 잡티 제거 기준(min_area)이 커서 점까지 삭제 | min_area 2, 잡티는 drop_boxes로 |
| 세로 문구가 캐릭터와 겹침 | 레퍼런스 구도와 우리 구도가 다름 | 좌우 위치·자르기(cropx)·여백 조정, 약간 겹침은 허용 |
| 제목 오른쪽 끝이 지팡이에 닿음 | 그림을 옮긴 뒤 위치가 가까워짐 | 크기는 유지하고 제목을 살짝 위로(ty 70→55) |
| 업스케일 후 도시가 유화처럼 뭉개짐 | anime 모델 특성 | 일반 확대 15% 섞기 |

---

## 6. 최종 점검 체크리스트

- [ ] 오타: **아스트라에 + 오라티오**, **그러니 그대는 결국, / 나의 별(꿈)이었던 거다**, **사람의 꿈은 별에서부터 시작되었다。**
- [ ] 제목·라이선스가 실제 글자 폭 기준 가운데
- [ ] 지평선·잔여 빛줄기·글씨 잔상 없음 (지팡이 주변, 세로 문구 자리 확대해서 확인)
- [ ] 캐릭터와 글씨 겹침 최소 (약간은 허용)
- [ ] 별 잡티가 글씨 레이어에 안 섞였는지
- [ ] 라이선스 문구 위치 = 우리 포스터 위치
- [ ] 결과 크기: 휴대폰 1882×3344 / 아이패드 2732×2048

---

## 7. 코드

### 7-1. `upscale.py` (Real-ESRGAN anime 6B, CPU 타일 처리)

사용법: `python3 upscale.py 입력.png 출력_4배.png` (모델은 `models/anime.pth`)

```python
import sys, torch, torch.nn as nn, torch.nn.functional as F, numpy as np
from PIL import Image

class RDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__()
        s.conv1 = nn.Conv2d(nf, gc, 3, 1, 1); s.conv2 = nn.Conv2d(nf+gc, gc, 3, 1, 1)
        s.conv3 = nn.Conv2d(nf+2*gc, gc, 3, 1, 1); s.conv4 = nn.Conv2d(nf+3*gc, gc, 3, 1, 1)
        s.conv5 = nn.Conv2d(nf+4*gc, nf, 3, 1, 1); s.l = nn.LeakyReLU(0.2, True)
    def forward(s, x):
        x1 = s.l(s.conv1(x)); x2 = s.l(s.conv2(torch.cat((x, x1), 1)))
        x3 = s.l(s.conv3(torch.cat((x, x1, x2), 1))); x4 = s.l(s.conv4(torch.cat((x, x1, x2, x3), 1)))
        return s.conv5(torch.cat((x, x1, x2, x3, x4), 1)) * 0.2 + x

class RRDB(nn.Module):
    def __init__(s, nf, gc=32):
        super().__init__(); s.rdb1 = RDB(nf, gc); s.rdb2 = RDB(nf, gc); s.rdb3 = RDB(nf, gc)
    def forward(s, x): return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x

class RRDBNet(nn.Module):
    def __init__(s, nb=6, nf=64):
        super().__init__()
        s.conv_first = nn.Conv2d(3, nf, 3, 1, 1)
        s.body = nn.Sequential(*[RRDB(nf) for _ in range(nb)])
        s.conv_body = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_up1 = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_up2 = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_hr = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_last = nn.Conv2d(nf, 3, 3, 1, 1)
        s.l = nn.LeakyReLU(0.2, True)
    def forward(s, x):
        f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        f = s.l(s.conv_up1(F.interpolate(f, scale_factor=2, mode='nearest')))
        f = s.l(s.conv_up2(F.interpolate(f, scale_factor=2, mode='nearest')))
        return s.conv_last(s.l(s.conv_hr(f)))

m = RRDBNet()
sd = torch.load('models/anime.pth', map_location='cpu', weights_only=True)
m.load_state_dict(sd.get('params_ema', sd)); m.eval()
torch.set_num_threads(max(1, torch.get_num_threads()))

img = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32) / 255
H, W, _ = img.shape
out = np.zeros((H*4, W*4, 3), np.float32)
T, P = 256, 16
with torch.no_grad():
    for y in range(0, H, T):
        for x in range(0, W, T):
            y0, x0 = max(y-P, 0), max(x-P, 0); y1, x1 = min(y+T+P, H), min(x+T+P, W)
            t = torch.from_numpy(img[y0:y1, x0:x1].transpose(2, 0, 1))[None]
            o = m(t)[0].clamp(0, 1).numpy().transpose(1, 2, 0)
            ty, tx = (y-y0)*4, (x-x0)*4; h, w = min(T, H-y)*4, min(T, W-x)*4
            out[y*4:y*4+h, x*4:x*4+w] = o[ty:ty+h, tx:tx+w]
Image.fromarray((out*255+0.5).astype(np.uint8)).save(sys.argv[2])
print('done', out.shape)
```

### 7-2. `wallpaper_tools.py` (정렬·색 맞춤·글씨 추출/삭제/배치)

```python
"""Astrae Oratio wallpaper kit — reusable helpers.

All functions work on float32 RGB numpy arrays (0..255).
"""
import cv2
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
WHITE = np.array([247, 249, 251], np.float32)  # title/tagline text colour


def load(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.float32)


def save(arr, path):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path)


# ---------------------------------------------------------------- upscale blend
def blend_upscaled(ai_path, orig_path, size, ai_weight=0.85):
    """Mix the AI-upscaled image with a plain Lanczos upscale so texture stays natural."""
    ai = Image.open(ai_path).convert('RGB').resize(size, Image.LANCZOS)
    lz = Image.open(orig_path).convert('RGB').resize(size, Image.LANCZOS)
    return np.asarray(ai).astype(np.float32) * ai_weight + np.asarray(lz).astype(np.float32) * (1 - ai_weight)


# ---------------------------------------------------------------- registration
def register(src, dst, src_box=None, ratio=0.75, thresh=4.0):
    """Similarity transform (scale+rotation+shift) mapping src pixels onto dst, via SIFT + RANSAC.
    src_box=(x0,y0,x1,y1) limits keypoints to one region (e.g. one character)."""
    sift = cv2.SIFT_create(20000, contrastThreshold=0.02)
    g1 = cv2.cvtColor(np.clip(src, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    g2 = cv2.cvtColor(np.clip(dst, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    m1 = None
    if src_box:
        m1 = np.zeros_like(g1); x0, y0, x1, y1 = src_box; m1[y0:y1, x0:x1] = 255
    k1, d1 = sift.detectAndCompute(g1, m1)
    k2, d2 = sift.detectAndCompute(g2, None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < ratio * b.distance]
    p1 = np.float32([k1[a.queryIdx].pt for a in good]); p2 = np.float32([k2[a.trainIdx].pt for a in good])
    A, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=thresh, maxIters=20000)
    print(f'matches={len(good)} inliers={int(inl.sum())} scale={np.hypot(A[0,0], A[1,0]):.4f}')
    return A


def scale_affine(A, k):
    """Adapt a transform found at 1x to a canvas that is k times larger."""
    return A.astype(np.float64) * k  # dst is k x larger, src unchanged


def color_match(src, ref, mask, strength=0.7):
    """Shift src's Lab mean/std toward ref's, measured on mask. strength 0..1."""
    ls = cv2.cvtColor(np.clip(src, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    lr = cv2.cvtColor(np.clip(ref, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    for c in range(3):
        ms, ss = ls[..., c][mask].mean(), ls[..., c][mask].std()
        mr, sr = lr[..., c][mask].mean(), lr[..., c][mask].std()
        ls[..., c] = ls[..., c] * (1 - strength) + ((ls[..., c] - ms) * (sr / ss) + mr) * strength
    return cv2.cvtColor(np.clip(ls, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)


def vertical_feather(h, w, top, bottom, k=1.0, blur=3):
    """Alpha that ramps 0->1 over top=(y0,y1) and 1->0 over bottom=(y0,y1). Coords in 1x px, k = canvas scale."""
    y = np.arange(h, dtype=np.float32)[:, None] / k
    a = np.clip((y - top[0]) / (top[1] - top[0]), 0, 1) * np.clip((bottom[1] - y) / (bottom[1] - bottom[0]), 0, 1)
    a = np.repeat(a, w, 1)
    return cv2.GaussianBlur(a, (0, 0), blur)


# ---------------------------------------------------------------- text
def extract_text(img, box, kernel=25, thresh=40, min_bright=120, color=WHITE, pad=30):
    """Pull light text out of img inside box=(x0,y0,x1,y1) as an alpha matte.
    kernel: top-hat size, bigger than the thickest stroke (title ~45, small Korean ~21-25, license ~11-15).
    Returns dict(alpha, box=(X0,Y0)) — alpha is in img pixel coords starting at (X0,Y0)."""
    H, W, _ = img.shape
    x0, y0, x1, y1 = box
    X0, Y0, X1, Y1 = max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, W), min(y1 + pad, H)
    crop = img[Y0:Y1, X0:X1]; c8 = np.clip(crop, 0, 255).astype(np.uint8)
    th = cv2.morphologyEx(c8[..., 0], cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel, kernel)))
    inside = np.zeros(th.shape, bool); inside[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = True
    core = (th > thresh) & inside & (crop.min(2) > min_bright)
    m = cv2.dilate(core.astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
    bg = cv2.inpaint(cv2.cvtColor(c8, cv2.COLOR_RGB2BGR), m, 5, cv2.INPAINT_TELEA)
    bg = cv2.cvtColor(bg, cv2.COLOR_BGR2RGB).astype(np.float32)
    d = color - bg
    a = np.clip(((crop - bg) * d).sum(2) / np.maximum((d * d).sum(2), 1), 0, 1) * (m > 0)
    return dict(alpha=a.astype(np.float32), box=(X0, Y0))


def clean_specks(layer, min_area=15, keep_boxes=(), drop_boxes=()):
    """Remove stray stars/dots. keep_boxes protect tiny glyphs (e.g. ruby '꿈'); drop_boxes force-remove.
    Boxes are in source-image coords."""
    a = layer['alpha']; X0, Y0 = layer['box']
    num, lab, st, _ = cv2.connectedComponentsWithStats((a > 0.25).astype(np.uint8), connectivity=8)
    keep = np.zeros(num, bool)
    inside = lambda b, x, y: b[0] <= x <= b[2] and b[1] <= y <= b[3]
    for i in range(1, num):
        x, y, w, h, ar = st[i]; cx, cy = X0 + x + w / 2, Y0 + y + h / 2
        if any(inside(b, cx, cy) for b in drop_boxes):
            continue
        keep[i] = ar >= min_area or any(inside(b, cx, cy) for b in keep_boxes)
    layer['alpha'] = a * cv2.dilate(keep[lab].astype(np.uint8), np.ones((5, 5), np.uint8))
    return layer


def bbox(layer, th=0.3):
    """Tight bounding box of the glyphs, in source-image coords."""
    X0, Y0 = layer['box']; ys, xs = np.nonzero(layer['alpha'] > th)
    return X0 + xs.min(), Y0 + ys.min(), X0 + xs.max() + 1, Y0 + ys.max() + 1


def place(canvas, layer, s, anchor, target, color=WHITE, shadow=0.0):
    """Scale layer by s and paint it so source point `anchor` lands on canvas point `target`.
    shadow 0..1 adds a soft dark glow for legibility over bright city lights."""
    H, W, _ = canvas.shape; X0, Y0 = layer['box']
    M = np.float32([[s, 0, target[0] - (anchor[0] - X0) * s], [0, s, target[1] - (anchor[1] - Y0) * s]])
    a = np.clip(cv2.warpAffine(layer['alpha'], M, (W, H), flags=cv2.INTER_LANCZOS4), 0, 1)
    if shadow:
        sh = cv2.GaussianBlur(a, (0, 0), 6 * s + 2) * shadow
        canvas = canvas * (1 - sh[..., None]) + np.array([10, 15, 45], np.float32) * sh[..., None]
    return canvas * (1 - a[..., None]) + color * a[..., None]


def erase_text(img, box, detect_on=None, kernel=25, thresh=40, min_bright=110, dilate=13):
    """Remove old light text inside box by inpainting. Detect on a cleaner source (detect_on) when the
    area also contains clouds, so the clouds are not cut. Returns a new image."""
    out = img.copy(); x0, y0, x1, y1 = box
    c = np.clip(out[y0:y1, x0:x1], 0, 255).astype(np.uint8)
    src = c if detect_on is None else np.clip(detect_on[y0:y1, x0:x1], 0, 255).astype(np.uint8)
    th = cv2.morphologyEx(src[..., 0], cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel, kernel)))
    m = cv2.dilate(((th > thresh) & (src.min(2) > min_bright)).astype(np.uint8) * 255, np.ones((dilate, dilate), np.uint8))
    fill = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(c, cv2.COLOR_RGB2BGR), m, 7, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
    fill = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 2)
    mm = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2) / 255)[..., None]
    out[y0:y1, x0:x1] = c * (1 - mm) + fill * mm
    return out


def preview(arr, path, max_side=1400):
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); im.thumbnail((max_side, max_side), Image.LANCZOS); im.save(path)
```

### 7-3. `make_ipad.py` (아이패드 버전 전체, 이번 결과를 그대로 재현함)

```bash
python3 upscale.py input/art_original.webp out/art_up4.png
python3 upscale.py input/poster_phone.png out/poster_up4.png
python3 make_ipad.py out/art_up4.png input/art_original.webp input/poster_ref.jpg out/poster_up4.png input/poster_phone.png out/ipad.png
```

```python
"""iPad landscape wallpaper (2732x2048). Usage:
python3 make_ipad.py <art_up4.png> <art_original> <poster_ref.jpg> <poster_up4.png> <poster_phone.png> <out.png>
"""
import sys
from wallpaper_tools import *

art_up4, art_orig, ref_poster, poster_up4, poster_phone, out_path = sys.argv[1:7]
CW, CH = 2732, 2048
CROPX, CROPW = 131, 1973            # 4:3 crop of the 2104x1480 artwork (move CROPX to shift the art)

# 1) artwork: AI upscale (85%) + Lanczos (15%)
up = Image.open(art_up4); f = up.width // Image.open(art_orig).width
ai = up.crop((CROPX * f, 0, (CROPX + CROPW) * f, up.height)).resize((CW, CH), Image.LANCZOS)
lz = Image.open(art_orig).convert('RGB').crop((CROPX, 0, CROPX + CROPW, 1480)).resize((CW, CH), Image.LANCZOS)
c = np.asarray(ai.convert('RGB')).astype(np.float32) * 0.85 + np.asarray(lz).astype(np.float32) * 0.15

# 2) text from the clean reference poster
ref = load(ref_poster)
title = clean_specks(extract_text(ref, (215, 875, 1290, 1205), 45), 60)
sub = clean_specks(extract_text(ref, (918, 1208, 1282, 1266), 25), 6)
right = clean_specks(extract_text(ref, (1340, 70, 1430, 900), 25), 15)
left = clean_specks(extract_text(ref, (80, 1345, 240, 1795), 25), 15, keep_boxes=[(120, 1515, 152, 1548)])

# 3) license line from our own (upscaled) poster
ph = Image.open(poster_phone)
ours = blend_upscaled(poster_up4, poster_phone, (ph.width * 2, ph.height * 2))
lic = clean_specks(extract_text(ours, (565, 3185, 1325, 3235), 15, 45, pad=10), 2, drop_boxes=[(0, 0, 580, 3196)])

# 4) layout
tb, sb = bbox(title), bbox(sub)
bcx = (min(tb[0], sb[0]) + max(tb[2], sb[2])) / 2
c = place(c, title, 0.95, (bcx, tb[1]), (CW / 2, 55))
c = place(c, sub, 0.95, (bcx, tb[1]), (CW / 2, 55))
c = place(c, right, 0.85, (1430, 70), (CW - 30, 40), shadow=0.4)
c = place(c, left, 0.85, (80, 1795), (30, CH - 120), shadow=0.4)
lb = bbox(lic)
c = place(c, lic, 0.76, ((lb[0] + lb[2]) / 2, lb[3]), (CW / 2, CH - 45), shadow=0.35)

save(c, out_path)
preview(c, out_path.rsplit('.', 1)[0] + '_preview.png')
print('saved', out_path)
```
