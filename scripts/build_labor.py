"""More of the Labor tab, one file per metro area: labor/<metro index>.json.
Usage: python -I build_labor.py <pl folder> <acs folder> <LODES folder> <older LODES folder> <rush cache folder> history.json <dots folder> <areas folder> employers.json <out folder> [metro index ...]
(all 100 by default; <out>/all.json, the all-metro figures, is written only then)
- <pl folder>: what build_dots.py read (<st>2020.pl.zip and cb_2020_us_bg_500k.zip), so block groups come out in the dots files' order.
- Working from home ("wfh"): American Community Survey 2020-2024 5-year, table B08301 (means of transportation to work), by block
  group: worked from home (E021) out of all workers 16 and older (E001), in tenths of a percent, in the dots files' block-group order.
- Getting to work ("cf", "modeT"): the same table's car-free commuters (public transportation E010, bicycle E018, walked E019)
  out of those who don't work from home (E001 - E021), in tenths of a percent, by block group; and the metro's totals for
  drove alone (E003), carpooled (E004), transit, bicycle, walked, other means (taxi E016, motorcycle E017, other E020) and home.
- Jobs near downtown ("dt"): downtown is the block group with the most jobs within 2 km of it in the newest year (the densest
  cluster of jobs, so not an airport or a plant out of town), named for the nearest area; for every year
  of workplace files, the share of the metro's primary jobs in block groups whose centroid is within 5 and 10 km of it
  (head-office blocks left out, as there).
- Areas: the neighborhoods of areas/<metro>.json where the metro has them, and otherwise the dots files' largest places; each block
  group belongs to the nearest one.
- Day and night ("ar") and where people work ("fl"): the block-group home-to-work counts of primary jobs that build_rushhour.py
  cached (<rush cache folder>/<st>.npz, LODES 8, 2024; Michigan 2021; head-office jobs placed at home), summed to areas.
  For each area: workers living there and jobs there, and the areas its residents work in (top 6, rest summed).
- Industry over time ("tr"): LODES 8 workplace area characteristics, primary jobs (JT01), every other year from 2002 and the
  newest year, summed over the metro's counties by 2-digit NAICS sector. A year is left out when any of the metro's states has
  no file for it, or when its files cover less than 60% of the newest year's jobs (Massachusetts before 2011, for one).
- Pay ("pay"): the same files' three monthly earnings bands (CE01 $1,250 or less, CE02 $1,251-3,333, CE03 over $3,333), newest year.
"""
import csv, io, json, math, os, re, struct, sys, zipfile
import numpy as np, pandas as pd

PL, ACSD, LO, LOH, CACHE, HIST, DOTS, AREAS, EMPF, OUT = sys.argv[1:11]; ONLY = {int(a) for a in sys.argv[11:]}
EMP = json.load(open(EMPF, encoding='utf8'))
H = json.load(open(HIST, encoding='utf8'))
CTY = {c: i for i, m in enumerate(H['metros']) for c in m['c']}
ABBR = {'01': 'al', '04': 'az', '05': 'ar', '06': 'ca', '08': 'co', '09': 'ct', '10': 'de', '11': 'dc', '12': 'fl', '13': 'ga', '15': 'hi', '16': 'id',
        '17': 'il', '18': 'in', '19': 'ia', '20': 'ks', '21': 'ky', '22': 'la', '24': 'md', '25': 'ma', '26': 'mi', '27': 'mn', '28': 'ms',
        '29': 'mo', '31': 'ne', '32': 'nv', '33': 'nh', '34': 'nj', '35': 'nm', '36': 'ny', '37': 'nc', '39': 'oh', '40': 'ok', '41': 'or',
        '42': 'pa', '44': 'ri', '45': 'sc', '47': 'tn', '48': 'tx', '49': 'ut', '51': 'va', '53': 'wa', '54': 'wv', '55': 'wi'}
CNS = [f'CNS{i:02d}' for i in range(1, 21)]

# ---- the dots files' block groups (as in build_dotcats.py)
BG = {}
for s in sorted({c[:2] for c in CTY}):
    z = zipfile.ZipFile(os.path.join(PL, f'{ABBR[s]}2020.pl.zip')); want = {}
    for l in io.TextIOWrapper(z.open(f'{ABBR[s]}geo2020.pl'), encoding='latin1'):
        f = l.rstrip('\r\n').split('|')
        if f[4] == '00' and f[2] == '150' and f[9][:5] in CTY: want[f[7]] = f[9]
    for l in io.TextIOWrapper(z.open(f'{ABBR[s]}000012020.pl'), encoding='latin1'):
        f = l.rstrip('\r\n').split('|')
        if f[4] in want:
            p = [int(x) for x in f[76:87]]; BG[want[f[4]]] = [p[4], p[5], p[1], p[7] + p[8], p[6], p[9] + p[10]]

# ---- every block group's centroid, as build_rushhour.py computes them (its cache indexes this sorted list)
def centroids():
    z = zipfile.ZipFile(os.path.join(PL, 'cb_2020_us_bg_500k.zip')); nm = lambda e: next(n for n in z.namelist() if n.endswith(e))
    dbf = z.read(nm('.dbf')); n, hl, rl = struct.unpack('<IHH', dbf[4:12]); flds = []
    for o in range(32, hl - 1, 32): flds.append((dbf[o:o + 11].split(b'\x00')[0].decode(), dbf[o + 16]))
    gi = [f[0] for f in flds].index('GEOID'); go = 1 + sum(f[1] for f in flds[:gi])
    shx, shp, out, shapes = z.read(nm('.shx')), z.read(nm('.shp')), {}, set()
    for i in range(n):
        g = dbf[hl + i * rl + go: hl + i * rl + go + 12].decode(); shapes.add(g)
        off = struct.unpack('>I', shx[100 + 8 * i:104 + 8 * i])[0] * 2; ln = struct.unpack('>I', shp[off + 4:off + 8])[0] * 2
        b = shp[off + 8:off + 8 + ln]
        if struct.unpack('<i', b[:4])[0] != 5: continue
        np_, npt = struct.unpack('<ii', b[36:44]); parts = list(struct.unpack(f'<{np_}i', b[44:44 + 4 * np_])) + [npt]
        pts = np.frombuffer(b[44 + 4 * np_:44 + 4 * np_ + 16 * npt], dtype='<f8').reshape(-1, 2)
        A = cx = cy = 0
        for k in range(np_):
            p = pts[parts[k]:parts[k + 1]]; x, y = p[:, 0], p[:, 1]; cr = x[:-1] * y[1:] - x[1:] * y[:-1]
            A += cr.sum() / 2; cx += ((x[:-1] + x[1:]) * cr).sum() / 6; cy += ((y[:-1] + y[1:]) * cr).sum() / 6
        out[g] = (cx / A, cy / A) if A else tuple(pts.mean(0))
    return out, shapes
C, SHP = centroids()
BGL = sorted(C); BGI = {g: i for i, g in enumerate(BGL)}; LONA = np.array([C[g][0] for g in BGL]); LATA = np.array([C[g][1] for g in BGL]); CTYA = np.array([int(g[:5]) for g in BGL])

# ---- working from home, by block group
rd = csv.reader(open(os.path.join(ACSD, 'acsdt5y2024-b08301.dat'), encoding='latin1'), delimiter='|'); hd = next(rd)
COLS = [hd.index(f'B08301_E{k:03d}') for k in (1, 3, 4, 10, 18, 19, 16, 17, 20, 21)]
num = lambda v: float(v) if re.fullmatch(r'-?\d+(\.\d+)?', v or '') and float(v) >= 0 else 0
MODE = {r[0][9:]: [num(r[c]) for c in COLS] for r in rd if r[0].startswith('1500000US')}   # all, alone, carpool, transit, bike, walk, taxi, motorcycle, other, home
WFH = {g: (v[0], v[9]) for g, v in MODE.items()}
CTN = {}
for g in WFH:
    if g[:2] == '09': CTN.setdefault(g[5:], []).append(g)
def wfh(g):
    if g[:2] == '09':
        c = CTN.get(g[5:]); g = c[0] if c and len(c) == 1 else None
    return MODE.get(g) if g else None

# ---- workplace files by county and year
def wacf(s, y, folder): return os.path.join(folder, f'{ABBR[s]}_wac_S000_JT01_{y}.csv.gz')
NEW = {}
for s in sorted({c[:2] for c in CTY}):
    for y in (2024, 2023, 2022, 2021):
        if os.path.exists(wacf(s, y, LO)): NEW[s] = y; break
YEARS = list(range(2002, 2023, 2))
WC, WB = {}, {}
def wac_cty(s, y):
    """County sums of jobs, sectors and pay bands for state s in year y (None when there is no file)."""
    k = (s, y)
    if k not in WC:
        f = wacf(s, y, LO) if y == NEW[s] else wacf(s, y, LOH)
        if not os.path.exists(f): WC[k] = None
        else:
            d = pd.read_csv(f, usecols=['w_geocode', 'C000', 'CE01', 'CE02', 'CE03', *CNS], dtype={'w_geocode': str})
            c = d.groupby(d.w_geocode.str[:5])[['C000', 'CE01', 'CE02', 'CE03', *CNS]].sum()
            ok = ~((d.C000 >= 10000) & ((d.CNS15 + d.CNS20) >= .9 * d.C000))
            WB[k] = d[ok].groupby(d.w_geocode[ok].str[:12]).C000.sum()
            WC[k] = c
    return WC[k]

os.makedirs(OUT, exist_ok=True); ALLW = [0, 0]; ALLP = np.zeros(3)
for mi, m in enumerate(H['metros']):
    if ONLY and mi not in ONLY: continue
    cs = set(m['c']); sts = sorted({c[:2] for c in cs})
    dz = json.load(open(os.path.join(DOTS, f'{mi}.json'), encoding='utf8'))
    ids = sorted(g for g in BG if g[:5] in cs and g in SHP and BG[g] and sum(BG[g]))
    assert dz['b'] == [BG[g] for g in ids], f'block groups differ from dots/{mi}.json'
    lon0, lat0 = dz['o']; U = dz['u']; kx, ky = math.cos(math.radians(lat0)) * 111320 / U, 110574 / U
    proj = lambda lon, lat: ((np.asarray(lon) - lon0) * kx - dz['x0'], (lat0 - np.asarray(lat)) * ky - dz['y0'])
    rec = {}
    # working from home
    w, cf, tw, mt = [], [], [0, 0], np.zeros(10)
    for g in ids:
        v = wfh(g)
        if not v or v[0] <= 0: w.append(-1); cf.append(-1); continue
        mt += v; w.append(round(1000 * v[9] / v[0])); tw[0] += v[0]; tw[1] += v[9]
        go = v[0] - v[9]; cf.append(round(1000 * (v[3] + v[4] + v[5]) / go) if go > 0 else -1)
    rec['cf'] = cf; rec['modeT'] = [round(x) for x in (mt[1], mt[2], mt[3], mt[4], mt[5], mt[6] + mt[7] + mt[8], mt[9])]
    rec['wfh'] = w; rec['wfhT'] = [round(tw[0]), round(tw[1])]; ALLW[0] += tw[0]; ALLW[1] += tw[1]
    # areas
    ap = os.path.join(AREAS, f'{mi}.json')
    nb = [(a[0], a[5], a[6]) for a in json.load(open(ap, encoding='utf8'))['a']] if os.path.exists(ap) else []
    pl = [(p[0], p[2], p[3]) for p in dz['pl']]
    if nb: pl = [p for p in pl if min((p[1] - x) ** 2 + (p[2] - y) ** 2 for _, x, y in nb) > (4000 / U) ** 2]   # the city itself is split into its neighborhoods
    labels = nb + pl; LX = np.array([l[1] for l in labels], float); LY = np.array([l[2] for l in labels], float)
    inm = np.isin(CTYA, [int(c) for c in cs]); idx = np.nonzero(inm)[0]
    X, Y = proj(LONA[idx], LATA[idx]); lab = np.full(len(BGL), -1)
    for a in range(0, len(idx), 4000):
        d2 = (X[a:a + 4000, None] - LX[None]) ** 2 + (Y[a:a + 4000, None] - LY[None]) ** 2; lab[idx[a:a + 4000]] = d2.argmin(1)
    # flows between areas (primary jobs held in the metro's states; home and work both in the metro)
    NA = len(labels); M = np.zeros((NA, NA))
    for s in sts:
        z = np.load(os.path.join(CACHE, f'{ABBR[s]}.npz'), allow_pickle=False); h, wk, n = z['h'], z['w'], z['n']
        ok = (lab[h] >= 0) & (lab[wk] >= 0); np.add.at(M, (lab[h[ok]], lab[wk[ok]]), n[ok])
    res, job = M.sum(1), M.sum(0)
    keep = [i for i in range(NA) if res[i] >= 500 or job[i] >= 2000]; ki = {a: j for j, a in enumerate(keep)}
    ar, fl = [], []
    for a in keep:
        ar.append([labels[a][0], round(labels[a][1]), round(labels[a][2]), int(res[a]), int(job[a])])
        row = M[a]; top = [b for b in np.argsort(-row)[:7] if row[b] > 0 and b in ki][:6]
        fl.append([[ki[b], int(row[b])] for b in top] + [[-1, int(res[a] - sum(row[b] for b in top))]])
    rec['ar'] = ar; rec['fl'] = fl
    # industry over time, and pay
    tr, dt = [], []
    b = pd.concat([WB[(s, NEW[s])] for s in sts if wac_cty(s, NEW[s]) is not None]); b = b[b.index.str[:5].isin(cs) & b.index.isin(C)]
    bx, by = proj(LONA[[BGI[g] for g in b.index]], LATA[[BGI[g] for g in b.index]]); jv = b.values.astype(float); big = np.nonzero(jv >= 500)[0]
    dens = [jv[((bx - bx[i]) ** 2 + (by - by[i]) ** 2) <= (2000 / U) ** 2].sum() for i in big]; c0 = big[int(np.argmax(dens))]
    cx, cy = float(bx[c0]), float(by[c0]); site = [labels[int(np.argmin((LX - cx) ** 2 + (LY - cy) ** 2))][0], round(cx), round(cy)]
    for y in YEARS + ['new']:
        y0 = y; parts = [wac_cty(s, NEW[s] if y == 'new' else y) for s in sts]
        if any(p is None for p in parts): continue
        d = pd.concat(parts); d = d[d.index.isin(cs)]
        if y == 'new': rec['pay'] = [int(d[c].sum()) for c in ('CE01', 'CE02', 'CE03')]; ALLP += rec['pay']; y = max(NEW[s] for s in sts)
        if tr and tr[-1][0] == y: continue
        tr.append([y, *[int(d[c].sum()) for c in CNS]])
        b = pd.concat([WB[(s, NEW[s] if y0 == 'new' else y0)] for s in sts]); b = b[b.index.str[:5].isin(cs) & b.index.isin(C)]
        bx, by = proj(LONA[[BGI[g] for g in b.index]], LATA[[BGI[g] for g in b.index]]); r2 = (bx - cx) ** 2 + (by - cy) ** 2; t = b.values.sum()
        dt.append([y, round(float(b.values[r2 <= (5000 / U) ** 2].sum() / t), 4), round(float(b.values[r2 <= (10000 / U) ** 2].sum() / t), 4)])
    ok = {t[0] for t in tr if sum(t[1:]) >= .6 * sum(tr[-1][1:])} if tr else set()
    tr = [t for t in tr if t[0] in ok]; dt = [t for t in dt if t[0] in ok]
    rec['tr'] = tr; rec['dt'] = dt; rec['dtc'] = site
    json.dump(rec, open(os.path.join(OUT, f'{mi}.json'), 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
    print(mi, m['n'], len(ar), 'areas', [t[0] for t in tr][0], f'{100 * tw[1] / max(1, tw[0]):.1f}% from home', file=sys.stderr)
if not ONLY: json.dump({'wfh': round(1000 * ALLW[1] / ALLW[0]), 'pay': [round(float(v / ALLP.sum()), 4) for v in ALLP]}, open(os.path.join(OUT, 'all.json'), 'w'))
