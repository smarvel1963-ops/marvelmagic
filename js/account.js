// js/account.js
// Save to: C:\MarvelApps\marvelmagic\js\account.js
// PRIVACY + ACCOUNT (Scott 12/16: "yes fix those gaps in both"). One box in Settings: the privacy policy, Contact us, Delete my account.
//  DELETE: the person signs in with Google once more (proof it is them, and Google asks for it), THEN everything of theirs goes, in this order:
//   the household's emails at the membership check, their shared Top 50, their household (its profiles first), their own lists, the sign-in
//   itself, and what Marvel Magic keeps on this device. If one step fails it stops and says so; pressing again carries on.
//  NOT touched: the membership itself (it lives on Whop - cancel it there) and this device's free days / unlock (mm.* keys), so deleting an
//   account is not a way to a new free month. A household someone ELSE owns is theirs: they remove the person.
//  The database rules already let each person delete exactly these (C:\MarvelApps\marvelmagic_pc\firestore.rules) - no rule change.
"use strict";
const ACCT_MAIL = 'smarvel1963@gmail.com';   // the address privacy.html gives
let acctGone = false;   // true from the first delete on: nothing may be saved back
const acctStore = () => !!(window.mmMembership && mmMembership.storeApp && mmMembership.storeApp());
function acctBox() {
  const tv = typeof inTvApp === 'function' && inTvApp(), ver = typeof mmVer === 'function' ? mmVer() : '';
  const mail = `mailto:${ACCT_MAIL}?subject=${encodeURIComponent('Marvel Magic help')}&body=${encodeURIComponent('\n\n(Marvel Magic ' + ver + ')')}`;
  const del = !me || me.isAnonymous ? '<p class="fine" style="margin:12px 0 0">Not signed in, so nothing of yours is saved in our database. Clearing the app’s data removes what is on this device.</p>'
    : tv ? '<p class="fine" style="margin:12px 0 0">To delete your account, open Marvel Magic on a phone or computer: Settings → Privacy &amp; account.</p>'
    : '<button class="btn alt" data-acctdel style="margin-top:10px">Delete my account</button>';
  return `<div style="display:flex;gap:8px;flex-wrap:wrap"><a class="btn alt acctbtn" href="privacy.html">Privacy policy</a>${tv ? '' : `<a class="btn alt acctbtn" href="${esc(mail)}">Contact us</a>`}</div>
    <p class="fine" style="margin:10px 0 0">Questions or a problem? Email <b>${ACCT_MAIL}</b></p>${del}`;
}
function acctDialog() {
  const old = $('acctdlg'); if (old) old.remove();
  const own = S.houseRole === 'owner' && S.house, d = document.createElement('dialog'); d.id = 'acctdlg'; d.className = 'acctdlg';
  d.innerHTML = `<h3>Delete your account?</h3>
    <p>This removes for good:</p><ul><li>your lists, ratings, watch history and settings, here and in our database</li><li>your shared Top 50 list</li>${own ? '<li>your household, with the profiles on its TVs</li>' : ''}<li>your Marvel Magic sign-in</li></ul>
    <p><b>It can’t be undone.</b>${S.houseRole === 'member' ? ' You are also in someone else’s household: ask them to remove you there.' : ''}</p>
    ${acctStore() ? '<p class="fine">This does not cancel a paid membership.</p>' : '<p class="fine">This does not cancel a paid membership. <a href="https://whop.com/@me/settings/memberships/" target="_blank" rel="noopener">Cancel it on Whop</a> first if you have one.</p>'}
    <p class="fine">Google will ask you to sign in once more. Sign out of Marvel Magic on your other devices first.</p>
    <label class="stlab">Type DELETE to go on<input id="acctword" class="stin" maxlength="10" autocomplete="off" autocapitalize="characters"></label>
    <p class="acctmsg" id="acctmsg" role="status"></p>
    <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn acctred" data-acctgo disabled>Delete my account</button><button class="btn alt" data-acctno>Keep it</button></div>`;
  document.body.appendChild(d); d.showModal(); d.addEventListener('close', () => d.remove());
  $('acctword').addEventListener('input', e => { d.querySelector('[data-acctgo]').disabled = e.target.value.trim().toUpperCase() !== 'DELETE'; });
}
async function acctDelete() {
  const u = me, say = t => { const m = $('acctmsg'); if (m) m.textContent = t; }, go = document.querySelector('[data-acctgo]');
  if (!u || u.isAnonymous || !db) return;
  go.disabled = true; say('Waiting for Google…');
  try { await u.reauthenticateWithPopup(new firebase.auth.GoogleAuthProvider()); }
  catch (e) { go.disabled = false; say(e && e.code === 'auth/user-mismatch' ? 'That was a different Google account. Nothing was deleted.' : 'Google didn’t confirm it was you. Nothing was deleted.'); return; }
  say('Deleting…'); acctGone = true; clearTimeout(syncTimer); clearTimeout(mirrorTimer); if (stopWatch) { stopWatch(); stopWatch = null; }
  let left = '';
  try {
    if (window.mmMembership && mmMembership.syncHouse && S.houseRole === 'owner' && S.house && (S.house.memberEmails || []).length && mmMembership.houseState(S.house.memberEmails) === 'shared') {
      if (await mmMembership.syncHouse([]) !== 'ok') left = ' Your household’s emails are still at the membership check: email us and we’ll remove them.';
    }
    await db.collection('toplists').doc(u.uid).delete();
    const H = db.collection('households').doc(u.uid), ps = await H.collection('profiles').get();
    for (const p of ps.docs) await p.ref.delete();
    await H.delete();
    await db.collection('users').doc(u.uid).delete();
    await u.delete();
  } catch (e) { go.disabled = false; say('It stopped part way (' + ((e && (e.code || e.message)) || 'no connection') + '). Press Delete my account again to finish.'); return; }
  try { for (const k of Object.keys(localStorage)) if (k.startsWith('mm_')) localStorage.removeItem(k); } catch {}
  const d = $('acctdlg'); d.innerHTML = `<h3>Your account is deleted</h3><p>Everything listed is gone.${esc(left)}</p><button class="btn" data-acctdone>OK</button>`;
  d.addEventListener('close', () => location.reload());
}
document.addEventListener('click', e => {
  const t = e.target.closest && e.target.closest('[data-acctdel],[data-acctgo],[data-acctno],[data-acctdone]'); if (!t) return;
  if (t.hasAttribute('data-acctdel')) acctDialog(); else if (t.hasAttribute('data-acctgo')) acctDelete(); else $('acctdlg').close();
});
