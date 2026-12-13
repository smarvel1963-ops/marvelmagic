// quad.js - Magic 4-Screen (Scott 12/13: "do we have a way to make a 4 screen pic and choose what is in 4 screens?" -> "Yes, build it").
// Save to: C:\MarvelApps\marvelmagic\js\quad.js
// Four boxes on one screen; you pick what plays in each. Only streams that are allowed to play inside another page can go in a box:
// YouTube live channels (news, weather, space), free movies on YouTube, or any YouTube link. Netflix, Sling, Peacock, ESPN and the other paid
// apps refuse to play inside another app, so paid games get a button to YouTube TV, whose own Multiview shows 4 games at once.
// Every box starts muted; tap a box (or its 🔊) and the sound comes from that one only. The 4 picks are kept on this device.
const QUAD_LIVE = [   // YouTube channel ids, read from each channel's own YouTube page 12/13; a box shows whatever that channel has live right now
  ['ABC News Live', 'UCBi2mrWuNuyYy4gbM6fU18Q', 'News'], ['NBC News NOW', 'UCeY0bbntWzzVIaj2z3QigXg', 'News'], ['CBS News', 'UC8p1vwvWtl6T73JiExfWs1g', 'News'],
  ['LiveNOW from FOX', 'UCyEUZXhmHr2rXGVHqX4gt7g', 'News'], ['NewsNation', 'UCCjG8NtOig0USdrT5D1FpxQ', 'News'], ['Scripps News', 'UCTln5ss6h6L_xNfMeujfPbg', 'News'],
  ['Sky News', 'UCoMdktPbSTixAyNGwb-UYkQ', 'News'], ['Al Jazeera English', 'UCNye-wNBqNL5ZzHSJj3l8Bg', 'News'], ['Bloomberg TV', 'UCdK2BueKxC9VxXh7e1Ne4oQ', 'Business'],
  ['FOX Weather', 'UC1FbPiXx59_ltnFVx7IxWow', 'Weather'], ['NASA', 'UCLA_DiR1FfKNvjuUpBHmylQ', 'Space'],
];
const Q = { boxes: load('quad', [null, null, null, null]), sound: 0, pickFor: null, ytFree: null };
const qEmbed = b => b.kind === 'live' ? `https://www.youtube.com/embed/live_stream?channel=${encodeURIComponent(b.id)}&autoplay=1&mute=1&enablejsapi=1&playsinline=1`
  : `https://www.youtube.com/embed/${encodeURIComponent(b.id)}?autoplay=1&mute=1&enablejsapi=1&playsinline=1&rel=0`;
const ytId = u => { const m = String(u || '').match(/(?:youtu\.be\/|[?&]v=|\/embed\/|\/live\/|\/shorts\/)([A-Za-z0-9_-]{11})/); return m ? m[1] : (/^[A-Za-z0-9_-]{11}$/.test(String(u || '').trim()) ? String(u).trim() : null); };

function quadOpen() {
  let el = document.getElementById('quad');
  if (!el) { el = document.createElement('div'); el.id = 'quad'; document.body.appendChild(el); }
  el.hidden = false; document.body.classList.add('quadon'); quadDraw();
  const f = el.querySelector('.qbox button, .qbox'); if (f) f.focus();
}
function quadClose() { const el = document.getElementById('quad'); if (el) { el.innerHTML = ''; el.hidden = true; } document.body.classList.remove('quadon'); }
function quadDraw() {
  const el = document.getElementById('quad'); if (!el) return;
  el.innerHTML = `<div class="qhead"><b>🔲 Magic 4-Screen</b><span class="fine">Tap a box for its sound · picks stay on this device</span>
      <a class="btn alt" href="https://tv.youtube.com/" target="_blank" rel="noopener" title="Paid games: YouTube TV's own Multiview shows 4 games at once">🏈 Paid games: YouTube TV Multiview</a>
      <button class="btn alt" data-qclear>Clear all</button><button class="btn" data-qclose aria-label="Close 4-Screen">✕ Close</button></div>
    <div class="qgrid">${Q.boxes.map((b, i) => `<div class="qbox${b && Q.sound === i ? ' snd' : ''}" data-qbox="${i}">
      ${b ? `<iframe id="qf${i}" src="${esc(qEmbed(b))}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen title="${esc(b.label)}"></iframe>
        <div class="qbar"><span>${Q.sound === i ? '🔊' : '🔇'} ${esc(b.label)}</span><button class="btn alt" data-qsnd="${i}">${Q.sound === i ? '🔊 Sound on' : '🔊 Sound here'}</button><button class="btn alt" data-qpick="${i}">↻ Change</button><button class="btn alt" data-qx="${i}" aria-label="Empty this box">✕</button></div>`
      : `<button class="qempty" data-qpick="${i}"><span>＋</span>Pick what plays here</button>`}</div>`).join('')}</div>`;
  setTimeout(() => { quadListen(); quadSound(); }, 1500);   // the players need a moment before they take mute / unmute (and report errors)
  setTimeout(quadListen, 4000);
}
function qCmd(i, func) { const f = document.getElementById('qf' + i); try { f && f.contentWindow.postMessage(JSON.stringify({ event: 'command', func, args: [] }), '*'); } catch {} }
function quadSound() { Q.boxes.forEach((b, i) => { if (b) qCmd(i, Q.sound === i ? 'unMute' : 'mute'); }); }
function quadSet(i, b) { Q.boxes[i] = b; save('quad', Q.boxes); if (b) Q.sound = i; quadDraw(); }

async function quadPick(i) {
  Q.pickFor = i;
  const b = $('back'); if (b.open) b.close();
  const live = QUAD_LIVE.map(([n, id, g], k) => `<button class="btn alt qpl" data-qlive="${k}">📡 ${esc(n)} <small>${g}</small></button>`).join('');
  b.innerHTML = `<b>Box ${i + 1}: what should play?</b>
    <p class="fine" style="margin:6px 0">Live channels (whatever they have on now)</p><div class="qpicks">${live}</div>
    <p class="fine" style="margin:10px 0 6px">A free movie on YouTube</p><form id="qmf" class="search"><input id="qmq" placeholder="Movie name, like Rocky" aria-label="Free movie name"><button class="btn">Find</button></form><div id="qmr" class="qpicks"></div>
    <p class="fine" style="margin:10px 0 6px">Or paste any YouTube link</p><form id="qlf" class="search"><input id="qlq" placeholder="https://www.youtube.com/watch?v=..." aria-label="YouTube link"><button class="btn">Play</button></form>
    <p class="fine" style="opacity:.75">Netflix, Sling, Peacock, ESPN and other paid apps can't play inside another app, so they can't go in a box.</p>
    <div class="act"><button class="btn alt" data-qpx>Cancel</button></div>`;
  b.querySelectorAll('[data-qlive]').forEach(x => x.onclick = () => { const [n, id] = QUAD_LIVE[Number(x.dataset.qlive)]; b.close(); quadSet(i, { kind: 'live', id, label: n }); });
  b.querySelector('[data-qpx]').onclick = () => b.close();
  b.querySelector('#qlf').onsubmit = e => { e.preventDefault(); const v = ytId(b.querySelector('#qlq').value); if (!v) { b.querySelector('#qlq').value = ''; b.querySelector('#qlq').placeholder = 'That is not a YouTube link - try again'; return; } b.close(); quadSet(i, { kind: 'video', id: v, label: 'YouTube video' }); };
  b.querySelector('#qmf').onsubmit = async e => { e.preventDefault(); await quadFindMovie(b.querySelector('#qmq').value, b, i); };
  b.showModal(); const f = b.querySelector('[data-qlive]'); if (f) f.focus();
}
async function quadFindMovie(q, b, i) {
  const out = b.querySelector('#qmr'); q = String(q || '').trim().toLowerCase(); if (!q) return;
  if (!Q.ytFree) { out.innerHTML = '<span class="fine">Loading the free movie list…</span>'; try { Q.ytFree = (await fetch('youtube_free.json').then(r => r.json())).m || []; } catch { Q.ytFree = []; } }
  const hits = Q.ytFree.filter(m => String(m[1]).toLowerCase().includes(q)).slice(0, 8);
  out.innerHTML = hits.length ? hits.map((m, k) => `<button class="btn alt qpl" data-qm="${k}">🎬 ${esc(m[1])} <small>${m[2] || ''}</small></button>`).join('') : '<span class="fine">No free YouTube movie by that name.</span>';
  out.querySelectorAll('[data-qm]').forEach(x => x.onclick = async () => {
    const m = hits[Number(x.dataset.qm)]; x.disabled = true; x.textContent = 'Finding it on YouTube…';
    try {
      const w = await relay({ a: 'where', id: m[0] });
      const yt = (w.sources || []).map(s => ytId(s.web)).find(Boolean);
      if (!yt) { x.textContent = 'YouTube link not found for this one'; return; }
      b.close(); quadSet(i, { kind: 'video', id: yt, label: m[1] });
    } catch { x.textContent = 'Could not reach the movie lookup - try again'; x.disabled = false; }
  });
}
document.addEventListener('click', e => {
  const t = e.target.closest('[data-quad],[data-qclose],[data-qclear],[data-qpick],[data-qsnd],[data-qx],.qbox');
  if (!t) return;
  if (t.hasAttribute('data-quad')) { e.preventDefault(); quadOpen(); return; }
  if (t.hasAttribute('data-qclose')) { quadClose(); return; }
  if (t.hasAttribute('data-qclear')) { Q.boxes = [null, null, null, null]; save('quad', Q.boxes); quadDraw(); return; }
  if (t.dataset.qpick != null) { quadPick(Number(t.dataset.qpick)); return; }
  if (t.dataset.qx != null) { quadSet(Number(t.dataset.qx), null); return; }
  const i = Number(t.dataset.qsnd != null ? t.dataset.qsnd : t.dataset.qbox);
  if (Q.boxes[i] && Q.sound !== i) { Q.sound = i; quadSound(); document.querySelectorAll('.qbox').forEach((el, k) => { el.classList.toggle('snd', k === i); const s = el.querySelector('.qbar span'); if (s && Q.boxes[k]) s.textContent = (k === i ? '🔊 ' : '🔇 ') + Q.boxes[k].label; const sb = el.querySelector('[data-qsnd]'); if (sb) sb.textContent = k === i ? '🔊 Sound on' : '🔊 Sound here'; }); }
});
document.addEventListener('keydown', e => { if ((e.key === 'Escape' || e.key === 'Backspace' || e.key === 'GoBack') && document.body.classList.contains('quadon') && !$('back').open) { e.preventDefault(); quadClose(); } });
// Some videos are set by their owner to play only on YouTube itself. The player tells us (onError 101 / 150): that box says so plainly
// and offers another pick, instead of YouTube's grey "unavailable" card.
window.addEventListener('message', e => {
  if (!/youtube\.com$/.test(new URL(e.origin || 'http://x').hostname)) return;
  let d; try { d = typeof e.data === 'string' ? JSON.parse(e.data) : e.data; } catch { return; }
  if (!d || d.event !== 'onError') return;
  const i = Q.boxes.findIndex((b, k) => { const f = document.getElementById('qf' + k); return f && f.contentWindow === e.source; });
  const box = i >= 0 && document.querySelector(`[data-qbox="${i}"]`); if (!box || box.querySelector('.qerr')) return;
  box.insertAdjacentHTML('beforeend', `<div class="qerr"><b>This one only plays on YouTube itself.</b><span>Its owner doesn't allow it inside other apps.</span><button class="btn" data-qpick="${i}">↻ Pick something else</button></div>`);
});
function quadListen() { Q.boxes.forEach((b, i) => { const f = document.getElementById('qf' + i); if (f) try { f.contentWindow.postMessage(JSON.stringify({ event: 'listening', id: 'qf' + i, channel: 'widget' }), '*'); } catch {} }); }
