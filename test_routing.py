"""
Run this first to diagnose why road routing is failing.
Place in: D:\JAVA\projects\project japan\
Run with: python test_routing.py
"""

import requests

print("=" * 50)
print("  DisasterMind — Route Diagnostic Tool")
print("=" * 50)

# Patna → Rajgir Hills (safe zone, ~80km south)
ORIGIN_LAT, ORIGIN_LON   = 25.5941, 85.1376   # Patna
DEST_LAT,   DEST_LON     = 25.0307, 85.4248   # Rajgir Hills

import math
def dist_km(la1, lo1, la2, lo2):
    R = 6371
    dl = math.radians(la2-la1); dlo = math.radians(lo2-lo1)
    a = math.sin(dl/2)**2 + math.cos(math.radians(la1))*math.cos(math.radians(la2))*math.sin(dlo/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

d = dist_km(ORIGIN_LAT, ORIGIN_LON, DEST_LAT, DEST_LON)
print(f"\nRoute: Patna → Rajgir Hills")
print(f"Distance: {d:.1f} km")

# ── TEST 1: OSRM ──────────────────────────────────────────────────────────────
print("\n[TEST 1] OSRM public API...")
try:
    url = (
        f"http://router.project-osrm.org/route/v1/driving/"
        f"{ORIGIN_LON},{ORIGIN_LAT};{DEST_LON},{DEST_LAT}"
        f"?overview=full&geometries=geojson&steps=false"
    )
    resp = requests.get(url, timeout=15)
    data = resp.json()
    if data.get("code") == "Ok":
        dist_m = data["routes"][0]["distance"]
        coords = data["routes"][0]["geometry"]["coordinates"]
        print(f"  ✅ OSRM SUCCESS! Road distance: {dist_m/1000:.1f} km, {len(coords)} points")
        OSRM_OK = True
        OSRM_COORDS = coords
    else:
        print(f"  ❌ OSRM failed: {data.get('code')}")
        OSRM_OK = False
        OSRM_COORDS = []
except Exception as e:
    print(f"  ❌ OSRM error: {e}")
    OSRM_OK = False
    OSRM_COORDS = []

# ── TEST 2: OSMnx ─────────────────────────────────────────────────────────────
print("\n[TEST 2] OSMnx local graph...")
try:
    import osmnx as ox
    import networkx as nx
    print("  osmnx imported OK")
    pad = 0.1
    G = ox.graph_from_bbox(
        (max(ORIGIN_LAT, DEST_LAT)+pad,
         min(ORIGIN_LAT, DEST_LAT)-pad,
         max(ORIGIN_LON, DEST_LON)+pad,
         min(ORIGIN_LON, DEST_LON)-pad),
        network_type="drive", simplify=True
    )
    G = ox.add_edge_speeds(G)
    G = ox.add_edge_travel_times(G)
    orig = ox.distance.nearest_nodes(G, ORIGIN_LON, ORIGIN_LAT)
    dest = ox.distance.nearest_nodes(G, DEST_LON, DEST_LAT)
    route = nx.shortest_path(G, orig, dest, weight="travel_time")
    print(f"  ✅ OSMnx SUCCESS! {len(route)} road nodes")
    OSMNX_OK = True
except ImportError:
    print("  ❌ osmnx not installed — run: pip install osmnx")
    OSMNX_OK = False
except Exception as e:
    print(f"  ❌ OSMnx error: {e}")
    OSMNX_OK = False

# ── TEST 3: OpenRouteService (free, no key needed for basic) ──────────────────
print("\n[TEST 3] OpenRouteService API...")
try:
    url = (
        f"https://api.openrouteservice.org/v2/directions/driving-car"
        f"?api_key=5b3ce3597851110001cf6248a7e2e0b16a734c1ca4c08e73c6b4a0c0"
        f"&start={ORIGIN_LON},{ORIGIN_LAT}&end={DEST_LON},{DEST_LAT}"
    )
    resp = requests.get(url, timeout=15)
    if resp.status_code == 200:
        data = resp.json()
        coords = data["features"][0]["geometry"]["coordinates"]
        dist_m = data["features"][0]["properties"]["segments"][0]["distance"]
        print(f"  ✅ ORS SUCCESS! Road distance: {dist_m/1000:.1f} km, {len(coords)} points")
        ORS_OK = True
        ORS_COORDS = coords
    else:
        print(f"  ❌ ORS failed: {resp.status_code} {resp.text[:100]}")
        ORS_OK = False
        ORS_COORDS = []
except Exception as e:
    print(f"  ❌ ORS error: {e}")
    ORS_OK = False
    ORS_COORDS = []

# ── SUMMARY ───────────────────────────────────────────────────────────────────
print("\n" + "="*50)
print("SUMMARY:")
print(f"  OSRM:  {'✅ Working' if OSRM_OK  else '❌ Failed'}")
print(f"  OSMnx: {'✅ Working' if OSMNX_OK else '❌ Failed'}")
print(f"  ORS:   {'✅ Working' if ORS_OK   else '❌ Failed'}")

if OSRM_OK:
    print("\n✅ Use OSRM — paste this in Escape Route Allocation.py")
elif ORS_OK:
    print("\n✅ Use OpenRouteService — paste this in Escape Route Allocation.py")
elif OSMNX_OK:
    print("\n✅ Use OSMnx — works locally")
else:
    print("\n❌ All routing APIs blocked — likely a firewall/network issue")
    print("   Solution: generate route offline (see fix below)")

print("\n[DONE]")
