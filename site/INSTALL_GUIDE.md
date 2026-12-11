# 배경화면 적용 가이드

기울이면 그림이 바뀌고, 잠금을 풀면 캐릭터가 나오는 배경화면을 만들어 아이폰·아이패드에 넣는 방법이에요.

## 1. 내 버전 확인

**설정 → 일반 → 정보**에서 iOS(iPadOS) 버전을 봐요.

![설정 → 일반 → 정보의 버전](guide/version.png)

| 내 버전 | 넣는 방법 |
|---|---|
| **27.0 ~ 27.2.1** | Erosion 앱 → 3장 |
| 26.0 ~ 26.7 | Nugget 프로그램 → 4장 |
| 17 ~ 18 | Nugget 프로그램 → 4장 |
| 27.3 이상 | 움직이는 배경화면은 안 돼요 |

> **27.0 ~ 27.2.1이면 업데이트하지 마세요.** 27.3부터는 넣을 방법이 없어요. 설정 → 일반 → 소프트웨어 업데이트 → 자동 업데이트를 꺼 두세요.
>
> 시작하기 전에 백업해 두세요. 도구 제작자들이 데이터를 잃을 수 있다고 경고해요.

## 2. 배경화면 만들기

![구성 툴 화면](guide/tool.jpg)

1. **기기**를 골라요. 아이폰이면 기종도 골라요.
2. **그림**이나 아래쪽 **캐릭터**를 눌러요.
3. 위쪽 빈 칸의 **+** 를 눌러 넣어요.
   - **잠금화면** 5칸: 가운데가 평소 보이는 그림이에요. 기울이면 옆 칸 그림으로 바뀌어요. 캐릭터를 넣으면 혼자 화면을 다 써요. 가만히 있을 땐 눈을 감고 있고, 조금 기울이면 눈을 뜨고, 더 기울이면 컷인이 나와요.
   - **밀어 올릴 때**: 잠금을 풀 때 나와요.
   - **홈 화면**: 다 밀어 올린 뒤 앱 아이콘 뒤에 보이는 그림이에요. 비워 두면 밀어 올릴 때 나온 것이 그대로 남아요. 그림만 넣을 수 있어요.
   - **꺼진 화면**: 아이폰만 있어요.
4. 그림을 **드래그**해서 위치를 맞춰요.
5. **배경화면 파일 만들기** 왼쪽에서 기기의 iOS 버전을 고르고 버튼을 눌러요. 27.0 ~ 27.2.1이면 **iOS 27.0 ~ 27.2.1**, 17 ~ 26.7이면 **iOS 17 ~ 26.7**이에요.
   ![버전 고르고 배경화면 파일 만들기](guide/export.png)

다 되면 `astrae_<기기>_ios27.tendies`(또는 `_ios26`) 파일이 다운로드 폴더에 받아져요. 보통 몇 초 걸려요.

<details><summary>툴에서 막힐 때</summary>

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

## 3. iOS 27: Erosion으로 넣기

Erosion은 배경화면을 넣어 주는 앱이에요. App Store에 없어서 **윈도우 컴퓨터로 한 번 설치**해요. 맥은 필요 없어요. 기기마다 따로 설치해요.

### Erosion 설치 (처음 한 번)

1. 두 파일을 받아요. 받을 위치는 브라우저가 묻는 곳이나 다운로드 폴더 아무 데나 괜찮아요.
   - [Impactor 받기](https://github.com/khcrysalis/Impactor/releases/latest): 윈도우는 `Impactor-windows-x86_64-portable.exe`. 설치 없이 바로 열리는 파일이에요.
   - [Erosion 받기](https://github.com/jailbreakdotparty/Erosion/releases/latest): **최신** `.ipa` 하나. 예전에 받은 0.3.1은 쓰지 마세요.
2. 기기를 USB로 연결하고 **이 컴퓨터를 신뢰**를 눌러요. 윈도우에 iTunes나 Apple Devices 앱이 있어야 해요.
3. **Impactor**를 열고 받은 `.ipa`를 창에 끌어다 놓아요. 아래 **Import .ipa / .tipa**를 눌러 골라도 돼요.
   ![Impactor 첫 화면에 .ipa 끌어다 놓기](guide/impactor-drop@2x.png)
4. 오른쪽 아래 **Install**을 누르고, 뜨는 창에서 Apple ID로 로그인해요. **100% - Finished!**가 나오면 끝이에요.
   ![Install 누르기](guide/impactor-install@2x.png)
5. 기기에서 **설정 → 일반 → VPN 및 기기 관리 → 내 Apple ID → 신뢰**를 눌러요.
   ![VPN 및 기기 관리에서 신뢰](guide/trust.png)
6. **설정 → 개인정보 보호 및 보안 → 개발자 모드**를 켜요. 재시작 뒤 뜨는 창에서 **켜기**까지 눌러요.
   ![개발자 모드 켜기](guide/devmode.png)

무료 Apple ID면 7일 뒤 앱이 안 열려요. 그때 3~4번만 다시 하면 돼요.

<details><summary>설치하다 막힐 때</summary>

| 증상 | 해결 |
|---|---|
| "신뢰하지 않는 개발자"가 떠요 | 정상이에요. 5번대로 신뢰를 눌러요. 이때 인터넷이 연결돼 있어야 해요 |
| 설정에 "개발자 모드"가 없어요 | 5번(신뢰)을 먼저 하고 Erosion 아이콘을 한 번 눌러 본 뒤, 설정을 다시 열어요 |
| 개발자 모드를 켰는데 앱이 안 열려요 | 재시작 뒤 뜨는 창에서 **켜기**까지 눌러야 켜져요 |
| Impactor에 로그인하는 곳이 없어요 | `.ipa`를 끌어다 놓고 **Install**을 누르면 로그인 창이 떠요 |
| Impactor 창이 안 보여요 | 작업 표시줄 오른쪽 트레이에 숨어 있어요 |
| Impactor에 기기가 안 떠요 | 기기 잠금을 풀고 "이 컴퓨터를 신뢰"를 눌렀는지 봐요. 케이블을 다시 꽂아요 |
| 설치됐는지 모르겠어요 | Impactor에 **100% - Finished!**가 나오면 된 거예요. 기기 홈 화면에 Erosion 아이콘도 생겨요 |
| 학교·회사 기기예요 | 관리 프로필이 막을 수 있어요. 확인하지 못했어요 |

</details>

### PosterBoard 값 넣기 (처음 한 번)

Erosion이 배경화면을 넣을 곳을 알려 주는 값이에요. Erosion 설정의 Fetch 버튼은 이 값을 잘 못 찾아서, 컴퓨터에서 읽어 넣어요. 기기를 USB로 연결하고 잠금을 푼 채 PowerShell에 아래 한 줄을 붙여 넣고 실행해요.

```powershell
python -m pip install -q --disable-pip-version-check pymobiledevice3; (python -m pymobiledevice3 apps query com.apple.PosterBoard | Select-String 'Application/([0-9A-F-]{36})').Matches[0].Groups[1].Value
```

나온 36글자 값을 Erosion 위쪽의 톱니바퀴 → **Container Hashes**의 **PosterBoard** 칸에 그대로 넣어요(대문자와 `-`까지). 메모로 자기에게 보내 붙여 넣으면 틀리지 않아요. Phone 칸은 비워 둬도 돼요.

![Settings의 PosterBoard 칸](guide/erosion-settings@2x.png)

값이 들어가면 **Tweaks**의 **Custom Wallpapers**가 눌려요. 아래 "one or more tweaks is not available" 문구는 Phone 칸이 비어서 나오는 거라 그대로 둬도 돼요.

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

1. 만든 `.tendies` 파일을 기기로 옮겨요. 컴퓨터에서 icloud.com의 Drive에 올리면 기기의 **파일** 앱에 바로 보여요.
2. Erosion → **Tweaks** → **Custom Wallpapers** → 아래 **Import .tendies**로 파일을 골라요.
   ![Import .tendies](guide/erosion-import@2x.png)
3. 생긴 **카드를 눌러** 테두리가 켜지면 오른쪽 위 **Apply**를 눌러요.
   ![카드 고르고 Apply](guide/erosion-apply@2x.png)
4. 뜨는 창에서 **Continue**를 누르면 PosterBoard가 열려요.
   ![Continue](guide/erosion-continue@2x.png)
5. 앱 전환 화면에서 **PosterBoard를 위로 밀어 꺼요.** 이걸 해야 새 배경화면이 읽혀요.
   ![앱 전환 화면에서 PosterBoard 끄기](guide/switcher@2x.png)
6. 잠금화면을 길게 누르고 **+**를 눌러요. 기기 이름 줄(예: **iPad Air**)에 새 배경화면이 있어요.
   ![기기 이름 줄에서 고르기](guide/collections@2x.png)

![적용한 잠금화면](guide/result.jpg)

Apply는 고를 수 있는 목록에 넣어 줄 뿐이에요. 누를 때마다 하나씩 더 쌓이니 한 번만 눌러요.

<details><summary>안 될 때</summary>

| 증상 | 해결 |
|---|---|
| **Custom Wallpapers**가 회색이에요 | PosterBoard 칸에 값이 들어 있는지, 한 글자도 틀리지 않았는지 봐요. 위 "PosterBoard 값 넣기"를 다시 해요 |
| Apply 했는데 원래 배경화면만 보여요 | 5번(PosterBoard 끄기)과 6번(**+** → 기기 이름 줄)을 해요 |
| 기기 이름 줄에도 없어요 | Custom Wallpapers 오른쪽 위 **⋯** → **Reset Wallpapers** → PosterBoard 끄기 → 3번부터 다시 해요 |
| 새로 만든 파일로 바꾸고 싶어요 | 예전 카드를 길게 눌러 **Delete**하고 새 파일을 Import해요 |
| "one or more tweaks is not available"이 떠요 | Custom Wallpapers가 눌리면 무시해도 돼요 |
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
| 26.4 이상이에요 | 일부 기종만 되거나 불안정해요. |
| 26.0 ~ 26.7에서 Erosion을 쓰고 싶어요 | Erosion도 이 버전을 지원해요(기능 제한). 3장과 같고, iOS 26 이하용 파일부터 시도해요 |

Nugget에서 아이패드 배경화면이 되는지는 공식 문서에 없어요. 4번 순서는 실제로 해 보지 못했어요.

</details>

## 5. 더 알아 둘 것

배경화면 지우기: 잠금화면을 길게 누른 뒤 지울 배경화면을 위로 쓸어 올려요.

그림과 로고의 권리는 Dynamis One과 NC에 있어요. 이 사이트는 비영리 팬 제작물이에요. 개인 배경화면으로만 쓰세요.

<details><summary>확인된 것과 아직 모르는 것</summary>

**확인된 것 (2026-12-10).** 아이패드(iPad15,3, iPadOS 27.2.1)에 윈도우와 Impactor로 Erosion을 설치했어요. 0.3.1은 배경화면 저장소를 못 찾았고, 1.0으로 올린 뒤 저장소 값을 컴퓨터에서 읽어 넣으니(3장의 "PosterBoard 값 넣기") 원본 툴의 iOS 27용 파일(이 사이트가 만드는 파일과 구조가 같아요)이 잠금화면 + 의 기기 이름 줄에 나타나고 적용됐어요. 3장의 순서는 그때 실제로 한 대로예요.

**아직 모르는 것.**
- 아이폰에 들어가는지, iOS 26 이하용 파일이 들어가는지
- 기울이기·밀어 올리기·꺼진 화면이 툴 화면과 같게 움직이는지
- 기울이는 범위가 알맞은지. 잠금화면 5칸의 맨 끝 그림과 잠금화면 캐릭터의 컷인이 같은 기울기에서 다 나와요. 아이패드에서 너무 늦게 바뀌던 것과 너무 빨리 바뀌던 것 사이로 정했어요(2026-12-11)
- 잠금화면 캐릭터의 컷인 글자가 보이는지. 기울기로 투명도를 바꾸는 방식이라 아예 안 보일 수도 있어요
- 홈 화면 칸에 넣은 그림이 다 밀어 올린 뒤에 제대로 바뀌어 보이는지
- 캐릭터 컷인이 다 나온 뒤에도 끝까지 미는 동안 뒤의 캐릭터가 계속 움직이는지 (2026-12-11에 넣었고 컴퓨터 미리보기로만 확인했어요)
- 그림 여러 장을 넣으면 버벅이는지
- Erosion이 저장소를 못 찾는 일이 아이폰에서도 생기는지

</details>

<details><summary>다른 도구와 출처</summary>

| 도구 | 지원 버전 | 알아 둘 점 |
|---|---|---|
| AirCard-iOS | 27.0 ~ 27.0.1, 27.2 beta 1 ~ 2 | 27.2 beta 3부터 막혔어요 |
| Placard | iOS 26 ~ 27 | 맥의 Xcode로 직접 빌드해야 해요 |

지원 버전과 경고는 공식 문서에서 확인했어요(2026-12-10). 도구 버전이 자주 바뀌니 따라 하기 전에 한 번 보세요.

- Erosion: https://github.com/jailbreakdotparty/Erosion
- Nugget: https://github.com/leminlimez/Nugget
- AirCard-iOS: https://github.com/Mak5er/AirCard-iOS
- Placard: https://github.com/frs0n/placard

Impactor 설치 순서, Erosion 메뉴 순서, Nugget 적용 순서는 공식 문서에 없는 내용이에요. 버전에 따라 화면이 다를 수 있어요.

</details>
