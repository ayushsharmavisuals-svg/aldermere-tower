// Entry point: the catalogue appears at once; the 3D engine is loaded separately, when it is needed.
import './style.css'; import './catalogue.css';
import { loadCatalogue, BRAND } from './data.js'; import { hub } from './hub.js'; import { Sheet } from './catalogue.js'; import { initBook } from './book.js';
document.body.dataset.mode = 'intro';
try {
  await loadCatalogue(); document.title = `${BRAND.name}, ${BRAND.line.toLowerCase()}`; new Sheet(); initBook();
  document.querySelectorAll('[data-go]').forEach(b => b.onclick = () => { const g = b.dataset.go; if (g === 'home') hub.go('#/'); if (g === 'catalogue') hub.go('#/catalogue'); if (g === 'penthouse') hub.go('#/view/PH20'); if (g === 'arrival') hub.go('#/arrival/fountain'); if (g === 'towers') { hub.go('#/'); hub.start().then(() => setTimeout(() => hub.ui?.openList(), 60), () => { }); } });
  addEventListener('hashchange', () => hub.apply()); addEventListener('popstate', () => { if (!location.hash) hub.apply(); }); hub.apply();
} catch (e) { console.error(e); document.querySelector('#load p').textContent = 'The catalogue could not be loaded. Please refresh the page.'; }
