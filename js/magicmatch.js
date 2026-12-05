/* magicmatch.js
   Save to: C:\MarvelApps\marvelmagic\js\magicmatch.js
   MAGIC MATCH (Scott 12/05: "yes build magic match", from the Marvel Magic 2.0 plan he pasted - "Select who's watching, the mood, available
   time ... Marvel Magic gives three strong recommendations instead of hundreds of thumbnails, explaining why each fits").
   Home's big button opens it: who's watching (you + the people in your household), the mood, how much time -> 3 movies, each with
   Magic Match % (from the likes, moods, ratings and saved shows of the people watching), Family Match % when more than one is watching,
   and the reasons in plain words. Only movies on a service you have or free; never one you've watched; Kids Lock or a kid watching =
   family movies only. The pool is Browse's 3,000 most popular movies (catalogs/browse_top.json; all 43,000 when Browse has loaded them).
   The ★ rating is TMDB's and says so. Remote: every choice is a button; Back closes it. After editing run  python tools\stamp_versions.py */
const MM_TIMES = [['Under 1½ hours', 95], ['About 2 hours', 130], ['Any length', 0]];
const MM_MOODS = ['Any mood', 'Funny', 'Action', 'Mystery', 'Romance', 'Scary', 'Feel-good', 'Family Night', 'True story'];
const mmState = () => (S.mm = S.mm || { open: false, who: ['me'], mood: 'Any mood', time: 0, picks: null, shown: [] });
const mmOpen = () => S.tab === HOME && !!(S.mm && S.mm.open);
// the people who can be picked: you, then everyone in your household (kids marked)
function mmPeople() {
  const meName = (typeof profName === 'function' && profName()) || 'Me';
  const out = [{ id: 'me', name: meName, kid: typeof kidsOn === 'function' && kidsOn() }];
  for (const m of ((S.house && S.house.members) || [])) if (m && m.id && m.id !== S.prof) out.push({ id: m.id, name: m.name || 'Someone', kid: m.type === 'Kid' });
  return out;
}
// one person's taste: genre -> weight, from the same things the rest of the app uses (likes, moods, saved shows, hearts)
function mmTaste(id) {
  const p = id === 'me' ? { likes: S.likes, moods: S.moods, list: S.list, ratings: S.ratings } : ((S.profiles || {})[id] || {});
  const t = {}, add = (g, w) => { if (g) t[g] = (t[g] || 0) + w; };
  for (const g of (p.likes || [])) add(g, 3);
  for (const m of (p.moods || [])) for (const g of (MOOD2G[m] || [])) add(g, 1.5);
  for (const sh of (p.list || [])) for (const g of (sh.genres || [])) add(g, 1);
  for (const r of Object.values(p.ratings || {})) for (const g of (r.genres || [])) add(g, ((r.score || 3) - 3) * 0.8);
  return t;
}
// how well a movie fits one person: 0..1 (no likes told yet = a neutral 0.5)
const mmGenres = x => (x.genres && x.genres.length ? x.genres : (x.show && x.show.genres) || []);
function mmFit(x, t) {
  const pos = Object.values(t).filter(v => v > 0); if (!pos.length) return 0.5;
  const top = Math.max(...pos), gs = mmGenres(x);
  let s = 0; for (const g of gs) s += t[g] || 0;
  return Math.max(0, Math.min(1, 0.25 + s / (top * 1.6)));
}
const mmRating = x => Number(x.rating) || Number(x.show && x.show.rating && x.show.rating.average) || 0;
const mmQuality = x => Math.max(0, Math.min(1, (mmRating(x) - 5.5) / 3));
const mmPct = (fit, x) => Math.round(Math.min(99, 52 + fit * 34 + mmQuality(x) * 13));
const mmMins = m => m ? (m >= 60 ? Math.floor(m / 60) + 'h ' : '') + (m % 60) + 'm' : '';
function mmPool() {
  const src = (typeof BW_ALL !== 'undefined' && BW_ALL && BW_ALL.items) || (typeof BW_TOP !== 'undefined' && BW_TOP && BW_TOP.items) || null;
  return src;
}
function mmFind(more) {
  const st = mmState(), pool = mmPool(); if (!pool) return null;
  const people = mmPeople().filter(p => st.who.includes(p.id)); if (!people.length) people.push(mmPeople()[0]);
  const kids = people.some(p => p.kid) || (typeof kidsOn === 'function' && kidsOn());
  const maxM = st.time, moodG = st.mood !== 'Any mood' ? (MOOD2G[st.mood] || []) : [];
  const seen = new Set((S.history || []).map(h => String(h.title || '').toLowerCase()));
  const tastes = people.map(p => mmTaste(p.id));
  if (!more) st.shown = [];
  const shown = new Set(st.shown);
  const cands = [];
  for (const x of pool) {
    if (!x || !x.title || shown.has(x.key) || seen.has(x.title.toLowerCase())) continue;
    if (!x.svc || !hasIt(x.svc)) continue;                                   // on a service you have, or free
    if ((Number(x.votes) || 0) < 150 || (Number(x.rating) || 0) < 6.2) continue;
    if (maxM && (!x.mins || x.mins > maxM || x.mins < 60)) continue;
    if (kids && !x.kid) continue;
    if (moodG.length && !(x.genres || []).some(g => moodG.includes(g))) continue;
    const fits = tastes.map(t => mmFit(x, t)), each = fits.map(f => mmPct(f, x));
    const fam = each.length > 1 ? Math.round(each.reduce((a, b) => a + b, 0) / each.length - (Math.max(...each) - Math.min(...each)) / 2) : null;
    const score = (fam != null ? fam : each[0]) + Math.min(3, Math.log10((Number(x.votes) || 1)) - 2);
    cands.push({ x, each, fam, score });
  }
  cands.sort((a, b) => b.score - a.score);
  const out = [], used = new Set();
  for (const c of cands) {                                                   // three different kinds of movie when possible
    const g0 = (c.x.genres || [])[0] || '';
    if (out.length < 3 && (!used.has(g0) || cands.length < 12)) { out.push(c); used.add(g0); }
    if (out.length === 3) break;
  }
  for (const c of cands) { if (out.length >= 3) break; if (!out.includes(c)) out.push(c); }
  for (const c of out) st.shown.push(c.x.key);
  return { picks: out, people, kids, total: cands.length };
}
function mmWhy(c, res) {
  const st = mmState(), x = c.x, why = [];
  const t = {}; for (const p of res.people) for (const [g, v] of Object.entries(mmTaste(p.id))) t[g] = (t[g] || 0) + v;
  const g = (x.genres || []).filter(k => (t[k] || 0) > 0).sort((a, b) => t[b] - t[a])[0];
  if (g) why.push(res.people.length > 1 ? `Your group likes ${g}` : `You like ${g}`);
  if (st.mood !== 'Any mood') why.push(`Fits a ${st.mood.toLowerCase()} mood`);
  if (x.mins) why.push(st.time ? `Fits your time: ${mmMins(x.mins)}` : `Runs ${mmMins(x.mins)}`);
  why.push(mlFreeSvc(x.svc) ? `Free on ${x.svc}` : `On ${x.svc}, one of your services`);
  if (x.rating) why.push(`★ ${x.rating} from ${Number(x.votes).toLocaleString()} ratings (TMDB)`);
  if (res.kids) why.push('Family-friendly');
  return why.slice(0, 5);
}
function magicMatchPage() {
  const st = mmState(), people = mmPeople();
  if (!mmPool()) { if (typeof bwLoad === 'function') bwLoad('top'); }
  const chip = (on, attr, val, label) => `<button class="chip${on ? ' on' : ''}" ${attr}="${esc(String(val))}" aria-pressed="${on}">${esc(label)}</button>`;
  const ask = `<section class="mmask">
    <div class="mmq"><h3>Who's watching?</h3><div class="stchips">${people.map(p => chip(st.who.includes(p.id), 'data-mmwho', p.id, (p.kid ? '🧒 ' : '') + p.name)).join('')}</div></div>
    <div class="mmq"><h3>What's the mood?</h3><div class="stchips">${MM_MOODS.map(m => chip(st.mood === m, 'data-mmmood', m, m)).join('')}</div></div>
    <div class="mmq"><h3>How much time?</h3><div class="stchips">${MM_TIMES.map(([l, v]) => chip(st.time === v, 'data-mmtime', v, l)).join('')}</div></div>
    <div class="mmgo"><button class="btn mmfind" data-mmfind>✨ Find our 3 picks</button><button class="btn alt" data-mmclose>Close</button></div></section>`;
  let body = '';
  if (st.picks === 'wait') body = `<p class="fine mmwait">Loading the movie lists…</p>`;
  else if (st.picks) {
    const res = st.picks;
    body = !res.picks.length ? `<p class="fine mmwait">Nothing fits all of that on your services. Try another mood or Any length.</p>` :
      `<section class="mmres"><h2>Tonight's Magic Match</h2><div class="mmcards">${res.picks.map((c, i) => {
        const x = c.x, pct = c.fam != null ? null : c.each[0];
        return `<div class="mmcard"><div class="mmart">${x.img ? `<img src="${esc(x.img)}" alt="" loading="lazy">` : ''}</div><div class="mmin">
          <h3>${esc(x.title)}${x.year ? ` <small>(${esc(String(x.year))})</small>` : ''}</h3>
          <div class="mmscore">${pct != null ? `<span class="mmpct">${pct}%</span><small>Magic Match</small>` : `<span class="mmpct">${c.fam}%</span><small>Family Match</small>`}</div>
          ${c.fam != null ? `<div class="mmeach">${res.people.map((p, k) => `<span>${esc(p.name)} ${c.each[k]}%</span>`).join('')}</div>` : ''}
          <ul class="mmwhy">${mmWhy(c, res).map(w => `<li>${esc(w)}</li>`).join('')}</ul>
          <button class="btn mmwatch" data-mmwatch="${i}">▶ Watch on ${esc(x.svc)}</button></div></div>`; }).join('')}</div>
        <div class="mmgo"><button class="btn alt" data-mmmore>🔄 Show me 3 more</button></div>
        <p class="fine">Magic Match % is our estimate from the likes, moods, ratings and saved shows of the people watching. ★ ratings are TMDB's.</p></section>`;
  }
  return `<div class="mmpage"><div class="mmhead"><h1>✨ Magic Match</h1><p>What should we watch tonight? Three picks that fit who's watching, the mood and your time.</p></div>${ask}${body}</div>`;
}
const mmBanner = () => `<section class="mmbanner"><div><b>✨ Tonight's Magic Match</b><small>Can't decide? Tell us who's watching, the mood and your time. We'll pick 3.</small></div><button class="btn" data-mmopen>Find something great</button></section>`;
function mmRedraw(focusSel) { draw(); window.scrollTo(0, 0); const f = focusSel && document.querySelector(focusSel); if (f) f.focus({ preventScroll: true }); }
function mmRun(more) {
  const st = mmState(); st.lastMore = !!more;
  if (!mmPool()) { st.picks = 'wait'; if (typeof bwLoad === 'function') bwLoad('top'); mmRedraw('[data-mmfind]'); return; }
  st.picks = mmFind(more); draw();
  const r = document.querySelector('.mmres'); if (r) r.scrollIntoView({ block: 'start' });
  const w = document.querySelector('[data-mmwatch]'); if (w) w.focus({ preventScroll: true });
}
document.addEventListener('click', e => {
  const t = e.target.closest && e.target.closest('button'); if (!t) return;
  const st = mmState();
  if (t.hasAttribute('data-mmopen')) { st.open = true; st.picks = null; mmRedraw('[data-mmfind]'); return; }
  if (!mmOpen()) return;
  if (t.hasAttribute('data-mmclose')) { st.open = false; mmRedraw(); return; }
  if (t.dataset.mmwho) { const id = t.dataset.mmwho; st.who = st.who.includes(id) ? st.who.filter(x => x !== id) : [...st.who, id]; if (!st.who.length) st.who = ['me']; st.picks = null; mmRedraw(`[data-mmwho="${CSS.escape(id)}"]`); return; }
  if (t.dataset.mmmood) { st.mood = t.dataset.mmmood; st.picks = null; mmRedraw(`[data-mmmood="${CSS.escape(st.mood)}"]`); return; }
  if (t.dataset.mmtime != null && t.dataset.mmtime !== undefined && t.hasAttribute('data-mmtime')) { st.time = Number(t.dataset.mmtime) || 0; st.picks = null; mmRedraw(`[data-mmtime="${st.time}"]`); return; }
  if (t.hasAttribute('data-mmfind')) { mmRun(false); return; }
  if (t.hasAttribute('data-mmmore')) { mmRun(true); return; }
  if (t.dataset.mmwatch != null && st.picks && st.picks.picks) { const c = st.picks.picks[Number(t.dataset.mmwatch)]; if (c) openIt(c.x); return; }
});
// the movie lists arrive after the button was pressed: show the picks then
setInterval(() => { const st = S.mm; if (st && st.open && st.picks === 'wait' && mmPool() && S.tab === HOME) mmRun(st.lastMore); }, 700);
// Back (remote, phone, Escape) closes Magic Match first
{ const gb = goBack; goBack = function () { if (mmOpen() && !$('back').open) { S.mm.open = false; mmRedraw(); return; } return gb(); }; }
{ const mb = window.mmBack; window.mmBack = () => { if (mmOpen() && !$('back').open) { S.mm.open = false; mmRedraw(); return true; } return mb ? mb() : false; }; }
// leaving Home (a menu button) closes it, so Home opens as Home next time
document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('button[data-tab]'); if (b && S.mm) S.mm.open = false; }, true);
// MAGIC SCORE (Scott 12/05 "just go down list" - the 2.0 plan's #2: "show professional and audience ratings separately, plus an original
// Marvel Magic recommendation score ... include a Family Match score"): the bar under a picked movie or show shows each source on its own,
// named (TMDB for movies, TVmaze for shows - never blended into one number), then Your match % and, with a household, Family match %.
function scoreRow(x) {
  if (!x || x.sport || x.isGame || !x.title) return '';
  const gs = mmGenres(x), bits = [];
  if (Number(x.rating) && (Number(x.votes) || 0) >= 50) bits.push(`<span class="msrc">★ ${esc(String(x.rating))} <small>TMDB · ${Number(x.votes).toLocaleString()} ratings</small></span>`);
  else if (x.show && x.show.rating && x.show.rating.average) bits.push(`<span class="msrc">★ ${esc(String(x.show.rating.average))} <small>TVmaze viewers</small></span>`);
  if (gs.length) {
    const people = mmPeople(), mine = mmPct(mmFit(x, mmTaste(people[0].id)), x);
    bits.push(`<span class="mpct">${mine}% <small>your match</small></span>`);
    if (people.length > 1) { const each = people.map(p => mmPct(mmFit(x, mmTaste(p.id)), x)), fam = Math.round(each.reduce((a, b) => a + b, 0) / each.length - (Math.max(...each) - Math.min(...each)) / 2);
      bits.push(`<span class="mpct">${fam}% <small>family match</small></span>`); }
  }
  return bits.length ? `<div class="mscore"><b class="mlab">Magic Score</b>${bits.join('')}</div>` : '';
}
