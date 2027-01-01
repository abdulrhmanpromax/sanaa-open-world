<div align="center">

# صنعاء — عالم مفتوح

### Sanaa Open World

**A 3D open-world driving game that runs entirely in the browser — built on the real streets, buildings and terrain of Sanaa, from Aya Roundabout to Al-Nasr Roundabout.**

[![License: MIT](https://img.shields.io/badge/LICENSE-MIT-D4A017?style=for-the-badge&logo=opensourceinitiative&logoColor=0C1B3D)](LICENSE)
![JavaScript](https://img.shields.io/badge/JAVASCRIPT-ES_MODULES-0C1B3D?style=for-the-badge&logo=javascript&logoColor=D4A017)
![Three.js](https://img.shields.io/badge/THREE.JS-0.170-111318?style=for-the-badge&logo=threedotjs&logoColor=D4A017)
![WebGL 2](https://img.shields.io/badge/WEBGL-2-0C1B3D?style=for-the-badge&logo=webgl&logoColor=D4A017)
![No backend](https://img.shields.io/badge/BACKEND-NONE-111318?style=for-the-badge&logo=icloud&logoColor=D4A017)
[![Play in browser](https://img.shields.io/badge/PLAY%20IN%20BROWSER-abdulrhmanpromax.github.io-D4A017?style=for-the-badge&logo=googlechrome&logoColor=0C1B3D)](https://abdulrhmanpromax.github.io/sanaa-open-world/)

[**Run it locally**](#run-it-locally) · [**Controls**](#controls) · [**Data & credits**](#data--credits) · [**العربية**](#العربية)

</div>

<img src="docs/preview.jpg" width="100%" alt="Sanaa Open World in game — Aya roundabout, Yemeni traffic and the delivery mission HUD">

---

## A real city, not a mock-up

| | |
| :--- | :--- |
| **Playable area** | `1.77 km × 2.34 km` of Sanaa — Aya Roundabout → Al-Nasr Roundabout → Al-Nasr Street |
| **Roads** | `455` real roads from OpenStreetMap |
| **Buildings** | `3,800` real building footprints from Microsoft Global ML Building Footprints |
| **Terrain** | Real elevation from Copernicus DEM GLO-30 / SRTM |
| **Map payload** | `219 KB` (`data/world.json`) — no map tiles, no streaming, no backend |

Nothing is fetched at runtime except the Three.js library: the whole world ships as one static folder.

## Features

- **Drive or walk.** Step into any vehicle with `E`, drive the real street layout, or leave the car and walk. Traffic moves around you and cars sit parked along the roads.
- **Yemeni vehicles.** Toyota pickup (شاص), Sanaa taxi, Yemeni motorbike (دباب), Toyota Camry and a Toyota SW4 jeep — all `.glb` models with Meshopt compression.
- **A delivery mission.** A waypoint HUD sends you across town and counts the distance down as you drive.
- **Living street.** Pedestrians, a playable character in a Yemeni outfit (ثوب + كوت + جنبية or معوز + عصابة), and a minimap with a north marker.
- **Four times of day.** Morning, golden hour, sunset and a starry night, driven by real HDRI skies (`sky.hdr`, `sunset.hdr`).
- **Fast travel.** Jump straight to Al-Nasr Roundabout, Aya Roundabout or the western end of Al-Nasr Street from the pause menu.
- **Mobile ready.** An on-screen joystick plus interact / run / horn buttons appear on touch devices.
- **Arabic-first UI.** Full RTL interface with a live speedometer (كم/س) and area label.

## Controls

| Input | Action |
| :--- | :--- |
| `W A S D` / arrows | Walk, or drive |
| `Shift` | Run / turbo |
| `E` | Enter or exit a vehicle |
| `C` | Cycle the camera |
| `T` | Time of day — morning · golden · sunset · night |
| `H` | Horn |
| `P` | Pause menu — fast travel, lighting, vehicle spawn, outfits |
| Touch | Joystick + interact / run / horn buttons on mobile |

## Run it locally

No build step, no `npm install`. Any static file server works:

```bash
git clone https://github.com/abdulrhmanpromax/sanaa-open-world.git
cd sanaa-open-world
python3 -m http.server 8080
```

Then open **http://localhost:8080**.

## Deploy

**Play it now: https://abdulrhmanpromax.github.io/sanaa-open-world/** — the live build is served from the portfolio site.

The folder is fully static — drop it on **GitHub Pages**, **Cloudflare Pages**, **Vercel** or **Netlify** and it runs as-is. There is no server side and nothing to compile.

## Project structure

```
index.html          Loading screen, HUD, pause / fast-travel menu
style.css           RTL Arabic interface
data/world.json     Roads, buildings and terrain (219 KB)
assets/models/      .glb vehicles and the playable character
assets/env/         sky.hdr · sunset.hdr
scripts/            Python fetchers that rebuild world.json from OSM + building footprints + DEM
src/world.js        Terrain, roads, buildings and lighting
src/vehicle.js      Vehicle handling and camera rigs
src/traffic.js      Moving and parked traffic
src/player.js       Character movement and vehicle entry
src/characters.js   Pedestrians and outfits
src/minimap.js      Minimap and waypoint
src/audio.js        Engine, horn and ambience
src/textures.js     Procedural textures
```

## Data & credits

- **Roads and places:** © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors — ODbL 1.0
- **Building footprints:** Microsoft Global ML Building Footprints — CDLA-Permissive-2.0
- **Terrain:** Copernicus DEM GLO-30 / SRTM
- **3D models:** see [`assets/MODELS_CREDITS.md`](assets/MODELS_CREDITS.md)

## License

The code is released under the [MIT License](LICENSE). Bundled map data and 3D models keep their own licenses, listed above.

---

<div dir="rtl" id="العربية">

## العربية — صنعاء عالم مفتوح

لعبة عالم مفتوح ثلاثية الأبعاد تعمل مباشرة في المتصفح (**WebGL 2 / Three.js**) بدون أي سيرفر خلفي، مبنية على بيانات جغرافية حقيقية لمنطقة **جولة آية — جولة النصر — شارع النصر** في صنعاء بمساحة **1.77 كم × 2.34 كم**.

### المميزات

- **خريطة وتضاريس حقيقية (`219 KB`):** 455 طريقاً حقيقياً من OpenStreetMap، و3,800 مبنى حقيقي من Microsoft Global ML Building Footprints، وتضاريس من Copernicus/SRTM DEM.
- **مركبات يمنية ثلاثية الأبعاد:** شاص، تاكسي صنعاء، دباب، كامري، وجيب SW4 — مع حركة مرور وسيارات متوقفة.
- **مهمة توصيل:** نقطة وصول على الخريطة المصغّرة مع عدّاد مسافة.
- **شخصية متحركة + مشاة يمنيون + سماء HDRI:** نهار وغروب وليل مرصّع بالنجوم.
- **انتقال سريع:** جولة النصر، جولة آية، وشارع النصر (الغرب).
- **يعمل على الجوال:** عصا تحكم لمسية وأزرار ركوب/جري/بوري.
- **واجهة عربية RTL** كاملة مع عدّاد سرعة (كم/س).

### التشغيل

```bash
python3 -m http.server 8080
```

ثم افتح المتصفح على `http://localhost:8080` — لا يحتاج بناءً ولا تثبيت حزم.

### التحكم

`WASD` حركة وقيادة · `Shift` جري/تيربو · `E` ركوب ونزول · `C` الكاميرا · `T` الوقت · `H` بوري · `P` القائمة.

### الحقوق والمصادر

- الطرق والمعالم: © مساهمو [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL 1.0)
- المباني: Microsoft Global ML Building Footprints (CDLA-Permissive-2.0)
- التضاريس: Copernicus DEM GLO-30 / SRTM
- المجسمات: راجع [`assets/MODELS_CREDITS.md`](assets/MODELS_CREDITS.md)

</div>
