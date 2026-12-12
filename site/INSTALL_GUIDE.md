# 배경화면 적용 가이드

기울이면 일러스트가 바뀌고, 잠금을 풀면 영지선언이 나오는 배경화면을 만들어 아이폰·아이패드에 넣는 방법이에요.

## 1. 내 버전 확인

**설정 → 일반 → 정보**에서 iOS(iPadOS) 버전을 봐요.

| 내 버전 | 넣는 방법 |
|---|---|
| **27.0 ~ 27.2.1** | Erosion 앱 → 3장 |
| 17 ~ 26.7 | Nugget 프로그램 → 4장 |
| 27.3 이상 | 움직이는 배경화면은 안 돼요 |

> **27.0 ~ 27.2.1이면 업데이트하지 마세요.** 27.3부터는 넣을 방법이 없어요. 자동 업데이트도 꺼 두세요. 시작하기 전에 백업해 두면 안전해요.

## 2. 배경화면 만들기

1. **기기**를 고르고, 그 아래 메뉴에서 **기종**도 골라요. 기종마다 화면 비율이 달라요.
2. **일러스트**나 **애니메이션**, 아래쪽 **영지선언**을 눌러요.
3. 위쪽 빈 칸의 **+** 를 눌러 넣어요.
   - **잠금화면** 3칸: 가운데가 평소 그림이고, 기울이면 옆 칸 그림으로 바뀌어요. 영지선언은 혼자 한 화면을 쓰고, 기울이면 눈을 뜨고 컷인이 나와요. 애니메이션은 가운데 칸에만 들어가요.
   - **밀어 올릴 때**: 잠금을 풀 때 나와요.
   - **홈 화면**: 앱 아이콘 뒤 그림이에요. 비워 두면 밀어 올릴 때 나온 것이, 그 칸도 비었으면 잠금화면이 그대로 남아요.
   - **꺼진 화면**: 아이폰만 있어요.
4. 그림을 **드래그**해서 위치를 맞춰요.
   ![잠금화면 3칸과 밀어 올릴 때를 채운 화면](guide/site-make@2x.jpg)
5. iOS 버전을 고르고 **배경화면 파일 만들기**를 눌러요. 몇 초 뒤 `.tendies` 파일이 다운로드 폴더에 받아져요.
   ![버전 고르고 배경화면 파일 만들기](guide/site-export@2x.png)

<details><summary>툴에서 막힐 때</summary>

| 증상 | 해결 |
|---|---|
| 파일이 안 생겨요 | 잠금화면 칸에 한 장은 넣어요. 구성은 기기마다 따로예요 |
| 다른 영지선언이 안 들어가요 | 잠금화면에 영지선언이 이미 있으면 먼저 빼요 |
| 구성이 사라졌어요 | 구성은 쓰던 브라우저에만 저장돼요 |

파일은 브라우저 안에서 만들어져요. 어떤 그림과 기종을 골랐는지만 횟수로 세고, 누가 만들었는지는 기록하지 않아요.

</details>

## 3. iOS 27: Erosion으로 넣기

Erosion은 배경화면을 넣어 주는 앱이에요. App Store에 없어서 **윈도우 컴퓨터로 설치**해요.

### Erosion 설치 (처음 한 번)

1. 두 파일을 받아요.
   - [Impactor 받기](https://github.com/khcrysalis/Impactor/releases/latest): `Impactor-windows-x86_64-portable.exe` (설치 없이 바로 열려요)
   - [Erosion 받기](https://github.com/jailbreakdotparty/Erosion/releases/latest): 최신 `.ipa`
2. 기기를 USB로 연결하고 **이 컴퓨터를 신뢰**를 눌러요. 윈도우에 iTunes나 Apple Devices 앱이 있어야 해요.
3. **Impactor**를 열고 받은 `.ipa`를 창에 끌어다 놓아요. 아래 **Import .ipa / .tipa**를 눌러 골라도 돼요.
   ![Impactor 첫 화면에 .ipa 끌어다 놓기](guide/impactor-drop@2x.png)
4. 오른쪽 아래 **Install**을 누르고, 뜨는 창에서 Apple ID로 로그인해요. **100% - Finished!**가 나오면 설치된 거예요.
   ![Install 누르기](guide/impactor-install@2x.png)
5. 기기에서 **설정 → 일반 → VPN 및 기기 관리 → 내 Apple ID → 신뢰**를 눌러요.
6. **설정 → 개인정보 보호 및 보안 → 개발자 모드**를 켜요. 재시작 뒤 뜨는 창에서 **켜기**까지 눌러요.

무료 Apple ID면 7일 뒤 앱이 안 열려요. 그때 3~4번만 다시 하면 돼요.

<details><summary>설치하다 막힐 때</summary>

| 증상 | 해결 |
|---|---|
| "신뢰하지 않는 개발자"가 떠요 | 정상이에요. 5번대로 신뢰를 눌러요. 이때 인터넷이 연결돼 있어야 해요 |
| 설정에 "개발자 모드"가 없어요 | 5번(신뢰)을 먼저 하고 Erosion 아이콘을 한 번 눌러 본 뒤, 설정을 다시 열어요 |
| 개발자 모드를 켰는데 앱이 안 열려요 | 재시작 뒤 뜨는 창에서 **켜기**까지 눌러야 켜져요 |
| Impactor 창이 안 보여요 | 작업 표시줄 오른쪽 트레이에 숨어 있어요 |
| Impactor에 기기가 안 떠요 | 기기 잠금을 풀고 "이 컴퓨터를 신뢰"를 눌렀는지 봐요. 케이블을 다시 꽂아요 |

</details>

### PosterBoard 값 넣기 (처음 한 번)

Erosion이 배경화면을 넣을 곳을 가리키는 값이에요. Erosion의 Fetch 버튼은 잘 못 찾으니 컴퓨터에서 읽어요. 기기를 USB로 연결한 채 PowerShell에서 실행해요.

```powershell
python -m pip install -q --disable-pip-version-check pymobiledevice3; (python -m pymobiledevice3 apps query com.apple.PosterBoard | Select-String 'Application/([0-9A-F-]{36})').Matches[0].Groups[1].Value
```

나온 36글자를 Erosion 톱니바퀴 → **Container Hashes**의 **PosterBoard** 칸에 그대로 넣어요. 메모로 기기에 보내 붙여 넣으면 틀리지 않아요. Phone 칸은 비워 둬요.

![Settings의 PosterBoard 칸](guide/erosion-settings@2x.png)

**Custom Wallpapers**가 눌리게 되면 된 거예요. 아래 "one or more tweaks" 문구는 무시해요.

![눌리게 된 Custom Wallpapers](guide/erosion-wallpapers@2x.png)

<details><summary>값 넣다 막힐 때</summary>

| 증상 | 해결 |
|---|---|
| `python`을 찾을 수 없다고 나와요 | Python이 없어요. `winget install -e --id Python.Python.3.13`을 실행하고 PowerShell을 새로 연 뒤 다시 해요 |
| `... is not on PATH` 경고가 나와요 | 무시해도 돼요 |
| 아무것도 안 나와요 | 기기 잠금을 풀고 "이 컴퓨터를 신뢰"를 눌렀는지 봐요. 케이블을 다시 꽂아요 |
| Settings에 **Container Hashes** 칸이 없어요 | 예전 Erosion이에요. 최신 `.ipa`로 다시 설치해요(덮어써도 돼요) |

</details>

### 배경화면 넣기

1. 만든 `.tendies` 파일을 기기로 옮겨요. iCloud Drive에 올리면 **파일** 앱에서 보여요.
2. Erosion → **Tweaks** → **Custom Wallpapers** → 아래 **Import .tendies**로 파일을 골라요.
   ![Import .tendies](guide/erosion-import@2x.png)
3. 생긴 **카드를 눌러** 테두리가 켜지면 오른쪽 위 **Apply**를 눌러요.
   ![카드 고르고 Apply](guide/erosion-apply@2x.png)
4. 뜨는 창에서 **Continue**를 누르면 PosterBoard가 열려요.
   ![Continue](guide/erosion-continue@2x.png)
5. 앱 전환 화면에서 **PosterBoard를 위로 밀어 꺼요.**
   ![앱 전환 화면에서 PosterBoard 끄기](guide/switcher@2x.png)
6. 잠금화면을 길게 누르고 **+**를 눌러요. 기기 이름 줄(예: **iPad Air**)에 새 배경화면이 있어요.
   ![기기 이름 줄에서 고르기](guide/collections@2x.png)

Apply는 누를 때마다 목록에 하나씩 쌓이니 한 번만 눌러요.

<details><summary>안 될 때</summary>

| 증상 | 해결 |
|---|---|
| **Custom Wallpapers**가 회색이에요 | PosterBoard 칸에 값이 들어 있는지, 한 글자도 틀리지 않았는지 봐요. 위 "PosterBoard 값 넣기"를 다시 해요 |
| Apply하면 **Failed to apply wallpapers!**가 떠요 | PosterBoard 값이 한 글자라도 다르면 나요. 소문자로 들어가도 안 돼요. 대문자로 고치고 Erosion을 앱 전환 화면에서 껐다 켠 뒤 다시 Apply해요 |
| Apply 했는데 원래 배경화면만 보여요 | 5번(PosterBoard 끄기)과 6번(**+** → 기기 이름 줄)을 해요 |
| 기기 이름 줄에도 없어요 | Custom Wallpapers 오른쪽 위 **⋯** → **Reset Wallpapers** → PosterBoard 끄기 → 3번부터 다시 해요 |
| **+** 화면의 기기 이름 줄에 같은 배경화면이 여러 개예요 | Apply할 때마다 쌓여요. Custom Wallpapers 오른쪽 위 **⋯** → **Reset Wallpapers** → PosterBoard 끄기 → 남길 카드만 다시 Apply해요 |
| 꺼진 화면에서 시계가 잘 안 보여요 | 꺼진 화면의 시계는 늘 흰색이라 밝은 그림에 묻혀요. 시계 자리가 하얀 그림(지도, 별에 손 뻗기)은 배경화면 파일이 꺼진 화면에서만 위쪽을 서서히 어둡게 깔아 줘요. 다른 그림에서 잘 안 보이면 위쪽이 어두운 그림을 쓰거나, 그림을 내려서 시계 자리에 어두운 부분이 오게 맞춰요 |
| 배경화면이 혼자 꺼졌다 켜져요 | 애니메이션이 메모리를 넘겨서 iOS가 배경화면을 다시 띄우는 거예요. `설정 > 개인정보 보호 및 보안 > 분석 및 향상 > 분석 데이터`에 `JetsamEvent`가 남아 있으면 이 경우예요. 사이트 위쪽의 애니 화질을 중이나 하로 낮춰 파일을 다시 만들어요. iPad는 처음부터 중이에요 |
| 새로 만든 파일로 바꾸고 싶어요 | 예전 카드를 길게 눌러 **Delete**하고 새 파일을 Import해요 |
| 전에 Nugget이나 mond를 썼어요 | 그 도구에서 MobileGestalt 설정을 먼저 초기화해요 |

</details>

## 4. iOS 26 이하: Nugget으로 넣기

Nugget은 **컴퓨터 프로그램**이에요. 기기에 앱을 설치하지 않아요.

> **iOS 27에서는 절대 쓰지 마세요.** 데이터를 잃을 수 있어요.

1. 윈도우에 iTunes나 Apple Devices 앱을 깔아요.
2. [Nugget 릴리스 페이지](https://github.com/leminlimez/Nugget/releases)에서 최신 버전을 받아요.
3. 기기를 USB로 연결하고 **이 컴퓨터를 신뢰**를 눌러요.
4. Nugget의 **PosterBoard** 항목에 iOS 26 이하용 파일을 추가하고 적용해요. **나의 찾기**를 끄라고 나오면 끄고, 끝나면 다시 켜요.
5. 기기가 다시 켜지면 잠금화면을 길게 눌러 새 배경화면을 골라요.

<details><summary>안 될 때</summary>

| 증상 | 해결 |
|---|---|
| 배경화면이 안 보여요 | Nugget의 PosterBoard 강제 새로 고침 옵션을 써요 |
| 26.4 이상이에요 | 일부 기종만 되거나 불안정해요 |

Nugget 순서는 직접 해 보지 못했어요.

</details>

## 5. 더 알아 둘 것

배경화면 지우기: 잠금화면을 길게 누른 뒤 지울 배경화면을 위로 쓸어 올려요.

기울인 채로 두면 가운데 그림으로 돌아와요: 아이폰은 기울이는 움직임에 반응하고, 가만히 들고 있으면 그 자세를 새 기준으로 삼아요. iOS가 정하는 동작이라 파일로는 바꿀 수 없어요. 옆 그림은 기울이는 동안 보이는 그림이라고 생각해 주세요.

그림과 로고의 권리는 Dynamis One과 NC에 있어요. 이 사이트는 비영리 팬 제작물이에요. 개인 배경화면으로만 쓰세요.

출처: [Erosion](https://github.com/jailbreakdotparty/Erosion) · [Nugget](https://github.com/leminlimez/Nugget) · [Impactor](https://github.com/khcrysalis/Impactor)
