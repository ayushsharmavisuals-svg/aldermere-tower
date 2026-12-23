// Shared state between the catalogue pages and the 3D view: addresses, saved homes, comparison, and starting 3D on demand.
import { bySlug } from './data.js';
const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private window */ } };
export const hub = {
  app: null, failed: false, sheet: null, hold: 0, saved: new Set(read('aldermere-saved', [])), pair: read('aldermere-compare', []), finish: read('aldermere-finish', 'walnut'), listeners: [],
  on(f) { this.listeners.push(f); }, changed() { this.listeners.forEach(f => f()); },
  save(id) { this.saved.has(id) ? this.saved.delete(id) : this.saved.add(id); write('aldermere-saved', [...this.saved]); this.changed(); },
  compare(id) { const i = this.pair.indexOf(id); if (i >= 0) this.pair.splice(i, 1); else { if (this.pair.length > 2) this.pair.shift(); this.pair.push(id); } write('aldermere-compare', this.pair); this.changed(); },
  clearPair() { this.pair.length = 0; write('aldermere-compare', []); this.changed(); },
  setFinish(f) { this.finish = f; write('aldermere-finish', f); this.app?.finish(f); this.changed(); },
  /** record the current view in the address bar, so it can be shared and the back button works */
  nav(h) { if (this.hold || location.hash === h || (h === '#/' && !location.hash)) return; history.pushState(null, '', h); },
  go(h) { if (location.hash === h) return this.apply(); location.hash = h; },
  start() { return this.booting ??= import('./main.js').then(m => m.ready).then(a => { this.app = a; if (this.sheet.page) a.pause(); return a; }, e => { console.warn('3D is not available here:', e.message); this.failed = true; document.body.classList.add('no3d'); this.changed(); throw e; }); },
  async apply() {
    const [p, qs = ''] = location.hash.replace(/^#\/?/, '').split('?'), [a, b, c] = p.split('/').map(decodeURIComponent), home = b && bySlug(b), turn = this.turn = (this.turn || 0) + 1;
    if (a === 'catalogue' || a === 'compare' || (a === 'home' && home)) { this.sheet.open(a, home, new URLSearchParams(qs)); return; }
    this.sheet.close(); this.hold++; try { const S = await this.start(); if (turn !== this.turn) return; S.resume();
      if (a === 'view' && home) { if (S.S.res !== home || (S.S.mode !== 'floor' && S.S.mode !== 'room') || !c) await S.goFloor(home.id); if (c && turn === this.turn) await S.goRoom(c.toLowerCase()); } else if (a === 'arrival') await S.goArrival(['entrance', 'fountain', 'porte'].includes(b) ? b : 'fountain'); else if (S.S.mode !== 'tower') await S.goTower();
    } catch { if (this.failed) { history.replaceState(null, '', home ? `#/home/${home.slug}` : '#/catalogue'); this.sheet.open(home ? 'home' : 'catalogue', home, new URLSearchParams()); } } finally { this.hold--; }
  },
};
