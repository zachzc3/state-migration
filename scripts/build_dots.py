"""Block-group race and Hispanic origin counts and outlines for the Demographics tab's dot map, one file per metro area.
2020 Census (public domain): the page scatters one dot per N people of each group at random inside each block group.
Usage: python -I build_dots.py <folder> history.json <out folder>
The folder holds:
  <st>2020.pl.zip for every state in the 100 metro areas: 2020 Census Redistricting Data (P.L. 94-171), table P2
      (Hispanic or Latino, and not Hispanic or Latino by race), from
      https://www2.census.gov/programs-surveys/decennial/2020/data/01-Redistricting_File--PL_94-171/<State>/
  cb_2020_us_bg_500k.zip, cb_2020_us_county_500k.zip   Census 2020 cartographic boundaries (clipped to the shoreline),
      https://www2.census.gov/geo/tiger/GENZ2020/shp/
Metro areas are history.json's 100 (Census 2020 definitions). Each metro is projected to a flat local grid (east and
south from its center, in steps of U meters), outlines are simplified to about one step and stored as delta-coded
integers. <out>/<metro index>.json: {"n", "u": U, "o": [lon, lat] of the center, "x0", "y0": grid offset (a stored point (x, y) is at
lon = o[0] + (x + x0) * U / (111320 cos o[1]), lat = o[1] - (y + y0) * U / 110574), "w", "h", "k": [group names],
"b": [[people in each group] per block group], "r": [[ring, ...] per block group], "cty": [[ring, ...] per county],
"pl": [[name, people, x, y]] for the largest places}. A ring is [x0, y0, dx1, dy1, ...].
"""
import csv, io, json, math, os, struct, sys, zipfile

D, HIST, OUT = sys.argv[1:4]
H = json.load(open(HIST, encoding='utf8'))
U = 15                                                            # grid step, meters
K = ['White', 'Black', 'Hispanic or Latino', 'Asian or Pacific Islander', 'American Indian or Alaska Native', 'Other or two or more races']
CTY = {c: i for i, m in enumerate(H['metros']) for c in m['c']}
ABBR = {'01': 'al', '04': 'az', '05': 'ar', '06': 'ca', '08': 'co', '09': 'ct', '10': 'de', '11': 'dc', '12': 'fl', '13': 'ga', '15': 'hi', '16': 'id',
        '17': 'il', '18': 'in', '19': 'ia', '20': 'ks', '21': 'ky', '22': 'la', '24': 'md', '25': 'ma', '26': 'mi', '27': 'mn', '28': 'ms',
        '29': 'mo', '31': 'ne', '32': 'nv', '33': 'nh', '34': 'nj', '35': 'nm', '36': 'ny', '37': 'nc', '39': 'oh', '40': 'ok', '41': 'or',
        '42': 'pa', '44': 'ri', '45': 'sc', '47': 'tn', '48': 'tx', '49': 'ut', '51': 'va', '53': 'wa', '54': 'wv', '55': 'wi'}

# ---- counts: P2 for block groups (summary level 150) and places (160) in the metros' states
BG, PLACES = {}, []                                               # geoid -> [6 groups]; [name, people, lon, lat, state]
for s in sorted({c[:2] for c in CTY}):
    z = zipfile.ZipFile(os.path.join(D, f'{ABBR[s]}2020.pl.zip'))
    geo, want = {}, {}
    for l in io.TextIOWrapper(z.open(f'{ABBR[s]}geo2020.pl'), encoding='latin1'):
        f = l.rstrip('\r\n').split('|')
        if f[4] != '00': continue
        if f[2] == '150' and f[9][:5] in CTY: want[f[7]] = f[9]
        elif f[2] == '160' and int(f[-7] or 0) >= 10000: geo[f[7]] = (f[-11], int(f[-7]), float(f[-4]), float(f[-5]))
    for l in io.TextIOWrapper(z.open(f'{ABBR[s]}000012020.pl'), encoding='latin1'):
        f = l.rstrip('\r\n').split('|')
        if f[4] in want:
            p = [int(x) for x in f[76:87]]                         # P0020001 ... P0020011
            assert p[0] == p[1] + p[2] and p[2] == p[3] + p[10], f[4]
            BG[want[f[4]]] = [p[4], p[5], p[1], p[7] + p[8], p[6], p[9] + p[10]]
        elif f[4] in geo: PLACES.append(geo[f[4]] + (s,))
    print(s, len(want), 'block groups', file=sys.stderr)

# ---- shapefiles: only the records wanted, found through the .shx index
def shapes(zipname, key, keep):
    z = zipfile.ZipFile(os.path.join(D, zipname)); nm = lambda e: next(n for n in z.namelist() if n.endswith(e))
    dbf = z.read(nm('.dbf')); n, hl, rl = struct.unpack('<IHH', dbf[4:12]); flds = []
    for o in range(32, hl - 1, 32): flds.append((dbf[o:o + 11].split(b'\x00')[0].decode(), dbf[o + 16]))
    shx, shp, out = z.read(nm('.shx')), z.read(nm('.shp')), {}
    for i in range(n):
        r, o, d = dbf[hl + i * rl + 1:hl + (i + 1) * rl], 0, {}
        for f, ln in flds: d[f] = r[o:o + ln].decode('latin1').strip(); o += ln
        if d[key] not in keep: continue
        off = struct.unpack('>I', shx[100 + 8 * i:104 + 8 * i])[0] * 2; ln = struct.unpack('>I', shp[off + 4:off + 8])[0] * 2
        b = shp[off + 8:off + 8 + ln]
        if struct.unpack('<i', b[:4])[0] != 5: continue
        np_, npt = struct.unpack('<ii', b[36:44]); parts = list(struct.unpack(f'<{np_}i', b[44:44 + 4 * np_])) + [npt]
        pts = list(struct.iter_unpack('<dd', b[44 + 4 * np_:44 + 4 * np_ + 16 * npt]))
        out[d[key]] = [pts[parts[k]:parts[k + 1]] for k in range(np_)]
    return out
BGS = shapes('cb_2020_us_bg_500k.zip', 'GEOID', set(BG))
CTS = shapes('cb_2020_us_county_500k.zip', 'GEOID', set(CTY))
print('outlines:', len(BGS), 'of', len(BG), 'block groups;', len(CTS), 'counties', file=sys.stderr)

def simplify(pts, tol):                                           # Douglas-Peucker
    if len(pts) < 4: return pts
    keep, stack = [0, len(pts) - 1], [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop(); (x1, y1), (x2, y2) = pts[a], pts[b]; dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1e-9
        best, bi = 0, -1
        for i in range(a + 1, b):
            d = abs(dy * (pts[i][0] - x1) - dx * (pts[i][1] - y1)) / L if L > 1e-9 else math.hypot(pts[i][0] - x1, pts[i][1] - y1)
            if d > best: best, bi = d, i
        if best > tol: keep.append(bi); stack += [(a, bi), (bi, b)]
    return [pts[i] for i in sorted(keep)]
def inside(x, y, rings):
    c = False
    for r in rings:
        for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c

os.makedirs(OUT, exist_ok=True)
index = []
for mi, m in enumerate(H['metros']):
    cs = set(m['c']); ids = sorted(g for g in BG if g[:5] in cs and g in BGS and BG[g] and sum(BG[g]))
    ll = [p for g in ids for r in BGS[g] for p in r]
    lon0 = (min(p[0] for p in ll) + max(p[0] for p in ll)) / 2; lat0 = (min(p[1] for p in ll) + max(p[1] for p in ll)) / 2
    kx, ky = math.cos(math.radians(lat0)) * 111320 / U, 110574 / U
    proj = lambda p: ((p[0] - lon0) * kx, (lat0 - p[1]) * ky)
    xs = [proj(p) for p in ll]; x0, y0 = min(x for x, y in xs), min(y for x, y in xs)
    w, h = math.ceil(max(x for x, y in xs) - x0), math.ceil(max(y for x, y in xs) - y0)
    def enc(r, tol):
        q = [(round(x - x0), round(y - y0)) for x, y in simplify([proj(p) for p in r], tol)]
        q = [p for i, p in enumerate(q) if i == 0 or p != q[i - 1]]
        if len(q) < 3: return None
        out = [q[0][0], q[0][1]]
        for (a, b), (c, d) in zip(q, q[1:]): out += [c - a, d - b]
        return out
    rings = [[e for e in (enc(r, 1) for r in BGS[g]) if e] for g in ids]
    cty = [[e for e in (enc(r, 2) for r in CTS[c]) if e] for c in sorted(cs) if c in CTS]
    cproj = [[[proj(p) for p in r] for r in CTS[c]] for c in sorted(cs) if c in CTS]
    pl = []
    for n, pop, lon, lat, s in sorted(PLACES, key=lambda t: -t[1]):
        x, y = proj((lon, lat))
        if any(inside(x, y, c) for c in cproj) and n not in [q[0] for q in pl]: pl.append([n, pop, round(x - x0), round(y - y0)])
        if len(pl) >= 40: break
    rec = {'n': m['n'], 'u': U, 'o': [lon0, lat0], 'x0': x0, 'y0': y0, 'w': w, 'h': h, 'k': K, 'b': [BG[g] for g in ids], 'r': rings, 'cty': cty, 'pl': pl}
    p = os.path.join(OUT, f'{mi}.json'); json.dump(rec, open(p, 'w'), separators=(',', ':'))
    tot = [sum(b[k] for b in rec['b']) for k in range(6)]
    index.append({'n': m['n'], 'p': sum(tot), 'bg': len(ids)})
    print(mi, m['n'], len(ids), 'block groups', sum(tot), 'people', f'{os.path.getsize(p):,} bytes', file=sys.stderr)
json.dump(index, open(os.path.join(OUT, 'index.json'), 'w'), separators=(',', ':'))
print('total', sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)), 'bytes')
