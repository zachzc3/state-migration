"""Population through U.S. history, 1790-2025: states, counties, the largest cities and today's metro areas.
Usage: python -I build_history.py <folder of downloaded files> history.json
The folder holds (public domain unless noted; the Wikipedia tables' numbers are census counts and estimates):
  wp27_tab02.txt ... wp27_tab23.txt  Census Working Paper 27 (Gibson 1998), the 100 largest urban places 1790-1990:
      https://www2.census.gov/library/working-papers/1998/demo/pop-twps0027/tabNN.txt
  1900-90.txt          Forstall, Population of Counties by Decennial Census 1900-1990, state totals only (Census Bureau; archived copy of
      http://www.census.gov/population/www/censusdata/cencounts/files/1900-90.txt)
  co-est00int-tot.csv, co-est2020-alldata.csv, co-est2024-alldata.csv   Census county population estimates files
      (2000 estimates base, 2010 census, 2020 estimates base, 2024 estimate; Connecticut 2020 from the vintage-2020 estimate, since
      later files use its new planning regions)
  sub-est00int.csv     Census places, 2000 estimates base and 2010 census
  wiki_cities.json     Wikipedia "List of United States cities by population" wikitext (2020 census, 2025 estimate, coordinates)
  wiki_statehist.json  Wikipedia "List of U.S. states and territories by historical population" wikitext (1790-1890)
  2020_Gaz_counties_national.zip, 2020_Gaz_place_national.zip (as gaz_county.zip, gaz_place.zip)  land areas, coordinates
  county2010_hist_pops.xlsx  Jonathan P. Schroeder (2016), Historical Population Estimates for 2010 U.S. States,
      Counties and Metro/Micro Areas, 1790-2010, DRUM, http://doi.org/10.13020/D6XW2H (CC BY 4.0): county estimates for
      1790-1990 on 2010 county borders (0 = no one counted there yet; a whole number is an exact count, decimals an estimate)
  sub-est2024.csv      Census places and Connecticut towns, 2024 estimates; gaz_cousub.zip (2020 Gazetteer county
      subdivisions) puts each Connecticut town in its old county, since the 2024 county file uses planning regions
  list1_2020.xls       Census metro area delineation, March 2020 (counties in each metropolitan statistical area)
history.json: {"years": [...decennial years...], "cy": [county years], "c": {county fips: [people per cy year or null]},
  "e": {county fips: bitmask of the cy years whose count is an estimate, because borders changed}, "area": {county fips: land sq mi}, "sp": {state fips: [people per year in "years"]}, "cities": [{n, st, lat, lon,
  p: {year: people}, r: {year: rank}}], "metros": [{n, c: [county fips], p: [people per cy year]}]}
"""
import csv, io, json, os, re, sys, zipfile
import xlrd

D, OUT = sys.argv[1], sys.argv[2]
P = lambda f: os.path.join(D, f)
ST = {'AL': '01', 'AK': '02', 'AZ': '04', 'AR': '05', 'CA': '06', 'CO': '08', 'CT': '09', 'DE': '10', 'DC': '11', 'FL': '12', 'GA': '13',
      'HI': '15', 'ID': '16', 'IL': '17', 'IN': '18', 'IA': '19', 'KS': '20', 'KY': '21', 'LA': '22', 'ME': '23', 'MD': '24', 'MA': '25',
      'MI': '26', 'MN': '27', 'MS': '28', 'MO': '29', 'MT': '30', 'NE': '31', 'NV': '32', 'NH': '33', 'NJ': '34', 'NM': '35', 'NY': '36',
      'NC': '37', 'ND': '38', 'OH': '39', 'OK': '40', 'OR': '41', 'PA': '42', 'RI': '44', 'SC': '45', 'SD': '46', 'TN': '47', 'TX': '48',
      'UT': '49', 'VT': '50', 'VA': '51', 'WA': '53', 'WV': '54', 'WI': '55', 'WY': '56'}
ABBR = {v: k for k, v in ST.items()}
YEARS = [1790 + 10 * i for i in range(24)] + [2024]             # every census 1790-2020, then the 2024 estimate
CY = YEARS                                                       # county years: all of them
num = lambda s: int(s.replace(',', ''))
nint = lambda s: int(s) if (s or '').strip().isdigit() else None

# ---- counties ----
# as us-atlas draws them: renamed counties, Bedford city back in Bedford County, Valdez-Cordova not yet split
RENAME = {'46113': '46102', '02270': '02158', '51515': '51019', '02063': '02261', '02066': '02261'}
C = {}; EST = {}; STOT = {}
for line in open(P('1900-90.txt'), encoding='latin1'):
    m = re.match(r'^(\d{5})\s+((?:(?:\d+|---)\s+){10})[A-Z]{2} ', line)
    if not m: continue
    v = [int(x) if x.isdigit() else None for x in m.group(2).split()][::-1]   # file runs 1990..1900; --- = no county yet
    if m.group(1).endswith('000'): STOT[m.group(1)[:2]] = v         # its counties follow each census's own borders, so they aren't used
def put(f, y, v):
    f = RENAME.get(f, f); k = CY.index(y); C.setdefault(f, [None] * len(CY))
    if v is not None: C[f][k] = (C[f][k] or 0) + v
for r in csv.DictReader(open(P('co-est00int-tot.csv'), encoding='latin1')):
    if int(r['SUMLEV']) == 50: put(f"{int(r['STATE']):02d}{int(r['COUNTY']):03d}", 2000, nint(r['ESTIMATESBASE2000']))
for r in csv.DictReader(open(P('co-est2020-alldata.csv'), encoding='latin1')):
    if int(r['SUMLEV']) != 50: continue
    f = f"{int(r['STATE']):02d}{int(r['COUNTY']):03d}"; put(f, 2010, nint(r['CENSUS2010POP']))
    if f.startswith('09'): put(f, 2020, nint(r['POPESTIMATE2020']))
for r in csv.DictReader(open(P('co-est2024-alldata.csv'), encoding='latin1')):
    if int(r['SUMLEV']) == 50 and not r['STATE'].zfill(2) == '09': put(f"{int(r['STATE']):02d}{int(r['COUNTY']):03d}", 2020, nint(r['ESTIMATESBASE2020']))
import openpyxl                                                  # 1790-1990: Schroeder's estimates on 2010 county borders
ws = openpyxl.load_workbook(P('county2010_hist_pops.xlsx'), read_only=True)['c2010_hist_pops']
rows = ws.iter_rows(values_only=True); hd = next(rows)
for r in rows:
    d = dict(zip(hd, r))
    if not d.get('GEOID10'): continue
    for y in range(1790, 2000, 10):
        v = d.get(f'epop{y}'); f = str(d['GEOID10']).zfill(5)
        if v is None: continue
        put(f, y, round(v)); f = RENAME.get(f, f)
        if abs(v - round(v)) > 1e-6: EST[f] = EST.get(f, 0) | 1 << CY.index(y)
    if str(d['GEOID10']).zfill(5) in ('51515', '02261'): put(str(d['GEOID10']).zfill(5), 2010, d['pop2010'])   # not in the 2020 file
def gaz(z):
    f = zipfile.ZipFile(P(z)); return list(csv.DictReader(io.StringIO(f.read(f.namelist()[0]).decode('latin1')), delimiter='\t'))
for r in csv.DictReader(open(P('co-est2024-alldata.csv'), encoding='latin1')):      # 2024 estimates
    if int(r['SUMLEV']) == 50 and r['STATE'].zfill(2) != '09': put(f"{int(r['STATE']):02d}{int(r['COUNTY']):03d}", 2024, nint(r['POPESTIMATE2024']))
CTOWN = {}                                                       # Connecticut 2024: its towns summed into the old counties
for r in gaz('gaz_cousub.zip'):
    r = {k.strip(): v.strip() for k, v in r.items()}
    if r['USPS'] == 'CT': CTOWN[r['GEOID'][5:]] = r['GEOID'][:5]
SUB24 = list(csv.DictReader(open(P('sub-est2024.csv'), encoding='latin1')))
ct = {}
for r in SUB24:
    if r['SUMLEV'] == '061' and r['STATE'] == '09': c = CTOWN[r['COUSUB']]; ct[c] = ct.get(c, 0) + int(r['POPESTIMATE2024'])
for c, v in ct.items(): put(c, 2024, v)
AREA = {}
for r in gaz('gaz_county.zip'):
    r = {k.strip(): v.strip() for k, v in r.items()}; f = RENAME.get(r['GEOID'], r['GEOID']); AREA[f] = round(AREA.get(f, 0) + float(r['ALAND_SQMI']), 1)
C = {f: v for f, v in C.items() if f[:2] in ABBR and any(v)}

# ---- states: Wikipedia table for 1790-1890, county sums from 1900 ----
SP = {s: [None] * len(YEARS) for s in ABBR}
NAME2 = {}
t = json.load(open(P('wiki_statehist.json'), encoding='utf8'))['parse']['wikitext']
for tb in re.findall(r'\{\|.*?\n\|\}', t, re.S):
    hdr = [int(y) for y in re.findall(r'^!\s*(\d{4})(?!\d)', tb, re.M)]
    if not hdr: continue
    pre = next(i for i, x in enumerate(re.findall(r'^!(.*)$', tb, re.M)) if re.match(r'\s*\d{4}', x))   # name (+ admitted) columns
    for row in tb.split('\n|-')[1:]:
        m = re.search(r'\{\{flag(?:icon)?\|([^}|]+)', row)
        if not m: continue
        nm = m.group(1).replace(' (U.S. state)', '')
        cells = row.split('\n| ')
        j = next(i for i, c in enumerate(cells) if '{{flag' in c)
        vals = [re.sub(r'\{\{efn.*', '', re.sub(r'.*\|', '', c)).strip() for c in cells[j + pre:j + pre + len(hdr)]]
        for y, v in zip(hdr, vals): NAME2.setdefault(nm, {}).setdefault(y, v)     # the first table (total population) wins
SNAME = {'01': 'Alabama', '02': 'Alaska', '04': 'Arizona', '05': 'Arkansas', '06': 'California', '08': 'Colorado', '09': 'Connecticut', '10': 'Delaware',
         '11': 'District of Columbia', '12': 'Florida', '13': 'Georgia', '15': 'Hawaii', '16': 'Idaho', '17': 'Illinois', '18': 'Indiana', '19': 'Iowa',
         '20': 'Kansas', '21': 'Kentucky', '22': 'Louisiana', '23': 'Maine', '24': 'Maryland', '25': 'Massachusetts', '26': 'Michigan', '27': 'Minnesota',
         '28': 'Mississippi', '29': 'Missouri', '30': 'Montana', '31': 'Nebraska', '32': 'Nevada', '33': 'New Hampshire', '34': 'New Jersey',
         '35': 'New Mexico', '36': 'New York', '37': 'North Carolina', '38': 'North Dakota', '39': 'Ohio', '40': 'Oklahoma', '41': 'Oregon',
         '42': 'Pennsylvania', '44': 'Rhode Island', '45': 'South Carolina', '46': 'South Dakota', '47': 'Tennessee', '48': 'Texas', '49': 'Utah',
         '50': 'Vermont', '51': 'Virginia', '53': 'Washington', '54': 'West Virginia', '55': 'Wisconsin', '56': 'Wyoming'}
miss = []
for s, nm in SNAME.items():
    w = NAME2.get(nm) or NAME2.get(nm.replace('Washington', 'Washington (state)')) or {}
    if not w: miss.append(nm)
    for i, y in enumerate(YEARS):
        if y < 1900:
            v = w.get(y, ''); SP[s][i] = num(v) if re.fullmatch(r'[\d,]+', v or '') else None
        else:
            k = CY.index(y)                                     # 1900-1990 the state totals in Forstall's file, later the county sums
            SP[s][i] = STOT[s][(y - 1900) // 10] if y <= 1990 and s in STOT else (sum(C[f][k] or 0 for f in C if f[:2] == s) or None)
print('states missing in Wikipedia table:', miss)

# ---- cities ----
ALIAS = {'Nashville-Davidson': 'Nashville', 'Louisville/Jefferson County': 'Louisville', 'Lexington-Fayette': 'Lexington',
         'Athens-Clarke County': 'Athens', 'Augusta-Richmond County': 'Augusta', 'Urban Honolulu': 'Honolulu', 'Boise City': 'Boise',
         'San Buenaventura (Ventura)': 'Ventura', 'Macon-Bibb County': 'Macon', 'Anchorage municipality': 'Anchorage'}
SUF = r'\s+(city and borough|consolidated government|unified government|metropolitan government|metro government|urban county|city|town|village|borough|township|district|municipality|CDP)$'
def clean(n):
    n = re.sub(r'\s*\(balance\)', '', n.strip()); n = re.sub(r'\s*\*$', '', n).strip()
    for _ in range(2): n = re.sub(SUF, '', n)
    return ALIAS.get(n, n)
CIT = {}
FIX = {('Lynn', 'LA'): ('Lynn', 'MA'), ('Patterson', 'NJ'): ('Paterson', 'NJ')}   # typos in the 1998 tables
def cp(n, st, y, v, r=None):
    k = FIX.get((clean(n), st), (clean(n), st)); st = k[1]; c = CIT.setdefault(k, {'n': k[0], 'st': st, 'p': {}, 'r': {}})
    c['p'][y] = v
    if r: c['r'][y] = r
for i, y in enumerate(range(1790, 2000, 10)):
    for line in open(P(f'wp27_tab{i + 2:02d}.txt'), encoding='latin1'):
        m = re.match(r'^\s*(\d+)t?\s+(.+?),\s*([A-Z]{2})[ *.]+\s*([\d,]+)', line)
        if m: cp(m.group(2), m.group(3), y, num(m.group(4)), int(m.group(1)))
st = None                                                       # table 23: 1990 population of every place ever in the top 100
for line in open(P('wp27_tab23.txt'), encoding='latin1'):
    m = re.match(r'^([A-Z][A-Z .]+?)(?:\s*\(\d+\))?\s*$', line)
    if m and m.group(1).strip().title() in [x.title() for x in SNAME.values()]:
        st = ABBR[[s for s, n in SNAME.items() if n.upper() == m.group(1).strip()][0]]; continue
    m = re.match(r'^([A-Za-z][^.*]+?)[ *.]+\s+([\d,]+)\s', line)
    if m and st and (clean(m.group(1)), st) in CIT: CIT[(clean(m.group(1)), st)]['p'][1990] = num(m.group(2))
pl = {}
for r in csv.DictReader(open(P('sub-est00int.csv'), encoding='latin1')):
    if r['SUMLEV'] != '162' or r['STATE'] not in ABBR: continue
    pl[(clean(r['NAME']), ABBR[r['STATE']])] = (nint(r['ESTIMATESBASE2000']) or 0, nint(r['CENSUS2010POP']) or 0)
p24 = {}
for r in SUB24:
    if r['SUMLEV'] == '162' and r['STATE'] in ABBR:
        k = (clean(r['NAME']), ABBR[r['STATE']]); p24[k] = max(p24.get(k, 0), nint(r['POPESTIMATE2024']) or 0)
for y, j in ((2000, 0), (2010, 1)):
    for rk, (k, v) in enumerate(sorted(pl.items(), key=lambda kv: -kv[1][j])[:100], 1): cp(k[0], k[1], y, v[j], rk)
for rk, (k, v) in enumerate(sorted(p24.items(), key=lambda kv: -kv[1])[:100], 1): cp(k[0], k[1], 2024, v, rk)
W = json.load(open(P('wiki_cities.json'), encoding='utf8'))['parse']['wikitext']
wk = {}
for row in W.split('\n|-')[1:]:
    m = re.search(r'\[\[(?:[^\]|]*\|)?([^\]]+)\]\].*?\n\|\s*\[\[[^|\]]*\|([A-Z]{2})\]\].*?\{\{change\|invert=on\|(\d+)\|(\d+)\}\}.*?\{\{coord\|([\d.]+)\|N\|([\d.]+)\|W', row, re.S)
    if m: wk[(clean(m.group(1)), m.group(2))] = (int(m.group(3)), int(m.group(4)), float(m.group(5)), -float(m.group(6)))
for y, j in ((2025, 0), (2020, 1)):
    for rk, (k, v) in enumerate(sorted(wk.items(), key=lambda kv: -kv[1][j])[:100], 1): cp(k[0], k[1], y, v[j], rk)
for k, c in CIT.items():                                        # fill the later years for every city that was ever in the top 100
    if k in pl:
        c['p'].setdefault(2000, pl[k][0]); c['p'].setdefault(2010, pl[k][1])
    if k in p24: c['p'].setdefault(2024, p24[k])
    if k in wk:
        c['p'].setdefault(2025, wk[k][0]); c['p'].setdefault(2020, wk[k][1]); c['lat'], c['lon'] = wk[k][2], wk[k][3]
gp = {}
for r in gaz('gaz_place.zip'):
    r = {k.strip(): v.strip() for k, v in r.items()}; gp.setdefault((clean(r['NAME']), r['USPS']), (float(r['INTPTLAT']), float(r['INTPTLONG'])))
MAN = {('Brooklyn', 'NY'): (40.65, -73.95), ('Northern Liberties', 'PA'): (39.964, -75.142), ('Southwark', 'PA'): (39.93, -75.15),
       ('Spring Garden', 'PA'): (39.962, -75.16), ('Kensington', 'PA'): (39.98, -75.13), ('Moyamensing', 'PA'): (39.93, -75.165),
       ('Penn', 'PA'): (39.975, -75.17), ('Allegheny', 'PA'): (40.455, -80.01), ('Charlestown', 'MA'): (42.378, -71.06),
       ('Roxbury', 'MA'): (42.325, -71.085), ('Williamsburgh', 'NY'): (40.714, -73.957), ('Georgetown', 'DC'): (38.909, -77.065),
       ('Lafayette city (old)', 'LA'): (29.928, -90.08), ('Sherburne town (Nantucket)', 'MA'): (41.283, -70.1),
       ('Middleborough', 'MA'): (41.893, -70.911), ('Alexandria', 'DC'): (38.805, -77.047), ('Brooklyn', 'NY'): (40.65, -73.95), ('Southern Liberties', 'PA'): (39.93, -75.15),
       ('Washington', 'DC'): (38.9, -77.02), ('Honolulu', 'HI'): (21.31, -157.86), ('Nashville', 'TN'): (36.17, -86.78), ('Indianapolis', 'IN'): (39.77, -86.16),
       ('Louisville', 'KY'): (38.25, -85.76), ('Lexington', 'KY'): (38.04, -84.5), ('Augusta', 'GA'): (33.47, -81.97), ('Athens', 'GA'): (33.95, -83.38)}
miss = []
for k, c in CIT.items():
    if 'lat' not in c:
        ll = MAN.get(k) or gp.get(k)
        if ll: c['lat'], c['lon'] = ll
        else: miss.append(k)
print('cities without coordinates (left off the map):', miss)
cities = sorted((c for c in CIT.values() if c['r']), key=lambda c: -max(c['p'].values()))
for c in cities:
    c['p'] = {str(y): v for y, v in sorted(c['p'].items())}; c['r'] = {str(y): v for y, v in sorted(c['r'].items())}
    if 'lat' in c: c['lat'], c['lon'] = round(c['lat'], 3), round(c['lon'], 3)

# ---- today's metro areas (2020 definitions), summed from their counties for every year ----
wb = xlrd.open_workbook(P('list1_2020.xls')); sh = wb.sheet_by_index(0); M = {}
hdr = None
for i in range(sh.nrows):
    r = [str(x).strip() for x in sh.row_values(i)]
    if r[0] == 'CBSA Code': hdr = r; continue
    if not hdr or not r[0].isdigit(): continue
    d = dict(zip(hdr, r))
    if not d['Metropolitan/Micropolitan Statistical Area'].startswith('Metro'): continue
    f = d['FIPS State Code'].split('.')[0].zfill(2) + d['FIPS County Code'].split('.')[0].zfill(3)
    M.setdefault(d['CBSA Title'].replace('--', '–'), []).append(f)
metros = []
for n, cs in M.items():
    p = [sum(C.get(f, [0] * len(CY))[i] or 0 for f in cs) or None for i in range(len(CY))]
    metros.append({'n': n, 'c': sorted(cs), 'p': p})
metros = sorted(metros, key=lambda m: -(m['p'][-1] or 0))[:100]

out = {'years': YEARS, 'cy': CY, 'c': dict(sorted(C.items())), 'e': dict(sorted(EST.items())), 'area': {f: AREA[f] for f in sorted(C) if f in AREA},
       'sp': SP, 'cities': cities, 'metros': metros}
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print(f'{len(C)} counties, {len(cities)} cities, {len(metros)} metros; {os.path.getsize(OUT):,} bytes')
