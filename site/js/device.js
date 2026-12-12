// The connected iPhone/iPad, when this page runs inside the desktop program (desktop/app.py serves /api/device).
// On the public site that address does not exist: there the dialog only lists the steps, with links to the
// download pages (Impactor, Erosion) and the guide, since the page cannot see or do anything on the device.
// Once the wallpaper file is made (app.js fires 'astrae:made') a dialog walks through getting it onto the device as a
// checklist: what the program can see it ticks off by itself (device, iOS version -> which file, Erosion installed,
// Developer Mode, the value in Erosion's Settings), what it can do it does on one click (fetching Impactor and
// Erosion, copying the values to paste), and what only a finger on the device can do it spells out.
// Until then there is nothing on screen; the device is read once at the start to pick the iOS version.
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const IMPACTOR = 'https://github.com/khcrysalis/Impactor/releases/latest/download/Impactor-windows-x86_64-portable.exe';
const EROSION = 'https://github.com/jailbreakdotparty/Erosion/releases/latest';
let d = null, tools = null, timer;

async function ask(url, o) {
  try {
    const r = await fetch(url, o);
    return r.ok && (r.headers.get('content-type') || '').includes('json') ? await r.json() : null;
  } catch (e) { return null; }
}
// the newest Erosion .ipa: its file name carries the version, so ask GitHub which one is current
async function erosionIpa() {
  try {
    const j = await (await fetch('https://api.github.com/repos/jailbreakdotparty/Erosion/releases/latest')).json();
    return (j.assets.find(a => a.name.endsWith('.ipa')) || {}).browser_download_url || EROSION;
  } catch (e) { return EROSION; }
}

// one step of the checklist: done = true (ticked), false (to do), null (the program cannot tell)
function step(done, title, body = '') {
  return `<li class="${done === true ? 'done' : done === false ? 'todo' : ''}"><b>${title}</b>${done === true ? '' : body}</li>`;
}
const copy = (label, v) => v ? `<div class="dv-val"><span>${label}</span><code>${esc(v)}</code><button data-copy="${esc(v)}">복사</button></div>` : '';

// installing Erosion: one button and the program fetches Impactor and Erosion's .ipa (api/tools) into the Downloads
// folder; the links are the way out when that fails
const HOW = 'Impactor를 열고 Erosion .ipa를 창에 끌어다 놓은 뒤, Install을 누르고 뜨는 창에서 Apple ID로 로그인해요. 이어서 기기의 설정 → 일반 → VPN 및 기기 관리에서 신뢰를 눌러요.';
function getting() {
  const t = tools ? [tools.impactor, tools.erosion] : [], pct = x => x.size ? Math.round(100 * (x.done || 0) / x.size) + '%' : '준비 중';
  if (t.some(x => x.state === 'error'))
    return `<p>받지 못했어요. 아래에서 직접 받아 주세요. ${HOW}</p>
      <div class="dv-btns"><a class="dv-a" href="${IMPACTOR}">Impactor 받기</a><a class="dv-a" id="dvIpa" href="${EROSION}" target="_blank" rel="noopener">Erosion 받기</a></div>`;
  if (t.length && t.every(x => x.state === 'done'))
    return `<p>다운로드 폴더의 AstraeWallpaper에 받아 뒀어요. ${HOW}</p><div class="dv-btns"><button id="dvDir">받은 폴더 열기</button></div>`;
  if (t.some(x => x.state === 'loading'))
    return `<p>받는 중이에요 · Impactor ${t[0].state === 'done' ? '완료' : pct(t[0])} · Erosion ${t[1].state === 'done' ? '완료' : pct(t[1])}</p>`;
  return `<p>Impactor와 Erosion 파일을 받아요. ${HOW}</p><div class="dv-btns"><button class="primary" id="dvGet">Impactor·Erosion 받기</button></div>`;
}

const CMD = `python -m pip install -q --disable-pip-version-check pymobiledevice3; (python -m pymobiledevice3 apps query com.apple.PosterBoard | Select-String 'Application/([0-9A-F-]{36})').Matches[0].Groups[1].Value`;   // reads the PosterBoard value over USB (guide 3, PosterBoard 값 넣기)
const MOVE = `<ol><li>방금 저장한 파일을 기기로 옮기기 (iCloud Drive 등)</li>
     <li>Erosion → Tweaks → Custom Wallpapers → Import .tendies로 파일 고르기</li>
     <li>생긴 카드를 눌러 테두리 켜기 → Apply → Continue</li><li>앱 전환 화면에서 PosterBoard를 위로 밀어 끄기</li>
     <li>잠금화면 길게 누르기 → + → 기기 이름 줄(예: iPad Air)에서 고르기</li></ol>`;

function steps() {
  const kind = d.target === 'ipad' ? 'iPadOS' : 'iOS';
  let h = step(true, `${esc(d.name || d.type)} · ${kind} ${esc(d.version)}`);
  if (d.file === null) return h + step(false, '움직이는 배경화면을 넣을 수 없어요', '<p>27.3 이상은 방법이 없어요.</p>');
  if (d.file === 'ios26') return h + step(false, 'Nugget으로 넣어요', '<p>iOS 26 이하용 파일로 만들었는지 확인하고, 적용 가이드의 Nugget 순서를 따라 하세요.</p>');
  h += step(!!d.erosion, 'Erosion 설치', getting());
  h += step(d.devmode, '개발자 모드 켜기',
    `<p>기기의 설정 → 개인정보 보호 및 보안 → 개발자 모드를 켜요. 스위치는 보이게 해 뒀어요. 재시작 뒤 뜨는 창에서 켜기까지 눌러요.</p>`);
  if (!d.erosion) return h;
  h += step(d.hash_set, 'Erosion에 값 넣기 (처음 한 번)',
    `<p>Erosion → 톱니바퀴 → Container Hashes 칸에 붙여 넣어요. 메모나 메신저로 기기에 보내면 편해요.</p>` +
    copy('PosterBoard', d.posterboard) + copy('Phone', d.phone));
  h += step(null, '배경화면 옮기고 적용하기', MOVE);
  return h;
}

function draw() {
  const el = $('dev');
  el.innerHTML = `<h3><span>이제 기기에 넣어요</span><span class="dv-btns"><button id="dvAgain">다시 확인</button><button id="dvClose">닫기</button></span></h3>` +
    (d.state !== 'ok' ? `<p>${esc(d.message)}</p>` : `<ul>${steps()}</ul>`);
  $('dvClose').onclick = () => $('dvDlg').close();
  $('dvAgain').onclick = () => check();
  el.querySelectorAll('[data-copy]').forEach(b => b.onclick = async () => { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = '복사됨'; });
  if ($('dvIpa')) $('dvIpa').onclick = async e => { e.preventDefault(); location.href = await erosionIpa(); };
  if ($('dvGet')) $('dvGet').onclick = async () => { tools = await ask('api/tools', { method: 'POST' }); check(); };
  if ($('dvDir')) $('dvDir').onclick = () => fetch('api/tools/open', { method: 'POST' });
}

const CSS = `
  #dvDlg { width: 480px; max-width: calc(100vw - 32px); background: var(--card); color: var(--fg); border: 1px solid var(--border); border-radius: 12px; padding: 0; box-shadow: 0 24px 60px #000a; }
  #dvDlg::backdrop { background: #0008; } #dev { padding: 16px 20px 20px; }
  #dev h3 { margin: 0; display: flex; justify-content: space-between; align-items: center; font-size: 15px; font-weight: 600; }
  #dev p { margin: 4px 0 0; color: var(--fg-2); } #dev ul { list-style: none; margin: 12px 0 0; padding: 0; display: flex; flex-direction: column; gap: 10px; }
  #dev ul > li { padding-left: 22px; position: relative; } #dev ul > li::before { content: '○'; position: absolute; left: 0; color: var(--fg-2); }
  #dev ul > li.done::before { content: '✓'; color: var(--accent); } #dev ul > li.done b { color: var(--fg-2); font-weight: 400; }
  #dev ul > li.todo::before { content: '●'; color: #FBBF24; }
  #dev ol { margin: 4px 0 0; padding-left: 18px; color: var(--fg-2); display: flex; flex-direction: column; gap: 3px; }
  #dev button, .dv-a { height: 28px; padding: 0 10px; font-size: 12px; } #dev button.primary { height: 32px; font-size: 13px; }
  .dv-a { display: inline-flex; align-items: center; background: var(--muted); border-radius: var(--r); color: var(--fg); text-decoration: none; } .dv-a:hover { background: var(--border); }
  .dv-web h4 { margin: 14px 0 4px; font-size: 13px; font-weight: 600; } .dv-web ol { gap: 6px; padding-left: 20px; } .dv-web ol b { color: var(--fg); font-weight: 600; }
  .dv-web li .dv-a { height: 24px; margin-left: 6px; vertical-align: middle; } .dv-web small { display: block; margin-top: 2px; font-size: 11px; }
  .dv-web code { font: 11px ui-monospace, Consolas, monospace; } .dv-web .dv-more { margin-top: 10px; } .dv-web .dv-more .dv-a { margin-left: 6px; }
  .dv-web .dv-tip { margin-top: 12px; padding: 10px 12px; background: var(--muted); border-radius: var(--r); } .dv-web .dv-tip b { color: var(--fg); font-weight: 600; }
  .dv-btns { display: flex; gap: 8px; } #dev li .dv-btns { margin-top: 6px; }
  .dv-val { display: flex; align-items: center; gap: 8px; margin-top: 4px; } .dv-val span { color: var(--fg-2); flex: none; width: 76px; }
  .dv-val code { flex: 1; min-width: 0; font: 11px ui-monospace, Consolas, monospace; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }`;

function mount(made) {
  document.head.insertAdjacentHTML('beforeend', `<style>${CSS}</style>`);
  document.body.insertAdjacentHTML('beforeend', '<dialog id="dvDlg"><section id="dev" aria-label="기기에 넣기"></section></dialog>');
  $('dvDlg').onclick = e => { if (e.target === $('dvDlg')) $('dvDlg').close(); };      // a click on the backdrop
  document.addEventListener('astrae:made', () => { made(); if (!$('dvDlg').open) $('dvDlg').showModal(); });
}

// the public site: the steps for the kind of file just made (Erosion, Nugget or the Android app), with links instead of checks
const link = (href, t) => `<a class="dv-a" href="${href}" target="_blank" rel="noopener">${t}</a>`;
const guide = (way, t = '자세한 가이드 보기') => `<p class="dv-more">막히면 ${link('guide.html?doc=' + way, t)}</p>`;
// on an iPhone or iPad (iPadOS says Macintosh, but has a touch screen) / an Android phone the file is already where it is used
const onIos = () => /iPhone|iPad/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
const onAndroid = () => /Android/.test(navigator.userAgent);
const tip = (title, body) => `<p class="dv-tip"><b>${title}</b> ${body}</p>`;
const WAYS = {
  ios27: ['Erosion으로 넣기', () => { const here = onIos(); return `<h4>처음 한 번</h4><ol>
        <li>컴퓨터에 두 파일 받기 ${link('https://github.com/khcrysalis/Impactor/releases/latest', 'Impactor 받기')}${link(EROSION, 'Erosion 받기')}
          <small>Impactor는 <code>windows-x86_64-portable.exe</code>, Erosion은 최신 <code>.ipa</code></small></li>
        <li>기기를 USB로 컴퓨터에 연결 → 기기에서 <b>이 컴퓨터 신뢰</b></li>
        <li>Impactor를 열고 .ipa를 창에 끌어다 놓기 → <b>Install</b> → Apple ID 로그인</li>
        <li>기기 설정 → 일반 → VPN 및 기기 관리 → <b>신뢰</b></li>
        <li>설정 → 개인정보 보호 및 보안 → <b>개발자 모드</b> 켜기 → 재시작 뒤 <b>켜기</b></li>
        <li>기기를 연결한 채 PowerShell에서 아래 한 줄 실행 → 나온 값을 Erosion → 톱니바퀴 → <b>PosterBoard</b> 칸에 넣기
          <div class="dv-val"><code>${esc(CMD)}</code><button data-copy="${esc(CMD)}">복사</button></div></li></ol>
      <h4>배경화면 넣기</h4><ol>
        <li>${here ? '방금 받은 파일은 <b>파일 앱 → 다운로드</b>에 있어요' : '방금 저장한 파일을 기기로 옮기기 (iCloud Drive 등)'}</li>
        <li>Erosion → Tweaks → Custom Wallpapers → <b>Import .tendies</b></li>
        <li>생긴 카드 눌러 선택 → <b>Apply</b> → <b>Continue</b></li>
        <li>앱 전환 화면에서 PosterBoard를 위로 밀어 끄기</li>
        <li>잠금화면 길게 누르기 → <b>+</b> → 기기 이름 줄(예: iPad Air)에서 고르기</li></ol>
      ${here ? '' : tip('다음부터는 휴대폰에서 바로 만들어도 돼요.', `기기의 Safari에서 이 사이트(<code>${esc(location.host)}</code>)를 열고 만들면
        파일이 파일 앱에 저장돼서, 옮기지 않고 Erosion에서 바로 불러올 수 있어요. 처음 한 번 과정만 컴퓨터가 필요해요.`)}
      ${guide('erosion')}`; }],
  ios26: ['Nugget으로 넣기', () => `<p>Nugget은 <b>컴퓨터 프로그램</b>이에요. 기기에는 아무것도 설치하지 않아요. iOS 27에서는 쓰지 마세요.</p>
      <h4>처음 한 번</h4><ol>
        <li>윈도우에 iTunes나 Apple Devices 앱 설치</li>
        <li>컴퓨터에 Nugget 받기 ${link('https://github.com/leminlimez/Nugget/releases', 'Nugget 받기')}</li></ol>
      <h4>배경화면 넣기</h4><ol>
        <li>${onIos() || onAndroid() ? '이 파일을 컴퓨터로 옮기기 (Nugget은 컴퓨터에서 열어요)' : '방금 저장한 파일은 컴퓨터의 다운로드 폴더에 있어요'}</li>
        <li>기기를 USB로 연결 → 기기에서 <b>이 컴퓨터를 신뢰</b></li>
        <li>Nugget → <b>PosterBoard</b>에 파일 추가 → 적용. <b>나의 찾기</b>를 끄라고 나오면 끄고, 끝나면 다시 켜기</li>
        <li>기기가 다시 켜지면 잠금화면 길게 누르기 → 새 배경화면 고르기</li></ol>
      ${guide('nugget')}`],
  android: ['Android 앱으로 넣기', () => { const here = onAndroid(); return `<h4>처음 한 번</h4><ol>
        <li>폰에서 앱 받아 설치하기 ${link('android/astrae-wallpaper.apk', 'APK 받기')}
          <small>출처를 알 수 없는 앱 설치를 허용하라고 나오면 허용해요. Play 프로텍트가 막으면 세부정보 → 그래도 설치</small></li></ol>
      <h4>배경화면 넣기</h4><ol>
        <li>${here ? '방금 받은 zip은 <b>다운로드</b> 폴더에 있어요' : '방금 저장한 zip을 폰으로 옮기기 (메신저, 클라우드 등)'}</li>
        <li>Astrae Wallpaper 앱 → <b>구성 파일 불러오기</b> → zip 고르기</li>
        <li><b>배경화면으로 지정</b> → <b>홈 화면 및 잠금 화면</b></li></ol>
      <p>구성을 바꿀 때는 새 zip을 앱에서 다시 불러오기만 하면 돼요.</p>
      ${here ? '' : tip('다음부터는 폰에서 바로 만들어도 돼요.', `폰 브라우저에서 이 사이트(<code>${esc(location.host)}</code>)를 열고 만들면 zip이 폰에 바로 받아져요.`)}
      ${guide('android')}`; }],
};
function web() {
  const [title, body] = WAYS[document.body.dataset.file || $('ios').value] || WAYS.ios27;
  $('dev').innerHTML = `<h3><span>${title}</span><span class="dv-btns"><button id="dvClose">닫기</button></span></h3><div class="dv-web">${body()}</div>`;
  $('dvClose').onclick = () => $('dvDlg').close();
  $('dev').querySelectorAll('[data-copy]').forEach(b => b.onclick = async () => { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = '복사됨'; });
}

async function check() {
  clearTimeout(timer);
  const j = await ask('api/device');
  if (!j) { if (!$('dvDlg')) mount(web); return; }             // the public site: no program behind the page
  const first = !d;
  d = j;
  if (first) {
    mount(check);
    if (d.state === 'ok' && d.file) $('ios').value = d.file;                              // pick the file this device needs
  }
  if (document.body.dataset.file === 'android') return web();          // the Android app: nothing to check over USB, the public steps
  const need = d.state === 'ok' && d.file === 'ios27' && !d.erosion;      // Erosion is not on the device yet
  if (need) tools = await ask('api/tools') || tools;
  const busy = need && tools && [tools.impactor, tools.erosion].some(x => x.state === 'loading');
  draw();
  if ($('dvDlg').open) timer = setTimeout(check, busy ? 1000 : 4000);      // keep it current only while it is on screen
}
check();
