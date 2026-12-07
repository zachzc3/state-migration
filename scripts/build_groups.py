"""County counts of every group in six American Community Survey tables, for the Demographics tab's group map.
Census Bureau published tables (public domain), 2020-2024 5-year estimates.
Usage: python -I build_groups.py <folder> <out folder>
The folder holds, from https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/:
  data/5YRData/acsdt5y2024-<table>.dat for b05006 (country of birth of the foreign-born), b04006 (ancestry),
  b03001 (Hispanic or Latino origin), b02015 (Asian alone by group), b02016 (Native Hawaiian and Pacific Islander alone
  by group), b02020 (American Indian and Alaska Native alone by tribe or village);
  documentation/ACS20245YR_Table_Shells.txt for the labels.
Writes <out>/counties.json {"y", "f": [county], "pop": [people], "t": {table: [[label, depth]]}} and <out>/<TABLE>.json {"l": [[label, depth]],
"c": {line: [county index, people, county index, people, ...]}} with only the counties where the estimate isn't zero.
Counties are keyed the way the page's us-atlas map draws them. These tables report Connecticut by planning region, which
that map doesn't draw, so Connecticut's towns (county subdivisions, also in the files) are summed into its old counties
instead, placed by gaz_cousub.zip (the Census 2020 Gazetteer county subdivisions, from before the change).
"""
import csv, io, json, os, sys, zipfile

D, OUT = sys.argv[1:3]
TABLES = ['B05006', 'B04006', 'B03001', 'B02015', 'B02016', 'B02020']
REMAP = {'46113': '46102', '02270': '02158', '51515': '51019', '02063': '02261', '02066': '02261'}
shell = {}
for r in csv.DictReader(open(os.path.join(D, 'ACS20245YR_Table_Shells.txt'), encoding='latin1'), delimiter='|'):
    if r['Table ID'] in TABLES and r['Unique ID']: shell.setdefault(r['Table ID'], []).append([r['Label'], int(r['Indent'])])   # no ID: a heading only
z = zipfile.ZipFile(os.path.join(D, 'gaz_cousub.zip'))
CTOWN = {}                                                        # Connecticut town code -> old county
for r in csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode('latin1')), delimiter='	'):
    r = {k.strip(): v.strip() for k, v in r.items()}
    if r['USPS'] == 'CT': CTOWN[r['GEOID'][5:]] = r['GEOID'][:5]
def county(g):                                                    # 0500000US06037 -> 06037, or None
    if g.startswith('0600000US09'): return CTOWN[g[-5:]]           # a Connecticut town, into its old county
    if not g.startswith('0500000US'): return None
    f = REMAP.get(g[9:], g[9:])
    return None if f[:2] in ('72',) or f[:2] == '09' and f[2] == '1' else f
counts = {}
for t in TABLES:
    rd = csv.reader(open(os.path.join(D, f'acsdt5y2024-{t.lower()}.dat'), encoding='latin1'), delimiter='|')
    hd = next(rd); cols = [hd.index(f'{t}_E{k:03d}') for k in range(1, len(shell[t]) + 1)]
    for r in rd:
        f = county(r[0])
        if not f: continue
        row = counts.setdefault(t, {}).setdefault(f, [0] * len(cols))
        for j, c in enumerate(cols): row[j] += int(float(r[c])) if r[c] not in ('', 'null') else 0
F = sorted(counts['B03001'])
os.makedirs(OUT, exist_ok=True)
json.dump({'y': '2020–2024', 'f': F, 'pop': [counts['B03001'][f][0] for f in F], 't': shell}, open(os.path.join(OUT, 'counties.json'), 'w'), separators=(',', ':'))
for t in TABLES:
    c = {}
    for k in range(1, len(shell[t])):
        flat = []
        for i, f in enumerate(F):
            v = counts[t].get(f, [0] * len(shell[t]))[k]
            if v: flat += [i, v]
        c[k] = flat
    p = os.path.join(OUT, f'{t}.json')
    json.dump({'l': shell[t], 'c': c}, open(p, 'w'), separators=(',', ':'))
    print(t, len(shell[t]), 'lines', f'{os.path.getsize(p):,} bytes')
print(len(F), 'counties;', 'Connecticut:', [f for f in F if f[:2] == '09'])
