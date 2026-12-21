// js/core.js
// Save to: C:\MarvelApps\marvelmagic\js\core.js
// Marvel Magic - start-up, constants, services, tracker, guide data (ESPN channel map).
// Split out of index.html 2026-11-15 (sell-readiness pass). Plain script, shared global scope, loaded in order:
// core -> guide -> sports -> home -> app. After editing, run  python tools\stamp_versions.py  then  python tests\smoke_test.py

// SAMSUNG TV APP BRIDGE (Scott 11/15, Samsung TV add-on): inside the Samsung app (marvelmagic_samsung, a Tizen web app) this page runs in a
// frame opened with ?samsung=1. MMNative then asks the Samsung app (window.parent) to open the real streaming app, like the Fire TV app does.
// The Samsung app tells this page when the viewer comes back ('mm-resume') and when the remote's Back is pressed outside the frame.
// CAST (Scott 11/18, Google Cast app 697A9867): receiver.html on the Chromecast frames this page with ?tv=1&cast=1 and speaks the same
// bridge - the tablet/phone remote's keys arrive as 'key' / 'back', and a title picked on the TV comes back as 'open' for the tablet to play.
if (/[?&](samsung|cast)=1/.test(location.search) && window.parent !== window && typeof window.MMNative === 'undefined') {
  window.MMNative = {
    open: (url, svc) => window.parent.postMessage({ mm: 'open', url, svc: svc || '' }, '*'),
    platform: () => /[?&]cast=1/.test(location.search) ? 'cast' : 'samsung',
    has: svc => !window.__mmApps || window.__mmApps[svc] !== false   // the Samsung app sends which known apps are on this TV (11/21); unknown = present
  };
  window.addEventListener('message', e => {
    if (e.source !== window.parent || !e.data) return;
    if (e.data.mm === 'resume' && typeof cameBack === 'function') cameBack();
    if (e.data.mm === 'apps' && e.data.on) window.__mmApps = e.data.on;
    // remote arrows / OK pressed while the Samsung app's outer page has the keys (Scott 11/15 "round direction button dont move selection around")
    if (e.data.mm === 'key') { if (e.data.dir && typeof moveFocus === 'function') moveFocus(e.data.dir); else if (e.data.ok && document.activeElement && document.activeElement !== document.body) document.activeElement.click(); }
    if (e.data.mm === 'tab' && typeof showTab === 'function') showTab(Number(e.data.tab));   // the remote's Home button (cast)
    if (e.data.mm === 'back') { const handled = typeof window.mmBack === 'function' ? window.mmBack() : false; window.parent.postMessage({ mm: 'backed', handled }, '*'); }   // not handled on Home = the Samsung app closes
  });
}
// Marvel Magic test build. Listings: TVmaze (free, credit required). Scores: ESPN's public scoreboard (personal test only, not for a paid release).
// It opens each title on that service's own site or app; it never plays or stores a stream, and never holds a service's password.
const TABS = ['Live TV Guide', 'Movies & Shows', 'Sports', 'My Stuff', 'Free TV', 'My Ratings', 'Watched', 'Home', 'Coming Soon', 'For You', 'Settings', 'Browse Movies'];   // 11 = Browse Movies (browse.js, Scott 11/16)
// Home (Scott 11/14) is page 7 so every older page number stays the same; it shows FIRST in the menu and the app opens on it.
const HOME = 7, NAV_ORDER = [7, 0, 1, 11, 8, 9, 2, 3, 4, 5, 6, 10];   // Coming Soon + For You (Scott 11/14) are pages 8 and 9
const GPAGE = 25;   // 11/27 (Scott: "load next page only ... smaller batches"): guide rows drawn per page; gMore() adds the next page
const ICONS = ['<rect x="3" y="5" width="18" height="15" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>', '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M3 11h18M7 7l3-4M13 7l3-4"/>', '<path d="M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4M12 14v4M8 21h8"/>', '<path d="M6 3h12v18l-6-4-6 4z"/>', '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>', '<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>', '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/>', '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>', '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-4-1-6 1-9z"/>', '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>', '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>', '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="9" rx="1.5"/><rect x="3" y="15" width="7" height="6" rx="1.5"/><rect x="14" y="15" width="7" height="6" rx="1.5"/>'];
const icon = i => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[i]}</svg>`;
const LEAGUES = [['NBA', 'basketball/nba'], ['College Basketball', 'basketball/mens-college-basketball'], ['NFL', 'football/nfl'], ['College Football', 'football/college-football'], ['NHL', 'hockey/nhl'], ['MLB', 'baseball/mlb']];
const SERVICE_URL = {
  Netflix: q => 'https://www.netflix.com/search?q=' + q, Hulu: q => 'https://www.hulu.com/search?q=' + q, 'Prime Video': q => 'https://www.amazon.com/s?i=instant-video&k=' + q,
  'Disney+': () => 'https://www.disneyplus.com/', 'HBO Max': () => 'https://www.hbomax.com/', Peacock: () => 'https://www.peacocktv.com/', 'Paramount+': () => 'https://www.paramountplus.com/',
  'Apple TV': q => 'https://tv.apple.com/search?term=' + q, ESPN: () => 'https://www.espn.com/watch/', 'YouTube TV': () => 'https://tv.youtube.com/', 'Fox One': () => 'https://www.fox.com/', 'Sling Orange': () => 'https://watch.sling.com/', 'Sling Blue': () => 'https://watch.sling.com/', 'Hulu + Live TV': () => 'https://www.hulu.com/live', 'DirecTV Stream': () => 'https://stream.directv.com/', Fubo: () => 'https://www.fubo.tv/',
  Philo: () => 'https://www.philo.com/', Starz: () => 'https://www.starz.com/', 'MGM+': () => 'https://www.mgmplus.com/', 'AMC+': () => 'https://www.amcplus.com/',
  BritBox: () => 'https://www.britbox.com/', 'Acorn TV': () => 'https://acorn.tv/', Shudder: () => 'https://www.shudder.com/', Crunchyroll: () => 'https://www.crunchyroll.com/',
  'Discovery+': () => 'https://www.discoveryplus.com/', 'BET+': () => 'https://www.bet.plus/', 'Hallmark+': () => 'https://www.hallmarkplus.com/', 'Frndly TV': () => 'https://try.frndlytv.com/',
  'ESPN+': () => 'https://plus.espn.com/',
  'Samsung TV Plus': () => 'https://www.samsungtvplus.com/', 'Sling Freestream': () => 'https://www.sling.com/freestream', 'Pluto TV': () => 'https://pluto.tv/', Tubi: () => 'https://tubitv.com/', Plex: () => 'https://watch.plex.tv/', 'Xumo Play': () => 'https://play.xumo.com/', 'The Roku Channel': () => 'https://therokuchannel.roku.com/'
};
// SLING CHANNELS (Scott 11/15 'sling did not' go to what was clicked): Sling's own channel ids, read from Scott's paid Sling guide
// (Orange + Blue) on 11/15. watch.sling.com/1/channel/<id>/watch opens that channel live (checked: TNT, after Sling's profile screen).
// Sling can change ids; a channel missing here (FOX, NBC, FXX, CNBC, Cartoon Network, Animal Planet...) opens Sling's home as before.
const SLING_CH = {'TNT': '23a92a8fb160489b97fd746536551d50', 'TBS': '6f8a36632f45462db3b843ed96a1f96c', 'truTV': '1ed623f9dc97498cbe332bd5216a87c1', 'CNN': '24696f5c20ad4d1490111064f0b32dc1', 'HLN': 'bb0fdf8d3383417d8da4ef9a31b35237', 'AMC': '8da93b497e644312b17d2420f1cb77f4', 'A&E': '3844c0aee4df43849a938774ee504b4a', 'History': 'b6a52c66df864231807cdd9e0b15689f', 'Lifetime': '170d51e754ad458eb912ae89d1254ca2', 'Food Network': 'eca5bf0184054d4cb938c0476adc99db', 'HGTV': 'eebd3fb41ae04dc785767c0b4b0f34c0', 'Travel Channel': '2b9b9f1be4984590a4d30529bebef33b', 'Investigation Discovery': '065f55e5000448869547c8d24da0b999', 'Comedy Central': '29938328f60d447299ec48511a09ebab', 'IFC': 'd990d3f3d1a04c92ab2d1c76fba0b072', 'BBC America': '4ce1c9ae62e94d19a7c23c680928ccd1', 'VICE': '474f290be605427ea8f12de8ac5d474f', 'Bloomberg TV+': 'c5e802c0fba04d68b6c4aa2acb93876c', 'Local Now': 'eb9a3b106bfb44049d208a961608352d', 'ESPN': 'ca0cad8dbb4a4e68962810d8a6aa8b6a', 'ESPN2': '2ad976f9aa4b4796a52ae3d64b50db9c', 'ACC Network': 'd3d1428e9fea47eab11a4f35f0bda64e', 'Disney Channel': '0e183596617d4425b9026cbf9603984b', 'Freeform': 'e4096cf09e774670beea3fd7c5887e09', 'FOX Sports 1': '0c6964d26bcd450cb7d8c8af10b9da20', 'FX': '2f5c3abe53004a3db6b236739c12a955', 'USA': '35b320ac77ce4a2fbaf685e401933dc1', 'Bravo': '287f100993794e62a24fa8e8fbcca906', 'SYFY': '385c71f4210f457eb393041e36ed50b2', 'E!': 'eb6e6c19dbaa498cbe5acfc45d3f0ea7', 'MS NOW': 'b708785d33964014896ab636042af863', 'Fox News': 'e78cd8c7cca443cba7a70c6008c0291f', 'Discovery': '73653704f85b4bde9855ef29a6d3196e', 'TLC': '793b8cc7bdca43d9acb91432e1ccd24d', 'National Geographic': '0245123bd2154a74b101db99f3e96f11', 'NFL Network': '8a595ee9235f4d7f8b95dd35d268cdd5'};
const SLING_ALIAS = { FS1: 'FOX Sports 1', 'USA Network': 'USA', MSNBC: 'MS NOW', Syfy: 'SYFY', 'Bloomberg Television': 'Bloomberg TV+', Vice: 'VICE', ACCN: 'ACC Network', 'FOX News': 'Fox News', 'Fox News Channel': 'Fox News', 'National Geographic Channel': 'National Geographic', 'Discovery Channel': 'Discovery', 'A&E Network': 'A&E', 'History Channel': 'History' };
const slingCh = n => { const id = n && (SLING_CH[n] || SLING_CH[SLING_ALIAS[n]]); return id ? 'https://watch.sling.com/1/channel/' + id + '/watch' : null; };
const chanUrl = (svc, n) => (svc && svc.startsWith('Sling') && slingCh(n)) || (SERVICE_URL[svc] ? SERVICE_URL[svc]('') : '');
// Free services need no account, so they always count as yours (Scott 11/08: "plus all free one")
const FREE_SVC = new Set(['Pluto TV', 'Tubi', 'Plex', 'Xumo Play', 'The Roku Channel', 'Samsung TV Plus', 'Sling Freestream']);   // + Sling Freestream (Scott 11/20)
const NETWORK_SERVICE = { NBC: 'Peacock', Bravo: 'Peacock', USA: 'Peacock', CBS: 'Paramount+', 'CBS Sports Network': 'Paramount+', ABC: 'Hulu', FX: 'Hulu', HBO: 'HBO Max', TNT: 'HBO Max', TBS: 'HBO Max', TLC: 'HBO Max', Discovery: 'HBO Max', FOX: 'Fox One', FS1: 'Fox One', ESPN: 'ESPN', ESPN2: 'ESPN', ESPNU: 'ESPN', 'SEC Network': 'ESPN', ACCN: 'ESPN', Netflix: 'Netflix', Hulu: 'Hulu', 'Prime Video': 'Prime Video', 'Disney+': 'Disney+', 'HBO Max': 'HBO Max', Peacock: 'Peacock', 'Paramount+': 'Paramount+', 'Apple TV+': 'Apple TV', 'Apple TV': 'Apple TV' };
// Where a TV network's live games can be streamed (Scott 11/08: "show where all can be watched based on your accounts"). Claude's general knowledge, not a data feed: carriage can vary by area.
const YT = 'YouTube TV';
const NET_OPTS = { CBS: ['Paramount+', YT], CBSSN: ['Paramount+', YT], FOX: ['Fox One', YT], FS1: ['Fox One', YT, 'Sling Blue'], FS2: ['Fox One', YT], BTN: ['Fox One', YT], NBC: ['Peacock', YT], USA: ['Peacock', YT, 'Sling Blue'], PEACOCK: ['Peacock'], ABC: ['ESPN', YT], ESPN: ['ESPN', YT, 'Sling Orange'], ESPN2: ['ESPN', YT, 'Sling Orange'], ESPNU: ['ESPN', YT], SECN: ['ESPN', YT], ACCN: ['ESPN', YT, 'Sling Orange'], 'ESPN+': ['ESPN'], 'SECN+': ['ESPN'], ACCNX: ['ESPN'], TNT: ['HBO Max', YT, 'Sling Orange', 'Sling Blue'], TBS: ['HBO Max', YT, 'Sling Orange', 'Sling Blue'], TRUTV: ['HBO Max', YT, 'Sling Orange', 'Sling Blue'], 'PRIME VIDEO': ['Prime Video'], 'APPLE TV': ['Apple TV'], 'NBA TV': [YT], 'NFL NET': [YT, 'Sling Blue'], 'NHL NET': [YT], 'MLB NET': [YT] };
const SLING_BOTH = ['TNT', 'TBS', 'truTV', 'CNN', 'HLN', 'AMC', 'A&E', 'History', 'Lifetime', 'Food Network', 'HGTV', 'Travel Channel', 'Investigation Discovery', 'Comedy Central', 'Cartoon Network', 'Adult Swim', 'IFC', 'BBC America', 'Motor Trend', 'Vice', 'Bloomberg Television', 'Local Now'];
const LIVE_PKG = {   // '*' = a full live bundle (every channel in the guide); a list = only those channels; { not: [...] } = all but those
  'YouTube TV': '*', 'Hulu + Live TV': '*', 'DirecTV Stream': '*',
  Fubo: { not: ['TNT', 'TBS', 'truTV', 'CNN', 'HLN', 'Cartoon Network', 'Adult Swim', 'TCM'] },
  'Sling Orange': [...SLING_BOTH, 'ESPN', 'ESPN2', 'ESPN3', 'ACC Network', 'ACCN', 'Disney Channel', 'Freeform'],
  'Sling Blue': [...SLING_BOTH, 'FOX', 'NBC', 'FS1', 'FX', 'FXX', 'USA', 'USA Network', 'Bravo', 'Syfy', 'E!', 'Oxygen True Crime', 'MS NOW', 'MSNBC', 'CNBC', 'Fox News', 'Discovery', 'TLC', 'Animal Planet', 'National Geographic', 'NFL Network']
};
// a streaming service's own shows (TVmaze lists Prime Video, Netflix... as the "channel") are on that service only - no live bundle carries them
// (Scott 11/25: "you show a program say like its on prime i click it and tries to open it on you tube")
const STREAM_NETS = new Set(['Netflix', 'Hulu', 'Prime Video', 'Amazon Prime Video', 'Disney+', 'HBO Max', 'Max', 'Peacock', 'Paramount+', 'Apple TV+', 'Apple TV']);
const pkgHas = (pk, n) => { if (STREAM_NETS.has(n)) return false; const v = LIVE_PKG[pk]; return v === '*' || (Array.isArray(v) ? v.includes(n) : !v.not.includes(n)); };
const livePkgFor = n => Object.keys(LIVE_PKG).find(pk => S.mine.includes(pk) && pkgHas(pk, n)) || null;   // the live package of yours that carries channel n
const wayRank = svc => !S.mine.includes(svc) ? (FREE_SVC.has(svc) ? 1 : 3) : LIVE_PKG[svc] ? 0 : 2;   // your live package, then free, then your apps, then not yours
const optsFor = tv => [...new Set(tv.flatMap(n => NET_OPTS[String(n).toUpperCase()] || (NETWORK_SERVICE[n] ? [NETWORK_SERVICE[n]] : [])))].sort((a, b) => wayRank(a) - wayRank(b)).map(svc => ({ svc, url: SERVICE_URL[svc]('') }));
// every way this household can watch live channel n: the live packages that carry it, then the network's own app (Scott 11/14)
const waysFor = n => { const pk = Object.keys(LIVE_PKG).filter(k => S.mine.includes(k) && pkgHas(k, n)), app = NETWORK_SERVICE[n] && !['ABC', 'FX'].includes(n) ? [NETWORK_SERVICE[n]] : [], more = NET_OPTS[String(n).toUpperCase()] || [];
  return [...new Set([...pk, ...app, ...more])].filter(hasIt).sort((a, b) => wayRank(a) - wayRank(b)).map(svc => ({ svc, url: chanUrl(svc, n) })); };
// EVERY way to watch live channel n, yours first (Scott 11/21: "when a show list a particular channel and you open it ... that channel is one
// of the choices"): the live packages that carry it, the network's own app and its other options - all of them ways to THAT channel, never
// another network's app. The show and game cards use this, so what a card opens always matches the channel it lists.
const chanWays = n => { const pk = Object.keys(LIVE_PKG).filter(k => pkgHas(k, n)), app = NETWORK_SERVICE[n] && !['ABC', 'FX'].includes(n) ? [NETWORK_SERVICE[n]] : [], more = NET_OPTS[String(n).toUpperCase()] || [];
  return [...new Set([...pk, ...app, ...more])].sort((a, b) => wayRank(a) - wayRank(b)).map(svc => ({ svc, url: chanUrl(svc, n) })); };
// EVERY PLACE IT'S ON (Scott 12/13: "the channel finders dont always match or show you all the places a game or movie is on and it should
// always go to live subscriptions or let you pic which one"): a game counts every channel it airs on (each channel's live packages + its
// own app), a live show its channel, a movie / show its streaming homes - one list, your live TV packages first, then your other services
// and free ones, then the places you don't have.
const yourLive = svc => S.mine.includes(svc) && !!LIVE_PKG[svc];
function allWays(x) {
  if (!x) return [];
  const nets = x.isGame || x.sport ? [...new Set([x.net, ...(x.tv || [])].filter(Boolean).map(t => typeof gnet === 'function' ? gnet(t) : t))] : (x.net || x.chan ? [x.net || x.chan] : []);
  const seen = new Set();
  const all = [...nets.flatMap(n => chanWays(n)), ...(x.options || [])].filter(o => o && o.svc && !seen.has(o.svc) && seen.add(o.svc));
  const rank = o => yourLive(o.svc) ? 0 : hasIt(o.svc) ? (FREE_SVC.has(o.svc) ? 2 : 1) : 3;
  return all.map((o, i) => ({ o, i })).sort((a, b) => rank(a.o) - rank(b.o) || a.i - b.i).map(({ o }) => o);
}
// the household's own way in for anything (Scott 11/14 "i got asked to watch hbo max"): a ticked service as is; a live show -> your package
// or app that carries its channel (TNT -> Sling, not HBO Max); else one of its options you have; null = not on any of yours
const FREE_WEB = new Set(['YouTube', 'Freevee']);   // free movie lists (catalogs.js) that aren't free TV services: free for everyone
const ownSvc = v => !!v && (S.mine.includes(v) || FREE_SVC.has(v) || FREE_WEB.has(v));
function bestSvc(x) {
  if (!x) return null;
  if (!S.mine.length) return x.svc || null;
  // a live show on channel n opens only a way to THAT channel (Scott 11/21) - no way in = "not on your services", never another network's app
  const n = x.net || x.chan; if (n && !x.isGame) { const ws = waysFor(n); if (x.svc && ws.some(w => w.svc === x.svc && hasIt(w.svc))) return x.svc; const w = ws[0]; return w ? w.svc : null; }   // the one the card shows, when it is a way to that channel
  if (ownSvc(x.svc)) return x.svc;
  const o = (x.options || []).find(p => ownSvc(p.svc)); return o ? o.svc : null;
}
// RECENTLY OPENED (Scott 12/05: a movie "goes to wrong streaming service" on the Fire TV, can't recall which): every Watch press is kept -
// title, the service its card showed, the service it was handed to and the link sent - newest first, last 10, shown in Settings.
let openMeta = null;
function logOpen(svc, url, how) {
  const m = openMeta || {}; openMeta = null;
  const e = { at: Date.now(), title: String(m.title || '').slice(0, 80), card: String(m.card || '').slice(0, 40), svc: String(svc || '').slice(0, 40), url: String(url || '').slice(0, 300), how: String(how || '').slice(0, 40), tv: typeof inTvApp === 'function' && inTvApp() };
  save('recentOpens', [e, ...load('recentOpens', [])].slice(0, 10));
}
function notOnYours(svc) {
  if (openMeta) logOpen(svc, '', 'not on your services');
  const b = $('back'); if (b.open) return;
  b.innerHTML = `<b>Not on your services</b><p>${svc ? esc(svc) + ' isn’t' : 'That isn’t on any service'} ticked in your Settings, so Marvel Magic won’t open it. If you have it, tick it in ⚙ Settings → My Services.</p><div class="act"><button class="btn alt" data-nyok>OK</button><button class="btn" data-nyset>Open Settings</button></div>`
    + (svc && OFFER[svc] && offersOn() ? `<button class="btn" data-nyoffer style="width:100%;margin-top:8px">✨ Try ${esc(svc)}</button><p class="fine" style="margin:6px 0 0;opacity:.7">${OFFER_NOTE}</p>` : '');
  b.querySelector('[data-nyok]').onclick = () => b.close(); b.querySelector('[data-nyset]').onclick = () => { b.close(); showTab(10); }; const of = b.querySelector('[data-nyoffer]'); if (of) of.onclick = () => { b.close(); openOffer(svc); };
  b.showModal();
}
const SERVICES = Object.keys(SERVICE_URL).filter(n => !FREE_SVC.has(n));
// OFFERS (Scott 11/15: "yes show offers, let them turn it off and we add all streaming possible in settings with affiliate links").
// A show / game only on a service you don't have offers "Try it free"; Settings lists every service with a sign-up link. Viewers can turn
// offers off (Settings). Links = each service's own trial / sign-up page UNTIL its affiliate program approves us - then swap in the tracked
// link here (Fubo + Sling via Impact, Paramount+ / Peacock via FlexOffers, Philo...). Prime Video carries Scott's Amazon tag (usemart-20),
// so Amazon's disclosure shows wherever offers show. Never type an Amazon price by hand.
const AMZ_TAG = 'usemart-20';
const OFFER = {
  Fubo: 'https://www.fubo.tv/welcome', 'Sling Orange': 'https://www.sling.com/', 'Sling Blue': 'https://www.sling.com/', Philo: 'https://www.philo.com/',
  'Paramount+': 'https://www.paramountplus.com/', Peacock: 'https://www.peacocktv.com/', Hulu: 'https://signup.hulu.com/', 'Hulu + Live TV': 'https://signup.hulu.com/live-tv',
  'Prime Video': 'https://www.amazon.com/gp/video/storefront/?tag=' + AMZ_TAG, Starz: 'https://www.starz.com/', 'MGM+': 'https://www.mgmplus.com/', 'AMC+': 'https://www.amcplus.com/',
  BritBox: 'https://www.britbox.com/', 'Acorn TV': 'https://acorn.tv/', Shudder: 'https://www.shudder.com/', Crunchyroll: 'https://www.crunchyroll.com/', 'Discovery+': 'https://www.discoveryplus.com/',
  'BET+': 'https://www.bet.plus/', 'Hallmark+': 'https://www.hallmarkplus.com/', 'Frndly TV': 'https://try.frndlytv.com/', 'DirecTV Stream': 'https://streamtv.directv.com/',
  'YouTube TV': 'https://tv.youtube.com/', 'Disney+': 'https://www.disneyplus.com/', 'HBO Max': 'https://www.hbomax.com/', Netflix: 'https://www.netflix.com/signup', 'Apple TV': 'https://tv.apple.com/',
  'ESPN+': 'https://plus.espn.com/', ESPN: 'https://plus.espn.com/', 'Fox One': 'https://www.foxone.com/'
};
const offersOn = () => !load('offersOff', false);
const OFFER_NOTE = 'Offer · Marvel Magic may earn a commission. As an Amazon Associate I earn from qualifying purchases.';
function openOffer(svc) {
  const u = OFFER[svc]; if (!u) return;
  try { const o = load('offerClicks', {}); o[svc] = (o[svc] || 0) + 1; save('offerClicks', o); } catch {}
  if (typeof inTvApp === 'function' && inTvApp()) { try { MMNative.open(u, svc); } catch {} return; }   // TV: its app (it signs you up) or its store page
  const w = window.open(u, '_blank'); try { if (w) w.opener = null; } catch {}
}
const SLOT = 30 * 60000, SLOTS = 16;   // 8 hours from now (Scott 11/08)
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
// 11/27 (guide speed): toLocaleTimeString builds a new time formatter on every call - over half of a guide redraw on a Fire Stick (thousands
// of "7:00 PM" labels). One formatter, made once, and each minute's text kept, gives the same words.
const CLOCK_FMT = new Intl.DateTimeFormat([], { hour: 'numeric', minute: '2-digit' }), CLOCK_MEMO = new Map();
const clock = d => { const t = +d; if (!Number.isFinite(t)) return d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }); const k = Math.floor(t / 60000);
  let v = CLOCK_MEMO.get(k); if (v === undefined) { if (CLOCK_MEMO.size > 5000) CLOCK_MEMO.clear(); v = CLOCK_FMT.format(t); CLOCK_MEMO.set(k, v); } return v; };
const save = (k, v) => { try { localStorage.setItem('mm_' + k, JSON.stringify(v)); } catch {} if (['mine', 'list', 'setup', 'ratings', 'rank', 'opens', 'teams', 'history', 'likes', 'actors', 'moods', 'profile', 'order', 'lastOpen', 'svcSince', 'svcSnooze', 'svcRemindOff', 'later', 'profiles', 'svcRate', 'favCh', 'offersOff', 'remind', 'pushSubs'].includes(k)) queueSync(); /* 11/27: + reminders and closed-app alert addresses (push.js); 12/21: + favorite channels, offers switch */ };
const load = (k, d) => { try { const v = JSON.parse(localStorage.getItem('mm_' + k)); return v == null ? d : v; } catch { return d; } };
const S = { freeSvc: load('freeSvc', /Tizen|SMART-TV.*Samsung|SamsungBrowser.*TV/i.test(navigator.userAgent) ? 'Samsung TV Plus' : 'All'), tab: HOME, mine: load('mine', []), list: load('list', []), airings: [], games: [], results: null, sel: null, err: '', eps: {}, setup: load('setup', []), ratings: load('ratings', {}), rank: load('rank', []), opens: load('opens', {}), history: load('history', []), teams: load('teams', []), teamGames: [], allTeams: null, teamHits: null, remind: load('remind', {}), plutoCat: null, pool: null, likes: load('likes', []), kids: load('kids', { on: false, pin: '' }), told: load('told', {}), cat: {}, order: load('order', []), shared: load('shared', false), house: null, houseRole: null, paired: load('paired', null), pairCode: null, prof: load('prof', null), profLock: load('profLock', false), profiles: load('profiles', {}), svcRate: load('svcRate', {}), later: load('later', []), lastOpen: load('lastOpen', {}), svcSince: load('svcSince', {}), svcSnooze: load('svcSnooze', {}), svcRemindOff: load('svcRemindOff', false), lists: null, viewList: null, actors: load('actors', []), moods: load('moods', []), profile: load('profile', {}) };
const items = [];   // what each on-screen button points at (data-i)
const hasIt = svc => !S.mine.length || S.mine.includes(svc) || FREE_SVC.has(svc) || FREE_WEB.has(svc);   // nothing ticked yet = show everything as available
// SMALL PICTURES + LOW-MEMORY MODE (Scott 11/21: "do we need to monitor memory use on fire stick and make sure our guides dont slow
// everything down if memory is low" -> "Yes, all 3"). Measured at Fire TV size: Free TV's channel art and logos came full size (1920x1080
// or 4K art in a 290-px box, 1000x1000 logos shown at 64 px) - 63 pictures, ~152 MB of memory, 10.8 MB downloaded on one page.
// imgTag() asks the free wsrv.nl resizer for a copy about twice the shown size (webp, never enlarged); if wsrv fails the original
// loads (low-memory mode: dropped instead), and if that fails too the picture is dropped (as before). LOW-MEMORY MODE halves those sizes and shows fewer cards on the
// heavy pages. It turns on when: the TV app (1.6.3+) says memory is low (MMNative.memory(), or Android's warning -> mmLowMemory), the
// device has 1 GB or less (navigator.deviceMemory), or the viewer ticks "Always use low-memory mode" (Settings > TV App).
let MEM = null;   // the TV app's memory reading in MB: { avail, total, threshold, low, lowRam, trim }
function memRead() { try { if (window.MMNative && typeof MMNative.memory === 'function') { const m = JSON.parse(MMNative.memory()); MEM = m && m.total ? m : null; } } catch (e) { MEM = null; } return MEM; }
function liteCheck() {
  const m = memRead(), dm = Number(navigator.deviceMemory) || 0;
  S.liteWhy = load('liteForce', false) ? 'you turned it on' : S.liteSignal ? 'the TV said memory is low' : m && m.lowRam ? 'this TV is a low-memory model'
    : m && m.low ? 'this TV is low on memory' : dm && dm <= 1 ? 'this device has 1 GB of memory or less' : '';
  S.lite = !!S.liteWhy;
  document.documentElement.classList.toggle('lite', S.lite);
  return S.lite;
}
const lite = (full, small) => S.lite ? small : full;
const imgSmall = (u, w) => /^https?:\/\//.test(u || '') && !/^https:\/\/wsrv\.nl\//.test(u) ? `https://wsrv.nl/?url=${encodeURIComponent(u.replace(/^https:\/\//, ''))}&w=${lite(w, Math.round(w / 2))}&we&output=webp&q=78` : (u || '');
const imgTag = (u, w, cls) => `<img${cls ? ` class="${cls}"` : ''} src="${esc(imgSmall(u, w))}" data-o="${esc(u)}" alt="" loading="lazy" onerror="if(this.dataset.o&amp;&amp;this.getAttribute('src')!==this.dataset.o&amp;&amp;!document.documentElement.classList.contains('lite')){this.src=this.dataset.o;this.dataset.o=''}else this.remove()">`;
// (Roku's picture server refuses the resizer - 403 - so its art falls back to full size; in low-memory mode it is dropped instead and the
// card shows the channel's logo / name)
// the TV app's low-memory warning (1.6.3): low-memory mode for the rest of this visit, and the page on screen is redrawn lighter
window.mmLowMemory = level => { S.liteSignal = true; const was = S.lite; liteCheck(); if (!was && S.lite && typeof draw === 'function') { const y = window.scrollY; draw(); window.scrollTo(0, y); } };
liteCheck();
const slug = t => encodeURIComponent(t);
// 11/22 security (Aikido review): a link from outside data (TVmaze, Watchmode, a synced list) is used only if it is a web address
const webUrl = u => (/^https?:\/\//i.test(String(u || '')) ? String(u) : '');
function linkFor(x) { if (x.exact) return x.exact; const sc = x.svc && String(x.svc).startsWith('Sling') && slingCh(x.net || x.chan); if (sc) return sc; return x.svc && SERVICE_URL[x.svc] ? SERVICE_URL[x.svc](slug(x.title)) : x.url; }
const RELAY = 'https://script.google.com/macros/s/AKfycbzDFfE1Z_I8ZTYyQkCpMS45l2V8c7HTcm6-uwNxxgnUbX8VGSDw2-5t4_tqZiPcqW2zQQ/exec';
const relay = q => fetch(RELAY + '?' + new URLSearchParams(q)).then(r => r.json());
function svcOf(n) {
  const t = String(n).toLowerCase();
  if (t === 'the roku channel') return 'The Roku Channel';
  if (/^tubi/.test(t)) return 'Tubi'; if (t === 'plex') return 'Plex'; if (/^xumo/.test(t)) return 'Xumo Play';
  if (/via (amazon|apple|hulu)|channel/.test(t)) return null;   // add-on versions come after the service's own app
  return /netflix/.test(t) ? 'Netflix' : /hulu/.test(t) ? 'Hulu' : /prime video/.test(t) ? 'Prime Video' : /disney/.test(t) ? 'Disney+' : /hbo max|^max$/.test(t) ? 'HBO Max' : /peacock/.test(t) ? 'Peacock' : /paramount/.test(t) ? 'Paramount+' : /^apple ?tv/.test(t) ? 'Apple TV' : /youtube tv/.test(t) ? 'YouTube TV' : /pluto/.test(t) ? 'Pluto TV' : /espn/.test(t) ? 'ESPN' : null;
}
// enrich(x) always hands back the same lookup, so a Watch click can wait for one that is already running (Scott 11/15 "it dont go to what you clicked")
// A live listing (a guide cell or a show airing on a channel) keeps its channel's ways - the title lookup used to swap them for the show's
// streaming home (USA listing -> "Watch on: Peacock"), so the channel the card named wasn't a choice (Scott 11/21).
function enrich(x) { if (x.sport || ((x.net || x.chan) && !x.isGame)) return Promise.resolve(); if (!x.looked) { x.looked = true; x._look = enrichNow(x); } return x._look || Promise.resolve(); }
async function enrichNow(x) {
  try {
    let id = x.wmId;
    if (!id) {
      const f = await relay({ a: 'find', q: x.title }), want = x.title.toLowerCase(), rows = f.results || [];
      const hit = rows.find(r => r.name.toLowerCase() === want && /^tv/.test(r.type)) || rows.find(r => r.name.toLowerCase() === want); if (!hit) return; id = hit.id;
    }
    const w = await relay({ a: 'where', id }); if (!w.sources || !w.sources.length) return;
    // some links come wrapped in a tracking redirect (paramountplus.qflm.net/...?u=<real page>): use the real page, which the TV apps accept
    const unwrap = u => { try { const q = new URL(u).searchParams.get('u'); return q && /^https?:\/\//.test(q) ? q : u; } catch { return u; } };
    const rows = w.sources.filter(r => r.web).map(r => ({ ...r, web: unwrap(r.web), svc: svcOf(r.name) }));
    const seen = new Set(), own = rows.filter(r => r.svc && !seen.has(r.svc) && seen.add(r.svc)).sort((a, b) => Number(hasIt(b.svc)) - Number(hasIt(a.svc)) || Number(b.type === 'sub') - Number(a.type === 'sub'));
    // a movie from a full movie list (catalogs.js, 11/16) opens on the service it was listed on: its own page there
    const pr = x.pref && rows.find(r => x.pref === 'YouTube' ? r.type === 'free' && /^youtube$/i.test(r.name) : x.pref === 'Freevee' ? /freevee/i.test(r.name) : r.svc === x.pref);
    if (pr) { x.exact = pr.web; x.svc = x.pref; x.place = pr.name; x.options = [{ svc: x.pref, url: pr.web }, ...own.filter(r => r.svc !== x.pref).map(r => ({ svc: r.svc, url: r.web }))]; if (S.sel === x) { const y = window.scrollY; draw(); window.scrollTo(0, y); } return; }
    const best = own[0] || rows[0]; if (!best) return;
    x.exact = best.web; x.svc = best.svc; x.place = best.name;
    x.options = own.map(r => ({ svc: r.svc, url: r.web }));
    if (S.sel === x) { const y = window.scrollY; draw(); window.scrollTo(0, y); }
  } catch {}
}
const reg = x => (items.push(x), items.length - 1);
// 11/27 (Scott: "under clock on MM should be version number in tiny print", "mm is 1.7"): v1.7.<update> - the web version (index.html meta mm-version, bumped by
// tools/stamp_versions.py on every code change) + the Fire TV / Android TV app's own version when inside the TV app.
function mmVer() {
  const m = document.querySelector('meta[name=mm-version]'), w = m ? 'v' + m.content : '';
  let t = ''; try { t = window.MMNative && typeof MMNative.version === 'function' ? MMNative.version() : ''; } catch (e) { t = ''; }
  return [w, t && !(m && m.content.startsWith(t + '.')) ? 'TV app ' + t : ''].filter(Boolean).join(' · ');   // the TV app's number only when it differs
}

// Scott 11/14 "when time moves it still shows whats playing": a show that started before the visible edge keeps its title readable
function stickTitles() {
  for (const id of ['ggrid', 'fgrid']) { const g = $(id); if (!g) continue;
  const edge = g.getBoundingClientRect().left + 190;   // just right of the sticky channel column
  // 11/27 (guide speed): every row's track has the same left edge and width, so ONE track is measured and each box's place comes from its
  // own left/width % (it used to measure every box: ~0.5 s of a redraw on a Fire Stick). Boxes without a % fall back to measuring.
  const tr = g.querySelector(':scope > .row .track'); if (!tr) continue; const tl = tr.getBoundingClientRect();
  const cs = [...g.querySelectorAll('.cell')], rs = cs.map(c => { const l = parseFloat(c.style.left), w = parseFloat(c.style.width);
    return Number.isFinite(l) && Number.isFinite(w) && c.parentElement && c.parentElement.classList.contains('track') ? { left: tl.left + l / 100 * tl.width, width: w / 100 * tl.width } : c.getBoundingClientRect(); });
  cs.forEach((c, i) => { const p = (12 + Math.max(0, Math.min(edge - rs[i].left, rs[i].width - 70))) + 'px'; if (c.style.paddingLeft !== p) c.style.paddingLeft = p; }); }
}
// ONE CHANNEL COLUMN (Scott 11/25: "flow down the huge guide soft and smooth no lag or chops"). Every guide row had its own sticky
// channel box - up to hundreds in the free guide - and the browser re-tracked each one on every scroll and remote press (measured at Fire Stick
// speed: a Down press 330 ms, 80 ms without them). Now the boxes are MOVED (not copied - each logo loads once) into one column laid over the
// rows, which slides as a single piece when the grid slides sideways. The row keeps an empty, hidden box of the same size, so nothing shifts.
function chColumns() {
  for (const g of document.querySelectorAll('#view .grid')) {
    if (!g.getClientRects().length || g.querySelector(':scope > .chcol')) continue;
    const rows = [...g.querySelectorAll(':scope > .row')]; if (!rows.length) continue;
    g.classList.add('onecol');
    const col = document.createElement('div'); col.className = 'chcol'; col.setAttribute('aria-hidden', 'true');
    for (const r of rows) { const c = r.querySelector(':scope > .ch'); if (!c) continue; const k = document.createElement('div'); k.className = c.className; while (c.firstChild) k.appendChild(c.firstChild); col.appendChild(k); }
    g.prepend(col); col._rows = rows; chPlace(g);
    if (g.querySelector(':scope > .times')) { const cn = document.createElement('div'); cn.className = 'chcorner'; cn.setAttribute('aria-hidden', 'true'); g.prepend(cn); }   // covers the corner over the names, under the locked time bar
    let busy = false; g.addEventListener('scroll', () => { if (busy) return; busy = true; requestAnimationFrame(() => { busy = false; col.style.transform = 'translateX(' + g.scrollLeft + 'px)'; }); }, { passive: true });
  }
}
function chPlace(g) {   // each moved box sits exactly over its own row
  const col = g.querySelector(':scope > .chcol'); if (!col || !col._rows) return;
  const ks = col.children, at = col._rows.map(r => { const c = r.querySelector(':scope > .ch'); return c ? [r.offsetTop, c.offsetHeight] : null; });   // read all, then write all
  at.forEach((a, i) => { const k = ks[i]; if (a && k) { k.style.top = a[0] + 'px'; k.style.height = a[1] + 'px'; } });
  col.style.transform = 'translateX(' + g.scrollLeft + 'px)';
}
addEventListener('resize', () => { for (const g of document.querySelectorAll('#view .grid.onecol')) chPlace(g); chColumns(); });
// GUIDE PAGES (11/27): a marker (.gsent) under the last drawn row loads the next GPAGE rows when it comes within ~10 rows of the screen
// (scrolling, touch or the remote). gMore(grid) also runs straight away when the remote steps past the last drawn row.
let gIO = null;
function gMore(g) {
  const m = g && g.querySelector(':scope > .gsent'); if (!m) return false;
  const k = m.dataset.gmore, src = S._gMore && S._gMore[k];
  if (!src) { S[k] = (S[k] || GPAGE) + GPAGE; draw(); return true; }   // no builders (older page): the old way
  // 11/27: ADD the next page under the last row - nothing already on screen is redrawn, so the locked time bar, the highlighted box and
  // the scroll position stay exactly where they are (a full redraw made the guide jump while it glided)
  const cur = S[k] || GPAGE, next = cur + GPAGE, done = next >= src.all.length;
  m.insertAdjacentHTML('beforebegin', src.all.slice(cur, next).map(src.row).join('') + (done ? (src.tail || '') : ''));
  S[k] = next; if (done) m.remove();
  chAppend(g); stickTitles(); gWatch(); return true;
}
function chAppend(g) {   // rows added under a grid that already has its channel column: move their channel boxes into it too
  const col = g.querySelector(':scope > .chcol'); if (!col || !col._rows) { chColumns(); return; }
  for (const r of g.querySelectorAll(':scope > .row')) {
    if (col._rows.includes(r)) continue;
    const c = r.querySelector(':scope > .ch'); col._rows.push(r); const k = document.createElement('div');
    if (c) { k.className = c.className; while (c.firstChild) k.appendChild(c.firstChild); }
    col.appendChild(k);
  }
  chPlace(g);
}
function gWatch() {
  if (gIO) { gIO.disconnect(); gIO = null; }
  const ms = document.querySelectorAll('#view .grid > .gsent'); if (!ms.length || !('IntersectionObserver' in window)) return;
  for (const m of ms) {
    const g = m.parentElement, inner = g.scrollHeight > g.clientHeight + 4 && getComputedStyle(g).overflowY !== 'visible';
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); requestAnimationFrame(() => gMore(g)); } }, { root: inner ? g : null, rootMargin: '0px 0px 640px 0px' });
    io.observe(m); if (!gIO) gIO = { disconnect() { for (const x of gIO.list) x.disconnect(); }, list: [] }; gIO.list.push(io);
  }
}
function draw() {
  // 12/05 (Scott: guide "hop" on Fire TV): a guide box is put back by its row + spot, not by counting buttons - the preview above the
  // guide can gain or lose a button between redraws, which moved the highlight to a different box
  const ae = document.activeElement, gcell = ae && ae.matches && ae.matches('.grid .track .cell') ? ae : null;
  const gpos = gcell ? { grid: gcell.closest('.grid').id, row: [...gcell.closest('.grid').querySelectorAll(':scope > .row')].indexOf(gcell.closest('.row')), left: parseFloat(gcell.style.left) || 0 } : null;
  const had = gcell ? -1 : focusables().indexOf(ae), gx = $('ggrid') ? $('ggrid').scrollLeft : 0, fx = $('fgrid') ? $('fgrid').scrollLeft : 0;
  const gy = $('ggrid') ? $('ggrid').scrollTop : 0;
  items.length = 0;
  document.body.classList.toggle('easy', activeEasy());
  // 11/15 (Scott: "also on mm on left menu a search bar button"): Search sits under Home - same as Home's Search button (Movies & Shows, cursor in the box)
  const navSearch = `<button data-tab="1" data-q class="navsearch"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20.5 20.5-4.5-4.5"/></svg><span>Search</span></button>`;
  $('nav').innerHTML = NAV_ORDER.filter(i => !(kidsOn() && i === 2)).map((i, k) => `<button data-tab="${i}" ${i === S.tab ? 'aria-current="page"' : ''}>${icon(i)}<span>${esc(TABS[i])}</span></button>` + (k === 0 ? navSearch : '')).join('');
  $('view').innerHTML = [guide, shows, sports, stuff, freePage, ratingsPage, watchedPage, home, comingPage, forYouPage, settingsPage, browsePage][S.tab]();
  $('signside').innerHTML = sideFoot();
  document.body.dataset.tab = S.tab;
  drawAcct();
  dock();
  if (gx && $('ggrid')) $('ggrid').scrollLeft = gx;   // Scott 11/14: the guide keeps your place when it refreshes
  if (gy && $('ggrid')) $('ggrid').scrollTop = gy;   // 11/27: and its place down the channels (a new page of rows redraws the guide)
  if (fx && $('fgrid')) $('fgrid').scrollLeft = fx;
  drawPairQr(); if (linkPair) setTimeout(maybeApproveFromLink, 50);
  for (const id of ['ggrid', 'fgrid']) if ($(id)) $(id).addEventListener('scroll', function () { if (this._sl === this.scrollLeft) return; this._sl = this.scrollLeft; requestAnimationFrame(stickTitles); }, { passive: true });   // sideways only (11/25: the guide now also scrolls up/down inside itself)
  stickTitles();
  chColumns();
  gWatch();
  if (had >= 0) { const f = focusables(); (f[had] || f[f.length - 1]).focus({ preventScroll: true }); }
  if (gpos && gpos.grid && $(gpos.grid)) {
    const row = $(gpos.grid).querySelectorAll(':scope > .row')[gpos.row], cs = row ? [...row.querySelectorAll('.track .cell')].filter(c => c.matches('button:not([disabled]),a[href]')) : [];
    const best = cs.sort((p, q) => Math.abs((parseFloat(p.style.left) || 0) - gpos.left) - Math.abs((parseFloat(q.style.left) || 0) - gpos.left))[0];
    if (best) { best.focus({ preventScroll: true }); if (typeof guideMark === 'function') guideMark(best); }
  }
}
const rateKey = x => x.show ? 's' + x.show.id : x.key;
function rateRow(x) {
  if (x.sport) return '';
  const cur = (S.ratings[rateKey(x)] || {}).score;
  return `<div class="where rate hearts sm"><span>My rating:</span>${[1, 2, 3, 4, 5].map(n => `<button class="${n <= (cur || 0) ? 'on' : ''}" data-rate="${n}" aria-label="${n} of 5 hearts">${n <= (cur || 0) ? '♥' : '♡'}</button>`).join('')}${cur ? `<span>${fmtH(cur)}</span>` : ''}</div>`;
}
// TRACKER (Scott 11/08: "a tracker on all things watched by me"). Services don't report viewing, so this logs what's opened or marked in Marvel Magic; anything wrong can be removed.
const dayKey = t => new Date(t).toDateString();
function logWatch(e) { const at = Date.now(); S.history = [{ ...e, at }, ...S.history.filter(h => h.k !== e.k)].slice(0, 1500); save('history', S.history); }
function logPick(x) { if (!x || x.series) return; logWatch({ k: rateKey(x) + '-' + dayKey(Date.now()), title: x.title, kind: x.sport ? 'Sports' : 'Movie', svc: x.svc || x.place || '', img: x.img || null }); }
function countOpen(svc) { if (!svc) return; S.opens[svc] = (S.opens[svc] || 0) + 1; save('opens', S.opens); S.lastOpen[svc] = Date.now(); save('lastOpen', S.lastOpen); }
function whereRow(x) {
  const all = allWays(x).filter(p => webUrl(p.url) || !hasIt(p.svc));
  if (!all.length) return '';
  const mine = all.filter(p => hasIt(p.svc)), other = all.filter(p => !hasIt(p.svc));
  return `<div class="where">${mine.length ? `<span>Watch on:</span>${mine.map(p => `<a class="yours" data-opt href="${esc(p.url)}" target="_blank" rel="noopener">${yourLive(p.svc) ? '📺 ' : ''}${esc(p.svc)} ✓</a>`).join('')}` : '<span>Not on any of your services.</span>'}${other.length ? `<span class="alsoon">Also on: ${other.map(p => esc(p.svc)).join(', ')}</span>` : ''}</div>`;
}
function dock() {
  const d = $('dock'), x = S.sel; d.hidden = !x; if (!x) return;
  const ok = !x.svc || hasIt(x.svc);
  d.innerHTML = `<div class="t"><b>${esc(x.title)}</b><small class="${ok ? '' : 'no'}">${esc(x.note || '')}${!ok ? ' · ' + esc(x.svc) + ' is not one of your services' : ''}</small>${typeof scoreRow === 'function' ? scoreRow(x) : ''}${whereRow(x)}${rateRow(x)}</div>
    ${x.show ? `<button class="btn alt" data-save>${S.list.some(s => s.id === x.show.id) ? 'Saved' : 'Save'}</button>` : ''}
    <button class="btn alt" data-later>${isLater(x) ? '✓ Watch Later' : '⏰ Watch Later'}</button>
    ${x.start && x.start - Date.now() > 60000 ? `<button class="btn alt" data-remind="${esc(x.key)}" data-rt="${esc(x.title)}" data-rw="${x.start}" data-rn="${esc(x.net || (x.tv || [])[0] || '')}" data-rpage="${x.sport || x.isGame ? 2 : 0}" aria-pressed="${S.remind[x.key] ? 'true' : 'false'}">${S.remind[x.key] ? '✓ Reminder set' : '🔔 Remind me'}</button>` : ''}
    <button class="btn" data-open ${ok ? '' : 'disabled'}>${x.svc ? 'Open in ' + esc(x.svc) : x.place ? 'Open in ' + esc(x.place) : 'Open'}</button>`;
}
// GUIDE DATA (Scott 11/14 "we need more usable data in it"): ESPN's channel names -> the guide's channel names, game lengths, channel types.
const GNET = { SECN: 'SEC Network', ACCN: 'ACC Network', BTN: 'Big Ten Network', CBSSN: 'CBS Sports Network', 'NFL NET': 'NFL Network', 'NHL NET': 'NHL Network', 'MLB NET': 'MLB Network', 'NBA TV': 'NBA TV', TRUTV: 'truTV', truTV: 'truTV', 'USA Net': 'USA', 'USA NET': 'USA', 'ESPN+': 'ESPN+', 'SECN+': 'ESPN+', ACCNX: 'ESPN+', PEACOCK: 'Peacock', Peacock: 'Peacock', 'Prime Video': 'Prime Video', 'Apple TV': 'Apple TV' };
const gnet = t => GNET[t] || GNET[String(t).toUpperCase()] || t;
const GAME_MIN = { NFL: 200, 'College Football': 210, NBA: 150, 'College Basketball': 130, NHL: 155, MLB: 185 };
const NEWS_NETS = new Set(['CNN', 'HLN', 'MS NOW', 'MSNBC', 'Fox News', 'CNBC', 'Bloomberg Television', 'ABC News Live', 'Local Now', 'NewsNation']);
const SPORT_NETS = new Set(['ESPN', 'ESPN2', 'ESPN3', 'ESPNU', 'ESPN+', 'FS1', 'FS2', 'ACC Network', 'SEC Network', 'Big Ten Network', 'CBS Sports Network', 'NFL Network', 'NBA TV', 'NHL Network', 'MLB Network', 'Golf Channel']);
const MOVIE_NETS = new Set(['AMC', 'IFC', 'TCM', 'Hallmark Channel', 'Lifetime', 'Freeform', 'Syfy', 'FX', 'FXX']);
const gapWord = n => NEWS_NETS.has(n) ? 'Live news' : SPORT_NETS.has(n) ? 'Sports' : MOVIE_NETS.has(n) ? 'Movies & shows' : 'No listing';
// a game as a guide listing on each of its channels (one card per channel it airs on)
function gameAirings(t0, t1) {
  const out = [];
  for (const g of S.games) {
    if (g.state === 'post' && Date.now() - g.when > 6 * 3600000) continue;
    const len = (GAME_MIN[g.league] || 180) * 60000, end = g.state === 'in' ? Math.max(g.when + len, Date.now() + 20 * 60000) : g.state === 'post' ? g.when + len : g.when + len;
    if (end <= t0 || g.when >= t1) continue;
    // Scott 11/21: a game's card on channel X opens through a way to X first - that channel's own choices lead, the game's other channels follow
    for (const raw of (g.tv || [])) { const net = gnet(raw), cw = chanWays(net), opts = [...cw, ...(g.options || []).filter(o => !cw.some(c => c.svc === o.svc))];
      out.push({ ...g, key: g.key + '@' + net, gkey: g.key, net, start: g.when, end, title: (g.away || '') + ' at ' + (g.home || ''), isGame: true,
        options: opts, svc: ((cw.find(w => hasIt(w.svc)) || cw[0] || {}).svc) || g.svc }); }
  }
  return out;
}
// LIVE TV GUIDE (Scott 11/14 "Magic Guide" board): big preview of the picked show, the grid, the Magic Sports ticker. Art + summaries from TVmaze.
