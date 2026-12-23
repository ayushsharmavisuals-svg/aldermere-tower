// Homes come from public/catalogue.json, which can be edited without touching any code.
export const BASE = import.meta.env.BASE_URL;
export const BRAND = { name: 'Aldermere', line: 'Park residences' }, CONTACT = { endpoint: '', email: '' }, RES = [];
export const SLOTS = ['Morning', 'Afternoon', 'Golden hour'];
export const FINISHES = [{ id: 'walnut', name: 'Walnut', chips: ['#6b4330', '#d8c8b2', '#0c5a38'] }, { id: 'linen', name: 'Linen', chips: ['#c9ab84', '#efe8dc', '#b9a888'] }, { id: 'slate', name: 'Slate', chips: ['#3a322d', '#8b8883', '#2d4254'] }];
export async function loadCatalogue() {
  const d = await fetch(`${BASE}catalogue.json`).then(r => { if (!r.ok) throw new Error('catalogue.json could not be read'); return r.json(); });
  Object.assign(BRAND, d.brand); Object.assign(CONTACT, d.enquiries);
  for (const h of d.homes) RES.push({ ...h, slug: h.id.replace(/\s/g, ''), pent: h.plan === 'penthouse', beds: h.bedrooms, status: ['open', 'reserved', 'sold'].includes(h.status) ? h.status : 'open', height: Math.round(10 + (h.level - 1) * 3.8) });
}
export const bySlug = s => RES.find(r => r.slug.toLowerCase() === String(s).replace(/\s/g, '').toLowerCase());
export const picture = (r, shot) => `${BASE}assets/homes/${r.slug}-${shot}.webp`;
export const ARRIVAL = [
  { id: 'entrance', name: 'Entrance', line: 'Double-height lobby', eye: [-7.5, 1.7, 40.5], at: [7, 4.3, 17], fov: 60 },
  { id: 'fountain', name: 'Fountain court', line: 'Turn off by the water', eye: [9.6, 2.5, 77.6], at: [-2.2, 4.9, 48], fov: 62 },
  { id: 'porte', name: 'Porte-cochère', line: 'Covered drop-off', eye: [57, 2.3, 57], at: [31, 5.9, 21], fov: 52 },
];
