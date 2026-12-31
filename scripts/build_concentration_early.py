"""Where people lived inside each state, 1790-1980, for the concentration map.
Usage, from the repo root after build_concentration.py: python -I scripts/build_concentration_early.py <folder> <centers cache>
Needs numpy, rasterio, shapely. The folder holds:
  pop_m5_1790 ... pop_m5_1990   Esri grids from USA_HistoricalPopulationDataset.7z (with its info/ folder): Fang & Jawitz (2018),
      Historical population dataset for the conterminous US, 1 km, https://doi.org/10.6084/m9.figshare.5803110 (CC BY 4.0;
      paper: https://doi.org/10.1038/sdata.2018.67). Model M5. No 1960 grid exists.
  counties.geojson              the counties layer of https://cdn.jsdelivr.net/npm/us-atlas@3/counties-10m.json as GeoJSON
Each grid gives the pattern inside a county; the county's count comes from history.json (2010 borders), and the state's total is
the census count there. 1960 uses the average of the 1950 and 1970 patterns with 1960 counts.
A county's grid pattern is used only where the grid holds 1/3 to 3 times its census count (stray edge pixels otherwise
stand in for whole counties); if not, the nearest census year's is.
D.C. is one county, too small for the grids to say anything about its inside, so its file is empty (it starts in 1990).
Alaska and Hawaii are outside the grids: each county's count is spread over its 1990 block groups, with Honolulu's own
census counts splitting Oahu between the city and the rest.
concentration/early/<fips>.json: {"xy": [lon, lat, ... in 1e-5 degrees], "y": {year: [people per point]}}
"""
import json, pathlib, sys
import numpy as np, rasterio
from rasterio.features import rasterize
from rasterio.warp import transform, transform_geom
from dbfread import DBF

src, cache = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out = pathlib.Path('concentration/early'); out.mkdir(exist_ok=True)
H = json.loads(pathlib.Path('history.json').read_text())
YEARS = [y for y in range(1790, 1990, 10)]
GRID = [y for y in YEARS if y != 1960] + [1990]                   # 1990 only as a fallback pattern
FEW = 1000                                                        # skip a year when fewer people than this were counted
HONOLULU = {1900: 39306, 1910: 52183, 1920: 83327, 1930: 137582, 1940: 179326, 1950: 248034, 1960: 294194, 1970: 324871, 1980: 365048}
CELLS = 600                                                      # split a block while it holds more than 1/CELLS of the state

def whole(v, total):                                              # round to integers that add up to total
    v = v * total / v.sum(); f = np.floor(v).astype(int); k = int(total - f.sum())
    f[np.argsort(f - v)[:k]] += 1
    return f
def write(s, xy, pops):
    keep = np.any([p > 0 for p in pops.values()], axis=0)
    (out/(s+'.json')).write_text(json.dumps({'xy': [int(c) for p in xy[keep] for c in p],
        'y': {str(y): [int(n) for n in p[keep]] for y, p in pops.items()}}, separators=(',', ':')))
    print(s, int(keep.sum()), 'points', min(pops), flush=True)
def years_of(s):
    return [(y, H['sp'][s][i]) for i, y in enumerate(H['years']) if y in YEARS and (H['sp'][s][i] or 0) >= FEW]
def count(f, y): return (H['c'][f][H['cy'].index(y)] or 0)

def lower48():
    feats = [f for f in json.loads((src/'counties.geojson').read_text())['features']
             if f['id'][:2] in H['sp'] and f['id'][:2] not in ('02', '11', '15')]
    ds = {y: rasterio.open(src/f'pop_m5_{y}') for y in GRID}
    ref = ds[1950]
    assert all(d.transform == ref.transform and d.shape == ref.shape for d in ds.values())
    geoms = [transform_geom('EPSG:4326', ref.crs, f['geometry']) for f in feats]
    ids = np.zeros(ref.shape, 'int32')
    rasterize([(g, i+1) for i, g in enumerate(geoms)], out=ids, transform=ref.transform)
    # every pixel in the land area, and a county too small to hold a pixel's center gets the pixels it touches
    have = set(np.unique(ids))
    for i, g in enumerate(geoms):
        if i+1 not in have: rasterize([(g, i+1)], out=ids, transform=ref.transform, all_touched=True)
    assert len(set(np.unique(ids))) == len(feats)+1
    r, c = np.nonzero(ids); lab = ids[r, c]-1
    raw = {y: np.where((a := d.read(1)[r, c].astype('f8')) > 0, a, 0) for y, d in ds.items()}
    share, tot = {}, {}
    n = len(feats)
    for y in GRID:
        t = tot[y] = np.bincount(lab, raw[y], n); share[y] = raw[y] / np.where(t > 0, t, 1)[lab], t > 0
    n_of = {y: np.array([count(f['id'], y) for f in feats]) for y in GRID}
    ok = {y: (tot[y] > n_of[y]/3) & (tot[y] < 3*n_of[y]) for y in GRID}
    print('county-years without a usable grid pattern:', {y: int(((n_of[y] > 0) & ~ok[y]).sum()) for y in GRID})
    share = {y: (v[0], v[1] & ok[y]) for y, v in share.items()}
    area = 1 / np.bincount(lab, minlength=n)[lab]
    def pattern(y):
        p = np.zeros(len(lab)); done = np.zeros(n, bool)
        if y == 1960:
            ok = share[1950][1] & share[1970][1]; p = (share[1950][0]+share[1970][0])/2 * ok[lab]; done = ok
        for g in sorted((g for g in GRID), key=lambda g: (abs(g-y), g)):   # nearest census with anyone there
            new = share[g][1] & ~done; p = np.where(new[lab], share[g][0], p); done |= new
        return np.where(done[lab], p, area)
    pat = {y: pattern(y) for y in YEARS}
    fips = np.array([f['id'] for f in feats]); st = np.array([f[:2] for f in fips])[lab]
    for s in sorted(set(st)):
        m = np.flatnonzero(st == s); R, C, L = r[m], c[m], lab[m]
        pops = {}
        for y, total in years_of(s):
            cnt = np.array([count(f, y) if f[:2] == s else 0 for f in fips], float)
            if not cnt.sum(): cnt = np.array([count(f, y+10) if f[:2] == s else 0 for f in fips], float)
            v = pat[y][m]*cnt[L]; pops[y] = v*total/v.sum()
        P = np.stack(list(pops.values()))
        # merge pixels into square blocks: up to 2 of the map's 400 steps wide where people are, up to 6 elsewhere
        # (the map smooths over 8 steps)
        km = max(np.ptp(R), np.ptp(C))+1; size = low = 1
        while size*2 <= 6*km/400: size *= 2
        while low*2 <= 2*km/400: low *= 2
        cell = np.full(len(m), -1); nxt = 0; todo = np.ones(len(m), bool); lim = P.sum(1)/CELLS
        while size >= low:
            i = np.flatnonzero(todo); key = (R[i]//size)*100000 + C[i]//size
            _, inv = np.unique(key, return_inverse=True); k = inv.max()+1
            tot = np.stack([np.bincount(inv, p[i], k) for p in P])
            ok = (tot <= lim[:, None]).all(0) if size > low else np.ones(k, bool)
            new = np.cumsum(ok)-1+nxt; hit = ok[inv]
            cell[i[hit]] = new[inv[hit]]; todo[i[hit]] = False; nxt += int(ok.sum()); size //= 2
            if not todo.any(): break
        T = np.stack([np.bincount(cell, p, nxt) for p in P])
        w = (P/P.sum(1)[:, None]).sum(0) + 1e-12; W = np.bincount(cell, w, nxt)    # average position over the years
        x = np.bincount(cell, w*C, nxt)/W; yy = np.bincount(cell, w*R, nxt)/W
        X, Y = ref.transform*(x+.5, yy+.5); lon, lat = transform(ref.crs, 'EPSG:4326', X, Y)
        xy = np.round(np.stack([lon, lat], 1)*1e5).astype(int)
        write(s, xy, {y: whole(T[j], total) for j, (y, total) in enumerate(years_of(s))})

def outlying(s, ab):
    rows = list(DBF(cache/f'stf1a0{ab}.dbf', encoding='latin1'))
    key = lambda r: (r['CNTY'], r['TRACTBNA'], r['BLCKGR'])
    hon = {key(r) for r in rows if r['SUMLEV'] == '091' and r['PLACEFP'] == '17000'} if s == '15' else set()
    bg = [r for r in rows if r['SUMLEV'] == '150' and r['POP100']]
    geo = {f['id']: f['geometry'] for f in json.loads((src/'counties.geojson').read_text())['features'] if f['id'][:2] == s}
    from shapely.geometry import Point, shape
    shp = {f: shape(g) for f, g in geo.items() if f in H['c']}
    xy = np.array([[round(int(r['INTPTLNG'])/10), round(int(r['INTPTLAT'])/10)] for r in bg])
    pt = [Point(a/1e5, b/1e5) for a, b in xy]
    home = np.array([min(shp, key=lambda f: shp[f].distance(p)) for p in pt])   # today's borough or county
    pop = np.array([r['POP100'] for r in bg], float); city = np.array([key(r) in hon for r in bg])
    assert set(home) == {f for f in H['c'] if f[:2] == s}, set(shp)-set(home)
    pops = {}
    for y, total in years_of(s):
        v = np.zeros(len(bg))
        for f in shp:
            m = home == f; n = count(f, y)
            if f == '15003':
                a, b = m & city, m & ~city
                v[a] = pop[a]/pop[a].sum()*HONOLULU[y]; v[b] = pop[b]/pop[b].sum()*(n-HONOLULU[y])
            else: v[m] = pop[m]/pop[m].sum()*n
        pops[y] = whole(v, total)
    if s == '15': print('Honolulu 1990', pop[city].sum(), '(census 365,272)')
    write(s, xy, pops)

outlying('02', 'ak'); outlying('15', 'hi'); (out/'11.json').write_text('{"xy":[],"y":{}}'); lower48()
