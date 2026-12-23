// Turns the Blender output and raw textures into the small web files under public/assets.
// usage: node tools/pack.mjs <raw> <build> [part ...]   parts: tex trees exterior residence penthouse car
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, weld, meshopt, textureCompress, simplify, join, flatten } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer'; import sharp from 'sharp'; import { Logger } from '@gltf-transform/core'; import fs from 'node:fs'; import path from 'node:path';
const [raw, build, ...want] = process.argv.slice(2); const parts = want.length ? want : ['tex', 'trees', 'exterior', 'residence', 'penthouse', 'car'];
const out = path.join(import.meta.dirname, '..', 'public', 'assets'); fs.mkdirSync(out + '/tex', { recursive: true });
await MeshoptEncoder.ready; await MeshoptDecoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().setLogger(new Logger(Logger.Verbosity.ERROR)).registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const size = f => (fs.statSync(f).size / 1e6).toFixed(2) + ' MB';
const quant = { quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizeColor: 12, quantizationVolume: 'scene' };
async function webp(src, name, w, q = 82, opt = {}) { let s = sharp(src); if (w) s = s.resize(w, opt.h ?? null, { fit: 'fill', kernel: 'lanczos3' }); await s.webp({ quality: q, effort: 5, ...opt.webp }).toFile(`${out}/tex/${name}.webp`); }
const jobs = {
  async tex() {
    const P = 'wool_boucle walnut_veneer smoked_walnut_veneer sapele_veneer rough_linen velour_velvet brown_leather fabric_leather_02 wood_floor_deck white_plaster_02 clean_asphalt concrete_pavement leafy_grass sparse_grass sand_01 precast_stone_paving cotton_jersey granite_tile_03'.split(' ');
    await Promise.all(P.flatMap(p => [['Diffuse', 'd', 80], ['nor_gl', 'n', 86], ['Rough', 'r', 78]].map(async ([k, s, q]) => { const f = `${raw}/tex/${p}_${k}.jpg`; if (fs.existsSync(f)) await webp(f, `${p}_${s}`, 1024, q); else console.log('missing', f); })));
    const T = `${build}/tex`; await Promise.all(fs.readdirSync(T).filter(f => /\.jpg$/.test(f) && !/view/.test(f)).map(f => webp(`${T}/${f}`, f.replace('.jpg', ''), null, 88)));
    await webp(`${T}/terrain_a.png`, 'terrain_a', null, 95); await webp(`${T}/terrain_b.png`, 'terrain_b', null, 95); await webp(`${T}/terrain_c.png`, 'terrain_c', null, 85);
    if (fs.existsSync(`${T}/clouds.png`)) await webp(`${T}/clouds.png`, 'clouds', null, 88); fs.copyFileSync(`${T}/terrain.json`, `${out}/terrain.json`);
  },
  async trees() {
    await Promise.all('shade olive spread airy palm'.split(' ').map(async n => {
      const d = await io.read(`${build}/trees/${n}.glb`); await d.transform(dedup({ keepUniqueNames: true }), weld(), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [512, 512], quality: 85 }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...quant }));
      await io.write(`${out}/tree_${n}.glb`, d); await webp(`${build}/trees/${n}_col.png`, `imp_${n}_c`, null, 84, { webp: { alphaQuality: 90 } }); await webp(`${build}/trees/${n}_nrm.png`, `imp_${n}_n`, null, 84, { webp: { alphaQuality: 60 } });
      console.log('tree', n, size(`${out}/tree_${n}.glb`)); }));
    fs.writeFileSync(`${out}/trees.json`, JSON.stringify(Object.fromEntries('shade olive spread airy palm'.split(' ').map(n => [n, JSON.parse(fs.readFileSync(`${build}/trees/${n}.json`))]))));
  },
  async exterior() { const d = await io.read(`${build}/exterior.glb`); await d.transform(dedup({ keepUniqueNames: true }), weld(), prune({ keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...quant })); await io.write(`${out}/exterior.glb`, d); fs.copyFileSync(`${build}/exterior.json`, `${out}/exterior.json`); console.log('exterior', size(`${out}/exterior.glb`)); },
  async props() {
    const chair = await io.read(`${raw}/models/mid_century_lounge_chair/mid_century_lounge_chair.gltf`), tree = await io.read(`${raw}/models/pachira_aquatica_01/pachira_aquatica_01.gltf`); for (const n of tree.getRoot().listNodes()) if (n.getMesh() && !/_c$|_c\./.test(n.getName())) n.dispose();
    for (const [d, n, r] of [[chair, 'chair', .5], [tree, 'plant', .35]]) { await d.transform(dedup(), weld(), simplify({ simplifier: MeshoptSimplifier, ratio: r, error: .004 }), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [512, 512] }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...quant })); await io.write(`${out}/prop_${n}.glb`, d); console.log(n, size(`${out}/prop_${n}.glb`)); }
  },
  async car() {
    const d = await io.read(`${raw}/CarConcept.glb`); const r = d.getRoot(); for (const a of r.listAnimations()) a.dispose();
    for (const m of r.listMaterials()) if (/logo|khronos|badge|plate|license/i.test(m.getName())) { for (const me of r.listMeshes()) for (const p of me.listPrimitives()) if (p.getMaterial() === m) p.dispose(); console.log('removed', m.getName()); }
    for (const m of r.listMaterials()) for (const e of m.listExtensions()) m.setExtension(e.extensionName, null);
    await d.transform(dedup({ keepUniqueNames: true }), flatten(), weld(), simplify({ simplifier: MeshoptSimplifier, ratio: .3, error: .0012 }), join(), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [512, 512] }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...quant }));
    await io.write(`${out}/car.glb`, d); console.log('car', size(`${out}/car.glb`), r.listMaterials().map(m => m.getName()).join(','));
  },
};
for (const pl of ['residence', 'penthouse']) jobs[pl] = async () => {
  const d = await io.read(`${build}/${pl}.glb`); await d.transform(dedup({ keepUniqueNames: true }), weld(), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [512, 512], quality: 82 }), prune({ keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', ...quant, quantizationVolume: 'mesh' }));
  await io.write(`${out}/${pl}.glb`, d); fs.copyFileSync(`${build}/${pl}.json`, `${out}/${pl}.json`); await Promise.all(['sky', 'sun', 'lamp'].map(t => webp(`${build}/${pl}_${t}.png`, `lm_${pl}_${t}`, null, 95))); console.log(pl, size(`${out}/${pl}.glb`), ...['sky', 'sun', 'lamp'].map(t => size(`${out}/tex/lm_${pl}_${t}.webp`)));
};
await Promise.all(parts.map(async p => { try { await jobs[p](); } catch (e) { console.log('FAIL', p, e.stack); process.exitCode = 1; } }));
