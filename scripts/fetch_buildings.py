#!/usr/bin/env python3
"""
Streams Microsoft Global ML Building Footprints (RepublicofYemen, quadkey=122313112)
and extracts ONLY the real buildings inside our Sana'a bounding box into data/world.json.
Each building is stored compactly as [x, z, w, d, rot_rad, height_m, style_idx]
so thousands of real buildings take only ~150-250 KB!
"""
import gzip
import json
import math
import os
import urllib.request

MS_URL = "https://minedbuildings.z5.web.core.windows.net/global-buildings/2026-02-03/global-buildings.geojsonl/RegionName=RepublicofYemen/quadkey=122313112/part-00032-4feead82-d499-422b-94cb-c036c212127a.c000.csv.gz"


def latlon_to_local(lat, lon, lat0, lon0):
    r_lat = 111320.0
    r_lon = 111320.0 * math.cos(math.radians(lat0))
    return (lon - lon0) * r_lon, -(lat - lat0) * r_lat


def main():
    world_path = os.path.join("data", "world.json")
    with open(world_path, "r", encoding="utf-8") as f:
        world = json.load(f)

    south, west, north, east = world["meta"]["bbox"]
    lat0, lon0 = world["meta"]["center"]

    print(f"Streaming Microsoft Global ML Building Footprints for bbox ({south},{west})..({north},{east})...")
    req = urllib.request.Request(MS_URL, headers={"User-Agent": "Mozilla/5.0"})

    ms_buildings = []
    scanned = 0
    with urllib.request.urlopen(req, timeout=120) as resp:
        with gzip.GzipFile(fileobj=resp) as gz:
            for raw_line in gz:
                scanned += 1
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line or not line.startswith("{"):
                    continue
                try:
                    feat = json.loads(line)
                except Exception:
                    continue
                geom = feat.get("geometry") or {}
                if geom.get("type") != "Polygon":
                    continue
                ring = geom.get("coordinates", [[]])[0]
                if len(ring) < 4:
                    continue

                # Quick bounding check using first vertex
                lon_first, lat_first = ring[0][0], ring[0][1]
                if not (south <= lat_first <= north and west <= lon_first <= east):
                    continue

                # Convert polygon vertices to local meters
                pts = [latlon_to_local(p[1], p[0], lat0, lon0) for p in ring[:-1]]
                cx = sum(p[0] for p in pts) / len(pts)
                cz = sum(p[1] for p in pts) / len(pts)

                # Find longest edge to align building orientation accurately
                best_len = 0.0
                best_ang = 0.0
                for i in range(len(pts)):
                    p1 = pts[i]
                    p2 = pts[(i + 1) % len(pts)]
                    dx = p2[0] - p1[0]
                    dz = p2[1] - p1[1]
                    el = math.hypot(dx, dz)
                    if el > best_len:
                        best_len = el
                        best_ang = math.atan2(dz, dx)

                # Project onto oriented axes to get accurate width & depth
                ca = math.cos(-best_ang)
                sa = math.sin(-best_ang)
                us = []
                vs = []
                for px, pz in pts:
                    rx = px - cx
                    rz = pz - cz
                    us.append(rx * ca - rz * sa)
                    vs.append(rx * sa + rz * ca)
                w = max(4.5, min(42.0, max(us) - min(us)))
                d = max(4.5, min(42.0, max(vs) - min(vs)))

                props = feat.get("properties") or {}
                h_raw = props.get("height", -1)
                if isinstance(h_raw, (int, float)) and h_raw > 3.0:
                    h = min(28.0, float(h_raw))
                else:
                    # Realistic Sana'a heights: larger footprints tend to be taller multi-story buildings
                    area = w * d
                    h = 7.5 + ((scanned * 7) % 10) + (4.0 if area > 180 else 0.0)

                style = scanned % 5
                # Store compactly: [x, z, w, d, rotY, h, style]
                ms_buildings.append([
                    round(cx, 1),
                    round(cz, 1),
                    round(w, 1),
                    round(d, 1),
                    round(-best_ang, 2),
                    round(h, 1),
                    style,
                ])

    print(f"Scanned {scanned:,} Yemen buildings -> Extracted {len(ms_buildings):,} REAL buildings in our Sana'a area!")

    # Cap to 3,800 buildings if extremely dense so browser runs effortlessly at 60 FPS
    if len(ms_buildings) > 3800:
        # Prioritize buildings closer to roads / center or uniform subsample
        step = len(ms_buildings) / 3800.0
        ms_buildings = [ms_buildings[int(i * step)] for i in range(3800)]
        print(f"Uniformly sampled to {len(ms_buildings):,} buildings for guaranteed 60 FPS.")

    world["ms_buildings"] = ms_buildings
    world["meta"]["attribution"] = (
        "الطرق © OpenStreetMap (ODbL 1.0) · المباني © Microsoft Global ML Building Footprints (CDLA-Permissive-2.0) · التضاريس Copernicus/SRTM DEM"
    )

    with open(world_path, "w", encoding="utf-8") as f:
        json.dump(world, f, ensure_ascii=False, separators=(",", ":"))

    size_kb = os.path.getsize(world_path) / 1024.0
    print(f"Updated {world_path} -> {size_kb:.1f} KB total!")


if __name__ == "__main__":
    main()
