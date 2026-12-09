"""A modelled workday of a metro area's commuters: who is at home, on the way, and at work, every 10 minutes.
Usage: python -I build_rushhour.py <lodes folder> <acs folder> <cb_2020_us_bg_500k.zip> history.json <dots folder> <areas folder> <out folder> <metro index> ...
<lodes folder>: LEHD Origin-Destination Employment Statistics (LODES 8), primary jobs (JT01), 2024, <st>_od_main_JT01_2024.csv.gz and
    <st>_od_aux_JT01_2024.csv.gz for every state the metro's counties are in (and its neighbors, for people living there),
    from https://lehd.ces.census.gov/data/lodes/LODES8/. Each job links the census block of the home to that of the workplace.
<acs folder>: American Community Survey 2020-2024 5-year table-based summary files acsdt5y2024-b08301.dat (means of
    transportation; used to leave out people working from home), b08302 (time leaving home to go to work) and b08303 (travel
    time to work), from https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/.
The model, per home census tract: leaving time and travel time are drawn from that tract's ACS distributions (independently;
the ACS publishes them separately), time at the workplace from a fixed spread of shift lengths (TIME_AT_WORK, an assumption),
and the way home takes as long as the way there. Jobs are placed at their LODES workplace block group. Trips over 100 km are
left out. Workplace blocks reporting 10,000 or more jobs, at least 90% of them in schools (NAICS 61) or public administration
(NAICS 92), are taken to be head offices reporting for staff who work all over (a school district, a city): those workers are
placed in their own home block group instead (<st>_wac_S000_JT01_2024.csv.gz, the LODES workplace file, gives the industries).
Writes <out>/<metro index>.json with block-group points on the dot map's grid (dots/<metro index>.json), low-rank curves for
people at home and at work in each, metro totals every 10 minutes, and a sample of trips for the moving lights.
"""
import csv, gzip, json, math, os, struct, sys, zipfile
import numpy as np
import pandas as pd

LO, ACSD, BGZ, HIST, DOTS, AREAS, OUT = sys.argv[1:8]; METROS = [int(x) for x in sys.argv[8:]] or list(range(100))
CACHE = os.path.join(OUT, '_cache')   # per-state block-group flows, so each state's files are read once
H = json.load(open(HIST, encoding='utf8'))
ST = {'01': 'al', '04': 'az', '05': 'ar', '06': 'ca', '08': 'co', '09': 'ct', '10': 'de', '11': 'dc', '12': 'fl', '13': 'ga', '15': 'hi', '16': 'id',
      '17': 'il', '18': 'in', '19': 'ia', '20': 'ks', '21': 'ky', '22': 'la', '24': 'md', '25': 'ma', '26': 'mi', '27': 'mn', '28': 'ms',
      '29': 'mo', '31': 'ne', '32': 'nv', '33': 'nh', '34': 'nj', '35': 'nm', '36': 'ny', '37': 'nc', '39': 'oh', '40': 'ok', '41': 'or',
      '42': 'pa', '44': 'ri', '45': 'sc', '47': 'tn', '48': 'tx', '49': 'ut', '51': 'va', '53': 'wa', '54': 'wv', '55': 'wi'}
STEP = 5; N = 24 * 60 // STEP          # 5-minute model grid
OUTSTEP = 2                            # written every 10 minutes
# time at the workplace, hours -> share (an assumption: about 8 hours on average, mostly full-time shifts with a meal break)
TIME_AT_WORK = {4: .05, 5: .05, 6: .07, 7: .08, 8: .20, 8.5: .20, 9: .17, 10: .10, 11: .05, 12: .03}
MAXKM = 100; NTRIPS = 6000; K = 6

def read_acs(t):
    f = open(os.path.join(ACSD, f'acsdt5y2024-{t}.dat'), encoding='latin1'); hd = f.readline().rstrip('\r\n').split('|')
    cols = [i for i, h in enumerate(hd) if h.startswith(t.upper() + '_E')]; out = {}
    for l in f:
        if l.startswith('1400000US') or l.startswith('0500000US'):
            r = l.rstrip('\r\n').split('|'); out[r[0][9:]] = np.array([max(float(r[c] or 0), 0) if r[c] not in ('', 'null') else 0 for c in cols])
    return out
print('reading ACS', file=sys.stderr)
A1, A2, A3 = read_acs('b08301'), read_acs('b08302'), read_acs('b08303')

# distributions on the 5-minute grid
DEP_BINS = [(0, 300), (300, 330), (330, 360), (360, 390), (390, 420), (420, 450), (450, 480), (480, 510), (510, 540), (540, 600), (600, 660), (660, 720), (720, 960), (960, 1440)]
TT_BINS = [(1, 5), (5, 10), (10, 15), (15, 20), (20, 25), (25, 30), (30, 35), (35, 40), (40, 45), (45, 60), (60, 90), (90, 120)]
def spread(counts, bins, n):
    v = np.zeros(n)
    for c, (a, b) in zip(counts, bins):
        lo, hi = a / STEP, b / STEP; k = np.arange(int(lo), int(math.ceil(hi)))
        w = np.minimum(k + 1, hi) - np.maximum(k, lo); v[k] += c * w / w.sum()
    return v / v.sum() if v.sum() else v
WD = np.zeros(13 * 60 // STEP)
for h, s in TIME_AT_WORK.items(): WD[int(h * 60 / STEP)] += s
WD /= WD.sum()

def dist(tract, county, metro_fb):
    for g in (tract, county):
        d, t, w = A2.get(g), A3.get(g), A1.get(g)
        if d is not None and t is not None and d[1:].sum() >= 30 and t[1:].sum() >= 30:
            wfh = w[20] / w[0] if w is not None and w[0] else metro_fb[2]
            return spread(d[1:], DEP_BINS, N), spread(t[1:], TT_BINS, 24), wfh
    return metro_fb


def curves(D, T):
    """Share of a tract's commuters on the way there, at work, and on the way back at each 5-minute step of a typical day."""
    L3 = 3 * N; d = np.zeros(L3); d[:N] = D
    a = np.convolve(d, T)[:L3]; l = np.convolve(a, WD)[:L3]; r = np.convolve(l, T)[:L3]
    cd, ca, cl, cr = (np.cumsum(x) for x in (d, a, l, r))
    fold = lambda x: x.reshape(3, N).sum(0)
    return fold(cd - ca), fold(ca - cl), fold(cl - cr)

# block-group centroids, from the cartographic boundary file
def centroids(want_states):
    z = zipfile.ZipFile(BGZ); nm = lambda e: next(n for n in z.namelist() if n.endswith(e))
    dbf = z.read(nm('.dbf')); n, hl, rl = struct.unpack('<IHH', dbf[4:12]); flds = []
    for o in range(32, hl - 1, 32): flds.append((dbf[o:o + 11].split(b'\x00')[0].decode(), dbf[o + 16]))
    gi = [f[0] for f in flds].index('GEOID'); go = 1 + sum(f[1] for f in flds[:gi])
    shx, shp, out = z.read(nm('.shx')), z.read(nm('.shp')), {}
    for i in range(n):
        g = dbf[hl + i * rl + go: hl + i * rl + go + 12].decode()
        if g[:2] not in want_states: continue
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
    return out

# every block group in the country, its centroid, county and tract
C = centroids(set(ST) | {f'{i:02d}' for i in range(1, 57)})
BGL = sorted(C); BGI = {g: i for i, g in enumerate(BGL)}; NB = len(BGL)
LON = np.array([C[g][0] for g in BGL]); LAT = np.array([C[g][1] for g in BGL]); CTY = np.array([int(g[:5]) for g in BGL])
TRL = sorted({g[:11] for g in BGL}); TRI = {t: i for i, t in enumerate(TRL)}; BGT = np.array([TRI[g[:11]] for g in BGL])
_ct = {}   # Connecticut: LODES 2024 and the ACS use its planning regions, the 2020 outlines its old counties; matched by tract + block group
for g in BGL:
    if g[:2] == '09': _ct.setdefault(g[5:], []).append(g)
CTNEW = {}   # 2020 Connecticut tract -> ACS 2024 tract
for g in list(A2):
    if g[:2] == '09' and len(g) == 11: CTNEW.setdefault(g[5:], []).append(g)
print('block groups', NB, file=sys.stderr)
NAT = (spread(sum(v for g, v in A2.items() if len(g) == 5)[1:], DEP_BINS, N), spread(sum(v for g, v in A3.items() if len(g) == 5)[1:], TT_BINS, 24),
       (lambda w: w[20] / w[0])(sum(v for g, v in A1.items() if len(g) == 5)))

def lodes(s, kind):
    """Newest LODES year on hand for the state (Michigan stops at 2021)."""
    for y in (2024, 2023, 2022, 2021):
        f = os.path.join(LO, f'{ST[s]}_{kind}_{y}.csv.gz')
        if os.path.exists(f): YEAR[s] = y; return f
    raise FileNotFoundError(f'{ST[s]} {kind}')
YEAR = {}

def state_flows(s):
    """Primary jobs held in state s (its main and aux files), summed to (home block group, work block group); head offices moved home."""
    os.makedirs(CACHE, exist_ok=True); cp = os.path.join(CACHE, f'{ST[s]}.npz')
    if os.path.exists(cp): z = np.load(cp, allow_pickle=False); return z['h'], z['w'], z['n'], dict(zip(z['mc'].tolist(), z['mv'].tolist()))
    wac = pd.read_csv(lodes(s, 'wac_S000_JT01'), usecols=['w_geocode', 'C000', 'CNS15', 'CNS20'], dtype={'w_geocode': str})
    admin = set(wac.loc[(wac.C000 >= 10000) & ((wac.CNS15 + wac.CNS20) >= .9 * wac.C000), 'w_geocode'])
    hs, ws, ns, moved = [], [], [], {}
    for t in ('main', 'aux'):
        d = pd.read_csv(lodes(s, f'od_{t}_JT01'), usecols=['w_geocode', 'h_geocode', 'S000'], dtype={'w_geocode': str, 'h_geocode': str})
        ad = d.w_geocode.isin(admin)
        for c, v in d.S000[ad].groupby(d.w_geocode[ad].str[:5]).sum().items(): moved[c] = moved.get(c, 0) + int(v)
        h12 = d.h_geocode.str[:12]; w12 = d.w_geocode.str[:12].where(~ad, h12)
        fix = lambda x: x.where(x.str[:2] != '09', x.map(lambda g: (lambda c: c[0] if c and len(c) == 1 else g)(_ct.get(g[5:]))))
        h12, w12 = fix(h12), fix(w12)
        hi = h12.map(BGI); wi = w12.map(BGI); ok = hi.notna() & wi.notna()
        hs.append(hi[ok].astype(np.int64).values); ws.append(wi[ok].astype(np.int64).values); ns.append(d.S000[ok].values.astype(np.int32))
        print(f'  {ST[s]} {t}: {len(d):,} rows, {int((~ok).sum()):,} without an outline', file=sys.stderr)
    h, w, n = np.concatenate(hs), np.concatenate(ws), np.concatenate(ns)
    key = h * NB + w; u, inv = np.unique(key, return_inverse=True); n = np.bincount(inv, n).astype(np.int32); h, w = u // NB, u % NB
    np.savez(cp, h=h, w=w, n=n, mc=np.array(list(moved) or ['00000']), mv=np.array(list(moved.values()) or [0]))
    return h, w, n, moved

def tract_dist(t):
    g = t
    if t[:2] == '09':
        c = CTNEW.get(t[5:]); g = c[0] if c and len(c) == 1 else t
    return dist(g, g[:5], NAT)
TD_CACHE = {}

index = []
for mi in METROS:
    m = H['metros'][mi]; cs = set(m['c']); dz = json.load(open(os.path.join(DOTS, f'{mi}.json'), encoding='utf8'))
    lon0, lat0 = dz['o']; U = dz['u']; kx, ky = math.cos(math.radians(lat0)) * 111320 / U, 110574 / U
    X = (LON - lon0) * kx - dz['x0']; Y = (lat0 - LAT) * ky - dz['y0']
    sts = sorted({c[:2] for c in cs}); parts = [state_flows(s) for s in sts]
    h = np.concatenate([p[0] for p in parts]); w = np.concatenate([p[1] for p in parts]); n = np.concatenate([p[2] for p in parts]).astype(float)
    moved_all = sum(v for p in parts for c, v in p[3].items() if c in cs)
    csi = np.array(sorted(int(c) for c in cs)); inh = np.isin(CTY[h], csi); inw = np.isin(CTY[w], csi)
    km = np.hypot(X[h] - X[w], Y[h] - Y[w]) * U / 1000
    keep = (inh | inw) & (km <= MAXKM); h, w, n, inh = h[keep], w[keep], n[keep], inh[keep]
    # model per home tract
    tr_u, tp = np.unique(BGT[h], return_inverse=True); tracts = [TRL[t] for t in tr_u]
    TD = [TD_CACHE.setdefault(t, tract_dist(t)) for t in tracts]
    CV = np.array([np.stack(curves(d, t)) for d, t, _ in TD])            # tracts x 3 x N
    wfh = np.array([x[2] for x in TD])
    # points: every block group that is a home or a workplace
    G, inv = np.unique(np.concatenate([h, w]), return_inverse=True); hp, wp = inv[:len(h)], inv[len(h):]
    val = n * (1 - wfh[tp])                                                 # jobs held by people who travel to them
    homeW = np.bincount(hp, val, len(G)); jobs = np.bincount(wp, val, len(G))
    S = OUTSTEP; away = CV.sum(1)[:, ::S]; work = CV[:, 1, ::S]; NT = away.shape[1]
    # at home in block group i: its commuters times (1 - away share of its tract); every home is in tracts, by construction
    tmap = dict(zip(tr_u.tolist(), range(len(tr_u)))); gt = np.array([tmap.get(BGT[g], -1) for g in G])
    homeC = np.zeros((len(G), NT)); ok = gt >= 0; homeC[ok] = homeW[ok, None] * (1 - away[gt[ok]])
    # at work in block group i: sum over the people working there of the at-work share of their home tract
    workC = np.zeros((len(G), NT))
    for a in range(0, len(val), 200000):
        np.add.at(workC, wp[a:a + 200000], val[a:a + 200000, None] * work[tp[a:a + 200000]])
    def lowrank(Xm):
        u, s_, vt = np.linalg.svd(Xm, full_matrices=False); B = vt[:K]; c = Xm @ B.T
        return c, B, np.abs(c @ B - Xm).sum() / max(np.abs(Xm).sum(), 1)
    hc, hB, he = lowrank(homeC); wc, wB, we = lowrank(workC)
    # metro totals, people living in the metro
    v = val[inh]; tv = tp[inh]; tot = np.zeros((3, N)); bt = np.bincount(tv, v, len(tracts))
    for j in range(3): tot[j] = (bt[:, None] * CV[:, j]).sum(0)
    allc = v.sum()
    # sample trips for the lights
    rng = np.random.default_rng(7); pick = rng.choice(len(val), NTRIPS, p=val / val.sum()); trips = []
    for k in pick:
        d, t, _ = TD[tp[k]]; dep = (rng.choice(N, p=d) + rng.random()) * STEP; tt = (rng.choice(24, p=t) + rng.random()) * STEP
        wd = rng.choice(len(WD), p=WD) * STEP; a, b = G[hp[k]], G[wp[k]]
        trips += [round(X[a]), round(Y[a]), round(X[b]), round(Y[b]), round(dep), round(tt), round(wd)]
    top = np.argsort(-jobs)[:8]
    sc = lambda c: [[round(x, 1) for x in r] for r in c]
    ap = os.path.join(AREAS, f'{mi}.json')   # neighborhood and city names, with label points on the same grid
    nb = [[a[0], a[5], a[6]] for a in json.load(open(ap, encoding='utf8'))['a']] if os.path.exists(ap) else []
    rec = {'n': m['n'], 'nb': nb, 'step': STEP * S, 'commuters': round(allc), 'jobs_total': round(val.sum()),
           'tot': [[round(x) for x in tot[j, ::S]] for j in range(3)],
           'xy': [[round(X[g]), round(Y[g])] for g in G], 'hB': [[round(x, 5) for x in r] for r in hB], 'wB': [[round(x, 5) for x in r] for r in wB],
           'hc': sc(hc), 'wc': sc(wc), 'trips': trips, 'per_trip': round(val.sum() / NTRIPS),
           'admin': [[], moved_all], 'years': sorted({YEAR.get(s, 2024) for s in sts}), 'top': [[BGL[G[i]], round(jobs[i])] for i in top]}
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, f'{mi}.json')
    json.dump(rec, open(p, 'w'), separators=(',', ':'))
    index.append([mi, m['n'], round(allc)])
    print(mi, m['n'], len(G), 'block groups', round(allc), 'commuters', f'low-rank error {he:.3f}/{we:.3f}', f'{os.path.getsize(p):,} bytes', file=sys.stderr)
if len(METROS) > 1: json.dump(index, open(os.path.join(OUT, 'index.json'), 'w'), separators=(',', ':'))
