// Local server for the site: serves the built page and keeps viewing requests. No packages needed. Only listens on this computer.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { exec, spawn } from 'node:child_process'; import os from 'node:os';
const root = path.join(import.meta.dirname, 'site'), store = path.join(import.meta.dirname, 'enquiries.json'), want = +process.env.PORT || 5280, quiet = process.argv.includes('--no-open');
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.glb': 'model/gltf-binary', '.woff2': 'font/woff2', '.woff': 'font/woff', '.svg': 'image/svg+xml', '.png': 'image/png', '.wasm': 'application/wasm' };
let list = []; try { list = JSON.parse(fs.readFileSync(store, 'utf8')); } catch { }
const slots = () => JSON.stringify(list.map(({ id, date, slot }) => ({ id, date, slot }))), live = new Set(), SLOT = ['Morning', 'Afternoon', 'Golden hour'];
const json = (r, c, o) => { r.writeHead(c, { 'content-type': 'application/json', 'cache-control': 'no-store' }); r.end(typeof o === 'string' ? o : JSON.stringify(o)); };
const srv = http.createServer((q, r) => {
  const host = (q.headers.host || '').split(':')[0]; if (host !== 'localhost' && host !== '127.0.0.1') return json(r, 403, { error: 'Local use only.' });
  let p; try { p = decodeURIComponent(new URL(q.url, 'http://x').pathname); } catch { return json(r, 400, { error: 'Bad address.' }); }
  if (p === '/api/slots') return json(r, 200, slots());
  if (p === '/api/live') { r.writeHead(200, { 'content-type': 'text/event-stream', 'cache-control': 'no-store', connection: 'keep-alive' }); r.write(`data: ${slots()}\n\n`); live.add(r); q.on('close', () => live.delete(r)); return; }
  if (p === '/api/enquiry' && q.method === 'POST') {
    if (!/^application\/json/.test(q.headers['content-type'] || '')) return json(r, 415, { error: 'Please use the form.' }); let b = ''; q.on('data', c => { b += c; if (b.length > 5000) q.destroy(); });
    q.on('end', () => { let d; try { d = JSON.parse(b); } catch { return json(r, 400, { error: 'The form could not be read.' }); } const s = k => String(d?.[k] ?? '').trim().slice(0, 120), e = { name: s('name'), email: s('email'), phone: s('phone'), date: s('date'), id: s('id'), slot: s('slot'), at: new Date().toISOString() };
      if (!e.name || !/^\S+@\S+\.\S+$/.test(e.email)) return json(r, 400, { error: 'Please give your name and a valid email.' }); if (!/^\d{4}-\d\d-\d\d$/.test(e.date) || !SLOT.includes(e.slot) || !/^(PH )?\d{1,2}[AB]?$/.test(e.id)) return json(r, 400, { error: 'Please choose a date, a residence and a time.' });
      if (list.some(x => x.id === e.id && x.date === e.date && x.slot === e.slot)) return json(r, 409, { error: 'That time has just been requested. Please choose another.' }); list.push(e); try { fs.writeFileSync(store, JSON.stringify(list, null, 2)); } catch { list.pop(); return json(r, 500, { error: 'The request could not be saved on this computer.' }); } for (const c of live) c.write(`data: ${slots()}\n\n`); json(r, 200, { ok: true }); }); return;
  }
  const f = path.join(root, p === '/' ? 'index.html' : p); if (!f.startsWith(root + path.sep)) return json(r, 404, { error: 'Not found.' });
  if (f === path.join(root, 'index.html')) return fs.readFile(f, 'utf8', (e, t) => { if (e) return json(r, 404, { error: 'The site folder is missing. Run npm run build in the source folder first.' }); r.writeHead(200, { 'content-type': types['.html'], 'cache-control': 'no-cache' }); r.end(t.replace('<head>', '<head><meta name="request-desk" content="on">')); });
  fs.stat(f, (e, st) => { if (e || !st.isFile()) return json(r, 404, { error: 'Not found.' }); r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream', 'content-length': st.size, 'cache-control': /-[\w-]{8}\.(js|css|woff2?)$/.test(f) ? 'max-age=31536000' : 'no-cache' }); q.method === 'HEAD' ? r.end() : fs.createReadStream(f).pipe(r); });
});
// Laptops with two graphics chips give browsers the slower one. On Windows a separate Edge or Chrome window is opened that asks for the fast one.
function open(u) {
  if (process.platform === 'win32' && !process.argv.includes('--plain')) for (const d of [process.env['ProgramFiles(x86)'], process.env.ProgramFiles, process.env.LOCALAPPDATA]) for (const e of ['Google/Chrome/Application/chrome.exe', 'Microsoft/Edge/Application/msedge.exe']) { const f = d && path.join(d, e); if (f && fs.existsSync(f)) { spawn(f, ['--force_high_performance_gpu', `--user-data-dir=${path.join(os.tmpdir(), 'aldermere-view')}`, '--no-first-run', '--no-default-browser-check', '--start-maximized', u], { detached: true, stdio: 'ignore' }).unref(); return; } }
  exec(process.platform === 'win32' ? `start "" "${u}"` : `open "${u}"`);
}
let port = want; srv.on('error', e => { if (e.code === 'EADDRINUSE' && port < want + 20) srv.listen(++port, '127.0.0.1'); else { console.error(e.message); process.exit(1); } });
srv.on('listening', () => { const u = `http://localhost:${port}/`; console.log(`\n  Aldermere is running at ${u}\n  Keep this window open while you use the site. Close it to stop.\n`); if (!quiet) open(u); }); srv.listen(port, '127.0.0.1');
