// The connected iPhone/iPad, when this page runs inside the desktop program (desktop/app.py serves /api/device).
// On the public site that address does not exist, so nothing here shows up.
// It walks through getting the wallpaper onto the device as a checklist: what the program can see it ticks off by
// itself (device, iOS version -> which file, Erosion installed, Developer Mode, the value in Erosion's Settings),
// what it can do it does (fetching Impactor and Erosion, copying the values to paste), and what only
// a finger on the device can do it spells out.
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const IMPACTOR = 'https://github.com/khcrysalis/Impactor/releases/latest/download/Impactor-windows-x86_64-portable.exe';
const EROSION = 'https://github.com/jailbreakdotparty/Erosion/releases/latest';
let d = null, tools = null, timer, open = true;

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

// installing Erosion: the program fetches Impactor and Erosion's .ipa by itself (api/tools); the links are the way out
// when that fails
const HOW = 'Impactor를 열어 Apple ID로 로그인하고, Erosion .ipa를 창에 끌어다 놓아요. 이어서 기기의 설정 → 일반 → VPN 및 기기 관리에서 신뢰를 눌러요.';
function getting() {
  const t = tools && [tools.impactor, tools.erosion], pct = x => x.size ? Math.round(100 * (x.done || 0) / x.size) + '%' : '준비 중';
  if (t && t.every(x => x.state === 'done'))
    return `<p>Impactor와 Erosion을 다운로드 폴더의 AstraeWallpaper에 받아 뒀어요. ${HOW}</p><div class="dv-btns"><button id="dvDir">받은 폴더 열기</button></div>`;
  if (t && !t.some(x => x.state === 'error'))
    return `<p>Impactor와 Erosion을 받는 중이에요 · Impactor ${t[0].state === 'done' ? '완료' : pct(t[0])} · Erosion ${t[1].state === 'done' ? '완료' : pct(t[1])}</p>`;
  return `<p>${t ? '자동으로 받지 못했어요. 아래에서 직접 받아 주세요. ' : ''}${HOW}</p>
     <div class="dv-btns"><a class="dv-a" href="${IMPACTOR}">Impactor 받기</a><a class="dv-a" id="dvIpa" href="${EROSION}" target="_blank" rel="noopener">Erosion 받기</a></div>`;
}

function steps() {
  const kind = d.target === 'ipad' ? 'iPadOS' : 'iOS';
  let h = step(true, `${esc(d.name || d.type)} · ${kind} ${esc(d.version)}`);
  if (d.file === null) return h + step(false, '움직이는 배경화면을 넣을 수 없어요', '<p>27.3 이상은 방법이 없어요. PNG 저장으로 그림 한 장을 쓰세요.</p>');
  if (d.file === 'ios26') return h + step(false, 'Nugget으로 넣어요', '<p>iOS 26 이하용 파일이 골라져 있어요. 배경화면 파일 만들기로 받은 뒤 적용 가이드 4장을 따라 하세요.</p>');
  h += step(!!d.erosion, 'Erosion 설치', getting());
  h += step(d.devmode, '개발자 모드 켜기',
    `<p>기기의 설정 → 개인정보 보호 및 보안 → 개발자 모드를 켜요. 스위치는 보이게 해 뒀어요. 재시작 뒤 뜨는 창에서 켜기까지 눌러요.</p>`);
  if (!d.erosion) return h;
  h += step(d.hash_set, 'Erosion에 값 넣기 (처음 한 번)',
    `<p>Erosion → 톱니바퀴 → Container Hashes 칸에 붙여 넣어요. 메모나 메신저로 기기에 보내면 편해요.</p>` +
    copy('PosterBoard', d.posterboard) + copy('Phone', d.phone));
  h += step(null, '배경화면 옮기고 적용하기',
    `<ol><li>위의 배경화면 파일 만들기로 파일을 받아 기기로 옮기기 (iCloud Drive 등)</li>
     <li>Erosion → Tweaks → Custom Wallpapers → Import .tendies로 파일 고르기</li>
     <li>생긴 카드를 눌러 테두리 켜기 → Apply → Continue</li><li>앱 전환 화면에서 PosterBoard를 위로 밀어 끄기</li>
     <li>잠금화면 길게 누르기 → + → 컬렉션에서 고르기</li></ol>`);
  return h;
}

function draw() {
  const el = $('dev');
  el.innerHTML = `<h3><button id="dvFold" aria-expanded="${open}">기기에 넣기 ${open ? '▾' : '▸'}</button><button id="dvAgain">다시 확인</button></h3>` +
    (open ? d.state !== 'ok' ? `<p>${esc(d.message)}</p>` : `<ul>${steps()}</ul>` : '');
  $('dvFold').onclick = () => { open = !open; draw(); };
  $('dvAgain').onclick = () => check(true);
  el.querySelectorAll('[data-copy]').forEach(b => b.onclick = async () => { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = '복사됨'; });
  if ($('dvDir')) $('dvDir').onclick = () => fetch('api/tools/open', { method: 'POST' });
  if ($('dvIpa')) $('dvIpa').onclick = async e => { e.preventDefault(); location.href = await erosionIpa(); };
}

async function check(byHand) {
  clearTimeout(timer);
  const j = await ask();
  if (!j) return;                                             // the public site: no program behind the page
  const first = !d, was = d && d.state;
  d = j;
  const need = d.state === 'ok' && d.file === 'ios27' && !d.erosion;      // Erosion is not on the device yet: fetch what installs it
  if (need && !(tools && tools.impactor.state === 'done' && tools.erosion.state === 'done'))
    try { tools = await (await fetch('api/tools', { method: 'POST' })).json(); } catch (e) { tools = null; }
  const busy = need && tools && [tools.impactor, tools.erosion].some(x => x.state === 'loading');
  if (first) {
    document.head.insertAdjacentHTML('beforeend', `<style>
      #dev { position: fixed; right: 16px; top: calc(var(--top, 120px) + 12px); z-index: 6; width: 340px; max-height: calc(100vh - var(--top, 120px) - 110px); overflow: auto; background: var(--card); border: 1px solid var(--border); border-radius: var(--r); padding: 10px 14px 12px; font-size: 13px; box-shadow: 0 8px 24px #0008; }
      #dev h3 { margin: 0; display: flex; justify-content: space-between; align-items: center; }
      #dev h3 button { font-size: 13px; } #dvFold { background: none; padding: 0; font-weight: 600; }
      #dev p { margin: 4px 0 0; color: var(--fg-2); } #dev ul { list-style: none; margin: 8px 0 0; padding: 0; display: flex; flex-direction: column; gap: 10px; }
      #dev ul > li { padding-left: 22px; position: relative; } #dev ul > li::before { content: '○'; position: absolute; left: 0; color: var(--fg-2); }
      #dev ul > li.done::before { content: '✓'; color: var(--accent); } #dev ul > li.done b { color: var(--fg-2); font-weight: 400; }
      #dev ul > li.todo::before { content: '●'; color: #FBBF24; }
      #dev ol { margin: 4px 0 0; padding-left: 18px; color: var(--fg-2); display: flex; flex-direction: column; gap: 3px; }
      #dev button, .dv-a { height: 28px; padding: 0 10px; font-size: 12px; }
      .dv-a { display: inline-flex; align-items: center; background: var(--muted); border-radius: var(--r); color: var(--fg); text-decoration: none; } .dv-a:hover { background: var(--border); }
      .dv-btns { display: flex; gap: 8px; margin-top: 6px; }
      .dv-val { display: flex; align-items: center; gap: 8px; margin-top: 4px; } .dv-val span { color: var(--fg-2); flex: none; width: 76px; }
      .dv-val code { flex: 1; min-width: 0; font: 11px ui-monospace, Consolas, monospace; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    </style>`);
    document.body.insertAdjacentHTML('beforeend', '<section id="dev" aria-label="기기에 넣기"></section>');
  }
  if (d.state === 'ok' && d.file && (byHand || was !== 'ok')) $('ios').value = d.file;      // pick the file this device needs
  draw();
  if (document.visibilityState === 'visible') timer = setTimeout(check, busy ? 1000 : d.state === 'ok' && d.erosion && d.devmode ? 20000 : 4000);
}
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') check(); });
check();
