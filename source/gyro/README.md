# 기울이면 바뀌는 잠금화면 (자이로 .tendies)

2026-12-07 밤에 만든 실험용 배경화면 묶음. 폰 연결은 아직 안 했다. 아래 순서대로 테스트하면 된다.

## 먼저 알아야 할 것: 내 폰은 iOS 27.2.1

| 도구 | 27.2.1 | 근거 |
|---|---|---|
| **Erosion v0.3.1** (jailbreakdotparty) | **됨** (27.0~27.2.1, 27.3 beta 1) | 공식 README. `worse_query` 샌드박스 탈출 사용, 27.3 beta 2에서 막힘 |
| Nugget v7.4.1 | 안 됨. 쓰면 데이터 손실 위험 | 공식 릴리스 노트 "iOS 27 is NOT currently supported" |
| AirCard-iOS v1.3.2 | 안 됨 (27.2 beta 3부터 막힘) | 공식 README 호환표, 이슈 #95 "27.2.1에서 안 됨" |
| Placard v2.0.3 | 아직 27.2 미지원 | 이슈 #18 "언제 27.2 지원?" 열려 있음 |

- **iOS를 업데이트하지 말 것.** 27.3(beta 2부터)으로 올리면 Erosion도 안 된다. 자동 업데이트를 꺼 두자(설정 → 일반 → 소프트웨어 업데이트 → 자동 업데이트).
- Erosion은 폰에 설치하는 앱이라 Nugget처럼 매번 컴퓨터에 연결할 필요는 없다. 대신 처음 한 번 사이드로드(SideStore, Impactor 같은 도구로 내 Apple ID로 서명)해야 한다. 공식 릴리스 노트가 기업용 인증서보다 내 Apple ID 서명을 권한다. 무료 Apple ID로 서명하면 7일마다 다시 서명해야 한다.
- Erosion 소스(PBHandler.swift)를 확인해 보니 .tendies 안의 descriptor 폴더를 통째로 옮기고 ID만 바꾼다. 그래서 숨김 파일(iOS 27 수정에 필요한 옵션 파일)도 지워지지 않는다. 다만 압축을 풀 때도 숨김 파일이 유지되는지는 실기기에서 확인해야 한다.

### iOS 27용 파일 (out/ios27/)

iOS 27에서는 배경화면 폴더 이름에 `Clownfish`가 들어가고 렌더링 설정에서 모션 효과가 켜져 있어야 깊이 효과와 자이로가 동작한다고 한다. tendies-wallpaper-skill(MIT)이 실기기로 검증한 수정을 `build.py`의 `ios27_fix()`로 옮겨 왔다. 템플릿 파일이 그 저장소의 템플릿과 바이트 단위로 같은 것도 확인했다.

- `out/ios26/`: Nugget용(iOS 26 이하)
- `out/ios27/`: Erosion용. **27.2.1에서는 이쪽을 쓴다.**

## 테스트 파일 (out/)

`python build.py`로 다시 만든다. 그림 미리보기는 `out/preview.html`(근사치: 실제 폰 렌더링과 다를 수 있음).

렌티큘러 = 카드는 그대로 있고, 기울이는 각도에 따라 같은 자리의 그림이 바뀌는 것. 회전하는 방식은 뺐다.

| 파일 | 무엇을 확인하나 | 기대 동작 |
|---|---|---|
| 01_gyro_check | 설치 경로 자체가 되는지 (검증된 위치 이동 방식) | 기울이면 카드가 좌우·상하로 살짝 움직임 |
| **02_lenticular_strips** | **본 결과물.** 위치 이동만 써서 만든 렌티큘러 + 잠금 해제 변화 | 가운데=웃음, 왼쪽으로 기울이면 윙크, 오른쪽이면 놀람. 바뀌는 순간에만 세로 줄무늬, 위에 빛 띠가 지나감. 위로 밀어 잠금을 풀면 카드가 작아지며 내려가고 배경이 어두워짐 |
| 03_lenticular_fade | 투명도로 만든 렌티큘러 | 02와 같은 순서로 바뀌되 줄무늬 없이 겹쳐서 전환. 04가 될 때만 동작 |
| 04_probe_opacity | 기울기 → 투명도 바인딩이 되는지 | 왼쪽 빨강, 오른쪽 파랑, 가운데 보라 |
| 05_planB_slide_character | 플랜 B: 앞 그림이 옆으로 밀려남 | 앞 그림이 밀려나며 뒤 그림이 드러남 |

권장 순서: 01 → 02 → 04(되면 03). 01이 안 움직이면 나머지도 의미가 없으니 설치 쪽부터 본다.

### 02가 어떻게 그림을 바꾸나

기울기에 묶을 수 있는 게 사실상 위치 이동뿐이라, 위치 이동만으로 그림이 바뀌게 했다.
- 바닥에 가운데 그림 한 장을 깐다.
- 왼쪽·오른쪽 그림은 4pt 폭 세로 조각 70개로 자른다. 조각은 화면에서 움직이지 않는다.
- 조각마다 좁은 창(잘라내기 영역)이 있고, 기울이면 이 창만 미끄러진다. 바깥 레이어는 +d, 안쪽 레이어는 -d만큼 움직여서 그림은 제자리에 두고 창만 옮기는 구조다.
- 창이 조각을 다 덮으면 그 그림이 보이고, 70개가 동시에 움직이니 카드 전체가 한 번에 바뀐다. 바뀌는 중간에는 조각마다 옛 그림과 새 그림이 반씩 보여서 실제 렌티큘러처럼 줄무늬가 진다.
- 잠금 해제 변화는 자이로와 다른 설정(`wallpaperPropertyGroups`의 v_lock/v_home/v_sleep)이다. 자이로가 걸린 레이어와 겹치지 않게 바깥 `Unlock Stage` 레이어에만 걸었다.
- 레이어 569개, 자이로 바인딩 281개다. 폰에서 버벅이면 `LENS_W`를 6~8로 키워서 줄인다.

## 확인된 것 / 추측인 것

확인됨(문서·소스·예제 파일에서 직접 봄)
- 자이로 바인딩 위치: `wallpaper.ca/main.caml` 루트 레이어의 `<style>` 안 `wallpaperParallaxGroups` 배열. 사전 하나가 `axis`(x=좌우, y=상하), `keyPath`, `layerName`, `mapMinTo`/`mapMaxTo`, `view`(Background/Floating)를 가진다. `Wallpaper.plist`에 `wantsDeviceMotion = true`, 타입은 `ParameterizedCA`.
- 레이어는 이름으로 찾는다. 이름이 겹치면 안 된다.
- CAPlayground 편집기는 자이로 keyPath로 `position.x/y`, `transform.translation.x/y`, `transform.rotation.x/y/z`, `anchorPoint.x/y`를 고를 수 있다(회전은 라디안). 투명도(opacity)는 자이로 목록에 없다.
- CAPlayground 공개 예제 중 자이로가 실기기에서 쓰이는 건 전부 위치 이동(translation/position)이다.
- 예제 Emoji_3D는 `transform.rotation.y = 3.14159`로 카드를 뒤집는다. 다만 기울기가 아니라 잠금 해제 상태 전환(wallpaperPropertyGroups)에 걸려 있다.
- tendies-wallpaper-skill 문서: 3개 .ca로 나뉜 LayeredAnimation 형식은 iOS 27에서 자이로가 빠진다. 상태 전환으로 opacity를 바꾸는 건 실기기 검증됨.

추측(실기기 확인 필요)
- 02처럼 레이어·바인딩이 수백 개여도 PosterBoard가 무리 없이 그리는지. 공개 예제 중 최대는 Emoji_3D의 바인딩 163개다.
- 잘라내기 영역(masksToBounds) 안에 넣은 레이어에도 자이로가 먹는지. 01과 05 구조로 비교할 수 있다.
- 기울기에 `opacity`를 묶을 수 있는지 → 04로 확인. 편집기 목록에 없어서 안 될 가능성이 더 높다고 본다. 03은 0~1을 벗어난 값이 잘려 적용된다는 가정까지 깔고 있다.
- 왼쪽으로 기울일 때가 `mapMinTo`인지. 반대면 윙크와 놀람의 자리만 바뀐다.
- 기울기 1(끝)이 실제로 몇 도인지, 들고 있으면 중심이 다시 돌아오는지(iOS 시차 효과는 보통 서서히 원위치됨). 렌티큘러처럼 "움직일 때 바뀌는" 느낌이 될 가능성이 높다.
- `productTypes`가 템플릿에서 `iPhone18,3` 하나다(CAPlayground 예제 그대로). Nugget 7.3.1 노트에 26.4에서 기기별 검사 때문에 descriptor가 안 먹는 경우가 언급돼 있다. 안 되면 여기를 내 기종 값으로 바꿔 볼 것.

## 값 정리 (build.py 맨 위)

| 값 | 기본 | 의미 / 바꿔 볼 방향 |
|---|---|---|
| `LENS_W` | 4pt | 렌티큘러 줄 폭. 작을수록 줄이 곱지만 레이어가 늘어남(폭 280pt ÷ LENS_W × 8개) |
| `LENS_SWITCH` | 1/3 | 기울기가 이만큼 넘어가면 옆 그림이 나타나기 시작 (0=가운데, 1=끝) |
| `LENS_SPAN` | 0.25 | 전환에 걸리는 기울기 폭. 작을수록 딱 끊어지듯 바뀜 |
| `SHEEN_RANGE` | 220pt | 빛 띠가 움직이는 거리 |
| `HOME_SCALE`, `HOME_DROP` | 0.78, 90pt | 잠금 해제(홈 화면)에서 카드 크기와 내려가는 거리. 위로 미는 만큼 비례해서 바뀜 |
| `HOME_DIM`, `SLEEP_DIM` | 0.4, 0.6 | 홈 화면 / 꺼진 화면 표시(AOD)에서 배경을 어둡게 하는 정도 |
| `FADE_EDGE`, `FADE_SPAN` | 0.2, 0.25 | 03(투명도판) 전환 시작점과 폭 |
| `SLIDE_RANGE` | 340pt | 플랜 B에서 앞 그림이 밀려나는 거리. 카드 폭(280)보다 커야 끝에서 다 빠짐 |
| `FEATHER` | 60pt | 플랜 B 경계 부드러움 폭 |
| `CARD_X, CARD_Y` | 195, 350 | 카드 중심(아래에서 위로 잰 pt). 화면 위에서 494pt, 카드 윗변 약 304pt로 시계 아래 |
| `LENS_ARTS` | 윙크/웃음/놀람 | 왼쪽·가운데·오른쪽 그림. 내 그림으로 바꿀 땐 `lens_arts()`가 280×380pt(@3x 840×1140px) 이미지를 돌려주게 고치면 됨 |

## 적용하는 날 직접 할 일 (iOS 27.2.1, Erosion)

1. 아이폰 전체 백업. Erosion README도 데이터 손실 가능성을 경고한다.
2. 자동 업데이트 끄기.
3. Erosion 설치(사이드로드). PC 준비는 끝나 있다(2026-12-07): iTunes 12.13.12.3과 Apple Mobile Device Support(드라이버, 서비스 실행 중) 설치, 아래 두 파일은 공식 릴리스에서 받아 SHA-256 일치 확인.
   - `tools/Impactor/Impactor-windows-x86_64-portable.exe` (claration/impactor v2.7.3)
   - `tools/Erosion/Erosion_v0.3.1.ipa` (jailbreakdotparty/Erosion 0.3.1)
   1. 아이폰을 USB로 연결하고, 잠금을 푼 뒤 "이 컴퓨터를 신뢰" → 암호 입력.
   2. Impactor 실행 → Apple ID로 로그인(내가 직접 입력. 무료 계정이면 7일마다 재서명, 앱 3개까지).
   3. Erosion_v0.3.1.ipa를 Impactor 창에 끌어다 놓고 설치.
   4. 아이폰: 설정 → 개인정보 보호 및 보안 → 개발자 모드 켜기 → 재시작 → 켜기 확인.
   5. 앱이 "신뢰하지 않는 개발자"로 안 열리면: 설정 → 일반 → VPN 및 기기 관리 → 내 Apple ID → 신뢰.
4. `out/ios27/01_gyro_check.tendies`를 폰으로 옮기기(AirDrop, iCloud Drive 등).
5. Erosion → Custom Wallpapers → Import .tendies → 01 선택 → 적용. 배경화면 목록에 안 보이면 앱의 Reset Collections를 쓴다(README FAQ).
6. 잠금화면 길게 눌러 새 배경화면 선택 → 기울여 보기. 01이 움직이면 02 → 04 순서로. 결과를 번호별로 알려주면 다음 단계로 간다.
7. Erosion README에는 '나의 iPhone 찾기'를 끄라는 말이 없다. 백업 복원 방식을 쓰는 Nugget과 달리 폰 안에서 파일을 쓰는 방식이라 필요 없을 것으로 본다(추측). 혹시 끄게 되면 끝나고 꼭 다시 켠다.

(iOS 26 기기에서는 Nugget: Apple Devices 앱 설치 → USB 연결·신뢰 → `tools/Nugget/Nugget/Nugget.exe` → PosterBoard에 `out/ios26/` 파일 추가. 이때는 '나의 iPhone 찾기'를 끄고, 끝나면 다시 켠다.)

## 출처
- Nugget: https://github.com/leminlimez/Nugget (릴리스 v7.4.1, documentation.md)
- CAPlayground: https://github.com/CAPlayground/CAPlayground (GyroTab.tsx, serializeLayer.ts)
- 예제/템플릿: https://github.com/CAPlayground/wallpapers (Gyro_Parallax_3D, Emoji_3D 등)
- tendies-wallpaper-skill: https://github.com/iceorange-dev/tendies-wallpaper-skill
- AirCard-iOS: https://github.com/Mak5er/AirCard-iOS · Placard: https://github.com/frs0n/placard
- Erosion: https://github.com/jailbreakdotparty/Erosion · worse_query: https://github.com/forcequitOS/worse_query

## 타카나 에린 SUD intro 배경화면 (out_erin/)

원본: Astrae 뷰어의 CH10001_SUD Spine 데이터(4.2). `sources/CH10001_SUD/`에 받아 두고 `tools/spine/render.html`(같은 버전 런타임)로 레이어별로 렌더했다. 게임 원본 그림이라 개인 배경화면으로만 쓰고 배포하지 않는다.

| 파일 | 동작 |
|---|---|
| erin_wake | 꽉 찬 얼굴 클로즈업 고정. 꺼진 화면(잠자기)에선 눈 감음 → 화면 켜면 눈 뜸 |
| erin_unlock | 화면을 꽉 채우는 크기 고정(아이폰은 클로즈업과 같음). 잠금화면에선 눈 감음 → 위로 미는 만큼 intro 3초까지 진행 |
| erin_tilt | 클로즈업 고정, 가운데는 눈 감음, 기울이면 눈 뜬 그림(렌티큘러 줄무늬 방식) |

- intro 시간 0 / 0.6 / 0.9 / 1.5초 네 장면을 진행도(잠금 해제 정도 또는 잠자기→잠금)에 따라 차례로 겹쳐 바꾼다. 새 장면이 위에서 다 나타난 뒤 옛 장면이 밑에서 빠지는 순서라 중간에 비쳐 보이지 않는다.
- 줌은 장면 그룹(`Erin Scene`)의 position/scale 상태값, 반짝이와 장면 전체에는 작은 기울기 시차.
- 캐릭터는 클로즈업에서 보이는 가운데 부분만 0.75px/unit 고해상도 타일, 나머지는 0.35. 이미지 메모리 약 57MB(tilt 34MB).
- 추측: 투명도 상태값이 0 아래로 내려가도 0으로 잘린다고 가정했다(1 위는 검증됨). 잠자기→잠금 전환이 AOD 없는 기종에서도 보이는지 모름. 기울기는 크기 조절을 못 해서 tilt판에는 줌이 없다.
- 확인 도구: `python tools/sim_caml.py <main.caml> <assets> --from lock --to home --u 0 .5 1` (근사 렌더러), 미리보기 `out_erin/preview_unlock.gif`, `preview_tilt.gif`.

### 아이패드판 (erin_ipad_wake, erin_ipad_unlock)

- 줌은 모두 뺐다(사용자 요청): wake는 꽉 찬 클로즈업 고정, unlock은 화면을 꽉 채우는 크기(`fixed="F"`) 고정. 아이패드 F는 카드 높이를 11인치 가로 화면 높이에 맞춘 것.
- intro는 0 / 0.6 / 0.9 / 1.8 / 3초 다섯 장면을 쓴다(눈 뜨기 → 입 벌림과 땋은 머리 흔들림 → 정리).
- 화면이 카드보다 길면(아이패드 세로, 아이폰) 위는 배경 윗줄 색, 아래는 카드 맨 아랫줄(코트) 색을 늘여 채운다(`Erin BG Ext`, `Erin Bottom Ext`). 줌 코드는 `scene_intro(..., fixed=None)`으로 남아 있다.
- 카드 밖으로 삐져나온 부분(오른쪽 땋은 머리 끝, 아래 붉은 테두리, 카드 밖 반짝이)은 `Erin Card` 레이어(masksToBounds)로 잘라낸다. 범위는 `CARD`.
- 전체 카드 고정판의 아이패드 캐릭터는 0.5px/unit 한 장(`erin_chr_full50_t*`)을 쓴다. 이미지 메모리는 다섯 장면 기준 아이폰·아이패드 모두 약 66MB.
- 원본 배경은 시계 높이쯤에서 끝나서, 배경 맨 윗줄 색을 위로 늘인 확장 레이어(`Erin BG Ext`)로 화면 끝까지 채운다. 줌아웃하는 버전에서는 줌아웃하는 동안 이 확장이 사라져 원래 카드 모양이 된다.

- 캔버스는 1376×1376 정사각형 하나. PosterBoard가 화면 비율에 맞춰 가운데를 채워 보여 주니, 가로에선 가운데 가로띠, 세로에선 가운데 세로띠가 보인다.
- 눈 뜬 상태(B): 일러스트 폭 85%, 아래 16.5% 높이에 붙여서 가로 화면에서 시계 자리를 비웠다. 눈 감은 상태(A): 일러스트 높이 = 캔버스 높이, 머리 위를 캔버스 위에서 28.5% 아래로.
- 캐릭터 고해상도 타일은 0.6px/unit(A에서 약 1.5배 확대), 이미지 메모리 약 69MB.
- `productTypes`에 최근 아이패드 기종 값(iPad12,1~iPad16,6)을 추가했다. PosterBoard가 이걸로 걸러내는지는 모름.
- 로컬 미리보기: `.claude/launch.json`의 `spine` 서버(포트 8780)를 띄우고 http://localhost:8780/tools/caml_viewer.html 을 연다. main.caml을 직접 읽어 그리는 뷰어라 기기(아이폰/아이패드 가로·세로), 잠금 해제 진행도, 기울기, 시계 위치를 바꿔 볼 수 있다.

아이패드에 넣을 수 있는지 근거
- 확인: Erosion README가 iOS/iPadOS 27.0~27.2.1을 지원한다고 적었고, PosterBoard 가져오기 코드에 아이패드 전용 분기가 없다.
- 확인: CAPlayground 카탈로그의 "Arima Kana (ipad 9)" 배경화면은 아이폰 이름 템플릿(7400.WWDC_2022-390w-844h@3x~iphone)을 그대로 쓰고 캔버스만 2160×1620이다. 아이패드 전용 메타데이터가 따로 필요 없다는 뜻.
- 확인: Placard 이슈 #21에 iPad Pro 사용자가 쓰고 있다는 기록이 있다.
- 미확인: 우리 형식(ParameterizedCA + Clownfish)이 iPadOS 27에서 자이로·상태 전환까지 되는지, productTypes 검사, 아이패드 가로 잠금화면 시계 위치(Apple 문서에는 가로에서 위젯이 왼쪽에 온다는 것만 있음).

### 컷인 띠 (눈 뜬 뒤)

- 핸드폰 배치(`PHONE_LAYOUT`, 환경변수 `ERIN_PHONE_LAYOUT`): 기본 `stack`은 "領地"를 눈 위, "宣言"을 눈 아래에 글자 크기는 폭 72% 기준(`STACK_W`), 두 글자는 화면 폭 92%에 걸치게 좌우로 벌려(`STACK_SPAN`) 쌓고 영문 줄을 맨 아래에 둔다(띠가 화면의 60%쯤). `row`는 게임과 같은 한 줄 배치(글자가 작음).

- 타이밍(진행 0~1): 눈 뜨기 0.13~0.21, 띠 0.30부터 들어와 0.60(`DONE`)에 제자리, 글자·흰 반짝이 0.55~0.60. 0.60 이후로는 완성된 모습 그대로 유지된다. intro 다섯 장면도 0.57까지로 당겼다(`FRAME_AT`).
- 위치 상태값은 0~1 전체에서 선형으로만 변해서 "0.6에 도착 후 정지"가 안 된다. 그래서 띠를 둘로 나눴다: 움직이는 띠(`... Move`, 0.6까지만 보임)와 제자리에 고정된 띠(0.6부터 보임). 둘의 교대는 폭 0.002짜리 급한 투명도 경사(`SNAP`)로 한다. 투명도가 0~1 밖에서 잘린다는 가정에 기댄다.

- 진행 0.30부터 끝(1)까지 위·아래에서 검은 띠가 밀려 들어와 눈 주변만 가로 띠로 남긴다. 띠 안쪽 가장자리는 찢어진 흰 종이 모양(`torn_edge`, 절차 생성)이다. 그림 크기는 그대로고 위아래만 검게 가린다.
- 띠와 글자 배치는 게임 스크린샷(`sources/dominion_reference.webp`, 폭 2000px)에서 잰 값 그대로다: 띠 비율 2000:525(`BAND_ASPECT`), 흰 선 중심 y 208/733, 한자 4자와 영문 글자 하나하나의 위치. 띠는 눈높이(`BAND_CENTER_U`)를 가운데로 한다. 아이폰은 폭이 좁아 띠만 1.6배 높게 잡는다(`PHONE_BAND`).
- 흰 선과 흰 반짝이는 게임 공용 틀 Spine `Battle_Dominion_frame`(`sources/Battle_Dominion_frame/`)을 1초 시점으로 렌더한 것(`frames/dominion_lines_t1`, `dominion_stars_t1`)을 게임과 같은 배율로 쓴다.
- 글자는 사용자가 직접 누끼 딴 게임 글자(`sources/dominion_cutout_user.webp`, RGBA 1941×512)를 `python tools/extract_title.py cutout`으로 가공한 `sources/dominion_lettering.png`: 스크린샷 좌표로 옮기고(ref_x = 1.013x + 2.4, ref_y = 1.003y + 214.7), 틀이 따로 그리는 반짝이·생성 도구 워터마크를 지우고, 글자와 얇은 외곽선 사이에 게임처럼 어두운 반투명 판(0.20)을 깔았다. 글자는 원본 흰색과 순백의 중간(`fill_white=0.5`), 불투명도는 한자 1.0(`fill_alpha`)·영문 줄 0.90(`sub_alpha`), 외곽선은 원본 농도 그대로. 이전 방식(`clean`: 다시 그린 글자 이미지 가공)은 예비용으로 남아 있다.
- 띠는 캔버스 기준이라 아이패드는 가로·세로 모두 같은 높이에 띠가 생긴다. 시계는 위쪽 검은 영역에 온다.
- `scene_intro(..., banner=False)`로 끌 수 있다.

### 기울이면 컷인 (erin_tilt, erin_ipad_tilt)

- 좌우 기울기 크기(|t|, 0~1)에 따라: 눈 뜨기 0.12~0.30(렌티큘러 줄무늬), 띠 0.30~0.70, 글자·흰 반짝이 0.55~0.70(제자리에서 서서히 나타남). 그 뒤로는 완성된 모습 유지. 값은 `T_EYE`, `T_BAR`, `T_TEXT`.
- 기울기에는 위치 이동만 묶는다. 멈춤은 잘라내기로 만든다: 띠는 고정된 잘라내기 영역 안에서 움직여 최종 위치를 넘어가도 검은 면이 더 늘지 않고, 찢어진 흰 선은 띠와 같이 움직이는 창이 제자리의 선을 드러내는 식으로 남는다. 글자는 기울기를 투명도에 묶어 제자리에서 나타나게 했다(사용자 요청). 이 바인딩은 편집기에 없는 조합이라 실기기 미확인이고, 레이어 기본 투명도를 0으로 둬서 안 먹으면 글자만 안 나온다. 왼쪽·오른쪽 기울기용으로 각 효과가 두 벌씩 있다.
- 눈 감은 그림과 눈 뜬 그림은 잠금 해제판 장면(컷인 제외)을 `tools/sim_caml.py`로 진행 0과 1에서 그린 것(`flats()`, frames/에 캐시).
- 미확인: 잘라내기 영역 안 레이어에 자이로가 먹는지, 기울기 1이 실제로 몇 도인지, 가만히 들고 있으면 값이 가운데로 돌아오는지. 레이어 수는 아이폰 562개(자이로 276), 아이패드 730개(자이로 360).

## 전체 캐릭터 (out_all/)

- 뷰어의 캐릭터 일러스트(SUD) 18종 전부에 대해 아이폰·아이패드용 밀면/켜면/기울이면 6개씩 만들었다(총 108개, 약 1.2GB, ios27만). 목록과 설명은 `out_all/README.md`.
- 에린 전용(`build_erin.py`)과 달리 `build_all.py`는 손으로 나눈 레이어 대신 intro 다섯 시점을 통짜 그림으로 쓴다. 카드 범위는 BG 슬롯 경계, 눈높이는 눈동자 슬롯 위치로 자동으로 잡는다(`EYES`; CH10022는 얼굴 뼈 위치). intro 시점은 길이 대비 0 / 15 / 22.5 / 45 / 75%.
- 순서: `python tools/fetch_sud.py` → 렌더 페이지에서 `infoAll(labels)` → `python build_all.py plan` → 렌더 페이지에서 `renderPlan()` → `python build_all.py build`.
- 미확인: 캐릭터별 구도는 미리보기 한 장씩만 훑어봤다. 밝은 배경 캐릭터(CH10012, CH10018)는 흰 글자가 덜 또렷하다. 실기기 적용은 전부 미확인.
