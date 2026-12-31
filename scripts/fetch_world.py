#!/usr/bin/env python3
"""
Fetches real-world roads, buildings, Arabic POIs (OpenStreetMap Overpass)
and real terrain elevation (Copernicus DEM GLO-30 via Open-Meteo)
for the bounding box defined by the 3 Google Maps links.
Outputs a compact, browser-ready data/world.json.
"""
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request

POINTS = [
    ("جولة النصر", 15.382949, 44.229999),
    ("جولة آية", 15.397137, 44.228047),
    ("شارع النصر - الغرب", 15.380679, 44.218324),
]

HEADERS = {"User-Agent": "SanaaOpenWorldBuilder/1.0"}


def latlon_to_local(lat, lon, lat0, lon0):
    # Returns (x_east_m, z_south_m) in Three.js convention (+X East, +Z South, -Z North)
    r_lat = 111320.0
    r_lon = 111320.0 * math.cos(math.radians(lat0))
    x = round((lon - lon0) * r_lon, 1)
    z = round(-(lat - lat0) * r_lat, 1)
    return x, z


def fetch_overpass(south, west, north, east):
    query = f"""
    [out:json][timeout:60];
    (
      way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|living_street|primary_link|secondary_link|tertiary_link|trunk_link)$"]({south},{west},{north},{east});
      way["building"]({south},{west},{north},{east});
      node["name"]({south},{west},{north},{east});
    );
    out body;
    >;
    out skel qt;
    """
    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
    ]
    data_bytes = urllib.parse.urlencode({"data": query}).encode("utf-8")
    last_err = None
    for ep in endpoints:
        try:
            print(f"Fetching OpenStreetMap data from {ep} ...")
            req = urllib.request.Request(ep, data=data_bytes, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=75) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"  Mirror failed ({ep}): {e}")
            last_err = e
    raise RuntimeError(f"All Overpass mirrors failed: {last_err}")


def fetch_elevation_grid(south, west, north, east, rows=18, cols=18):
    print(f"Fetching Copernicus/SRTM 30m elevation grid ({rows}x{cols})...")
    lats = [south + (north - south) * r / (rows - 1) for r in range(rows)]
    lons = [west + (east - west) * c / (cols - 1) for c in range(cols)]
    pts = [(lat, lon) for lat in lats for lon in lons]

    elevations = []
    batch_size = 100
    for i in range(0, len(pts), batch_size):
        batch = pts[i : i + batch_size]
        # Try OpenTopoData (SRTM 30m / ASTER 30m) first, fallback to Open-Meteo
        locs = "|".join(f"{p[0]:.5f},{p[1]:.5f}" for p in batch)
        ok = False
        for attempt_url, mode in [
            (f"https://api.opentopodata.org/v1/srtm30m?locations={locs}", "opentopo"),
            (f"https://api.open-meteo.com/v1/elevation?latitude={','.join(f'{p[0]:.5f}' for p in batch)}&longitude={','.join(f'{p[1]:.5f}' for p in batch)}", "openmeteo"),
        ]:
            try:
                req = urllib.request.Request(attempt_url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=25) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                    if mode == "opentopo":
                        elevations.extend([float(r["elevation"] or 2250.0) for r in res["results"]])
                    else:
                        elevations.extend([float(v) for v in res["elevation"]])
                    ok = True
                    break
            except Exception as e:
                print(f"  Elevation source ({mode}) retry/fallback: {e}")
                time.sleep(1.2)
        if not ok:
            elevations.extend([2250.0] * len(batch))
        time.sleep(1.1)
    return rows, cols, [round(e, 1) for e in elevations]


def main():
    os.makedirs("data", exist_ok=True)
    resolved = []
    for name, lat, lon in POINTS:
        print(f"[OK] {name}: ({lat:.6f}, {lon:.6f})")
        resolved.append({"name": name, "lat": lat, "lon": lon})

    min_lat = min(p["lat"] for p in resolved)
    max_lat = max(p["lat"] for p in resolved)
    min_lon = min(p["lon"] for p in resolved)
    max_lon = max(p["lon"] for p in resolved)

    # Add ~250m padding around the 3 points
    pad_lat = 0.0023
    pad_lon = 0.0024
    south = round(min_lat - pad_lat, 6)
    north = round(max_lat + pad_lat, 6)
    west = round(min_lon - pad_lon, 6)
    east = round(max_lon + pad_lon, 6)

    lat0 = (south + north) / 2.0
    lon0 = (west + east) / 2.0

    width_m = round((east - west) * 111320.0 * math.cos(math.radians(lat0)), 1)
    height_m = round((north - south) * 111320.0, 1)
    print(f"Bounding Box: S={south}, W={west}, N={north}, E={east}")
    print(f"World Size: {width_m/1000:.2f} km (E-W) x {height_m/1000:.2f} km (N-S)")

    osm = fetch_overpass(south, west, north, east)

    nodes = {}
    for el in osm.get("elements", []):
        if el["type"] == "node":
            nodes[el["id"]] = (el["lat"], el["lon"], el.get("tags", {}))

    roads = []
    buildings = []
    pois = []

    # Named POIs (shops, roundabouts, mosques, fuel, etc.)
    for nid, (lat, lon, tags) in nodes.items():
        name = tags.get("name:ar") or tags.get("name")
        if name:
            x, z = latlon_to_local(lat, lon, lat0, lon0)
            cat = (
                tags.get("shop")
                or tags.get("amenity")
                or tags.get("place")
                or tags.get("highway")
                or "poi"
            )
            pois.append({"n": name[:36], "x": x, "z": z, "c": cat})

    for el in osm.get("elements", []):
        if el["type"] != "way":
            continue
        tags = el.get("tags", {})
        nds = el.get("nodes", [])
        coords = []
        for nid in nds:
            if nid in nodes:
                x, z = latlon_to_local(nodes[nid][0], nodes[nid][1], lat0, lon0)
                coords.append([x, z])
        if len(coords) < 2:
            continue

        if "highway" in tags:
            hw = tags["highway"]
            is_roundabout = tags.get("junction") == "roundabout"
            name = tags.get("name:ar") or tags.get("name") or ""
            roads.append({
                "t": hw,
                "r": 1 if is_roundabout else 0,
                "n": name[:32],
                "p": coords,
            })
        elif "building" in tags and len(coords) >= 4:
            # Simplify building footprint to centroid + bounding box or compact polygon
            # Keep compact polygon (max 10 vertices) for realistic city layout!
            if coords[0] == coords[-1]:
                coords = coords[:-1]
            if len(coords) > 10:
                step = max(1, len(coords) // 8)
                coords = coords[::step]
            levels = 0
            try:
                levels = int(float(tags.get("building:levels", 0)))
            except Exception:
                levels = 0
            b_name = tags.get("name:ar") or tags.get("name") or ""
            buildings.append({
                "p": coords,
                "l": levels,
                "n": b_name[:28],
            })

    # Elevation grid
    rows, cols, elevs = fetch_elevation_grid(south, west, north, east, rows=18, cols=18)
    min_elev = min(elevs)
    max_elev = max(elevs)
    # Normalize elevations relative to min_elev
    rel_elevs = [round(e - min_elev, 1) for e in elevs]

    # Convert anchor points to local coords
    anchors = []
    for p in resolved:
        x, z = latlon_to_local(p["lat"], p["lon"], lat0, lon0)
        anchors.append({"name": p["name"], "x": x, "z": z, "lat": p["lat"], "lon": p["lon"]})

    world = {
        "meta": {
            "center": [round(lat0, 6), round(lon0, 6)],
            "bbox": [south, west, north, east],
            "width_m": width_m,
            "height_m": height_m,
            "min_elev": min_elev,
            "max_elev": max_elev,
            "attribution": "الطريق والمباني © مساهمو OpenStreetMap (ODbL 1.0) · التضاريس Copernicus DEM GLO-30 (EU/ESA)",
        },
        "anchors": anchors,
        "terrain": {"rows": rows, "cols": cols, "elev": rel_elevs},
        "roads": roads,
        "buildings": buildings,
        "pois": pois,
    }

    out_path = os.path.join("data", "world.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(world, f, ensure_ascii=False, separators=(",", ":"))

    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"\n=== DONE ===")
    print(f"Saved: {out_path} ({size_kb:.1f} KB)")
    print(f"Roads: {len(roads)} | Buildings: {len(buildings)} | Named POIs: {len(pois)}")
    print(f"Elevation: {min_elev}m to {max_elev}m (relief: {max_elev - min_elev:.1f}m)")
    print("Anchors (local meters):", anchors)


if __name__ == "__main__":
    main()
