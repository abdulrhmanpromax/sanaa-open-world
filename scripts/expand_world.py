#!/usr/bin/env python3
"""
Rebuilds data/world.json for a larger slice of real Sana'a:
  * real roads and named POIs from the OpenStreetMap API (tiled),
  * real building footprints from Microsoft Global ML Building Footprints,
  * terrain from the Copernicus/SRTM DEM via Open-Meteo,
covering Aya roundabout, Al-Nasr, Al-Nasr street and the Sa'wan / Shu'ub districts.
"""
import gzip
import json
import math
import os
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

# Real, geocoded anchor points (Nominatim / OSM)
ANCHORS = [
    ("جولة آية", 15.397103, 44.228010),
    ("جولة النصر", 15.382949, 44.229999),
    ("شارع النصر - الغرب", 15.380679, 44.218324),
    ("حي سعوان", 15.378625, 44.234057),
    ("حي شعوب - الغوارس", 15.385523, 44.240178),
    ("شارع الجامعة العربية", 15.382928, 44.229981),
]

BBOX = (15.3750, 44.2140, 15.4010, 44.2420)   # south, west, north, east
HEADERS = {"User-Agent": "SanaaOpenWorldBuilder/1.1 (github.com/abdulrhmanpromax)"}
MS_URL = ("https://minedbuildings.z5.web.core.windows.net/global-buildings/2026-02-03/"
          "global-buildings.geojsonl/RegionName=RepublicofYemen/quadkey=122313112/"
          "part-00032-4feead82-d499-422b-94cb-c036c212127a.c000.csv.gz")

HIGHWAYS = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
            "residential", "service", "living_street", "primary_link", "secondary_link",
            "tertiary_link", "trunk_link", "road"}


def local(lat, lon, lat0, lon0):
    return (round((lon - lon0) * 111320.0 * math.cos(math.radians(lat0)), 1),
            round(-(lat - lat0) * 111320.0, 1))


def fetch_osm_tiles(south, west, north, east, step_lat=0.006, step_lon=0.008):
    nodes, roads, buildings, pois = {}, [], [], []
    lat = south
    tiles = []
    while lat < north:
        lon = west
        while lon < east:
            tiles.append((lat, lon, min(north, lat + step_lat), min(east, lon + step_lon)))
            lon += step_lon
        lat += step_lat
    print(f"Fetching {len(tiles)} OpenStreetMap tiles ...")
    for i, (s, w, n, e) in enumerate(tiles):
        url = f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.5f},{s:.5f},{e:.5f},{n:.5f}"
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=90) as resp:
                xml = resp.read()
        except Exception as exc:
            print(f"  tile {i+1}/{len(tiles)} failed: {exc}")
            time.sleep(2)
            continue
        root = ET.fromstring(xml)
        for nd in root.findall("node"):
            tags = {t.get("k"): t.get("v") for t in nd.findall("tag")}
            nodes[nd.get("id")] = (float(nd.get("lat")), float(nd.get("lon")), tags)
        for wy in root.findall("way"):
            tags = {t.get("k"): t.get("v") for t in wy.findall("tag")}
            refs = [x.get("ref") for x in wy.findall("nd")]
            if "highway" in tags:
                roads.append((tags, refs))
            elif "building" in tags:
                buildings.append((tags, refs))
        print(f"  tile {i+1}/{len(tiles)}: nodes={len(nodes)} roads={len(roads)} buildings={len(buildings)}")
        time.sleep(0.6)
    for nid, (la, lo, tags) in nodes.items():
        name = tags.get("name:ar") or tags.get("name")
        if not name:
            continue
        cat = (tags.get("shop") or tags.get("amenity") or tags.get("place")
               or tags.get("highway") or tags.get("tourism") or tags.get("office") or "poi")
        pois.append({"n": name[:36], "lat": la, "lon": lo, "c": cat})
    return nodes, roads, buildings, pois


def fetch_elevation(south, west, north, east, rows=40, cols=40):
    print(f"Fetching DEM grid {rows}x{cols} ...")
    lats = [south + (north - south) * r / (rows - 1) for r in range(rows)]
    lons = [west + (east - west) * c / (cols - 1) for c in range(cols)]
    pts = [(la, lo) for la in lats for lo in lons]
    elev = []
    for i in range(0, len(pts), 100):
        batch = pts[i:i + 100]
        url = ("https://api.opentopodata.org/v1/srtm30m?locations="
               + "|".join(f"{p[0]:.5f},{p[1]:.5f}" for p in batch))
        for attempt in range(5):
            try:
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode())
                elev.extend([float(r["elevation"] if r["elevation"] is not None else 2250.0)
                             for r in data["results"]])
                break
            except Exception as exc:
                print(f"  elevation batch retry {attempt+1}: {exc}")
                time.sleep(3)
        else:
            elev.extend([2250.0] * len(batch))
        time.sleep(1.3)
    return rows, cols, elev


def fetch_buildings(south, west, north, east, limit=12000):
    print("Streaming Microsoft Global ML Building Footprints ...")
    req = urllib.request.Request(MS_URL, headers={"User-Agent": "Mozilla/5.0"})
    out = []
    scanned = 0
    with urllib.request.urlopen(req, timeout=180) as resp:
        with gzip.GzipFile(fileobj=resp) as gz:
            for raw in gz:
                scanned += 1
                if b'"Polygon"' not in raw:
                    continue
                try:
                    feat = json.loads(raw)
                except Exception:
                    continue
                ring = feat.get("geometry", {}).get("coordinates", [[]])[0]
                if len(ring) < 4:
                    continue
                lon, lat = ring[0][0], ring[0][1]
                if not (south <= lat <= north and west <= lon <= east):
                    continue
                pts = [local(p[1], p[0], lat0, lon0) for p in ring[:-1]]
                cx = sum(p[0] for p in pts) / len(pts)
                cz = sum(p[1] for p in pts) / len(pts)
                best_len, best_ang = 0.0, 0.0
                for i in range(len(pts)):
                    x1, z1 = pts[i]
                    x2, z2 = pts[(i + 1) % len(pts)]
                    el = math.hypot(x2 - x1, z2 - z1)
                    if el > best_len:
                        best_len, best_ang = el, math.atan2(z2 - z1, x2 - x1)
                ca, sa = math.cos(-best_ang), math.sin(-best_ang)
                us, vs = [], []
                for px, pz in pts:
                    rx, rz = px - cx, pz - cz
                    us.append(rx * ca - rz * sa)
                    vs.append(rx * sa + rz * ca)
                w = max(4.0, min(42.0, max(us) - min(us)))
                d = max(4.0, min(42.0, max(vs) - min(vs)))
                props = feat.get("properties") or {}
                h_raw = props.get("height", -1)
                if isinstance(h_raw, (int, float)) and h_raw > 3.0:
                    h = min(30.0, float(h_raw))
                else:
                    area = w * d
                    h = 7.0 + ((scanned * 7) % 11) + (4.5 if area > 170 else 0.0)
                out.append([round(cx, 1), round(cz, 1), round(w, 1), round(d, 1),
                            round(-best_ang, 2), round(h, 1), scanned % 5])
    print(f"Scanned {scanned:,} Yemen footprints -> {len(out):,} inside the Sana'a bbox")
    if len(out) > limit:
        step = len(out) / limit
        out = [out[int(i * step)] for i in range(limit)]
        print(f"Uniformly sampled to {len(out):,} for a smooth 60 FPS on phones")
    return out


south, west, north, east = BBOX
lat0 = (south + north) / 2
lon0 = (west + east) / 2
width_m = round((east - west) * 111320.0 * math.cos(math.radians(lat0)), 1)
height_m = round((north - south) * 111320.0, 1)
print(f"BBox S={south} W={west} N={north} E={east} -> {width_m/1000:.2f} x {height_m/1000:.2f} km")

nodes, raw_roads, raw_buildings, raw_pois = fetch_osm_tiles(south, west, north, east)

roads = []
for tags, refs in raw_roads:
    hw = tags.get("highway")
    if hw not in HIGHWAYS:
        continue
    pts = []
    for ref in refs:
        if ref in nodes:
            la, lo, _ = nodes[ref]
            pts.append(list(local(la, lo, lat0, lon0)))
    if len(pts) < 2:
        continue
    roads.append({
        "t": hw,
        "r": 1 if tags.get("junction") == "roundabout" else 0,
        "n": (tags.get("name:ar") or tags.get("name") or "")[:32],
        "p": pts,
    })

buildings = []
for tags, refs in raw_buildings:
    pts = []
    for ref in refs:
        if ref in nodes:
            la, lo, _ = nodes[ref]
            pts.append(list(local(la, lo, lat0, lon0)))
    if len(pts) >= 4:
        buildings.append({"p": pts[:10], "l": int(float(tags.get("building:levels", 0) or 0)),
                          "n": (tags.get("name:ar") or tags.get("name") or "")[:28]})

pois, seen = [], set()
for p in raw_pois:
    key = (p["n"], round(p["lat"], 5), round(p["lon"], 5))
    if key in seen:
        continue
    seen.add(key)
    x, z = local(p["lat"], p["lon"], lat0, lon0)
    pois.append({"n": p["n"], "x": x, "z": z, "c": p["c"]})

rows, cols, elev = fetch_elevation(south, west, north, east)
min_elev = min(elev)
rel = [round(e - min_elev, 1) for e in elev]

ms = fetch_buildings(south, west, north, east)

anchors = []
for name, la, lo in ANCHORS:
    x, z = local(la, lo, lat0, lon0)
    anchors.append({"name": name, "x": x, "z": z, "lat": la, "lon": lo})

world = {
    "meta": {
        "center": [round(lat0, 6), round(lon0, 6)],
        "bbox": [south, west, north, east],
        "width_m": width_m,
        "height_m": height_m,
        "min_elev": min_elev,
        "max_elev": max(elev),
        "attribution": ("الطرق والأسماء © مساهمو OpenStreetMap (ODbL 1.0) · "
                        "المباني © Microsoft Global ML Building Footprints (CDLA-Permissive-2.0) · "
                        "التضاريس Copernicus DEM (EU/ESA)"),
    },
    "anchors": anchors,
    "terrain": {"rows": rows, "cols": cols, "elev": rel},
    "roads": roads,
    "buildings": buildings,
    "pois": pois,
    "ms_buildings": ms,
}

os.makedirs("data", exist_ok=True)
with open("data/world.json", "w", encoding="utf-8") as f:
    json.dump(world, f, ensure_ascii=False, separators=(",", ":"))

print(f"\nSaved data/world.json ({os.path.getsize('data/world.json')/1024:.0f} KB)")
print(f"roads={len(roads)} osmBuildings={len(buildings)} pois={len(pois)} msBuildings={len(ms)}")
print(f"elevation {min_elev:.0f}..{max(elev):.0f} m  anchors={[a['name'] for a in anchors]}")
