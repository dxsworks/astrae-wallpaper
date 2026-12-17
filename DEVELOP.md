# 개발 메모

Astrae Oratio 일러스트·애니메이션·영지선언으로 아이폰·아이패드 배경화면을 만드는 팬 제작 도구다. 서버 없이 브라우저만으로 돈다. 로컬에서 쓰던 파이썬 툴(`tool_server.py` + `tool.html`)을 정적 사이트로 옮긴 것이다.

2026-12-11부터 배경화면을 만드는 화면은 이 사이트만 고친다. 로컬 툴 폴더는 그림, 문구 레이어, 캐릭터 장면, 가이드 원문을 대는 곳으로만 쓴다(`extract_assets.py`, `sync_guide.py`가 읽는다). 미리보기, 칸 수, 전환 방식 같은 화면 기능은 로컬 툴과 맞추지 않아서 둘이 다르다: 사이트는 잠금화면 3칸·부드러운 쓸기, 로컬 툴은 5칸·줄무늬 띠 쓸기다.

화면과 안내 문구의 이름: 정지 그림은 일러스트, 움직이는 그림(Spine VT)은 애니메이션, 캐릭터 장면은 영지선언이라고 부른다. 코드와 이 문서의 기술 설명에서는 그림·캐릭터라고 써도 된다.

- 일러스트·애니메이션·영지선언 고르기, 드래그·휠 위치 조정, 잠금화면(다섯 칸)·밀어 올릴 때·홈 화면·꺼진 화면(AOD) 구성
- 기울기·밀기·AOD 미리보기, 기기 화면(다이내믹 아일랜드·시계) 표시
- 기기 해상도 PNG 내보내기
- 효과가 들어간 배경화면 파일(.tendies) 내보내기: iOS 27(Erosion)용, iOS 26 이하(Nugget)용
- Android: 잠금화면·홈 화면 구성 파일(.zip) 내보내기와 그것을 읽는 라이브 배경화면 앱(아래 "Android 앱")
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
  stats.html          제작 통계 대시보드. 키를 아는 사람(사이트 주인)만 숫자를 본다
  assets/             그림·캐릭터·문구 레이어·템플릿. git에는 넣지 않는다(아래)
functions/            Cloudflare Pages Functions. 사이트에서 서버가 하는 일은 이것뿐이다
  api/made.js         POST /api/made: 내려받을 때 고른 그림·기종을 횟수로 센다
  api/stats.js        GET /api/stats: 대시보드에 줄 합계. x-stats-key 헤더가 STATS_KEY와 같아야 한다
wrangler.toml         Pages 설정: site/ 를 올리고, 횟수를 담는 D1(DB)을 묶는다
source/               사이트 자산의 원본. 코드만 git에 있고 그림·게임 파일·결과물은 이 PC에만 둔다(.gitignore)
  tool/               로컬 파이썬 툴(tool.html, tool_server.py, make_new.py, make_tendies.py), 가이드 원문
  gyro/               자이로 프로젝트: 캐릭터 프레임, 빌드 코드(build*.py), .tendies 템플릿
tools/
  extract_assets.py   site/assets 를 다시 뽑는다
  match_v.py          가로 그림이 핸드폰 세로판 어디에 들어 있는지 찾아 site/assets/vpair.json 에 적는다(세운 아이패드의 위아래 채움)
  sharp_thumbs.py     목록 썸네일을 큰 그림에서 2배(480px)로 다시 만든다. extract_assets.py·hd_art.py 뒤에 돌린다
  lite_art.py         미리보기용 반 크기 그림(assets/art_s)과 원래 크기(sizes.json)를 만든다. 그림을 바꾼 뒤 돌린다
  sync_guide.py       원본 툴의 적용 가이드를 가져와 사이트에 맞게 고친다
  serve.py            로컬 정적 서버(+ 확인용 파일 받기)
  compare_tendies.py  사이트가 만든 .tendies 를 파이썬 결과와 비교
```

캐릭터 장면(잠금화면의 기울기판, 밀어 올릴 때의 컷인)은 캐릭터마다 구도 계산이 달라서 자바스크립트로 다시 계산하지 않는다. `extract_assets.py`가 파이썬 코드(`make_tendies.tilt`, `make_tendies.cutin`)를 빈 문서에 돌려 나온 레이어와 바인딩을 `assets/char/<id>/<ph|pad>.json`에 담아 두고, 사이트는 레이어 번호만 밀어서 끼운다. 다만 잠금화면 기울기판은 불러올 때 `caml.js` `smooth()`가 두 가지를 바꾼다(2026-12-12): 눈 뜬 그림이 6pt 줄무늬로 갈려 들어오던 것을 화면 전체가 겹쳐 바뀌게 하고(기울기 폭 0.04, 그림 렌티큘러가 넘어가는 0.05~0.15 전체로 하면 눈이 겹쳐 보이는 게 너무 길었다. `site/char-drafts.html`에서 9가지를 비교해 골랐다), 컷인 검은 띠를 2.6배 빠르게 한다(전에는 `cfg.range` 0.31에 끝났다). 시점은 `TIMING`으로 기기마다 따로다: 아이폰·아이패드는 눈 0.12~0.16·띠 0.24, Android는 눈 0.06~0.10·띠 0.17(실기기에서 아이폰은 0.04~0.08·0.14가 너무 빨랐고 0.08~0.12·0.2도 빨랐다. Android는 0.04~0.08·0.14와 0.08~0.12·0.2의 중간이 맞았다). Android zip에는 Android 시점으로 만든 장면이 따로 들어간다. 띠가 빨라진 만큼 다 내려온 뒤에도 더 멀리 움직여서, 그대로면 아이폰 기울기 0.76쯤에서 검은 판과 찢긴 선의 창이 끝나 그림이 다시 보였다. 그래서 `smooth()`가 그 두 레이어를 띠 반대쪽으로 4배 길게 늘려 기울기 끝(1)까지 띠가 유지된다. 미리보기, 아이폰 파일, Android zip이 모두 이 결과를 쓴다. 그림 구성(고정·렌티큘러), 문구 레이어, 밀어 올릴 때 그림, AOD는 자바스크립트가 직접 쓴다.

## 데스크톱 프로그램

같은 사이트를 내 컴퓨터에서 띄우고, 웹 페이지가 못 하는 일 하나를 더한다: USB로 연결한 아이폰·아이패드와 이야기하기.

웹만으로 충분해서 공개하지 않는다(2026-12-11). 더하는 건 기기 상태 체크, Erosion에 넣는 값 읽기, Impactor·Erosion 받기뿐이고, 대신 큰 다운로드와 서명 없는 실행 파일 경고, Windows의 Apple 기기 드라이버가 따라온다. 코드는 남겨 둔다. 값을 Erosion이 못 찾는 경우는 적용 가이드의 pymobiledevice3 명령으로 해결한다.

### 구조


- `desktop/app.py`: `site/`를 127.0.0.1에서 서빙하고 자체 창(pywebview)에 띄운다. `GET /api/device`는 연결된 기기의 기종·iOS 버전(어느 파일이 필요한지), 개발자 모드, Erosion 설치 여부, Erosion Settings에 넣는 저장소 값(PosterBoard·Phone)을 돌려준다. `POST /api/device/send`는 만든 `.tendies`를 기기의 Erosion 폴더에 넣는다.
- `site/js/device.js`: 위 주소가 있을 때만, 배경화면 파일을 만든 뒤 기기에 넣는 단계를 창으로 띄운다. 공개 사이트에는 그 주소가 없어서 아무것도 안 보인다.
- `desktop/build.py`: PyInstaller로 `desktop/dist/AstraeWallpaper/`(실행 파일 + 그림)와 그 zip을 만든다. 깨끗한 venv에서 돌린다(파일 머리말).

Impactor 로그인(Apple ID), 기기로 파일 옮기기, Erosion 안에서 누르는 일은 프로그램이 대신하지 못한다. 기기에는 읽기만 한다. Erosion에 직접 써 넣는 방법은 시험해 봤지만 iOS가 Erosion 설정을 예전 값으로 되돌려 버려서 뺐다.

## Android 앱

`.tendies`는 iOS 전용이라 Android는 라이브 배경화면 앱(`android/`, Java, 의존성 없음)이 그린다. 앱은 그림을 담지 않고, 사이트가 만든 구성 파일을 불러온다. 그래서 그림을 바꿔도 앱을 다시 빌드하거나 올릴 필요가 없다.

- 사이트: 기기 탭에서 안드로이드·태블릿을 고르면 밀어 올릴 때·꺼진 화면 칸이 숨고, 캐릭터는 잠금화면에 못 넣는다. 배경화면 파일 만들기는 `app.js`의 `android()`로 `astrae_<기기>_android.zip`을 만든다: `manifest.json`(로컬 툴 `make_new.compose`와 같은 모양) + 잠금화면 그림 PNG(`normal<n>_<id>.png`) + 문구 레이어(`text.png`, .tendies와 같은 흰 글자) + 홈 그림(`home_<id>.png`). 통계에는 종류 `android`로 센다.
- Android 기종: 기기 탭이 2×2(아이폰·아이패드 / 안드로이드·태블릿, 태블릿은 안드로이드 태블릿)다(2026-12-12, 전에는 오른쪽 파일 메뉴의 `Android`). 안드로이드는 아이폰 구성을, 태블릿은 아이패드 구성을 그대로 Android 앱 파일로 만든다(`app.js` `andr` + `target`, `mt()`가 탭). 기종은 비율로만 고른다(`ANDROID`): 폰 19.5:9(1080×2340, 갤럭시 S·A), 20:9(1080×2400), 21:9(1080×2520), 패드 16:10(2560×1600), 3:2(2400×1600). 고해상도(QHD+) 폰은 따로 두지 않았다: 대부분 FHD+로 나오고, 앱이 1080 그림을 조금 키울 뿐이다. 그림과 문구 레이어가 고른 크기로 만들어지고, 화질·초당 장수도 탭마다 따로 기억한다. 폰 미리보기는 그 비율에 카메라 구멍, 덜 둥근 모서리, 시계 아래 날짜(One UI처럼)로 그린다. 앱은 그림을 화면에 꽉 차게 맞추고 넘치는 곳을 자르므로 비율이 같으면 미리보기와 같다(패드를 세로로 들면 가운데가 보인다). 새 크기의 문구 레이어(`text/ov_<iphone|ipad>_<WxH>.png`·`ova_`)는 로컬 툴 목록에 없어서 `extract_assets.py` `android_text()`가 툴의 `make_new.text_items`·`put`을 그 크기로 돌려 만든다(같은 방법으로 만든 1080×2340이 툴의 파일과 픽셀까지 같다). 크기를 바꾸면 `app.js` `ANDROID`와 `extract_assets.py` `ANDROID`를 같이 고친다. 접는 폰은 아래 "폴드".
- 폴드(2026-12-16): 안드로이드 탭의 기종 목록 끝에 `폴드`가 있고, 고르면 옆에 폴드 기종 목록(`#fold`, `app.js` `FOLD`: 이름, 접은 화면, 펼친 화면, 각 인치)이 뜬다. 두 화면을 따로 채운다(`#orient`가 접은 화면/펼친 화면 버튼이 된다, `fd` = 'c'/'m'). 구성 키는 접은 화면 `foldc`, 펼친 화면 `foldm`(세로로 긴 것: 핸드폰 그림·규칙), 폴드8처럼 가로로 넓은 펼친 화면은 `foldw`(태블릿 그림·규칙, `target` 'ipad'). 기종을 바꿔도 접은 화면 구성은 그대로 쓰고(자르는 비율만 다시 맞춤), 펼친 화면은 폴드8과 나머지가 따로다. 그림은 기종의 실제 해상도로 만든다. 문구 레이어는 `text/ov_fold_<WxH>.png`(`extract_assets.fold_text`: 좁은 접은 화면은 폰 배치, 폴드8 펼친 화면은 태블릿 배치, 그 사이 비율은 세운 태블릿 배치). 미리보기는 두 화면을 실제 크기 비율로 그리고, 펼친 화면에는 가운데 접힌 자국과 오른쪽 카메라 구멍을 그린다(`device()`의 `main`). 파일은 `astrae_fold_android.zip`: 펼친 화면이 기본, 접은 화면이 `portrait`(파일 `v_...`). 둘 다 가운데 칸이 차야 만들어진다. 앱 0.18부터 `LensWallpaper.shape()`가 세로/가로가 아니라 화면 비율에 가까운 쪽을 고른다: 폴드7까지와 울트라는 두 화면이 모두 세로로 길어서다(0.17은 둘 다 접은 화면 구성을 그린다, 폴드8은 0.17에서도 된다). 통계에는 폰(`target` iphone), 기종은 펼친 화면 크기로 센다(접은 화면 1080×2520이 21:9 폰과 같아서). 크기를 바꾸면 `app.js` `FOLD`, `extract_assets.py` `FOLD`, `stats.html` `ANDROID`를 같이 고친다. 실기기는 아직이다.
- 태블릿 세로(2026-12-14): 태블릿 탭의 가로/세로 버튼(`#orient`)에서 세로를 고르면 따로 된 구성 `padv`를 편집한다. `app.js`의 `pv`가 켜지고, 그림·규칙은 아이폰 것(`target` 'iphone', 핸드폰 그림)을 쓰며 칸·위치·문구 스위치는 `ck()` = 'padv'에 저장한다. 기종은 태블릿 기종을 돌린 크기(`flip`), 화질·fps는 태블릿 것을 같이 쓴다. 문구 레이어는 `ov_padv_<크기>.png`(`extract_assets.padv_text`: 폰 배치를 폭 기준과 높이 기준 크기의 중간으로, 오른쪽 세로 문구는 제목 위에서 끝나게 0.19H에서 시작). 자동으로 만들어 주지 않는다(2026-12-16, 전에는 `carried`): 가로와 세로의 가운데 칸이 둘 다 차야 파일이 만들어지고, 한쪽이 비면 만들기 버튼이 그쪽으로 옮겨 가서 알려 준다. 상단에는 태블릿일 때 반대쪽 방향의 잠금화면·홈 칸도 작게 함께 보이고(`other()`), 누르면 그쪽으로 간다. `#copyO`(가로/세로 설정 불러오기)는 반대쪽 구성을 짝 그림(`g1`↔`g1v`, `vt30004`↔`vt30004v`, 내 사진·캐릭터는 그대로)으로 옮기고, 옮긴 위치는 가로 띠를 세운 화면 가운데에서 보는 자리로 바꾼다(`twinRect`, 왕복하면 제자리). 파일은 가로 구성에 `portrait`(파일 이름 `v_…`)를 더해 한 zip으로 나가고, 앱(0.17~)은 화면이 세로일 때 `portrait`를 읽는다(`LensWallpaper.shape`). 돌릴 때마다 다시 읽으므로 메모리에는 한 벌만 있다.
- 앱(`MainActivity`): 구성 파일 불러오기(파일 선택, 또는 zip을 이 앱으로 열기) → `files/composition/`에 풀고 검사한 뒤 바꿔 넣는다. 배경화면으로 지정 버튼은 시스템의 라이브 배경화면 화면을 연다.
- 배경화면(`LensWallpaper`): 잠금화면은 `caml.js`의 `bounds()`·`lens()`와 같은 부드러운 쓸기(`EDGE` 0.256은 흐린 경계 폭, `SWEEP`은 사이트 `config.json`의 `sweep` 0.5, `RANGE`는 `make_tendies.py`의 0.27을 사이트가 그림용 `lens_range`를 0.31에서 0.24로 줄인 만큼 줄인 0.21), 그 위에 문구. 홈 화면은 홈 그림, 없으면 가운데 그림. 잠금 여부는 `KeyguardManager`, 기울기는 가속도계로 화면 가로축이 기운 각도를 90도 = 1로 본다(`FULL_TILT_DEG`, 실기기로 맞춰야 한다). 새 구성 파일을 불러오면 다음에 화면에 보일 때 다시 읽는다.
- 구성 파일이 없으면 APK 안의 `assets/<ipad|iphone>/`를 읽는다. 로컬 배경화면 툴(`wallpaper/android/`, 같은 Java 사본)이 이 방식으로 구성을 넣어 빌드한다.
- 안 되는 것: 밀어 올리는 정도에 맞춘 컷인(Android가 알려 주지 않는다), 잠금화면 캐릭터, AOD. 삼성 등 일부 기기는 다른 앱의 라이브 배경화면을 잠금화면에 못 쓰게 한다.

빌드(이 PC, 오프라인: Gradle 9.4.1·Android 플러그인 9.2.1이 `C:\Android\gradle` 캐시에, SDK가 `C:\Android\sdk`에 있다):

```
python tools/build_apk.py            # 배포용: 고정 키로 서명해 site/android/astrae-wallpaper.apk
python tools/build_apk.py --debug    # 시험용: 이 PC의 디버그 키
```

`site/android/`는 빌드 결과라 git에 넣지 않는다. `build_apk.py`는 APK 옆에 `version.json`(build.gradle의 versionCode·versionName)도 쓴다. 앱(0.14부터)은 열릴 때 공개 주소의 이 파일을 읽어 자기보다 높으면 "새 버전 받기" 버튼을 보이고, 누르면 APK를 PackageInstaller 세션에 받아 Android의 업데이트 확인을 띄운다. 그래서 새 APK를 올릴 때는 versionCode를 올려야 한다. 배포 전에 위 명령을 먼저 돌린다. 서명 키는 저장소 밖에 둔다: `C:\Android\gradle\gradle.properties`에 `ASTRAE_STORE_FILE`, `ASTRAE_KEY_ALIAS`, `ASTRAE_STORE_PASSWORD`, `ASTRAE_KEY_PASSWORD`. 키를 잃으면 이미 설치한 사람은 앱을 지우고 다시 설치해야 한다.

확인(2026-12-11, 에뮬레이터 Android 15, 1080x2400): 사이트에서 아이폰 구성(그림 3장 + 홈 그림)을 zip으로 만들어 앱에서 불러오고, 배경화면 지정 → 잠금화면에서 가속도 값을 바꿔 가운데·왼쪽·띠·오른쪽 그림, 잠금 해제 후 홈 그림, 다른 zip을 다시 불러왔을 때 홈 그림이 바뀌는 것까지 봤다. 실기기는 아직이다.

## 로컬에서 띄우기

```
python tools/serve.py        # http://127.0.0.1:8791/
```

`site/` 폴더를 아무 정적 서버로 열어도 된다. 파일을 직접 열면(file://) 모듈을 못 불러오니 서버가 하나는 있어야 한다.

## 자산 다시 뽑기

원본은 `source/` 아래 두 곳이고 둘 다 읽기만 한다. 2026-12-17에 따로 있던 폴더(`C:\project\wallpaper`, `C:\project\gyro-wallpaper`)를 이 저장소로 옮겼다.

- 로컬 배경화면 툴(`source/tool`): `input/art_*.webp`, `out/tool/`(config.json, 문구 레이어 `ov_*`·`ova_*`, 썸네일, 캐릭터 이름)
- 자이로 프로젝트(`source/gyro`): 캐릭터 프레임, 빌드 코드, .tendies 템플릿

```
python tools/extract_assets.py [--only CH10001_SUD ...]
```

전체는 15분쯤 걸린다. `--only`를 주면 그 캐릭터의 장면만 다시 만든다(그림·템플릿·설정은 매번 새로 쓴다). numpy, scipy, opencv, Pillow가 필요하다(원본 툴과 같다).

원본 툴에서 그림을 더하거나 문구 배치를 바꿨으면 그쪽에서 `python make_new.py overlays`를 먼저 돌린 뒤 이 스크립트를 다시 돌린다. `make_tendies.py`의 조립 방식이 바뀌면 `site/js/caml.js`도 같이 고쳐야 한다. 맞게 고쳤는지는 아래 비교로 본다.

지금 크기(2026-12-10): 475개 파일, 108MB. 그림 38MB, 캐릭터 18명 64MB, 문구 레이어 3MB. 가장 큰 파일은 `art/map.webp` 9.3MB다. 캐릭터 그림은 원본 PNG(캐릭터당 약 21MB)를 WebP 품질 92로 줄였고, 내보낼 때 브라우저가 다시 PNG로 바꿔 넣는다.

## 제작 통계

방문자가 PNG나 배경화면 파일을 내려받으면 `site/js/app.js`의 `count()`가 `/api/made`로 고른 것만 보낸다: 종류(PNG, iOS 27, iOS 26 이하), 기기와 기종, 칸마다 넣은 그림·캐릭터 id, 그리고 조합 전체(잠금화면 다섯 칸의 순서, 밀어 올릴 때, 꺼진 화면, 제목·문구 넣기). 서버는 D1의 `made` 표(그림별)와 `combo` 표(조합별)에 날짜별 횟수만 더한다. 위치·확대는 보내지 않는다. 주소(IP), 브라우저, 쿠키, 개별 기록은 남기지 않아서 누가 만들었는지는 알 수 없다. 표는 첫 요청 때 저절로 만들어진다.

- 대시보드: `/stats.html`. 기간(7일·30일·90일·전체), 만든 횟수, 날짜별 추이, 많이 쓴 그림·캐릭터(어느 칸에 넣었는지), 기종, 내보낸 조합(같은 조합은 한 줄, 파일 종류와 기종은 그 안에 나눠 보인다. 많은 순 200개까지).
- 숫자는 주인만 본다. `/api/stats`는 요청의 `x-stats-key`가 Cloudflare에 넣어 둔 비밀 값 `STATS_KEY`와 같을 때만 답하고, 비밀 값이 없으면 아무에게도 답하지 않는다. 대시보드에서 키를 한 번 넣으면 그 브라우저에 저장되고, 오른쪽 위 잠그기로 지운다. 페이지 자체(`stats.html`)는 공개 파일이지만 키 없이는 입력칸만 보인다.
- 키 정하기와 바꾸기: `npx wrangler pages secret put STATS_KEY --project-name astrae-wallpaper` 를 실행하고 값을 직접 입력한다(채팅이나 파일에 적지 않는다). 바꾸면 다음 배포부터 새 키가 쓰인다.
- `/api/made`는 같은 사이트에서 온 요청만 받고 값의 모양만 검사한다. 누군가 일부러 숫자를 부풀릴 수는 있다. 대시보드는 `config.json`에 없는 id를 버린다.
- 로컬에서 보기: `.dev.vars.example`을 `.dev.vars`로 복사해 아무 테스트 키나 적고(git에 안 올라간다) `npx wrangler pages dev --port 8792` 후 http://127.0.0.1:8792/stats.html. 로컬 D1(`.wrangler/`)을 쓰고 실제 숫자와는 무관하다. `wrangler.toml`의 빈 `[vars]` 표는 지우지 않는다: 없으면 wrangler 4.173의 `pages dev`가 `.dev.vars` 값을 함수에 넘기지 않는다. `tools/serve.py`로 띄우면 함수가 없어서 통계는 나오지 않고, 내보내기는 그대로 된다.
- 숫자 지우기: `npx wrangler d1 execute astrae-wallpaper-stats --remote --command "DELETE FROM made; DELETE FROM combo"`

## 적용 가이드 다시 가져오기

가이드 원문은 `source/tool`의 `INSTALL_GUIDE.md`와 `guide.html`이다. 원문이 바뀌면 아래를 다시 돌린다.

```
python tools/sync_guide.py
```

로컬 툴 기준으로 적힌 곳(2-2·2-3장의 파일 만들기, 5장의 그림 한 장 만들기, 출력 폴더 이름)만 이 사이트의 방식으로 바꾸고 나머지는 원문 그대로 둔다. 바꿔 넣는 글은 스크립트 안에 있다. 원문에 로컬 전용 내용이 새로 생기면 스크립트가 멈추고 그 줄을 알려 준다. 가이드 위쪽의 방법 버튼(Erosion · Nugget · Android, `guide.html?doc=`)도 이 스크립트가 넣는다. Erosion과 Nugget은 `INSTALL_GUIDE.md`에서 다른 방법의 장을 빼고 보여 주고, Android는 이 사이트에서 직접 쓰는 `ANDROID_GUIDE.md`를 보여 준다.

## 확인: 파이썬 결과와 비교

사이트에서 구성을 만든 뒤 개발자 도구 콘솔에서 파일과 구성을 `out/`으로 보낸다(`tools/serve.py`로 띄웠을 때만 된다).

```js
const out = await astrae.build('ios27')        // 또는 'ios26'
await fetch('/_out/a.tendies', { method: 'POST', body: out.blob })
await fetch('/_out/a.json', { method: 'POST', body: JSON.stringify(astrae.layout()) })
```

```
python tools/compare_tendies.py --js out/a.tendies --layout out/a.json
```

세 가지를 본다. 파이썬 쪽 결과는 임시 폴더에 만들고, 원본 폴더에는 아무것도 쓰지 않는다.
잠금화면 그림 전환과 컷인 검은 띠 시점은 일부러 다르게 만들었으니(위 참고) 그 레이어의 차이는 정상이다.

1. 포장: 사이트의 main.caml과 PNG를 `build.py`의 포장 코드에 그대로 넣었을 때 zip 안 모든 파일이 바이트까지 같은가
2. 문서: 같은 구성으로 `make_tendies.assemble()`을 돌렸을 때 main.caml 글자가 같은가
3. 그림: 자산 이름과 픽셀 크기가 같은가, 픽셀 평균 차이는 얼마인가

2026-12-11, 원본 툴의 새 렌티큘러(가는 줄무늬 띠가 쓸고 지나가는 방식, `RANGE`·`SWEEP`·`BAND`)와 홈 화면 칸을 옮긴 뒤 세 구성으로 돌렸고 전부 통과했다(main.caml 글자 동일, 포장 파일 바이트 일치, 그림 평균 차이 최대 1.87).

- 아이폰 iOS 27: 그림 3장 렌티큘러 + 밀기 그림 + 홈 그림 + AOD 그림, 문구 포함
- 아이패드 iOS 26: 그림 5장 렌티큘러 + 밀기 캐릭터 + 홈 그림, 문구 포함
- 아이폰 iOS 27: 캐릭터 혼자 + 밀기 캐릭터 + AOD 캐릭터 + 홈 그림, 문구 없음

같은 날 원본 툴의 컷인이 바뀌어서(띠가 들어오는 동안 중간 그림 3장, 다 들어온 뒤 띠 안쪽 그림 6장으로 캐릭터가 끝까지 움직임) 자산을 다시 뽑았다. 사이트 코드는 그대로다. 두 구성으로 다시 돌렸고 통과했다(그림 평균 차이 최대 1.24). 자산은 105MB에서 175MB가 됐다.

- 아이패드 iOS 27: 그림 5장 렌티큘러 + 밀기 캐릭터, 문구 포함
- 아이폰 iOS 27: 그림 1장 + 밀기 캐릭터, 문구 포함

렌티큘러 상수는 `extract_assets.py`가 `make_tendies.py`에서 읽어 `assets/config.json`에 넣는다(`range`, `sweep`, `band`, `home_at`, `fade_in`).

| 구성 | 파일 | main.caml | 그림 평균 차이(0~255) |
|---|---|---|---|
| 아이폰 iOS 27: 그림 3장 렌티큘러 + 밀기 그림 + AOD 그림(문구 포함) | 149개 일치 | 동일(레이어 528) | 최대 1.74 |
| 아이폰 iOS 27: 캐릭터 혼자 + 밀기 캐릭터 + AOD 캐릭터 | 96개 일치 | 동일(594) | 최대 1.19 |
| 아이패드 iOS 26: 그림 3장(-2·0·+2) + 밀기 캐릭터 + 문구 | 164개 일치 | 동일(590) | 최대 1.75 |
| 아이패드 iOS 27: 캐릭터 혼자 + 밀기 그림 + AOD 그림, 문구 끔 | 107개 일치 | 동일(730) | 최대 1.12 |

### 애니메이션

게임의 애니메이션(VT30002~VT30030, 13개)은 Astrae 뷰어에서 Spine 원본을 받아 브라우저가 직접 그린다. 원본 툴에는 없는 사이트 기능이다.

```
python tools/fetch_vt.py [VT30016 ...]
```

`site/assets/vt/<id>/`에 skeleton·atlas·아틀라스 WebP(품질 92)·썸네일을, `list.json`에 목록을 쓴다(13개 15MB). 그 뒤 썸네일은 사이트에서 첫 포즈로 다시 그려 480×320으로 바꿨다. Spine 런타임은 뷰어가 쓰는 4.2 빌드(`site/vendor/spine-webgl.min.js`)를 그대로 뒀다.

- `vt.js`: 그림 영역은 첫 포즈를 투명 배경에 작게 그려 꽉 찬 사각형을 찾는다(슬롯 이름으로는 배경이 띠로 나뉘거나 효과선이 밖으로 뻗은 세트가 틀린다). 이 사각형이 일반 그림의 원본 크기 역할을 해서 위치·확대가 그림과 똑같이 저장된다.
- Idle이 처음과 끝 포즈가 같은 루프라 한 바퀴를 그대로 쓴다. 물리가 있는 세트 때문에 한 바퀴 미리 돌린 뒤 프레임을 뽑는다. 눈 깜빡임(Blink)이 있으면 한 바퀴에 한 번 넣는다. 30005·30006·30010의 배경 전용 긴 루프(40~666초)는 빼서 배경은 멈춰 있다.
- 파일에는 잠금화면 칸에 넣었을 때만 움직임이 들어간다: 그 칸의 Picture 레이어에 `contents` 키프레임 애니메이션(CAPlayground의 영상 레이어와 같은 형식, iOS 27 Erosion에서 실기기 확인), 초당 15장이나 30장 JPEG(품질 0.88). 초당 장수는 화면의 `15fps/30fps`로 기기마다 고르고(`app.js` `fps`), 기본은 아이폰·Android 30, 아이패드 15다, 마지막에 첫 장을 한 번 더 넣어 이어지게 한다. 부드러운 쓸기의 두 창이 같은 프레임 파일을 같이 쓴다. 아이패드는 선명한 띠만 움직이고 뒤의 흐린 채움은 첫 장으로 멈춰 있다.
- 크기: 5.33초짜리(VT30016)가 아이폰에서 15장이면 80장 약 11MB, 30장이면 160장 약 21MB. 아이패드는 한 장이 커서(2064×1548) 몇 배가 된다. 한 바퀴 장수 제한은 없다: 예전엔 160장까지만 넣었는데, 실기기에서 12초 30장(360장, 81MB, VT30030)도 아이폰에서 잘 돌아갔다(2026-12-12). 메모리를 가르는 건 장수보다 한 장의 크기라(아이패드가 꺼진 것도 그 때문) 화질 선택(상 1, 중 0.85, 하 2/3, `app.js` `lite`)이 따로 있다. 기기마다 따로 고르고 기본은 아이폰·Android 상, 아이패드 중이다. Android 앱은 작은 장을 화면 크기로 늘려 그린다. 가장 긴 20초짜리를 30장으로 하면 600장이다.
- 홈 칸에 넣어도 움직인다(`caml.js` `entry()`를 잠금화면 칸과 같이 쓴다). 밀어 올릴 때 칸에는 넣을 수 없고, AOD 칸과 PNG 받기에는 루프 첫 포즈가 정지 그림으로 들어간다.
- Android 구성 파일(.zip)도 잠금화면 칸의 애니메이션은 프레임을 담는다: 칸의 PNG는 첫 장면, `manifest.json`의 그 칸에 `anim: {dur, rect, files}`(rect는 그림 크기에 대한 비율, 아이폰과 같은 섞어 둔 JPEG). 홈 칸도 같은 `anim`을 담는다. 앱(`LensWallpaper`의 `Anim`)은 JPEG를 메모리에 두고 화면이 보일 때 초당 30번 시계로 지금 장면을 골라 한 장씩 풀어 그린다. 홈 화면도 움직인다: 홈 그림이 일러스트면 그것, 홈 그림이 없으면 가운데 잠금 그림의 루프.
- 아이폰은 세로 그림 안에서 움직인다. 정지 그림의 세로판(`vt16v`처럼 가로 그림을 위아래로 확장한 그림, 30004·30006·30007은 `hero7v`·`g1v`·`g9v`)에 원본이 그대로 들어 있어서, 그 자리에 일러스트를 겹치고 가장자리를 그림 높이의 7%만큼 섞는다(`vt.drawOver`). 확장한 위아래는 멈춰 있다. 위치는 `tools/match_vt.py`가 SIFT 특징점 + RANSAC(배율·이동)으로 찾아 `list.json`의 `bg`·`at`에 쓴다(사이트가 그린 첫 포즈 PNG가 필요하다: 독스트링). 세로 그림은 `hd_art.py`가 채도를 10~30% 올려 둬서, 같은 도구가 맞는 `saturate()` 값(`sat`, 1.05~1.3)도 찾아 일러스트에 건다. `hd_art.py`나 그림 가져오기를 다시 돌리면 `match_vt.py`도 다시 돌린다. 그래서 일러스트 하나가 아이패드용(가로)과 아이폰용(`<id>v`, 세로) 두 항목이 된다.
- 아이폰 파일은 화면 전체 정지 그림 1장 + 움직이는 사각형만 담은 프레임(이미 정지 그림과 섞어 둔 JPEG)이라 용량이 줄었다: VT30016이 17.9MB에서 12.3MB.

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
- 아이패드는 가로 화면만 미리본다. 세웠을 때는 정사각형 그림의 가운데 기둥이 보이는데, 띠 위아래를 흐린 채움 대신 그 그림의 핸드폰 세로판으로 채운다(2026-12-14, `app.js` `fillOf`, `caml.js` `Dev.picture`의 `im.fill`). 위치·확대를 따르고, 확대해서 원본 안에 있는 줄은 원본에서 가져온다. 세로판이 다른 구도인 g3·p03·vt02와 내 사진은 흐린 채움 그대로다. 확인은 콘솔에서 `astrae.upright()`(채움) / `astrae.upright(false)`(예전), 애니메이션 한 장면과 문구까지는 `astrae.upright(true, 초, true)`(숨은 창에서는 `requestAnimationFrame`이 멈춰 애니메이션이 안 불러지니 setTimeout으로 바꿔 둔다).
- 세운 아이패드의 애니메이션(2026-12-14, 실기기 스크린샷): 움직이는 띠의 위아래 끝에 그 정지 화면에서 띠 높이의 5%를 지나며 투명해지는 줄을 얹어(`Dev.edges`) 띠가 채움과 섞이게 했다. VT30004는 루프 중간에 배경이 1%쯤 내려가 맨 윗줄이 검게 비었고, 세우면 그게 화면 가운데의 선이 됐다. `vt.js` `safe`가 루프 전체에서 덮여 있는 범위를 재고 `draw`는 그 안만 보인다.
- 아이패드 문구: iOS는 파일 하나를 가로·세로가 같이 쓴다. 정사각형에서 띠 양옆은 가로에서만, 띠 위아래는 세로에서만 보인다. 그래서 문구 레이어(`ov_ipad_*`)는 툴의 것에서 라이선스만 지우고(`extract_assets.ipad_text`, 세우면 85% 높이에 떠 보였다), 라이선스는 띠 아래 자리(`caml.js` `UP_LIC`)에 `ov_ipad_lic.png`로 따로 둔다(파일에서는 `Text Upright` 레이어, 문구가 그림에 박힐 때는 `Dev.picture`의 `im.lic`). 세로 문구 두 줄은 가로에서만 보인다: 안쪽으로 당기면 가로에서 가운데로 몰린다(2026-12-14에 해 보고 되돌림). Android 태블릿은 세로 구성이 따로라 그대로다.
- 채움과 그림의 경계(2026-12-16): `caml.js` `matched`가 경계 양쪽 줄의 색 차이를 가로 위치마다 재서, 평균은 끝까지 서서히, 나머지는 띠 높이의 16% 안에서 채움에 더한다. 비율로 곱하면 불빛이 물들어서(분홍 도로) 더하기로 했다. 정지 그림은 띠가 아니라 그림이 실제로 끝나는 줄에서 맞춘다(`fillOf`). 핸드폰판이 조금 짧은 곳(16%까지)은 마지막 줄들을 뒤집어 흐리게 잇고, 세운 화면보다 좁은 세로판(VT30002)은 쓰지 않고 흐린 채움으로 둔다.
- 캐릭터 한 명을 고르면 그림 10장쯤(1.5MB)을 받고, 풀면 100MB쯤 메모리를 쓴다. 화면이나 구성에 없는 캐릭터는 바로 버린다.

### 불러오는 속도

- 미리보기는 `assets/art_s/<id>.webp`(반 크기, 그림 전체 22.4MB → 7.2MB)를 먼저 받는다. 받은 그림의 width/height를 원래 크기로 바꿔 두므로 위치·확대는 계속 원래 크기 픽셀로 저장되고, 자를 때만 `blit()`이 실제 픽셀로 줄인다. 미리보기가 반 크기보다 크게 그려지면(크게 보기, 많이 확대) `sharpen()`이 원본을 받아 바꾼다. 배경화면 파일은 `withFull`(build, android)로 항상 원본에서 만든다. sizes.json에 없는 그림(새로 넣고 lite_art.py를 안 돌린 것)은 원본을 받는다.
- `site/_headers`: 그림·썸네일·애니메이션·캐릭터·문구 레이어는 하루 동안 서버에 다시 묻지 않는다(바꿔 올리면 이미 받은 사람에게는 최대 하루 늦게 보인다). sizes.json과 vt/list.json은 빼 두었다.
- 썸네일에 손가락이 닿거나 마우스가 0.12초 머물면 그 그림·캐릭터를 미리 받기 시작한다(`pointerover`). 같은 것을 두 번 받지 않게 `need`가 진행 중인 것을 기억한다.

## 배포

2026-12-11에 Cloudflare Pages에 올렸다. 주소는 https://astrae-wallpaper.pages.dev 이고, 서브도메인은 붙이지 않았다(dxsworks.com DNS는 건드리지 않았다). 계정은 Gmail로 가입한 Cloudflare 계정이다.

다시 올리기(이 PC에서, 자산이 `site/assets`에 있어야 한다):

```
npx wrangler pages deploy --project-name astrae-wallpaper --branch main
```

올릴 폴더(`site`)와 D1 묶음은 `wrangler.toml`에서 읽고, `functions/`도 같이 올라간다. 2026-12-11에 통계를 켰다(D1 `astrae-wallpaper-stats`, APAC). 처음 켤 때 한 번 한 일: D1 권한을 더해 로그인하고(`npx wrangler login --scopes account:read user:read pages:write d1:write`), `npx wrangler d1 create astrae-wallpaper-stats`가 알려 주는 id를 `wrangler.toml`의 `database_id`에 적고, 위의 `pages secret put STATS_KEY`로 키를 정한다. 이걸 하기 전에는 위 명령으로 올리지 않는다(D1이 없어 기록이 실패한다).

처음 한 번 한 일과 알아 둘 점:

- 로그인은 Pages 권한만 줬다: `npx wrangler login --scopes account:read user:read pages:write`. 기본 로그인은 결제·DNS·Workers 권한까지 달라고 한다. 다른 기기에서 올릴 때도 이렇게 로그인한다.
- 지금 wrangler는 Pages 프로젝트를 만들 때 Workers로 넘기려 하고, Pages 권한만으로는 실패한다. 그래서 프로젝트는 `npx wrangler pages project create astrae-wallpaper --production-branch main --force`로 만들었다. 이미 만들어졌으니 앞으로는 `--force`가 필요 없다.
- 그때 wrangler가 `wrangler.jsonc`를 만들고 `.gitignore`를 고쳤는데, 되돌리고 `.wrangler/`만 무시 목록에 넣었다.
- 서브도메인을 붙이려면: 대시보드 → Workers & Pages → astrae-wallpaper → Custom domains. 도메인이 같은 Cloudflare 계정에 있어야 CNAME이 자동으로 생긴다.
- Pages 한도는 파일 2만 개, 파일 하나에 25MiB다. 지금은 482개, 최대 9.3MB다.

### git과 자산

`site/assets/`는 `.gitignore`에 넣어 두었다. 108MB의 그림이 저장소 기록에 남으면 저장소를 공개했을 때 내리기가 어려워지기 때문이다. 자산은 이 PC에서 `extract_assets.py`로 다시 만들 수 있다. 다른 기기에서도 배포하려면 `.gitignore`에서 그 줄을 빼고 비공개 저장소에 올리면 된다(파일 하나가 100MB를 넘지 않아 GitHub 제한에는 걸리지 않는다).

## 내리는 법

- 전부 내리기: Cloudflare 대시보드에서 Custom domain을 지우고 Pages 프로젝트를 삭제한다. 바로 반영된다.
- 그림 하나만 내리기: `site/assets/config.json`의 `arts`(캐릭터는 `chars`)에서 그 항목을 지우고 해당 파일(`art/<id>.webp`, `thumb/<id>.jpg`, `char/<id>/`)을 지운 뒤 다시 올린다. 원본 툴에서 지우고 `extract_assets.py`를 다시 돌려도 된다.
