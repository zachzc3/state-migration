"""Race, Hispanic origin, country of birth and ancestry for the Demographics tab. Census Bureau tables only (public
domain), all of them published aggregates.
Usage: python -I build_demog.py <folder> history.json demog.json
The folder holds:
  wp56/table01.xlsx, wp56/table15.xlsx ... table65.xlsx   Census Working Paper 56 (Campbell Gibson and Kay Jung, 2002),
      race 1790-1990 and Hispanic origin 1980-1990 for the U.S. and each state:
      https://www2.census.gov/library/working-papers/2002/demo/pop-twps0056/tableNN.xlsx
  co-est00int-sexracehisp.csv   county race and Hispanic origin, 2000 (estimates base, from the 2000 census)
      https://www2.census.gov/programs-surveys/popest/datasets/2000-2010/intercensal/county/
  CC-EST2020-ALLDATA.csv        county race and Hispanic origin, 2010 census (YEAR=1); Connecticut July 2020 (YEAR=13),
      since the 2024 file has it in planning regions, which today's county map doesn't draw (so no Connecticut 2024)
      https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/asrh/
  cc-est2024-alldata.csv        county race and Hispanic origin, 2020 estimates base (YEAR=1) and July 2024 (YEAR=6)
      https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/asrh/
  acsdt5y2024-b05006.dat, -b04006.dat, -b03001.dat, Geos20245YR.txt, ACS20245YR_Table_Shells.txt
      2020-2024 American Community Survey 5-year, table-based summary file (the 1-year tables leave out about
      half the states) (country of birth of the foreign-born, ancestry,
      Hispanic or Latino origin by group): https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/
  list1_2023.xlsx               Census metro area delineation, July 2023 (what the 2024 ACS uses), to find the ACS
      figures for each of history.json's 100 metro areas (Census 2020 definitions)
  counties-10m.json             us-atlas county outlines, so counties are keyed the way the page draws them
  cb/cb_2024_us_county_20m.zip  Census cartographic boundaries, for Connecticut's nine planning regions, which the 2024
      estimates use and us-atlas doesn't draw: https://www2.census.gov/geo/tiger/GENZ2024/shp/
demog.json: {"ry": [years], "rk": [race groups], "r": {"us": [[...per year]], "s": [...]},
  "hy": [2000, 2010, 2020, 2024], "hk": [groups], "h": {"us", "s", "m"}, "c": {county: [[...] per hy year]},
  "acs": {"y": "2020–2024", "t": {table: [[label, depth]]}, "us": {table: [...]}, "s": [...], "m": [...]}, "mn": [metro names]}
Race (r): [total, White, Black, American Indian and Alaska Native, Asian and Pacific Islander, other race (1950-1990) or
two or more races (2000 on), Hispanic of any race (1980 on, else null)]; null rows before a state's first census.
Hispanic origin (h, c): [total, Hispanic, then non-Hispanic White, Black, American Indian and Alaska Native, Asian,
Native Hawaiian and Pacific Islander, two or more races]. ACS values are estimates; the page shows them rounded.
"""
import csv, io, json, os, re, struct, sys, zipfile
import openpyxl

D, HIST, OUT = sys.argv[1:4]
P = lambda f: os.path.join(D, f)
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25',
         '26', '27', '28', '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48',
         '49', '50', '51', '53', '54', '55', '56']

# ---- race by census, 1790-1990 (Working Paper 56); table 15 + i is the i-th state in FIPS order (alphabetical, with D.C.)
def num(v):
    if isinstance(v, (int, float)): return round(v)
    return 0 if str(v).strip() in ('-', '(X)', '(NA)') else None
def wp56(n):
    ws = openpyxl.load_workbook(P(f'wp56/table{n:02d}.xlsx'), read_only=True, data_only=True).worksheets[0]
    out = {}
    for r in ws.iter_rows(values_only=True):
        a = str(r[0] or '')
        if a.startswith('PERCENT'): break
        m = re.match(r'(\d{4})', a)
        if not m or not isinstance(r[1], (int, float)): continue
        y = int(m.group(1))
        if y in out: continue                                     # 1890: the first row, which counts Indian reservations
        tot, w, b, ai, api = (num(x) for x in r[1:6])
        late = y >= 1890                                          # before 1890 the columns after Asian hold free/enslaved Black
        oth = num(r[6]) if late else 0
        hisp = r[7] if late and y >= 1980 and isinstance(r[7], (int, float)) else None
        out[y] = [tot, w, b, ai or 0, api or 0, oth or 0, hisp]
    return out
RY = list(range(1790, 2000, 10)) + [2000, 2010, 2020, 2024]
wus = wp56(1); wst = [wp56(15 + i) for i in range(51)]
for i, t in enumerate(wst): assert t, SFIPS[i]

# ---- counties, 2000-2024
HY = [2000, 2010, 2020, 2024]
topo = json.load(open(P('counties-10m.json'), encoding='utf8'))
TOPO = {g['id'] for g in topo['objects']['counties']['geometries']}
REMAP = {'46113': '46102', '02270': '02158', '51515': '51019', '02063': '02261', '02066': '02261'}
C = {}                                                            # county -> year -> [tot, H, NHW, NHB, NHI, NHA, NHN, NHT, W, B, I, A, N, T]
def add(f, y, v):
    f = REMAP.get(f, f); row = C.setdefault(f, {}).setdefault(y, [0] * 14)
    for k, x in enumerate(v): row[k] += x
for r in csv.DictReader(open(P('co-est00int-sexracehisp.csv'), encoding='latin1')):
    if int(r['SUMLEV']) != 50 or r['SEX'] != '0': continue
    f = r['STATE'].zfill(2) + r['COUNTY'].zfill(3); o, rc, v = int(r['ORIGIN']), int(r['RACE']), int(r['ESTIMATESBASE2000'])
    row = [0] * 14
    if o == 0 and rc == 0: row[0] = v
    elif o == 2 and rc == 0: row[1] = v
    elif o == 1 and rc: row[1 + rc] = v
    elif o == 0 and rc: row[7 + rc] = v
    else: continue
    add(f, 2000, row)
def ccest(fn, years, only=None, skip=()):
    for r in csv.DictReader(open(P(fn), encoding='latin1')):
        if int(r['SUMLEV']) != 50 or r['AGEGRP'] != '0' or int(r['YEAR']) not in years or r['TOT_POP'] == 'X': continue   # X: areas created later
        if only and r['STATE'].zfill(2) != only or (r['STATE'].zfill(2), int(r['YEAR'])) in skip: continue
        g = lambda k: int(r[k + '_MALE']) + int(r[k + '_FEMALE'])
        add(r['STATE'].zfill(2) + r['COUNTY'].zfill(3), years[int(r['YEAR'])],
            [int(r['TOT_POP']), g('H')] + [g('NH' + k) for k in ('WA', 'BA', 'IA', 'AA', 'NA', 'TOM')] + [g(k) for k in ('WA', 'BA', 'IA', 'AA', 'NA', 'TOM')])
ccest('CC-EST2020-ALLDATA.csv', {1: 2010})
ccest('cc-est2024-alldata.csv', {1: 2020, 6: 2024}, skip={('09', 1)})
ccest('CC-EST2020-ALLDATA.csv', {13: 2020}, '09')                # Connecticut 2020 on its old counties: the July 2020 estimate
for f, ys in C.items():
    for y, v in ys.items(): assert v[0] == sum(v[1:8]) == sum(v[8:]), (f, y, v)
def tot(keys, y):
    rows = [C[k][y] for k in keys if y in C[k]]
    return [sum(c) for c in zip(*rows)] if rows else None
ST = {s: [f for f in C if f[:2] == s] for s in SFIPS}

def race(w, keys):
    rows = []
    for y in RY:
        if y < 2000: v = w.get(y); rows.append(v if v and v[0] else None); continue
        t = tot(keys, y); rows.append([t[0], t[8], t[9], t[10], t[11] + t[12], t[13], t[1]])
    return rows
hk = lambda keys: [(lambda t: t[:8] if t else None)(tot(keys, y)) for y in HY]
H = json.load(open(HIST, encoding='utf8'))
out = {'ry': RY, 'rk': ['White', 'Black', 'American Indian and Alaska Native', 'Asian and Pacific Islander', 'Other race or two or more races', 'Hispanic or Latino (any race)'],
       'r': {'us': race(wus, list(C)), 's': [race(wst[i], ST[s]) for i, s in enumerate(SFIPS)]},
       'hy': HY, 'hk': ['Hispanic or Latino', 'White', 'Black', 'American Indian and Alaska Native', 'Asian', 'Native Hawaiian and Pacific Islander', 'Two or more races'],
       'h': {'us': hk(list(C)), 's': [hk(ST[s]) for s in SFIPS], 'm': []},
       'c': {f: [ys[y][:8] if y in ys else None for y in HY] for f, ys in sorted(C.items()) if f[:2] in SFIPS}}
for m in H['metros']:
    cs = [REMAP.get(c, c) for c in m['c']]
    out['h']['m'].append([(lambda rows: [sum(c) for c in zip(*rows)][:8] if len(rows) == len(cs) else None)([C[c][y] for c in cs if c in C and y in C[c]]) for y in HY])
miss = {y: [f for f in TOPO if f[:2] in SFIPS and y not in C.get(f, {})] for y in HY}
print('counties drawn with no figures:', {y: len(v) for y, v in miss.items()}, 'not drawn:', sorted(f for f in C if f not in TOPO and f[:2] in SFIPS)[:12])

# ---- ACS 2024: country of birth (B05006), ancestry (B04006), Hispanic origin (B03001)
shell = {}
for r in csv.DictReader(open(P('ACS20245YR_Table_Shells.txt'), encoding='latin1'), delimiter='|'):
    if r['Table ID'] in ('B05006', 'B04006', 'B03001') and r['Unique ID']: shell.setdefault(r['Table ID'], []).append([r['Label'], int(r['Indent'])])   # a label ending in ':' is a subtotal
A = {}
KEEP = ('0100000US', '0400000US', '310M700US')                # the nation, states and metro areas
for t in shell:
    rd = csv.reader(open(P(f'acsdt5y2024-{t.lower()}.dat'), encoding='latin1'), delimiter='|')
    hd = next(rd); cols = [hd.index(f'{t}_E{k:03d}') for k in range(1, len(shell[t]) + 1)]
    for r in rd:
        if r[0].startswith(KEEP): A.setdefault(r[0], {})[t] = [int(float(r[c])) if r[c] not in ('', 'null') else None for c in cols]
geo = {r['GEO_ID']: r['NAME'] for r in csv.DictReader(open(P('Geos20245YR.txt'), encoding='latin1'), delimiter='|') if r['GEO_ID'].startswith(KEEP)}
wb = openpyxl.load_workbook(P('list1_2023.xlsx'), read_only=True, data_only=True).worksheets[0]
rows = list(wb.iter_rows(values_only=True)); hi = next(i for i, r in enumerate(rows) if r and r[0] == 'CBSA Code'); hd = rows[hi]
CB = {}
for r in rows[hi + 1:]:
    if r[0] and r[hd.index('FIPS State Code')]: CB[str(r[hd.index('FIPS State Code')]).zfill(2) + str(r[hd.index('FIPS County Code')]).zfill(3)] = str(r[0])
acs = {'y': '2020–2024', 't': shell, 'us': A['0100000US'], 's': [A['0400000US' + s] for s in SFIPS], 'm': []}
for m in H['metros']:
    votes = {}
    for c in m['c']:                                              # the 2023 area holding most of the metro's 2020 people
        if c in CB: votes[CB[c]] = votes.get(CB[c], 0) + C.get(c, {}).get(2020, [0])[0]
    g = f'310M700US{max(votes, key=votes.get)}' if votes else None
    if g not in geo:                                              # Connecticut's areas are now made of planning regions
        first, sts = m['n'].split('-')[0].split(',')[0], m['n'].split(', ')[-1]
        g = next(k for k, v in geo.items() if v.startswith(first) and v.endswith(f', {sts} Metro Area'))
    acs['m'].append(A.get(g))
    if geo.get(g, '').replace(' Metro Area', '') != m['n']: print('metro', m['n'], '->', geo.get(g))
out['acs'] = acs
out['mn'] = [m['n'] for m in H['metros']]

# ---- Connecticut's planning regions, as GeoJSON, read straight from the shapefile
z = zipfile.ZipFile(P('cb/cb_2024_us_county_20m.zip')); nm = lambda e: next(n for n in z.namelist() if n.endswith(e))
dbf = z.read(nm('.dbf')); n, hl, rl = struct.unpack('<IHH', dbf[4:12]); flds = []
for o in range(32, hl - 1, 32): flds.append((dbf[o:o + 11].split(b'\x00')[0].decode(), dbf[o + 16]))
recs = []
for i in range(n):
    r, o, d = dbf[hl + i * rl + 1:hl + (i + 1) * rl], 0, {}
    for f, ln in flds: d[f] = r[o:o + ln].decode('latin1').strip(); o += ln
    recs.append(d)
shp, o, ctr = z.read(nm('.shp')), 100, []
for d in recs:
    ln = struct.unpack('>I', shp[o + 4:o + 8])[0] * 2; b = shp[o + 8:o + 8 + ln]; o += 8 + ln
    if not d['GEOID'].startswith('09'): continue
    assert struct.unpack('<i', b[:4])[0] == 5                       # polygon
    np_, npt = struct.unpack('<ii', b[36:44]); parts = list(struct.unpack(f'<{np_}i', b[44:44 + 4 * np_])) + [npt]
    pts = [[round(x, 4), round(y, 4)] for x, y in struct.iter_unpack('<dd', b[44 + 4 * np_:44 + 4 * np_ + 16 * npt])]
    rings = [pts[parts[k]:parts[k + 1]] for k in range(np_)]
    area = lambda r: sum(r[k][0] * r[k + 1][1] - r[k + 1][0] * r[k][1] for k in range(len(r) - 1))
    polys = [[r] for r in rings if area(r) < 0]                     # outer rings run clockwise; this file has no holes
    assert len(polys) == len(rings), d['GEOID']
    ctr.append({'id': d['GEOID'], 'n': d['NAMELSAD'], 'g': {'type': 'MultiPolygon', 'coordinates': polys}})
out['ctr'] = sorted(ctr, key=lambda c: c['id'])
print('Connecticut regions:', [(c['id'], c['n']) for c in out['ctr']])
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print(f"{len(out['c'])} counties; {os.path.getsize(OUT):,} bytes")
