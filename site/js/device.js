// The connected iPhone/iPad, when this page runs inside the desktop program (desktop/app.py serves /api/device).
// On the public site that address does not exist, so nothing here shows up.
// It tells which wallpaper file the device needs, reads the two values Erosion's Settings ask for, and can put the
// finished wallpaper into Erosion's folder on the device. Everything inside Erosion is still done by hand.
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const HOW = {
  ios27: 'Erosion 앱으로 넣어요 (iOS 27 파일)',
  ios26: 'Nugget으로 넣어요 (iOS 26 이하 파일)',
  null: '27.3 이상은 움직이는 배경화면을 넣을 수 없어요. PNG 저장을 쓰세요',
};
let d = null, timer, sending = false, note = '';

async function ask() {
  try {
    const r = await fetch('api/device');
    return r.ok && (r.headers.get('content-type') || '').includes('json') ? await r.json() : null;
  } catch (e) { return null; }
}

function row(label, value, cls = '') { return `<div class="dv-row"><span>${label}</span><b class="${cls}">${value}</b></div>`; }
function value(label, v) {
  return v ? `<div class="dv-row"><span>${label}</span><code>${esc(v)}</code><button data-copy="${esc(v)}">복사</button></div>` : row(label, '못 읽음', 'bad');
}

function draw() {
  const el = $('dev');
  if (d.state !== 'ok') { el.innerHTML = `<h3>기기 <button id="dvAgain">다시 확인</button></h3><p>${esc(d.message)}</p>`; }
  else {
    const kind = d.target === 'ipad' ? 'iPadOS' : 'iOS', can = d.erosion && d.file === 'ios27';
    el.innerHTML = `<h3>기기 <button id="dvAgain">다시 확인</button></h3>` +
      row(esc(d.name || d.type), `${kind} ${esc(d.version)}`) +
      `<p>${HOW[d.file]}</p>` +
      (d.file === 'ios27'
        ? row('개발자 모드', d.devmode == null ? '모름' : d.devmode ? '켜짐' : '꺼짐', d.devmode === false ? 'bad' : '') +
          row('Erosion', d.erosion ? '설치됨' : '없음 · 가이드 3장', d.erosion ? '' : 'bad') +
          `<p class="dv-sub">Erosion → Settings → Container Hashes에 넣는 값</p>` + value('PosterBoard', d.posterboard) + value('Phone', d.phone) +
          `<button class="primary" id="dvSend" ${can && !sending ? '' : 'disabled'}>${sending ? '보내는 중...' : '배경화면을 기기로 보내기'}</button>`
        : '') +
      (note ? `<p class="dv-note">${esc(note)}</p>` : '');
  }
  $('dvAgain').onclick = () => check(true);
  el.querySelectorAll('[data-copy]').forEach(b => b.onclick = async () => { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = '복사됨'; });
  if ($('dvSend')) $('dvSend').onclick = send;
}

async function send() {
  sending = true; note = ''; draw();
  try {
    const out = await window.astrae.build('ios27');
    const r = await fetch('api/device/send?name=' + encodeURIComponent(`astrae_${window.astrae.target()}.tendies`), { method: 'POST', body: out.blob });
    note = (await r.json()).message;
  } catch (e) { note = '실패: ' + e.message; }
  sending = false; draw();
}

async function check(byHand) {
  clearTimeout(timer);
  const j = await ask();
  if (!j) return;                                             // the public site: no program behind the page
  const first = !d, was = d && d.state;
  d = j;
  if (first) {
    document.head.insertAdjacentHTML('beforeend', `<style>
      #dev { position: fixed; right: 16px; top: calc(var(--top, 120px) + 12px); z-index: 6; width: 320px; background: var(--card); border: 1px solid var(--border); border-radius: var(--r); padding: 12px 14px; font-size: 13px; box-shadow: 0 8px 24px #0008; display: flex; flex-direction: column; gap: 6px; }
      #dev h3 { margin: 0; font-size: 13px; display: flex; justify-content: space-between; align-items: center; }
      #dev p { margin: 0; color: var(--fg-2); } #dev .dv-sub { margin-top: 4px; font-size: 12px; } #dev .dv-note { color: var(--fg); }
      #dev button { height: 28px; padding: 0 10px; font-size: 12px; } #dev button.primary { height: 34px; margin-top: 4px; font-size: 13px; }
      .dv-row { display: flex; align-items: center; gap: 8px; } .dv-row span { color: var(--fg-2); flex: none; } .dv-row b { margin-left: auto; font-weight: 600; }
      .dv-row b.bad { color: #FCA5A5; } .dv-row code { margin-left: auto; font: 11px ui-monospace, Consolas, monospace; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    </style>`);
    document.body.insertAdjacentHTML('beforeend', '<section id="dev" aria-label="연결된 기기"></section>');
  }
  if (d.state === 'ok' && d.file && (byHand || was !== 'ok')) $('ios').value = d.file;      // pick the file this device needs
  draw();
  if (document.visibilityState === 'visible') timer = setTimeout(check, d.state === 'ok' ? 20000 : 4000);
}
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') check(); });
check();
