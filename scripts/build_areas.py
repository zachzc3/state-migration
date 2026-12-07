"""Cities, towns and neighborhoods for the dot map's area layer, one file per metro area, on the same grid as dots/.
2020 Census counts (public domain), table P2: race and Hispanic origin, the same six groups as the dot map.
Usage: python -I build_areas.py <folder> history.json <dots folder> <out folder>
The folder holds:
  pl/<st>2020.pl.zip, pl/cb_2020_us_county_500k.zip   as for build_dots.py
  place/cb_2020_<SS>_place_500k.zip   Census 2020 cartographic boundaries for places (cities, towns and census-designated
      places), https://www2.census.gov/geo/tiger/GENZ2020/shp/
  nb/<city>.geojson       each city's own neighborhood map (see CITIES below for the source of each)
Cities and towns: every census place of 10,000 people or more whose center is in the metro, with its exact 2020 count.
Neighborhoods: the 2020 census blocks whose internal point falls inside each neighborhood are summed, so a neighborhood's
count is an estimate built from whole blocks (a block is usually a city block). A city with neighborhoods is not also
drawn as a city. <out>/<metro index>.json: {"src": [sources], "a": [[name, kind (0 city or town, 1 neighborhood), city,
[people in each group], [ring, ...], label x, label y, S, state FIPS, Fm, Hm]], "city": [[name, S, state FIPS, Fm, Hm]] for
each city split into neighborhoods}, where Fm and Hm are build_social.py's family and home-and-language vectors (their
tables are in the same folder),
rings delta-coded on the dots/<metro index>.json grid. S is build_social.py's vector of American Community Survey
2020-2024 estimates (the folder also holds its acsdt5y2024-<table>.dat files): a city's own, or for a neighborhood the
block groups' estimates weighted by the share of each block group's 2020 population living inside it (for tables
published only down to census tracts, the tracts' estimates weighted the same way).
"""
import csv, io, json, math, os, re, struct, sys, zipfile

D, HIST, DOTS, OUT = sys.argv[1:5]
H = json.load(open(HIST, encoding='utf8'))
CTY = {c: i for i, m in enumerate(H['metros']) for c in m['c']}
ABBR = {'01': 'al', '04': 'az', '05': 'ar', '06': 'ca', '08': 'co', '09': 'ct', '10': 'de', '11': 'dc', '12': 'fl', '13': 'ga', '15': 'hi', '16': 'id',
        '17': 'il', '18': 'in', '19': 'ia', '20': 'ks', '21': 'ky', '22': 'la', '24': 'md', '25': 'ma', '26': 'mi', '27': 'mn', '28': 'ms',
        '29': 'mo', '31': 'ne', '32': 'nv', '33': 'nh', '34': 'nj', '35': 'nm', '36': 'ny', '37': 'nc', '39': 'oh', '40': 'ok', '41': 'or',
        '42': 'pa', '44': 'ri', '45': 'sc', '47': 'tn', '48': 'tx', '49': 'ut', '51': 'va', '53': 'wa', '54': 'wv', '55': 'wi'}
def tc(s):   # title case for names given in capitals: keep short acronyms (NW, MLK), capitalize after - / : (
    w = [x if x.isupper() and len(x) <= 3 and not re.search('[AEIOU]', x) else re.sub(r"(^|[-/:(])([a-z])", lambda m: m[1] + m[2].upper(), x.lower()) for x in s.split()]
    s = ' '.join(w).replace(' Of ', ' of ').replace(' And ', ' and ').replace(' The ', ' the ')
    return re.sub(r"\b(Mc|O')([a-z])", lambda m: m[1] + m[2].upper(), s)

def lcc_ma(x, y):   # EPSG:2249, NAD83 / Massachusetts Mainland (US feet) -> lon, lat (Snyder, Lambert conformal conic)
    a, f = 6378137.0, 1 / 298.257222101; e = math.sqrt(2 * f - f * f); ft = 1200 / 3937
    p1, p2, p0, l0 = (math.radians(v) for v in (42 + 41 / 60, 41 + 43 / 60, 41, -71.5))
    m = lambda p: math.cos(p) / math.sqrt(1 - (e * math.sin(p)) ** 2)
    t = lambda p: math.tan(math.pi / 4 - p / 2) / ((1 - e * math.sin(p)) / (1 + e * math.sin(p))) ** (e / 2)
    n = (math.log(m(p1)) - math.log(m(p2))) / (math.log(t(p1)) - math.log(t(p2))); F = m(p1) / (n * t(p1) ** n)
    r0 = a * F * t(p0) ** n; X = x * ft - 200000; Y = r0 - (y * ft - 750000); r = math.copysign(math.hypot(X, Y), n)
    tt = (r / (a * F)) ** (1 / n); th = math.atan2(X, Y); lat = math.pi / 2 - 2 * math.atan(tt)
    for _ in range(8): lat = math.pi / 2 - 2 * math.atan(tt * ((1 - e * math.sin(lat)) / (1 + e * math.sin(lat))) ** (e / 2))
    return math.degrees(th / n + l0), math.degrees(lat)

# metro (name prefix), place GEOID the neighborhoods replace, file, name of each feature (None to skip), source
CITIES = [
    ('New York-Newark', '3651000', 'nyc', lambda p: p['NTAName'], 'NYC Department of City Planning, 2020 Neighborhood Tabulation Areas'),
    ('Los Angeles-Long Beach', '0644000', 'la', lambda p: p['COMMUNITY'].strip() if p['LCITY'] == 'Los Angeles' and p['Feat_Type'] == 'Land' else None,
     'Los Angeles County, Countywide Statistical Areas (City of Los Angeles communities)'),
    ('Chicago-Naperville', '1714000', 'chi', lambda p: tc(p['community']), 'City of Chicago, community areas'),
    ('Houston-The Woodlands', '4835000', 'hou', lambda p: tc(p['Name']), 'City of Houston, super neighborhoods'),
    ('Washington-Arlington', '1150000', 'dc', lambda p: p['NBH_NAMES'], 'D.C. Office of the Chief Technology Officer, neighborhood clusters'),
    ('Phoenix-Mesa', '0455000', 'phx', lambda p: p['NAME'] + ' Village', 'City of Phoenix, urban villages'),
    ('Boston-Cambridge', '2507000', 'bos', lambda p: p['BlockGr202'], 'City of Boston, neighborhoods approximated by 2020 census block groups'),
    ('San Francisco-Oakland', '0667000', 'sf', lambda p: p['nhood'], 'City and County of San Francisco, analysis neighborhoods'),
    ('Seattle-Tacoma', '5363000', 'sea', lambda p: p['S_HOOD'], 'City of Seattle, Neighborhood Map Atlas'),
    ('Philadelphia-Camden', '4260000', 'phl', lambda p: p['MAPNAME'], 'Philadelphia neighborhoods by Robert Cheetham (OpenDataPhilly, CC BY 4.0)'),
    ('Atlanta-Sandy Springs', '1304000', 'atl', lambda p: p['NAME'], 'City of Atlanta, neighborhoods'),
    ('Detroit-Warren', '2622000', 'det', lambda p: p['nhood_name'], 'City of Detroit, current neighborhoods'),
    ('Baltimore-Columbia', '2404000', 'bal', lambda p: p['Name'], 'Baltimore City Department of Planning, neighborhood statistical areas'),
    ('Minneapolis-St. Paul', '2743000', 'min', lambda p: p['BDNAME'], 'City of Minneapolis, neighborhoods'),
    ('Denver-Aurora', '0820000', 'den', lambda p: p['NBHD_NAME'], 'City and County of Denver, statistical neighborhoods'),
    ('San Diego-Chula Vista', '0666000', 'sd', lambda p: tc(p['CPNAME']), 'City of San Diego, community planning areas'),
    ('Portland-Vancouver', '4159000', 'pdx', lambda p: p['MAPLABEL'], 'City of Portland, neighborhood association boundaries'),
    ('Pittsburgh', '4261000', 'pgh', lambda p: p['hood'], 'City of Pittsburgh, neighborhoods'),
    ('Austin-Round Rock', '4805000', 'aus', lambda p: tc(p['neighname']), 'City of Austin, neighborhood planning areas'),
]

def shapes(zipname, key, keep=None):   # polygons from a zipped shapefile, through its .shx index
    z = zipfile.ZipFile(zipname); nm = lambda e: next(n for n in z.namelist() if n.endswith(e))
    dbf = z.read(nm('.dbf')); n, hl, rl = struct.unpack('<IHH', dbf[4:12]); flds = []
    for o in range(32, hl - 1, 32): flds.append((dbf[o:o + 11].split(b'\x00')[0].decode(), dbf[o + 16]))
    shx, shp, out = z.read(nm('.shx')), z.read(nm('.shp')), {}
    for i in range(n):
        r, o, d = dbf[hl + i * rl + 1:hl + (i + 1) * rl], 0, {}
        for f, ln in flds: d[f] = r[o:o + ln].decode('latin1').strip(); o += ln
        if keep is not None and d[key] not in keep: continue
        off = struct.unpack('>I', shx[100 + 8 * i:104 + 8 * i])[0] * 2; ln = struct.unpack('>I', shp[off + 4:off + 8])[0] * 2
        b = shp[off + 8:off + 8 + ln]
        if struct.unpack('<i', b[:4])[0] != 5: continue
        np_, npt = struct.unpack('<ii', b[36:44]); parts = list(struct.unpack(f'<{np_}i', b[44:44 + 4 * np_])) + [npt]
        pts = list(struct.iter_unpack('<dd', b[44 + 4 * np_:44 + 4 * np_ + 16 * npt]))
        out[d[key]] = [pts[parts[k]:parts[k + 1]] for k in range(np_)]
    return out

def simplify(pts, tol):   # Douglas-Peucker
    if len(pts) < 4: return pts
    keep, stack = [0, len(pts) - 1], [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop(); (x1, y1), (x2, y2) = pts[a], pts[b]; dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy)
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

# ---- counts: places of 10,000+ (exact) and, in the neighborhood cities' states, every block with its internal point
NBST = {g[:2] for _, g, *_ in CITIES}
PLACES, BLOCKS, BGPOP = {}, {}, {}   # geoid -> [name, people, lon, lat, [6]]; state -> [[lon, lat, [6], block group], ...]; block group -> people
def p2(f):
    p = [int(x) for x in f[76:87]]
    return [p[4], p[5], p[1], p[7] + p[8], p[6], p[9] + p[10]]
for s in sorted({c[:2] for c in CTY}):
    z = zipfile.ZipFile(os.path.join(D, 'pl', f'{ABBR[s]}2020.pl.zip'))
    pl, bl = {}, {}
    for l in io.TextIOWrapper(z.open(f'{ABBR[s]}geo2020.pl'), encoding='latin1'):
        f = l.rstrip('\r\n').split('|')
        if f[4] != '00': continue
        if f[2] == '160' and int(f[-7] or 0) >= 10000: pl[f[7]] = (f[9], f[-11], int(f[-7]), float(f[-4]), float(f[-5]))
        elif f[2] == '750' and s in NBST and int(f[-7] or 0) > 0: bl[f[7]] = (float(f[-4]), float(f[-5]), f[9][:12])
    B = BLOCKS.setdefault(s, [])
    for l in io.TextIOWrapper(z.open(f'{ABBR[s]}000012020.pl'), encoding='latin1'):
        f = l.rstrip('\r\n').split('|')
        if f[4] in pl: g, n, pop, lon, lat = pl[f[4]]; PLACES[g] = [n, pop, lon, lat, p2(f)]
        elif f[4] in bl:
            lon, lat, bg = bl[f[4]]; c = p2(f); B.append([lon, lat, c, bg]); BGPOP[bg] = BGPOP.get(bg, 0) + sum(c)
    print(s, len(pl), 'places', len(B), 'blocks', file=sys.stderr)

# ---- American Community Survey 2020-2024 for places and, in the neighborhood cities' states, block groups: the same
# S vector as build_social.py (sex, age, education, household income, race and Hispanic origin)
AGE = [[0], [1], [2], [3, 4], [5, 6, 7], [8], [9], [10], [11], [12], [13], [14], [15, 16], [17, 18], [19], [20], [21], [22]]
EDU = [range(2, 17), [17, 18], [19, 20], [21], [22], [23, 24, 25]]
RACE = [[3], [4], [12], [6, 7], [5], [8, 9]]
INC = [0, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 75, 100, 125, 150, 200]
def num(v):
    try: x = float(v)
    except ValueError: return None
    return x if x >= 0 else None   # the Census Bureau marks missing figures with negative codes
ACS = {}
BGT, TRT = ['b12001', 'b11005', 'b25002', 'b25003', 'b25075', 'b25063', 'b25070', 'b25034', 'b25024', 'b25041', 'b25044'], ['b09001', 'b09019', 'b13016', 'b13002', 'c16001']
PUBT = ['b25077', 'b25064', 'b25035']   # published medians, used for whole places   # family tables down to block groups, and to tracts
for t in ['b01001', 'b01002', 'b15003', 'b19001', 'b19013', 'b03002', *BGT, *TRT, *PUBT]:
    rd = csv.reader(open(os.path.join(D, f'acsdt5y2024-{t}.dat'), encoding='latin1'), delimiter='|')
    hd = next(rd); cols = [i for i, h in enumerate(hd) if re.fullmatch(rf'{t.upper()}_E\d+', h)]
    ACS[t] = {r[0]: [num(r[c]) for c in cols] for r in rd if r[0].startswith('1600000US') or r[0][:9] in ('1500000US', '1400000US') and r[0][9:11] in NBST}
    print(t, len(ACS[t]), 'places and block groups', file=sys.stderr)
def median(counts, floors, top):
    n = sum(counts)
    if not n: return None
    half, run = n / 2, 0
    for i, c in enumerate(counts):
        if run + c >= half and c:
            lo = floors[i]; hi = floors[i + 1] if i + 1 < len(floors) else top
            return lo + (hi - lo) * (half - run) / c
        run += c
    return floors[-1]
def S(parts, published=False):   # [(geography, weight)]: a place whole, or the share of each block group inside a neighborhood
    def tot(t, idx): return sum(((ACS[t].get(g) or [0] * 60)[i] or 0) * w for g, w in parts for i in idx)
    b = lambda t, groups: [round(tot(t, [i - 1 for i in g])) for g in groups]
    am = [round(tot('b01001', [2 + i for i in g])) for g in AGE]; af = [round(tot('b01001', [26 + i for i in g])) for g in AGE]
    inc = b('b19001', [[i] for i in range(2, 18)])
    ma = (ACS['b01002'].get(parts[0][0]) or [None])[0] if published else None
    mi = (ACS['b19013'].get(parts[0][0]) or [None])[0] if published else None
    if ma is None: ma = median([x + y for x, y in zip(am, af)], [5 * i for i in range(18)], 95)
    if mi is None: m = median(inc, INC, 300); mi = m * 1000 if m is not None else None
    return [round(tot('b01001', [1])), round(tot('b01001', [25])), *am, *af, round(ma, 1) if ma is not None else None,
            *b('b15003', EDU), *inc, round(mi) if mi is not None else None, *b('b03002', RACE)]

TRPOP = {}
for bg, n in BGPOP.items(): TRPOP[bg[:11]] = TRPOP.get(bg[:11], 0) + n
def FAM(bgw=None, place=None):   # a place whole, or a neighborhood from {block group: people inside}
    if place: pb = pt = [('1600000US' + place, 1)]
    else:
        pb = [('1500000US' + g, w / BGPOP[g]) for g, w in bgw.items()]; tw = {}
        for g, w in bgw.items(): tw[g[:11]] = tw.get(g[:11], 0) + w
        pt = [('1400000US' + t, w / TRPOP[t]) for t, w in tw.items()]
    def e(t, *idx): return round(sum(((ACS[t].get(g) or [0] * 60)[i - 1] or 0) * w for g, w in (pb if t in BGT else pt) for i in idx))
    mar = lambda o: [e('b12001', o + 3), e('b12001', o + 4) - e('b12001', o + 7), e('b12001', o + 7), e('b12001', o + 9), e('b12001', o + 10)]
    return [*mar(0), *mar(9), e('b11005', 1), e('b11005', 2), e('b11005', 4), e('b11005', 6), e('b11005', 7), e('b09001', 1),
            *[e('b09019', i) for i in (10, 11, 12, 13)], *[e('b13016', 3 + i) for i in range(7)],
            *[e('b13016', 3 + i, 11 + i) for i in range(7)], e('b13002', 7)]

VALF = [0, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80, 90, 100, 125, 150, 175, 200, 250, 300, 400, 500, 750, 1000, 1500, 2000]   # $1,000s
RENTF = [0, 100, 150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 650, 700, 750, 800, 900, 1000, 1250, 1500, 2000, 2500, 3000, 3500]
YRF = [1900, 1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020]   # oldest first; "1939 or earlier" is read as 1900-1939
def HOME(e, pub=None):   # e(table, *1-based columns) -> count; pub(table) -> the published median or None
    lang = [e('c16001', 2), *[e('c16001', i) for i in range(3, 37, 3)], e('c16001', *range(5, 39, 3))]
    val = [e('b25075', i) for i in range(2, 28)]; rent = [e('b25063', i) for i in range(3, 27)]
    yr = [e('b25034', i) for i in range(11, 1, -1)]
    def med(t, counts, floors, top, k=1):
        v = pub(t) if pub else None
        if v is None: m = median(counts, floors, top); v = m * k if m is not None else None
        return round(v) if v is not None else None
    g = lambda a, idx: [sum(a[i] for i in grp) for grp in idx]
    return [*lang, e('b25002', 2), e('b25002', 3), e('b25003', 2), e('b25003', 3),
            *g(val, [range(0, 13), range(13, 17), [17, 18], [19], [20], [21], [22], [23], [24], [25]]), med('b25077', val, VALF, 3000, 1000),
            *g(rent, [range(0, 9), range(9, 17), [17, 18], [19], [20], [21], [22, 23]]), e('b25063', 27), med('b25064', rent, RENTF, 5000),
            e('b25070', 2, 3, 4), e('b25070', 5, 6), e('b25070', 7, 8, 9), e('b25070', 10), e('b25070', 11),
            *[e('b25034', i) for i in range(2, 12)], med('b25035', yr, YRF, 2025),
            e('b25024', 2), e('b25024', 3), e('b25024', 4, 5), e('b25024', 6, 7), e('b25024', 8), e('b25024', 9), e('b25024', 10, 11),
            e('b25041', 2, 3), e('b25041', 4), e('b25041', 5), e('b25041', 6), e('b25041', 7),
            e('b25044', 3, 10), e('b25044', 4, 11), e('b25044', 5, 12), e('b25044', 6, 7, 8, 13, 14, 15)]
def HM(bgw=None, place=None):
    if place: pb = pt = [('1600000US' + place, 1)]
    else:
        pb = [('1500000US' + g, w / BGPOP[g]) for g, w in bgw.items()]; tw = {}
        for g, w in bgw.items(): tw[g[:11]] = tw.get(g[:11], 0) + w
        pt = [('1400000US' + t, w / TRPOP[t]) for t, w in tw.items()]
    def e(t, *idx): return round(sum(((ACS[t].get(g) or [0] * 60)[i - 1] or 0) * w for g, w in (pb if t in BGT else pt) for i in idx))
    return HOME(e, (lambda t: (ACS[t].get('1600000US' + place) or [None])[0]) if place else None)

os.makedirs(OUT, exist_ok=True)
SHP, CTS = {}, shapes(os.path.join(D, 'pl', 'cb_2020_us_county_500k.zip'), 'GEOID', set(CTY))
CBB = {c: (min(x for r in rs for x, y in r), min(y for r in rs for x, y in r), max(x for r in rs for x, y in r), max(y for r in rs for x, y in r)) for c, rs in CTS.items()}
PMETRO = {}   # place -> metro holding its center
for g, (n, pop, lon, lat, c) in PLACES.items():
    for k, b in CBB.items():
        if b[0] <= lon <= b[2] and b[1] <= lat <= b[3] and inside(lon, lat, CTS[k]): PMETRO[g] = CTY[k]; break
for mi, m in enumerate(H['metros']):
    G = json.load(open(os.path.join(DOTS, f'{mi}.json'), encoding='utf8'))
    U, (lon0, lat0), x0, y0 = G['u'], G['o'], G['x0'], G['y0']
    kx, ky = math.cos(math.radians(lat0)) * 111320 / U, 110574 / U
    proj = lambda p: ((p[0] - lon0) * kx - x0, (lat0 - p[1]) * ky - y0)
    def enc(r, tol):
        q = [(round(x), round(y)) for x, y in simplify([proj(p) for p in r], tol)]
        q = [p for i, p in enumerate(q) if i == 0 or p != q[i - 1]]
        if len(q) < 3: return None
        out = [q[0][0], q[0][1]]
        for (a, b), (c, d) in zip(q, q[1:]): out += [c - a, d - b]
        return out
    A, src, skip = [], [], set()
    # neighborhoods
    for pre, city, fn, name, source in CITIES:
        if not m['n'].startswith(pre): continue
        gj = json.load(open(os.path.join(D, 'nb', fn + '.geojson'), encoding='utf8')); skip.add(city); src.append(source)
        cname = PLACES[city][0]
        feats = {}
        for ft in gj['features']:
            nm = name(ft['properties'])
            if not nm or not ft['geometry']: continue
            g = ft['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
            rings = [[tuple(p[:2]) for p in r] for poly in polys for r in poly]
            if fn == 'bos': rings = [[lcc_ma(*p) for p in r] for r in rings]
            feats.setdefault(nm, []).extend(rings)
        nb = []
        for nm, rings in feats.items():
            gr = [simplify([proj(p) for p in r], .5) for r in rings]
            xs = [x for r in gr for x, y in r]; ys = [y for r in gr for x, y in r]
            nb.append({'n': nm, 'rings': rings, 'g': gr, 'bb': (min(xs), min(ys), max(xs), max(ys)), 'c': [0] * 6, 'sx': 0, 'sy': 0, 'w': {}})
        cell = 200; idx = {}
        for k, a in enumerate(nb):
            b = a['bb']
            for i in range(int(b[0] // cell), int(b[2] // cell) + 1):
                for j in range(int(b[1] // cell), int(b[3] // cell) + 1): idx.setdefault((i, j), []).append(k)
        miss = 0
        for lon, lat, c, bg in BLOCKS[city[:2]]:
            x, y = proj((lon, lat))
            for k in idx.get((int(x // cell), int(y // cell)), ()):
                a = nb[k]; b = a['bb']
                if b[0] <= x <= b[2] and b[1] <= y <= b[3] and inside(x, y, a['g']):
                    t = sum(c); a['c'] = [u + v for u, v in zip(a['c'], c)]; a['sx'] += x * t; a['sy'] += y * t; a['w'][bg] = a['w'].get(bg, 0) + t; break
        for a in nb:
            t = sum(a['c'])
            if t < 200: continue
            lx, ly = a['sx'] / t, a['sy'] / t
            if not inside(lx, ly, a['g']): lx, ly = (a['bb'][0] + a['bb'][2]) / 2, (a['bb'][1] + a['bb'][3]) / 2
            A.append([a['n'], 1, cname, a['c'], [e for e in (enc(r, 1.5) for r in a['rings']) if e], round(lx), round(ly),
                      S([('1500000US' + bg, w / BGPOP[bg]) for bg, w in a['w'].items()]), city[:2], FAM(a['w']), HM(a['w'])])
        tot = sum(sum(a[3]) for a in A if a[1] == 1)
        print(mi, m['n'], cname, len(A), 'neighborhoods,', tot, 'people of', PLACES[city][1], file=sys.stderr)
    # cities and towns: places of 10,000+ with their center in one of the metro's counties
    want = [g for g in PLACES if g not in skip and PMETRO.get(g) == mi]
    if want:
        byst = {}
        for g in want: byst.setdefault(g[:2], set()).add(g)
        for s, keep in byst.items():
            if ('p', s) not in SHP: SHP[('p', s)] = shapes(os.path.join(D, 'place', f'cb_2020_{s}_place_500k.zip'), 'GEOID')
        for g in want:
            rs = SHP[('p', g[:2])].get(g)
            if not rs: continue
            n, pop, lon, lat, c = PLACES[g]
            A.append([n, 0, '', c, [e for e in (enc(r, 1.5) for r in rs) if e], *[round(v) for v in proj((lon, lat))], S([('1600000US' + g, 1)], True), g[:2], FAM(place=g), HM(place=g)])
    rec = {'src': src, 'a': A, 'city': [[PLACES[g][0], S([('1600000US' + g, 1)], True), g[:2], FAM(place=g), HM(place=g)] for g in sorted(skip)]}
    json.dump(rec, open(os.path.join(OUT, f'{mi}.json'), 'w'), separators=(',', ':'))
print('total', sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)), 'bytes')
