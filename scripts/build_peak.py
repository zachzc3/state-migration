"""When each county held its largest share of the U.S. population, 1790-2025.
Usage: python -I build_peak.py <folder of downloaded files> history.json peak.json
The folder holds:
  county2010_hist_pops.xlsx  Jonathan P. Schroeder (2016), Historical Population Estimates for 2010 U.S. States, Counties and
      Metro/Micro Areas, 1790-2010, http://doi.org/10.13020/D6XW2H (CC BY 4.0): every census on 2010 county borders. A count that
      needed no splitting between counties is a whole number; an estimate has decimals.
  co-est2025-alldata.csv     Census Bureau county estimates, vintage 2025 (public domain):
      https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv
2020 comes from history.json (2020 estimates base), except Connecticut's old counties, whose 2020 census counts are below. The 2025
file has only Connecticut's new planning regions, so its old counties are their 2024 figures times the state's 2024-25 growth.
history.json's own 1900-1990 counts are not used: they follow each census's borders, and 300+ counties were created after 1900.
peak.json: {"y": [years], "us": [people per year], "c": {county fips as in us-atlas: [people per year]}, "e": {fips: bitmask of the
  years whose count is an estimate}, "p": {fips: [index of the peak year, 1 if firm else 0]}}
Firm: the peak year's count is exact, and no estimated year's share comes within 10% of it.
"""
import csv, json, os, sys
import openpyxl

D, HIST, OUT = sys.argv[1:4]
Y = [1790 + 10 * i for i in range(24)] + [2025]
CT20 = {'09001': 957419, '09003': 899498, '09005': 185186, '09007': 164245, '09009': 864835, '09011': 268555, '09013': 149788, '09015': 116418}
assert sum(CT20.values()) == 3605944
# county codes as us-atlas draws them: renamed counties, Bedford city back in Bedford County, Valdez-Cordova not yet split
TO = {'02270': '02158', '46113': '46102', '51515': '51019', '02063': '02261', '02066': '02261'}
C, EST = {}, {}
def add(f, i, v, est=False):
    f = TO.get(f, f); C.setdefault(f, [0] * len(Y)); C[f][i] += v or 0
    if est: EST[f] = EST.get(f, 0) | 1 << i

wb = openpyxl.load_workbook(os.path.join(D, 'county2010_hist_pops.xlsx'), read_only=True)
rows = wb['c2010_hist_pops'].iter_rows(values_only=True); hd = next(rows)
for r in rows:
    d = dict(zip(hd, r))
    if not d.get('GEOID10'): continue
    for i, y in enumerate(Y[:23]):
        v = d['pop2010' if y == 2010 else f'epop{y}'] or 0
        add(str(d['GEOID10']).zfill(5), i, v, abs(v - round(v)) > 1e-6)
H = json.load(open(HIST)); k20, k24 = H['cy'].index(2020), H['cy'].index(2024)
for f, v in H['c'].items():
    if v[k20] and f not in CT20: add(f, 23, v[k20])
for f, v in CT20.items(): add(f, 23, v)
ct = [0, 0]
for r in csv.DictReader(open(os.path.join(D, 'co-est2025-alldata.csv'), encoding='latin1')):
    if int(r['SUMLEV']) != 50: continue
    if r['STATE'].zfill(2) == '09': ct[0] += int(r['POPESTIMATE2024']); ct[1] += int(r['POPESTIMATE2025']); continue
    add(r['STATE'].zfill(2) + r['COUNTY'].zfill(3), 24, int(r['POPESTIMATE2025']))
for f in CT20: add(f, 24, H['c'][f][k24] * ct[1] / ct[0], True)

US = [sum(v[i] for v in C.values()) for i in range(len(Y))]
P = {}
for f, v in C.items():
    sh = [a / b for a, b in zip(v, US)]; k = max(range(len(Y)), key=lambda i: sh[i]); e = EST.get(f, 0)
    P[f] = [k, int(not e >> k & 1 and all(sh[i] < .9 * sh[k] for i in range(len(Y)) if e >> i & 1))]
json.dump({'y': Y, 'us': [round(x) for x in US], 'c': {f: [round(x) for x in v] for f, v in sorted(C.items())}, 'e': dict(sorted(EST.items())),
           'p': dict(sorted(P.items()))}, open(OUT, 'w'), separators=(',', ':'))
print(len(C), 'counties;', sum(p[1] for p in P.values()), 'firm;', f'{os.path.getsize(OUT):,} bytes'); print(dict(zip(Y, map(round, US))))
