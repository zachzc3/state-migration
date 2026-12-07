"""State and metro economies for the Economy tab, from the Bureau of Economic Analysis (public domain).
Usage: python -I build_econ.py <folder> history.json econ.json
The folder holds BEA's regional zip files, from https://apps.bea.gov/regional/zip/<name>.zip:
  SAGDP.zip   state GDP 1997-2025: SAGDP1 (real and current-dollar GDP), SAGDP2 (current-dollar GDP by industry)
  SAINC.zip   state personal income 1929-2025: SAINC1 (personal income, population, per capita personal income)
  CAGDP1.zip  county GDP 2001-2025
  CAINC1.zip  county personal income and population 1969-2025
and gaz_county.zip (Census 2020 Gazetteer counties), to place BEA's combined Virginia city-county areas.
Metro areas are the 100 in history.json (Census 2020 definitions), summed from their counties; a year where any of a
metro's counties is missing (Connecticut after BEA moved to its planning regions) is left empty.
econ.json: {"iy": [income years], "gy": [GDP years], "miy": [metro income years], "mgy": [metro GDP years],
  "sect": [industry names], "us": {...}, "s": [{...} per state, in the site's state order], "m": [{n, ...}]}, where
  pi = personal income ($ millions), pop = people, gdp = current-dollar GDP ($ millions), rgdp = real GDP ($ millions of
  chained 2017 dollars), ind = [[current-dollar GDP of each industry ($ millions) per GDP year]]; null = withheld.
"""
import csv, io, json, os, re, sys, zipfile

D, HIST, OUT = sys.argv[1:4]
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25',
         '26', '27', '28', '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48',
         '49', '50', '51', '53', '54', '55', '56']
SECT = [('Farming, forestry and mining', '87'), ('Utilities', '10'), ('Construction', '11'), ('Manufacturing', '12'), ('Wholesale and retail trade', '88'),
        ('Transportation and warehousing', '36'), ('Information', '45'), ('Finance and insurance', '51'), ('Real estate', '56'),
        ('Professional and business services', '59'), ('Education and health care', '68'), ('Leisure and hospitality', '75'),
        ('Other services', '82'), ('Government', '83')]

def table(z, prefix):
    f = zipfile.ZipFile(os.path.join(D, z))
    n = next(x for x in f.namelist() if x.startswith(prefix + '__ALL_AREAS'))
    rows = [r for r in csv.DictReader(io.StringIO(f.read(n).decode('latin1'))) if r.get('LineCode')]
    years = [k for k in rows[0] if re.fullmatch(r'\d{4}', k or '')]
    for r in rows: r['fips'] = r['GeoFIPS'].strip().strip('"').strip()
    return rows, [int(y) for y in years]
def val(s, scale=1):
    try: return round(float(s) * scale)
    except (TypeError, ValueError): return None                  # (D) withheld, (NA) not available
def pick(rows, years, line, scale=1):
    return {r['fips']: [val(r[str(y)], scale) for y in years] for r in rows if r['LineCode'] == line}

inc, iy = table('SAINC.zip', 'SAINC1'); PI, POP = pick(inc, iy, '1'), pick(inc, iy, '2')
gdp1, gy = table('SAGDP.zip', 'SAGDP1'); GDP, RGDP = pick(gdp1, gy, '3'), pick(gdp1, gy, '1')
gdp2, gy2 = table('SAGDP.zip', 'SAGDP2'); assert gy2 == gy
IND = {code: pick(gdp2, gy, code) for _, code in SECT}
def area(f):
    return {'pi': PI[f], 'pop': POP[f], 'gdp': GDP[f], 'rgdp': RGDP[f], 'ind': [IND[c].get(f, [None] * len(gy)) for _, c in SECT]}
out = {'iy': iy, 'gy': gy, 'sect': [s for s, _ in SECT], 'us': area('00000'), 's': [area(s + '000') for s in SFIPS]}

# metros: BEA county figures summed over each metro's counties
cinc, miy = table('CAINC1.zip', 'CAINC1'); cgdp, mgy = table('CAGDP1.zip', 'CAGDP1')
CPI, CPOP = pick(cinc, miy, '1', .001), pick(cinc, miy, '2')     # county income comes in $ thousands: to $ millions
CGDP, CRGDP = pick(cgdp, mgy, '3', .001), pick(cgdp, mgy, '1', .001)
f = zipfile.ZipFile(os.path.join(D, 'gaz_county.zip'))
NAME = {}
for r in csv.DictReader(io.StringIO(f.read(f.namelist()[0]).decode('latin1')), delimiter='\t'):
    r = {k.strip(): v.strip() for k, v in r.items()}; NAME[(r['USPS'], r['NAME'].replace(' County', '').replace(' city', ' City'))] = r['GEOID']
combo = {}                                                       # BEA's combined areas: 51901 "Albemarle + Charlottesville, VA"
for r in cinc + cgdp:
    if r['fips'][2] == '9' and r['fips'][2:] not in ('900',) and '+' in r['GeoName']:
        first = r['GeoName'].split('+')[0].split(',')[0].strip(); st = r['GeoName'].rstrip('*').split(',')[-1].strip()
        g = NAME.get((st, first))
        if g: combo[r['fips']] = g
H = json.load(open(HIST, encoding='utf8'))
def msum(cs, T, n):
    keys = [k for k in T if k in cs or combo.get(k) in cs]
    res = []
    for j in range(n):
        v = [T[k][j] for k in keys]
        res.append(None if not v or any(x is None for x in v) else sum(v))
    return res
out['miy'], out['mgy'] = miy, mgy
out['m'] = []
for m in H['metros']:
    cs = set(m['c'])
    out['m'].append({'n': m['n'], 'pi': msum(cs, CPI, len(miy)), 'pop': msum(cs, CPOP, len(miy)), 'gdp': msum(cs, CGDP, len(mgy)), 'rgdp': msum(cs, CRGDP, len(mgy))})
miss = [m['n'] for m in out['m'] if m['gdp'][-1] is None]
print('metros with no latest GDP:', miss)
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print(f"income {iy[0]}-{iy[-1]}, GDP {gy[0]}-{gy[-1]}, {len(out['m'])} metros; {os.path.getsize(OUT):,} bytes")
