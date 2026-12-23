// Viewing requests. With the bundled local server they are shared live between open pages; on a static host they go to the
// address set in catalogue.json (enquiries.endpoint), or stay in the visitor's browser when none is set.
import { RES, SLOTS, CONTACT, FINISHES, picture } from './data.js';
import { hub } from './hub.js';
const $ = s => document.querySelector(s), LOCAL = !!document.querySelector('meta[name=request-desk]');     // added by server.mjs

class Desk {
  constructor() { this.taken = []; this.server = false; this.start(); }
  async start() {
    if (LOCAL) try { const r = await fetch('api/slots', { cache: 'no-store' }); if (r.ok && /json/.test(r.headers.get('content-type'))) { this.taken = await r.json(); this.server = true; const es = new EventSource('api/live'); es.onmessage = e => { this.taken = JSON.parse(e.data); hub.changed(); }; } } catch { /* no server, keep requests here */ }
    if (!this.server) try { this.taken = JSON.parse(localStorage.getItem('aldermere-slots') || '[]'); } catch { this.taken = []; } hub.changed();
  }
  has(id) { const d = new Date(); d.setHours(0, 0, 0, 0); return this.taken.some(t => t.id === id && new Date(t.date + 'T00:00') >= d); }
  isTaken(id, date, slot) { return this.taken.some(t => t.id === id && t.date === date && t.slot === slot); }
  async send(d) {
    if (this.server) { const r = await fetch('api/enquiry', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(d) }), j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || 'The request could not be saved. Please try again.'); return 'server'; }
    if (this.isTaken(d.id, d.date, d.slot)) throw new Error('You have already requested that time. Please choose another.');
    if (CONTACT.endpoint) { const r = await fetch(CONTACT.endpoint, { method: 'POST', headers: { 'content-type': 'application/json', accept: 'application/json' }, body: JSON.stringify(d) }).catch(() => null); if (!r?.ok) throw new Error('The request did not go through. Please try again in a moment.'); }
    this.taken.push({ id: d.id, date: d.date, slot: d.slot }); try { localStorage.setItem('aldermere-slots', JSON.stringify(this.taken)); } catch { /* private window */ } hub.changed(); return CONTACT.endpoint ? 'sent' : 'browser';
  }
}
export const desk = new Desk();
/** what a home's status line should say right now */
export const statusOf = r => r.status !== 'open' ? { k: r.status, t: r.status === 'sold' ? 'Sold' : 'Reserved' } : desk.has(r.id) ? { k: 'held', t: 'Viewing requested' } : { k: 'open', t: 'Open for viewing' };

const d = $('#book'), f = d.querySelector('form'), home = () => RES.find(r => r.id === f.res.value);
export function initBook() {
  f.res.innerHTML = RES.filter(r => r.status !== 'sold').map(r => `<option value="${r.id}">${r.id} · ${r.name}</option>`).join(''); $('#slots').insertAdjacentHTML('beforeend', SLOTS.map((x, i) => `<label><input type="radio" name="slot" value="${x}" ${i === 2 ? 'checked' : ''}><span>${x}</span></label>`).join(''));
  const t = new Date(); t.setDate(t.getDate() + 1); f.date.min = new Date(t - t.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); f.date.value = f.date.min; f.res.onchange = fill; f.date.onchange = slots; hub.on(() => d.open && slots());
  $('#bfine').textContent = CONTACT.endpoint ? 'We use these details only to arrange your viewing.' : 'Concept project. Requests are kept on this device and are not sent to anyone.';
  $('#bclose').onclick = () => d.close(); d.addEventListener('click', e => { if (e.target === d) d.close(); }); $('#again').onclick = () => { d.classList.remove('sent'); slots(); };
  document.querySelectorAll('[data-book]').forEach(b => b.onclick = () => book());
  f.onsubmit = async e => {
    e.preventDefault(); const b = f.querySelector('.send'), er = $('#berr'); er.textContent = ''; if (!f.reportValidity()) return; b.disabled = true;
    try {
      const v = { name: f.name.value.trim(), email: f.email.value.trim(), phone: f.phone.value.trim(), date: f.date.value, id: f.res.value, slot: f.slot.value, finish: FINISHES.find(x => x.id === hub.finish)?.name }, how = await desk.send(v), r = home(), when = `${new Date(v.date + 'T12:00').toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' })}, ${v.slot.toLowerCase()}`;
      $('#sentline').textContent = `${r.id}, ${r.name}. ${when}.`; $('#sentnote').textContent = { server: 'Saved on this computer by the site’s own server. Nothing has been emailed.', sent: 'Your request has been sent.', browser: 'Kept on this device only. Nothing has been sent.' }[how];
      const m = $('#sentmail'); m.hidden = !CONTACT.email; if (CONTACT.email) m.href = `mailto:${CONTACT.email}?subject=${encodeURIComponent(`Viewing ${r.id}, ${r.name}`)}&body=${encodeURIComponent(`Name: ${v.name}\nEmail: ${v.email}\nPhone: ${v.phone}\nWhen: ${when}\nFinish: ${v.finish}`)}`; d.classList.add('sent');
    } catch (x) { slots(); er.textContent = x.message; } b.disabled = false;
  };
}
function slots() { let first = null, ok = false; for (const i of f.querySelectorAll('[name=slot]')) { const t = desk.isTaken(f.res.value, f.date.value, i.value); i.disabled = t; i.nextElementSibling.title = t ? 'Already requested' : ''; if (!t) { first ??= i; if (i.checked) ok = true; } else i.checked = false; } if (!ok && first) first.checked = true; const e = $('#berr'); if (!first) e.textContent = 'Every time on this day has been requested. Please pick another date.'; else if (/Every time/.test(e.textContent)) e.textContent = ''; }
function fill() { const r = home(); $('#bname').textContent = `${r.id} · ${r.name}`; $('#bmeta').textContent = `${r.area} m² inside · ${r.terrace} m² terrace · ${r.height} m up`; $('#bpic').style.backgroundImage = `url(${picture(r, r.pent ? 'salon' : 'living')})`; slots(); }
export function book(r) { r ??= hub.sheet.home || hub.app?.S.res || RES[0]; if (r.status === 'sold') r = RES.find(x => x.status !== 'sold') || r; d.classList.remove('sent'); $('#berr').textContent = ''; f.res.value = r.id; d.showModal(); fill(); }
