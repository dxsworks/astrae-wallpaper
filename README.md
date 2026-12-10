# Astrae Oratio 배경화면 구성 (공개판)

Astrae Oratio 그림과 캐릭터로 아이폰·아이패드 배경화면을 만드는 팬 제작 도구다. 서버 없이 브라우저만으로 돈다. 로컬에서 쓰던 파이썬 툴(`tool_server.py` + `tool.html`)을 정적 사이트로 옮긴 것이다.

- 그림·캐릭터 고르기, 드래그·휠 위치 조정, 잠금화면(다섯 칸)·밀어 올릴 때·꺼진 화면(AOD) 구성
- 기울기·밀기·AOD 미리보기, 기기 화면(다이내믹 아일랜드·시계) 표시
- 기기 해상도 PNG 내보내기
- 효과가 들어간 배경화면 파일(.tendies) 내보내기: iOS 27(Erosion)용, iOS 26 이하(Nugget)용
- 구성은 브라우저 저장소(localStorage)에 저절로 저장

비영리 팬 제작물이다. 그림과 캐릭터의 권리는 권리자에게 있다(©Dynamis One Licensed to NC Corporation). 권리자 요청이 오면 바로 내린다(아래 "내리는 법").

## 구조

```
site/                 올라가는 것 전부. 빌드 단계 없음
  index.html          화면과 스타일
  guide.html          배경화면 적용 가이드 페이지. INSTALL_GUIDE.md를 읽어서 그린다
  INSTALL_GUIDE.md    가이드 본문(원본 툴의 가이드를 이 사이트에 맞게 고친 사본)
  js/app.js           화면 동작: 선택, 위치 조정, 구성, 미리보기, 내보내기, 저장
  js/sim.js           CAML 근사 렌더러(자이로 프로젝트 tools/sim_caml.py 이식). 캐릭터 미리보기에 쓴다
  js/caml.js          CAML 작성기와 구성 → 문서 조립(build.py Doc, make_tendies.py Dev·lens·assemble 이식)
  js/tendies.js       포장: 바이너리 plist 작성, iOS 27 식별자 처리(ios27_fix), zip
  assets/             그림·캐릭터·문구 레이어·템플릿. git에는 넣지 않는다(아래)
tools/
  extract_assets.py   site/assets 를 다시 뽑는다
  sync_guide.py       원본 툴의 적용 가이드를 가져와 사이트에 맞게 고친다
  serve.py            로컬 정적 서버(+ 확인용 파일 받기)
  compare_tendies.py  사이트가 만든 .tendies 를 파이썬 결과와 비교
```

캐릭터 장면(잠금화면의 기울기판, 밀어 올릴 때의 컷인)은 캐릭터마다 구도 계산이 달라서 자바스크립트로 다시 계산하지 않는다. `extract_assets.py`가 파이썬 코드(`make_tendies.tilt`, `make_tendies.cutin`)를 빈 문서에 돌려 나온 레이어와 바인딩을 `assets/char/<id>/<ph|pad>.json`에 담아 두고, 사이트는 레이어 번호만 밀어서 끼운다. 그림 구성(고정·렌티큘러), 문구 레이어, 밀어 올릴 때 그림, AOD는 자바스크립트가 직접 쓴다.

## 로컬에서 띄우기

```
python tools/serve.py        # http://127.0.0.1:8791/
```

`site/` 폴더를 아무 정적 서버로 열어도 된다. 파일을 직접 열면(file://) 모듈을 못 불러오니 서버가 하나는 있어야 한다.

## 자산 다시 뽑기

원본은 두 곳이고 둘 다 읽기만 한다.

- 로컬 배경화면 툴 폴더: `input/art_*.webp`, `out/tool/`(config.json, 문구 레이어 `ov_*`·`ova_*`, 썸네일, 캐릭터 이름)
- 자이로 프로젝트(`C:\project\gyro-wallpaper`): 캐릭터 프레임, 빌드 코드, .tendies 템플릿

```
python tools/extract_assets.py --tool "<배경화면 툴 폴더>" [--gyro C:\project\gyro-wallpaper] [--only CH10001_SUD ...]
```

전체는 15분쯤 걸린다. `--only`를 주면 그 캐릭터의 장면만 다시 만든다(그림·템플릿·설정은 매번 새로 쓴다). numpy, scipy, opencv, Pillow가 필요하다(원본 툴과 같다).

원본 툴에서 그림을 더하거나 문구 배치를 바꿨으면 그쪽에서 `python make_new.py overlays`를 먼저 돌린 뒤 이 스크립트를 다시 돌린다. `make_tendies.py`의 조립 방식이 바뀌면 `site/js/caml.js`도 같이 고쳐야 한다. 맞게 고쳤는지는 아래 비교로 본다.

지금 크기(2026-12-10): 475개 파일, 108MB. 그림 38MB, 캐릭터 18명 64MB, 문구 레이어 3MB. 가장 큰 파일은 `art/map.webp` 9.3MB다. 캐릭터 그림은 원본 PNG(캐릭터당 약 21MB)를 WebP 품질 92로 줄였고, 내보낼 때 브라우저가 다시 PNG로 바꿔 넣는다.

## 적용 가이드 다시 가져오기

가이드 원문은 로컬 툴 폴더의 `INSTALL_GUIDE.md`와 `guide.html`이다. 원문이 바뀌면 아래를 다시 돌린다.

```
python tools/sync_guide.py --tool "<배경화면 툴 폴더>"
```

로컬 툴 기준으로 적힌 곳(2-2·2-3장의 파일 만들기, 5장의 그림 한 장 만들기, 출력 폴더 이름)만 이 사이트의 방식으로 바꾸고 나머지는 원문 그대로 둔다. 바꿔 넣는 글은 스크립트 안에 있다. 원문에 로컬 전용 내용이 새로 생기면 스크립트가 멈추고 그 줄을 알려 준다.

## 확인: 파이썬 결과와 비교

사이트에서 구성을 만든 뒤 개발자 도구 콘솔에서 파일과 구성을 `out/`으로 보낸다(`tools/serve.py`로 띄웠을 때만 된다).

```js
const out = await astrae.build('ios27')        // 또는 'ios26'
await fetch('/_out/a.tendies', { method: 'POST', body: out.blob })
await fetch('/_out/a.json', { method: 'POST', body: JSON.stringify(astrae.layout()) })
```

```
python tools/compare_tendies.py --tool "<배경화면 툴 폴더>" --js out/a.tendies --layout out/a.json
```

세 가지를 본다. 파이썬 쪽 결과는 임시 폴더에 만들고, 원본 폴더에는 아무것도 쓰지 않는다.

1. 포장: 사이트의 main.caml과 PNG를 `build.py`의 포장 코드에 그대로 넣었을 때 zip 안 모든 파일이 바이트까지 같은가
2. 문서: 같은 구성으로 `make_tendies.assemble()`을 돌렸을 때 main.caml 글자가 같은가
3. 그림: 자산 이름과 픽셀 크기가 같은가, 픽셀 평균 차이는 얼마인가

2026-12-10에 네 구성으로 돌렸고 전부 통과했다. 그 뒤 원본 툴을 따라 아이패드의 꺼진 화면 칸을 숨겼다(아이패드에는 AOD가 없다). 표의 넷째 구성은 숨기기 전에 만든 것이다.

| 구성 | 파일 | main.caml | 그림 평균 차이(0~255) |
|---|---|---|---|
| 아이폰 iOS 27: 그림 3장 렌티큘러 + 밀기 그림 + AOD 그림(문구 포함) | 149개 일치 | 동일(레이어 528) | 최대 1.74 |
| 아이폰 iOS 27: 캐릭터 혼자 + 밀기 캐릭터 + AOD 캐릭터 | 96개 일치 | 동일(594) | 최대 1.19 |
| 아이패드 iOS 26: 그림 3장(-2·0·+2) + 밀기 캐릭터 + 문구 | 164개 일치 | 동일(590) | 최대 1.75 |
| 아이패드 iOS 27: 캐릭터 혼자 + 밀기 그림 + AOD 그림, 문구 끔 | 107개 일치 | 동일(730) | 최대 1.12 |

## 원본 툴과 다른 점

- AI 업스케일이 없다. 원본보다 큰 화면에 넣는 그림은 브라우저가 그냥 늘린다. 1184×832짜리 그림을 아이폰에 넣으면 약 3배 확대라 흐리다. 작은 그림을 미리 업스케일해서 `input/`에 넣어 두면 사이트 쪽은 고칠 것이 없다.
- 캐릭터 그림이 WebP(품질 92)를 거친다. 파이썬 결과와 평균 1 안팎 차이가 난다.
- 브라우저의 PNG 인코더가 덜 줄여서 .tendies가 파이썬보다 20~40% 크다(예: 16.6MB 대 11.9MB).
- 문구 색을 자동으로 고르는 그림(지도)에서, 파이썬은 밝기를 흐리게 한 뒤 판정하고 사이트는 픽셀마다 판정한다.
- 미리보기의 잠금화면 문구는 파일과 똑같이 흰 글자 레이어로 그린다. 원본 `tool.html`은 미리보기에서 지도 그림에 남색 글자를 보여 주지만 실제 파일은 흰 글자다. 사이트는 파일 쪽에 맞췄다. 그림 한 장을 PNG로 받을 때와 AOD 그림에는 자동 색이 들어간다.
- 캐릭터 미리보기를 미리 만든 그림 7장이 아니라 실제 장면(CAML)을 그려서 보여 준다. 잠금화면에 캐릭터를 두고 기울이면 파일과 같은 띠·글자 움직임이 나온다.
- 저장 버튼이 없다. 바꿀 때마다 저장된다.

## 남은 것, 확인하지 못한 것

- **실기기 적용은 확인하지 못했다.** 이 사이트가 만든 파일도, 비교 대상인 파이썬 결과도 Erosion·Nugget으로 실제 기기에 넣어 본 기록이 없다(자이로 프로젝트 README에도 실기기 미확인으로 적혀 있다). 확인한 것은 파이썬 결과와 구조가 같다는 것까지다.
- Chromium에서만 확인했다. Safari와 Firefox는 돌려 보지 않았다. `CompressionStream('deflate-raw')`가 없는 브라우저에서는 zip을 압축 없이 담는다(파일은 유효하다).
- 휴대폰 화면에서 배치는 맞췄지만 손가락 두 개로 확대하는 동작은 없다. 확대는 슬라이더로 한다.
- 아이패드는 가로 화면만 미리본다.
- 캐릭터 한 명을 고르면 그림 10장쯤(1.5MB)을 받고, 풀면 100MB쯤 메모리를 쓴다. 화면이나 구성에 없는 캐릭터는 바로 버린다.

## 배포 순서 (아직 하지 않았다)

포트폴리오(dxsworks.com)는 Railway에 올라가 있고, 도메인의 네임서버는 Cloudflare다. 그래서 **Cloudflare Pages에 직접 올리고 서브도메인을 붙이는 방법**을 추천한다. 같은 Cloudflare 계정이라 DNS 레코드를 따로 만들 필요가 없고, 무료이고, 포트폴리오 서비스와 완전히 분리된다. 저장소를 GitHub에 올리지 않아도 배포된다.

1. Cloudflare 로그인: `npx wrangler login`
2. 프로젝트 만들기: `npx wrangler pages project create astrae-wallpaper --production-branch main`
3. 올리기: `npx wrangler pages deploy site --project-name astrae-wallpaper`
   - `*.pages.dev` 주소가 나온다. 여기서 먼저 열어 본다.
4. 서브도메인 붙이기: Cloudflare 대시보드 → Workers & Pages → astrae-wallpaper → Custom domains → 원하는 주소(예: `astrae.dxsworks.com`) 입력. CNAME이 자동으로 생긴다.
5. `site/index.html` 아래쪽의 삭제 요청 연락처(지금은 Gmail 주소)가 맞는지 확인한다.

Railway에도 올릴 수 있다. 다만 정적 파일을 내줄 서버(Caddy 등)를 서비스로 하나 더 띄워야 하고, 그림 108MB를 저장소나 이미지에 넣어야 하고, 켜 둔 만큼 사용료가 나간다. 서브도메인은 Railway가 알려 주는 주소로 Cloudflare에 CNAME을 직접 추가한다.

Pages 무료 한도는 파일 2만 개, 파일 하나에 25MiB다(올리기 전에 Cloudflare 문서에서 한 번 더 확인). 지금은 475개, 최대 9.3MB라 걸리지 않는다.

자산을 고친 뒤에는 3번만 다시 한다.

### git과 자산

`site/assets/`는 `.gitignore`에 넣어 두었다. 108MB의 그림이 저장소 기록에 남으면 저장소를 공개했을 때 내리기가 어려워지기 때문이다. 자산은 이 PC에서 `extract_assets.py`로 다시 만들 수 있다. 다른 기기에서도 배포하려면 `.gitignore`에서 그 줄을 빼고 비공개 저장소에 올리면 된다(파일 하나가 100MB를 넘지 않아 GitHub 제한에는 걸리지 않는다).

## 내리는 법

- 전부 내리기: Cloudflare 대시보드에서 Custom domain을 지우고 Pages 프로젝트를 삭제한다. 바로 반영된다.
- 그림 하나만 내리기: `site/assets/config.json`의 `arts`(캐릭터는 `chars`)에서 그 항목을 지우고 해당 파일(`art/<id>.webp`, `thumb/<id>.jpg`, `char/<id>/`)을 지운 뒤 다시 올린다. 원본 툴에서 지우고 `extract_assets.py`를 다시 돌려도 된다.
