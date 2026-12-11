// The connected iPhone/iPad, when this page runs inside the desktop program (desktop/app.py serves /api/device).
// On the public site that address does not exist, so nothing here shows up.
// It walks through getting the wallpaper onto the device as a checklist: what the program can see it ticks off by
// itself (device, iOS version -> which file, Erosion installed, Developer Mode, the value in Erosion's Settings),
// what it can do it does on one click (download links, importing the wallpaper into Erosion), and what only
// a finger on the device can do it spells out.
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const IMPACTOR = 'https://github.com/khcrysalis/Impactor/releases/latest/download/Impactor-windows-x86_64-portable.exe';
const EROSION = 'https://github.com/jailbreakdotparty/Erosion/releases/latest';
let d = null, timer, sending = false, sent = '', open = true;

async function ask() {
  try {
    const r = await fetch('api/device');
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

function steps() {
  const kind = d.target === 'ipad' ? 'iPadOS' : 'iOS';
  let h = step(true, `${esc(d.name || d.type)} · ${kind} ${esc(d.version)}`);
  if (d.file === null) return h + step(false, '움직이는 배경화면을 넣을 수 없어요', '<p>27.3 이상은 방법이 없어요. PNG 저장으로 그림 한 장을 쓰세요.</p>');
  if (d.file === 'ios26') return h + step(false, 'Nugget으로 넣어요', '<p>iOS 26 이하용 파일이 골라져 있어요. 배경화면 파일 만들기로 받은 뒤 적용 가이드 4장을 따라 하세요.</p>');
  h += step(!!d.erosion, 'Erosion 설치',
    `<p>Impactor와 Erosion을 받아요. Impactor를 열어 Apple ID로 로그인하고, 받은 .ipa를 창에 끌어다 놓아요. 이어서 기기의 설정 → 일반 → VPN 및 기기 관리에서 신뢰를 눌러요.</p>
     <div class="dv-btns"><a class="dv-a" href="${IMPACTOR}">Impactor 받기</a><a class="dv-a" id="dvIpa" href="${EROSION}" target="_blank" rel="noopener">Erosion 받기</a></div>`);
  h += step(d.devmode, '개발자 모드 켜기',
    `<p>기기의 설정 → 개인정보 보호 및 보안 → 개발자 모드를 켜요. 스위치는 보이게 해 뒀어요. 재시작 뒤 뜨는 창에서 켜기까지 눌러요.</p>`);
  if (!d.erosion) return h;
  h += step(sent ? true : false, '배경화면을 Erosion에 넣기',
    `<p>지금 구성을 파일로 만들어 Erosion에 바로 넣어요. Erosion이 묻는 값도 같이 넣어요. 기기에서 Erosion은 닫아 두세요.</p>
     <div class="dv-btns"><button class="primary" id="dvSend" ${sending ? 'disabled' : ''}>${sending ? '넣는 중...' : '만들어서 넣기'}</button></div>`);
  if (sent) h += `<li class="msg">${esc(sent)} <button id="dvMore">다시 넣기</button></li>`;
  h += step(null, '기기에서 마무리',
    `<ol><li>Erosion → Tweaks → Custom Wallpapers. 카드가 켜진 채로 들어 있어요</li><li>오른쪽 위 Apply → Continue</li>
     <li>앱 전환 화면에서 PosterBoard를 위로 밀어 끄기</li><li>잠금화면 길게 누르기 → + → 컬렉션에서 고르기</li></ol>
     <details><summary>값을 직접 넣어야 할 때</summary><p>Custom Wallpapers가 회색이면 Erosion → 톱니바퀴 → Container Hashes 칸에 붙여 넣어요.</p>` +
     copy('PosterBoard', d.posterboard) + copy('Phone', d.phone) + `</details>`);
  return h;
}

function draw() {
  const el = $('dev');
  el.innerHTML = `<h3><button id="dvFold" aria-expanded="${open}">기기에 넣기 ${open ? '▾' : '▸'}</button><button id="dvAgain">다시 확인</button></h3>` +
    (open ? d.state !== 'ok' ? `<p>${esc(d.message)}</p>` : `<ul>${steps()}</ul>` : '');
  $('dvFold').onclick = () => { open = !open; draw(); };
  $('dvAgain').onclick = () => check(true);
  el.querySelectorAll('[data-copy]').forEach(b => b.onclick = async () => { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = '복사됨'; });
  if ($('dvIpa')) $('dvIpa').onclick = async e => { e.preventDefault(); location.href = await erosionIpa(); };
  if ($('dvSend')) $('dvSend').onclick = send;
  if ($('dvMore')) $('dvMore').onclick = () => { sent = ''; draw(); };
}

async function send() {
  sending = true; draw();
  let said;
  try {
    const out = await window.astrae.build('ios27');
    const r = await fetch('api/device/install?name=' + encodeURIComponent(`astrae_${window.astrae.target()}.tendies`), { method: 'POST', body: out.blob });
    const j = await r.json(); said = j.message; if (j.ok) sent = said;
  } catch (e) { said = '실패: ' + e.message; }
  sending = false; draw();
  if (!sent) alert(said);
}

async function check(byHand) {
  clearTimeout(timer);
  const j = await ask();
  if (!j) return;                                             // the public site: no program behind the page
  const first = !d, was = d && d.state;
  d = j;
  if (first) {
    document.head.insertAdjacentHTML('beforeend', `<style>
      #dev { position: fixed; right: 16px; top: calc(var(--top, 120px) + 12px); z-index: 6; width: 340px; max-height: calc(100vh - var(--top, 120px) - 110px); overflow: auto; background: var(--card); border: 1px solid var(--border); border-radius: var(--r); padding: 10px 14px 12px; font-size: 13px; box-shadow: 0 8px 24px #0008; }
      #dev h3 { margin: 0; display: flex; justify-content: space-between; align-items: center; }
      #dev h3 button { font-size: 13px; } #dvFold { background: none; padding: 0; font-weight: 600; }
      #dev p { margin: 4px 0 0; color: var(--fg-2); } #dev ul { list-style: none; margin: 8px 0 0; padding: 0; display: flex; flex-direction: column; gap: 10px; }
      #dev ul > li { padding-left: 22px; position: relative; } #dev ul > li::before { content: '○'; position: absolute; left: 0; color: var(--fg-2); }
      #dev ul > li.done::before { content: '✓'; color: var(--accent); } #dev ul > li.done b { color: var(--fg-2); font-weight: 400; }
      #dev ul > li.todo::before { content: '●'; color: #FBBF24; } #dev ul > li.msg::before { content: ''; } #dev ul > li.msg { color: var(--fg-2); }
      #dev ol { margin: 4px 0 0; padding-left: 18px; color: var(--fg-2); display: flex; flex-direction: column; gap: 3px; }
      #dev button, .dv-a { height: 28px; padding: 0 10px; font-size: 12px; } #dev button.primary { height: 32px; font-size: 13px; }
      .dv-a { display: inline-flex; align-items: center; background: var(--muted); border-radius: var(--r); color: var(--fg); text-decoration: none; } .dv-a:hover { background: var(--border); }
      .dv-btns { display: flex; gap: 8px; margin-top: 6px; } #dev details { margin-top: 6px; color: var(--fg-2); } #dev summary { cursor: pointer; }
      .dv-val { display: flex; align-items: center; gap: 8px; margin-top: 4px; } .dv-val span { color: var(--fg-2); flex: none; width: 76px; }
      .dv-val code { flex: 1; min-width: 0; font: 11px ui-monospace, Consolas, monospace; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    </style>`);
    document.body.insertAdjacentHTML('beforeend', '<section id="dev" aria-label="기기에 넣기"></section>');
  }
  if (d.state === 'ok' && d.file && (byHand || was !== 'ok')) $('ios').value = d.file;      // pick the file this device needs
  if (!sending) draw();
  if (document.visibilityState === 'visible') timer = setTimeout(check, d.state === 'ok' && d.erosion && d.devmode ? 20000 : 4000);
}
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') check(); });
check();
