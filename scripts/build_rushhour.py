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

LO, ACSD, BGZ, HIST, DOTS, AREAS, OUT = sys.argv[1:8]; METROS = [int(x) for x in sys.argv[8:]]
H = json.load(open(HIST, encoding='utf8'))
ST = {'17': 'il', '18': 'in', '55': 'wi'}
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

for mi in METROS:
    m = H['metros'][mi]; cs = set(m['c']); dz = json.load(open(os.path.join(DOTS, f'{mi}.json'), encoding='utf8'))
    lon0, lat0 = dz['o']; U = dz['u']; kx, ky = math.cos(math.radians(lat0)) * 111320 / U, 110574 / U
    proj = lambda p: ((p[0] - lon0) * kx - dz['x0'], (lat0 - p[1]) * ky - dz['y0'])
    sts = sorted({c[:2] for c in cs}); files = [os.path.join(LO, f'{ST[s]}_od_{t}_JT01_2024.csv.gz') for s in sts for t in ('main', 'aux')]
    ADMIN = set()
    for s in sts:
        with gzip.open(os.path.join(LO, f'{ST[s]}_wac_S000_JT01_2024.csv.gz'), 'rt') as f:
            for r in csv.DictReader(f):
                c = int(r['C000'])
                if c >= 10000 and (int(r['CNS15']) + int(r['CNS20'])) / c >= .9: ADMIN.add(r['w_geocode'])
    print('head-office blocks:', sorted(ADMIN), file=sys.stderr)
    F = {}; moved = 0
    for fn in files:
        with gzip.open(fn, 'rt') as f:
            rd = csv.reader(f); next(rd)
            for w, h, n, *_ in rd:
                if w[:5] in cs or h[:5] in cs:
                    if w in ADMIN: moved += int(n); w = h
                    k = (h[:12], w[:12]); F[k] = F.get(k, 0) + int(n)
        print(fn, len(F), file=sys.stderr)
    C = centroids({k[0][:2] for k in F} | {k[1][:2] for k in F})
    print('centroids', len(C), file=sys.stderr)
    P = {g: proj(c) for g, c in C.items()}
    km = lambda a, b: math.hypot(P[a][0] - P[b][0], P[a][1] - P[b][1]) * U / 1000
    F = {k: n for k, n in F.items() if k[0] in P and k[1] in P and km(*k) <= MAXKM}
    # model per home tract
    fb_d = sum((A2.get(c, 0) for c in cs)); fb_t = sum((A3.get(c, 0) for c in cs)); fb_w = sum((A1.get(c, 0) for c in cs))
    FB = (spread(fb_d[1:], DEP_BINS, N), spread(fb_t[1:], TT_BINS, 24), fb_w[20] / fb_w[0])
    tracts = sorted({h[:11] for h, w in F}); TI = {t: i for i, t in enumerate(tracts)}
    TD = [dist(t, t[:5], FB) for t in tracts]
    CV = np.array([np.stack(curves(d, t)) for d, t, _ in TD])            # tracts x 3 x N
    wfh = np.array([x[2] for x in TD])
    # points: every block group that is a home or a workplace
    G = sorted({h for h, w in F} | {w for h, w in F}); GI = {g: i for i, g in enumerate(G)}
    hp = np.array([GI[h] for h, w in F]); wp = np.array([GI[w] for h, w in F]); tp = np.array([TI[h[:11]] for h, w in F])
    val = np.array(list(F.values()), float) * (1 - wfh[tp])                 # jobs held by people who travel to them
    inm = np.array([h[:5] in cs for h, w in F])
    homeW = np.bincount(hp, val, len(G))                                    # commuters living in each block group
    jobs = np.bincount(wp, val, len(G))
    S = OUTSTEP; away = CV.sum(1)[:, ::S]; work = CV[:, 1, ::S]; NT = away.shape[1]
    # at home in block group i: homeW[i] * (1 - away share of its tract)
    gt = np.full(len(G), -1)
    for g, i in GI.items():
        if g[:11] in TI: gt[i] = TI[g[:11]]
    homeC = np.zeros((len(G), NT)); ok = gt >= 0; homeC[ok] = homeW[ok, None] * (1 - away[gt[ok]])
    # at work in block group i: sum over the people working there of the at-work share of their home tract
    workC = np.zeros((len(G), NT))
    for a in range(0, len(val), 200000):
        np.add.at(workC, wp[a:a + 200000], val[a:a + 200000, None] * work[tp[a:a + 200000]])
    def lowrank(X):
        u, s, vt = np.linalg.svd(X, full_matrices=False); B = vt[:K]; c = X @ B.T
        err = np.abs(c @ B - X).sum() / max(np.abs(X).sum(), 1)
        return c, B, err
    hc, hB, he = lowrank(homeC); wc, wB, we = lowrank(workC)
    print(f'low-rank error: home {he:.4f}, work {we:.4f}', file=sys.stderr)
    # metro totals, people living in the metro
    v = val[inm]; tv = tp[inm]; tot = np.zeros((3, N))
    np.add.at(tot.T, slice(None), 0)
    for j in range(3): tot[j] = (np.bincount(tv, v, len(tracts))[:, None] * CV[:, j]).sum(0)
    allc = v.sum()
    # sample trips for the lights
    rng = np.random.default_rng(7); pick = rng.choice(len(val), NTRIPS, p=val / val.sum()); trips = []
    for k in pick:
        d, t, _ = TD[tp[k]]; dep = (rng.choice(N, p=d) + rng.random()) * STEP; tt = (rng.choice(24, p=t) + rng.random()) * STEP
        wd = rng.choice(len(WD), p=WD) * STEP
        (hx, hy), (wx, wy) = P[G[hp[k]]], P[G[wp[k]]]
        trips += [round(hx), round(hy), round(wx), round(wy), round(dep), round(tt), round(wd)]
    flagged = sorted(((jobs[i], G[i]) for i in range(len(G))), reverse=True)[:8]
    xy = [[round(P[g][0]), round(P[g][1])] for g in G]
    sc = lambda c: [[round(x, 1) for x in r] for r in c]
    ap = os.path.join(AREAS, f'{mi}.json')   # neighborhood and city names, with label points on the same grid
    nb = [[a[0], a[5], a[6]] for a in json.load(open(ap, encoding='utf8'))['a']] if os.path.exists(ap) else []
    rec = {'n': m['n'], 'nb': nb, 'step': STEP * S, 'commuters': round(allc), 'jobs_total': round(val.sum()),
           'tot': [[round(x) for x in tot[j, ::S]] for j in range(3)],
           'xy': xy, 'hB': [[round(x, 5) for x in r] for r in hB], 'wB': [[round(x, 5) for x in r] for r in wB],
           'hc': sc(hc), 'wc': sc(wc), 'trips': trips, 'per_trip': round(val.sum() / NTRIPS),
           'admin': [sorted(ADMIN), moved], 'top': [[g, round(j)] for j, g in flagged]}
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, f'{mi}.json')
    json.dump(rec, open(p, 'w'), separators=(',', ':'))
    print(mi, m['n'], len(G), 'block groups', round(allc), 'commuters', f'{os.path.getsize(p):,} bytes', file=sys.stderr)
