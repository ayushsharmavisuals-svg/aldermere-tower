// Interface: navigation, floor list, cards, room bar, time slider, enquiry window.
import { RES, ARRIVAL, FINISHES } from './data.js'; import { hub } from './hub.js'; import { statusOf } from './book.js';
const $ = s => document.querySelector(s), el = (t, c, h) => { const e = document.createElement(t); if (c) e.className = c; if (h != null) e.innerHTML = h; return e; }, esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const clock = h => { const m = Math.round(h * 60) % 1440, H = Math.floor(m / 60); return `${H % 12 || 12}:${String(m % 60).padStart(2, '0')} ${H < 12 ? 'AM' : 'PM'}`; };

export class UI {
  constructor(app) {
    this.a = app; this.cur = RES[0]; hub.on(() => this.status()); const S = app.S;
    // floor list
    const L = $('#list .rows'); for (const [t, f] of [['Penthouses', r => r.pent], ['Residences B', r => r.tower === 'B' && !r.pent], ['Residences A', r => r.tower === 'A']]) { const R = RES.filter(f); L.append(el('h3', '', `<span>${t}</span><span>${R.length}</span>`)); for (const r of R) { const b = el('button', 'row', `<b>${r.id}</b><span>${r.name}</span><i>${r.area} m²</i><em></em>`); b.dataset.id = r.id; b.onclick = () => { this.closeList(); app.goFloor(r.id); }; b.onpointerenter = () => { S.listHover = r; }; b.onpointerleave = () => { S.listHover = null; }; b.onfocus = () => { S.listHover = r; }; b.onblur = () => { S.listHover = null; }; L.append(b); } }
    $('#pick').onclick = () => $('#list').classList.contains('open') ? this.closeList() : this.openList();
    this.fins(); this.status();
    // time
    const s = $('#time input'); s.oninput = () => app.setHour(+s.value); s.onchange = () => app.settle(); $('#play').onclick = app.play; $('#now').onclick = app.now;
    $('#left').onclick = () => app.turn(-1); $('#right').onclick = () => app.turn(1); $('#out').onclick = () => S.mode === 'room' ? app.goFloor(S.res.id) : app.goTower(); $('#fback').onclick = () => app.goTower(); $('#aback').onclick = () => app.goTower();
    // arrival cards
    for (const a of ARRIVAL) { const b = el('button', 'acard', `<span class="th"></span><span><b>${a.name}</b><small>${a.line}</small></span>`); b.dataset.id = a.id; b.onclick = () => app.goArrival(a.id); $('#acards').append(b); }
  }
  openList() { $('#list').classList.add('open'); $('#pick').setAttribute('aria-expanded', 'true'); } closeList() { $('#list').classList.remove('open'); $('#pick').setAttribute('aria-expanded', 'false'); this.a.S.listHover = null; }
  status() { for (const e of document.querySelectorAll('.row')) e.className = `row ${statusOf(RES.find(r => r.id === e.dataset.id)).k}${e.dataset.id === this.cur.id && this.a.S.res ? ' on' : ''}`; const c = $('#card'); if (c.dataset.id) this.fillCard(RES.find(r => r.id === c.dataset.id)); this.fins(); }
  pick(r) { this.cur = r; $('#pick b').textContent = r.id; for (const e of document.querySelectorAll('.row')) e.classList.toggle('on', e.dataset.id === r.id); }
  wait(on) { document.body.classList.toggle('wait', on); }
  view(m, S, info) {
    const n = m === 'arrival' ? 'arrival' : S.res?.pent && m !== 'tower' ? 'penthouse' : 'towers'; document.querySelectorAll('nav [data-go]').forEach(b => b.classList.toggle('on', b.dataset.go === n));
    if (m === 'floor') { const r = S.res; $('#floor').innerHTML = ''; $('#floor').append(el('p', 'cap', `${r.pent ? 'Penthouse' : 'Residence'} <span>Level ${r.level}, tower ${r.tower}</span>`), el('h2', '', `${r.id} <i>${r.name}</i>`), el('dl', '', `<div><dt>Interior</dt><dd>${r.area}<small> m²</small></dd></div><div><dt>Terrace</dt><dd>${r.terrace}<small> m²</small></dd></div><div><dt>Bedrooms</dt><dd>${r.beds}</dd></div><div><dt>Height</dt><dd>${Math.round(10 + (r.level - 1) * 3.8)}<small> m</small></dd></div>`), el('p', 'cap', 'Step inside')); const g = el('div', 'rooms'); info.rooms.forEach((q, i) => { const b = el('button', '', `<i>${String(i + 1).padStart(2, '0')}</i>${esc(q.name)}`); b.onclick = () => this.a.goRoom(q.id); g.append(b); }); const w = el('button', 'pill', 'Walk through <span>→</span>'); w.onclick = () => this.a.goRoom(info.rooms[0].id); const pg = el('a', 'pgl', 'Home page, plan and brochure'); pg.href = `#/home/${r.slug}`; $('#floor').append(g, w, pg); }
    if (m === 'room') { const r = S.res, q = S.room, i = info.rooms.indexOf(q); this.title($('#rtitle'), `${r.id} · ${r.name} · Room ${String(i + 1).padStart(2, '0')}`, q.name, q.line); $('#comp span').textContent = `Level ${r.level}`; const c = $('#chips'); c.innerHTML = ''; info.rooms.forEach((x, k) => { const b = el('button', x === q ? 'on' : '', `<i>${String(k + 1).padStart(2, '0')}</i>${esc(x.name)}`); b.onclick = () => { if (x !== this.a.S.room && !this.a.S.fly) this.a.goRoom(x.id); }; c.append(b); if (x === q) requestAnimationFrame(() => c.scrollTo({ left: b.offsetLeft - c.clientWidth / 2 + b.clientWidth / 2, behavior: 'smooth' })); }); }
    if (m === 'arrival') { for (const b of document.querySelectorAll('.acard')) b.classList.toggle('on', b.dataset.id === S.spot.id); if (!this.th) { this.th = true; setTimeout(() => { const t = this.a.arrivalThumbs(); if (!t) { this.th = false; return; } for (const b of document.querySelectorAll('.acard')) b.querySelector('.th').style.backgroundImage = `url(${t[b.dataset.id]})`; }, 3500); } }
  }
  /** finish swatches inside the rooms */
  fins() { const b = $('#fins'); if (!b.children.length) for (const f of FINISHES) { const e = el('button', '', `<span>${f.chips.map(c => `<i style="background:${c}"></i>`).join('')}</span>${f.name}`); e.dataset.f = f.id; e.onclick = () => hub.setFinish(f.id); b.append(e); } for (const e of b.children) e.setAttribute('aria-pressed', e.dataset.f === hub.finish); }
  title(e, cap, name, line) { e.classList.remove('in'); void e.offsetWidth; e.innerHTML = `<p class="cap">${esc(cap)}</p><h1><span>${esc(name)}</span></h1><p class="ln">${esc(line)}</p>`; e.classList.add('in'); }
  fillCard(r) { $('#card').innerHTML = `<p class="cap">${r.pent ? 'Penthouse' : 'Residence'} · tower ${r.tower}</p><h2>${r.id}</h2><h3>${r.name}</h3><p>${r.area} m² inside, ${r.terrace} m² terrace</p><p class="st ${statusOf(r).k}"><em></em>${statusOf(r).t}</p>`; }
  card(r, p) { const c = $('#card'); if (!r || !p?.on) { c.classList.remove('on'); return; } if (c.dataset.id !== r.id) { c.dataset.id = r.id; this.fillCard(r); } const w = c.offsetWidth || 200, h = c.offsetHeight || 150, right = r.tower === 'B'; let x = right ? p.x + 14 : p.x - w - 14, y = p.y - h * .45; x = Math.min(innerWidth - w - 14, Math.max(14, x)); y = Math.min(innerHeight - h - 90, Math.max(86, y)); if (innerWidth < 720) { x = (innerWidth - w) / 2; y = innerHeight - h - 118; } c.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0)`; c.classList.add('on'); }
  spots(L, deg) {
    const box = $('#spots'), m = this.sp ??= new Map(), seen = new Set(), used = []; L = L.filter(s => s.on && s.x > 30 && s.x < innerWidth - 30).sort((a, b) => (a.d || 0) - (b.d || 0));
    for (const s of L) { let e = m.get(s.id); if (!e) { e = el('button', 'spot', `<em></em><span>${esc(s.name)}</span>`); e.onclick = () => { if (this.a.S.fly) return; this.a.S.mode === 'arrival' ? this.a.goArrival(s.id) : this.a.goRoom(s.id); }; box.append(e); m.set(s.id, e); } let y = Math.max(96, Math.min(innerHeight - 170, s.y)); for (const u of used) if (Math.abs(u[0] - s.x) < 150 && Math.abs(u[1] - y) < 30) y = u[1] - 32; used.push([s.x, y]); e.style.transform = `translate3d(${s.x.toFixed(1)}px,${y.toFixed(1)}px,0)`; e.classList.add('on'); seen.add(s.id); }
    for (const [k, e] of m) if (!seen.has(k)) { e.classList.remove('on'); if (!L.length) { m.delete(k); setTimeout(() => e.remove(), 300); } } if (deg != null) $('#comp b').textContent = `${Math.round(deg)}°`;
  }
  time(h, live) { const s = $('#time input'), k = (h - 5) / 19; s.value = h; s.setAttribute('aria-valuetext', clock(h)); $('#time').style.setProperty('--k', k); $('#time output').textContent = clock(h); $('#now').classList.toggle('on', !!live); }
  playing(on) { $('#play').classList.toggle('on', on); $('#play').setAttribute('aria-label', on ? 'Pause the day' : 'Play the day'); }
}
