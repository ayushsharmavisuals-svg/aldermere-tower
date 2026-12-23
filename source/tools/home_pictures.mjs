// Takes the catalogue pictures of every home from the running 3D site. Run the site first (npx vite, or the local server).
// node tools/home_pictures.mjs <site address> [part] [parts]
import { chromium } from 'playwright-core'; import sharp from 'sharp'; import fs from 'node:fs'; import path from 'node:path';
const [url = 'http://localhost:5273/', part = '0', parts = '1'] = process.argv.slice(2), root = path.join(import.meta.dirname, '..', 'public'), out = path.join(root, 'assets', 'homes'); fs.mkdirSync(out, { recursive: true });
const homes = JSON.parse(fs.readFileSync(path.join(root, 'catalogue.json'), 'utf8')).homes.sort((a, b) => a.plan.localeCompare(b.plan)).filter((_, i, L) => Math.floor(i * +parts / L.length) === +part);
const b = await chromium.launch({ channel: 'msedge', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu'] }), p = await b.newPage({ viewport: { width: 1200, height: 750 } });
await p.goto(url + '?q=2&nofly&nopre'); await p.waitForFunction(() => window.__app, null, { timeout: 60000 }); await p.addStyleTag({ content: 'body>:not(#gl){display:none!important}' });
let n = 0, bytes = 0; const t = Date.now(), settle = () => p.evaluate(() => new Promise(r => { let k = 0; const f = () => { const S = __app.S; ++k > 5 && !S.probe && !S.fly ? r() : requestAnimationFrame(f); }; f(); }));
for (const h of homes) {
  const rooms = h.plan === 'penthouse' ? ['salon', 'spa', 'dining', 'master'] : ['living', 'master', 'kitchen', 'guest', 'bath'];
  for (const shot of ['floor', ...rooms, 'night']) {
    await p.evaluate(async ([id, shot, first]) => { const A = __app; A.setHour(shot === 'night' ? 20 : A.S.h0); if (shot === 'floor') { await A.goFloor(id); A.rig.spin = 0; Object.assign(A.rig, { r: 33, gr: 33 }); A.rig.t.x += id.endsWith('A') ? 2.2 : 1.6; } else await A.goRoom(shot === 'night' ? first : shot); }, [h.id, shot, rooms[0]]); await settle();
    const f = path.join(out, `${h.id.replace(/\s/g, '')}-${shot}.webp`); await sharp(await p.screenshot({ type: 'png' })).resize(960, 600).webp({ quality: 70, effort: 5 }).toFile(f); n++; bytes += fs.statSync(f).size;
  }
}
console.log(`part ${part}: ${n} pictures, ${(bytes / 1e6).toFixed(1)} MB, ${((Date.now() - t) / 1000).toFixed(0)} s`); await b.close();
