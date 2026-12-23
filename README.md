# Aldermere

A property catalogue you can walk through. Browse 37 homes in two towers, compare them, then step inside any of them in live 3D. It runs in the browser from static files, so GitHub Pages can host it for free.

**[Open the live site](https://ayushsharmavisuals-svg.github.io/aldermere-tower/)**

![The towers in late afternoon light](docs/towers.jpg)

| | |
|---|---|
| ![Catalogue](docs/catalogue.jpg) | ![Home page](docs/home.jpg) |
| ![Living room in 3D](docs/living.jpg) | ![Arrival court at night](docs/night.jpg) |

## What it does

**Catalogue.** Search, filter by tower, type and level, save homes, compare three side by side. Every home has its own page with pictures, a measured floor plan and a printable brochure. Every page and room has its own link.

**3D.** Orbit the towers, open any floor, walk nine furnished rooms, visit the arrival court. The time slider moves the real sun path for today's date, and the sky, shadows, reflections and lamps follow it. Three interior finishes can be switched while you stand in the room.

**Without 3D.** The catalogue loads first and does not wait for the 3D. If a browser cannot run WebGL 2, everything else still works.

The homes, names and sizes are invented.

## Run it

Needs [Node.js](https://nodejs.org) 22 or newer.

```bash
cd source
npm ci
npm run dev
```

On Windows, after `npm run build`, `START_SITE.bat` also works. It opens a browser window on the faster graphics chip and saves viewing requests to `enquiries.json`.

## Publish it on GitHub Pages

1. Create a repository and push this folder to its `main` branch.
2. Open **Settings**, then **Pages**, and set **Source** to **GitHub Actions**.
3. The included workflow builds and publishes the site after every push.

## Make it yours

| To change | Edit |
|---|---|
| Homes, names, prices, status | `source/public/catalogue.json` |
| Where viewing requests go | `enquiries` in the same file: `endpoint` for a form service that accepts JSON, `email` to add a send-by-email button |
| Finishes and materials | `source/src/interior.js` |
| Buildings and rooms | `source/blender/*.py`, for Blender 5.2 |
| Catalogue pictures | `npm run pictures` while the site is running (uses Microsoft Edge) |

`status` can be `open`, `reserved` or `sold`. `price` can be a number, a text such as `"From 1.2 million"`, or `null` for "Price on request". With no endpoint set, requests stay in the visitor's own browser and are not sent anywhere.

### Rebuild the models

```bash
python source/tools/fetch_assets.py raw                    # CC0 assets from Poly Haven
python source/tools/make_textures.py raw build/tex
python source/tools/make_clouds.py raw build/tex
blender -b --factory-startup -P source/blender/cloth.py -- build/cloth.npz
blender -b --factory-startup -P source/blender/tower.py -- build
blender -b --factory-startup -P source/blender/interiors.py -- raw build residence 2048 96
blender -b --factory-startup -P source/blender/interiors.py -- raw build penthouse 2048 96
blender -b --factory-startup -P source/blender/trees.py -- raw build/trees shade    # also olive, spread, airy, palm
cd source && node tools/pack.mjs ../raw ../build
```

The Python tools need `numpy` and `opencv-python`. The car is downloaded separately; its source is in [CREDITS.md](CREDITS.md).

## Built with

[three.js](https://threejs.org), [postprocessing](https://github.com/pmndrs/postprocessing), [N8AO](https://github.com/N8python/n8ao), [glTF Transform](https://gltf-transform.dev), [meshoptimizer](https://github.com/zeux/meshoptimizer), [Vite](https://vite.dev) and [Blender](https://www.blender.org).

## Licence

Code and original models: [MIT](LICENSE). Third-party assets keep their own licences, listed in [CREDITS.md](CREDITS.md). The car is CC BY 4.0, so keep its credit if you publish the site.
