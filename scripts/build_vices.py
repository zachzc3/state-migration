"""Vices and safety, state by state: crime, arrests, homelessness, overdoses, drinking, smoking, weight, and where
fast food, bars, liquor stores and gambling are. Every figure is a published state total or rate; nothing about any one person.
Usage: python -I build_vices.py <folder> <out vices.json>
<folder> holds:
  fbi/t5.xls, fbi/t69.xls   FBI Uniform Crime Reporting, Crime in the United States 2019, Table 5 (offenses known, by state) and
                            Table 69 (arrests by state), from https://ucr.fbi.gov/crime-in-the-u.s/2019/crime-in-the-u.s.-2019/tables/
  hud/pit2025_state.csv     HUD 2025 Point-in-Time counts by state (2007-2025-PIT-Counts-by-State.xlsb, sheet 2025, read to a
                            |-separated file), from https://www.huduser.gov/portal/datasets/ahar.html
  cdc/od.csv                CDC NCHS VSRR provisional drug overdose death counts (data.cdc.gov xkb8-kh2a)
  cdc/brfss.csv             CDC Behavioral Risk Factor Surveillance System prevalence data, 2024, overall (data.cdc.gov dttw-5yxu)
  niaaa/r124.pdf            NIAAA Surveillance Report #124, apparent per capita alcohol consumption, 2024 (Table 2)
  cbp/cbp23st.zip           Census Bureau County Business Patterns 2023, state file
  pop/pop2025.csv           Census Bureau population estimates, NST-EST2025-ALLDATA
"""
import csv, io, json, os, re, sys, zipfile
import xlrd, pypdf

D, OUT = sys.argv[1:3]
P = lambda *a: os.path.join(D, *a)
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25', '26', '27', '28',
         '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48', '49', '50', '51', '53', '54', '55', '56']
AB = 'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split()
NM = {}
pop = {}
for r in csv.DictReader(open(P('pop', 'pop2025.csv'), encoding='latin1')):
    if r['SUMLEV'] in ('010', '040') and (r['SUMLEV'] == '010' or r['STATE'] in SFIPS):
        k = 'us' if r['SUMLEV'] == '010' else r['STATE']; pop[k] = {y: int(r[f'POPESTIMATE{y}']) for y in (2023, 2024, 2025)}
        if k != 'us': NM[r['NAME'].upper()] = k
NM['DIST. OF COLUMB.'] = '11'
FA = {a: f for a, f in zip(AB, SFIPS)}
M = {}   # key -> {"us": value, "st": {fips: value}, "n": {fips: count}}
def put(k, f, v, n=None):
    m = M.setdefault(k, {'st': {}, 'n': {}})
    if f == 'us': m['us'] = v; m['nus'] = n
    else: m['st'][f] = v; m['n'][f] = n

# FBI 2019: estimated offenses and rates, state totals
s = xlrd.open_workbook(P('fbi', 't5.xls')).sheet_by_index(0); cur = None
OFF = ['vio', 'mur', 'rape', 'rob', 'agg', 'prop', 'burg', 'larc', 'mvt']
tot = {k: 0 for k in OFF}; tpop = 0
for r in range(4, s.nrows):
    a = s.row_values(r)
    if a[0].strip(): cur = NM.get(re.sub(r'\d+$', '', a[0].strip()).strip())
    if a[1] in ('State Total', 'Total') and cur and cur not in M.get('c_vio', {}).get('st', {}):
        cnt = a[4:13]; rate = s.row_values(r + 1)[4:13]; tpop += a[3]
        for k, c, x in zip(OFF, cnt, rate): put('c_' + k, cur, round(x, 1), int(c)); tot[k] += c
for k in OFF: put('c_' + k, 'us', round(tot[k] / tpop * 1e5, 1), int(tot[k]))
pop19 = {f: M['c_vio']['n'][f] / M['c_vio']['st'][f] * 1e5 for f in M['c_vio']['st']}   # 2019 population, from the count and rate

# FBI 2019 arrests: only the agencies that sent figures, so the rate is per resident of the area those agencies cover
s = xlrd.open_workbook(P('fbi', 't69.xls')).sheet_by_index(0); hd = [str(x) for x in s.row_values(3)]
col = lambda pat: next(i for i, h in enumerate(hd) if re.search(pat, h, re.S))
AR = {'dui': col(r'Driving'), 'drug': col(r'Drug'), 'pros': col(r'Prostitution'), 'gamb': col(r'^Gambling'), 'liq': col(r'Liquor'),
      'drunk': col(r'Drunkenness'), 'vio': col(r'^Violent'), 'all': col(r'^Total')}
cp, ca = col(r'estimated'), col(r'agencies'); ta = {k: 0 for k in AR}; tc = 0; cov = {}
for r in range(4, s.nrows - 1):
    a, b = s.row_values(r), s.row_values(r + 1)
    if a[0].strip() and a[1] == 'Under 18' and b[1] == 'Total all ages':
        f = NM.get(re.sub(r'\d+$', '', a[0].strip()).strip())
        if not f: continue
        c = a[cp]; cov[f] = [round(c / pop19[f], 3), int(a[ca])]; tc += c
        for k, i in AR.items():
            put('a_' + k, f, round(b[i] / c * 1e5, 1) if c / pop19[f] >= .25 else None, int(b[i])); ta[k] += b[i]
for k in AR: put('a_' + k, 'us', round(ta[k] / tc * 1e5, 1), int(ta[k]))

# HUD 2025 Point-in-Time count (one night in January 2025)
hp = {}
for r in csv.DictReader(open(P('hud', 'pit2025_state.csv'), encoding='utf8'), delimiter='|'):
    f = 'us' if r['State'] == 'Total' else FA.get(r['State'])
    if not f: continue
    o, un, ch = int(r['Overall Homeless']), int(r['Unsheltered Homeless']), int(r['Overall Chronically Homeless'])
    fam, kid, vet = int(r['Overall Homeless People in Families']), int(r['Overall Homeless - Under 18']), int(r['Overall Homeless Veterans'])
    p = pop[f][2025] if f != 'us' else sum(pop[x][2025] for x in SFIPS)   # the U.S. count here leaves out Puerto Rico and the territories
    if f == 'us': o -= 2060 + 861 + 311; un -= 1582 + 779 + 241   # PR, Guam, Virgin Islands
    put('h_all', f, round(o / p * 1e4, 1), o); put('h_un', f, round(un / p * 1e4, 1), un); put('h_unsh', f, round(un / o, 3), un)
    put('h_chr', f, round(ch / o, 3), ch); put('h_fam', f, round(fam / o, 3), fam); put('h_vet', f, round(vet / o, 3), vet)

# CDC drug overdose deaths, 12 months ending December 2025 (predicted, adjusting for reports still coming in)
od = {}
for r in csv.DictReader(open(P('cdc', 'od.csv'), encoding='utf8')):
    if r['Indicator'] == 'Number of Drug Overdose Deaths' and r['Year'] == '2025' and r['Month'] == 'December':
        v = r['Predicted Value'] or r['Data Value']
        od[r['State']] = float(v.replace(',', '')) if v else None
od['NY'] = (od.get('NY') or 0) + (od.get('YC') or 0)   # CDC lists New York City apart from the rest of the state
for a, f in [*FA.items(), ('US', 'us')]:
    n = od.get(a); p = pop[f][2025] if f != 'us' else pop['us'][2025]
    put('od', f, round(n / p * 1e5, 1) if n else None, round(n) if n else None)

# CDC BRFSS 2024: share of adults
BR = {'ob': ('_BMI5CAT', 'Obese (BMI 30.0 - 99.8)'), 'ow': ('_BMI5CAT', 'Overweight (BMI 25.0-29.9)'), 'drk': ('DRNKANY6', 'Yes'),
      'bin': ('_RFBING6', 'Yes'), 'hvy': ('_RFDRHV9', 'Meet criteria for heavy drinking'), 'smk': ('_RFSMOK3', 'Yes'),
      'ecig': ('_CURECI3', 'Current E-cigarette user'), 'inact': ('_TOTINDA', 'No')}
for r in csv.DictReader(open(P('cdc', 'brfss.csv'), encoding='utf8')):
    for k, (q, a) in BR.items():
        if r['questionid'] == q and r['response'] == a and r['data_value']:
            f = 'us' if r['locationabbr'] == 'US' else FA.get(r['locationabbr'])
            if f: put('b_' + k, f, round(float(r['data_value']) / 100, 3))

# NIAAA: gallons of pure alcohol per person 14 and older, 2024
t = ''.join(p.extract_text() for p in pypdf.PdfReader(P('niaaa', 'r124.pdf')).pages[14:18])
for m in re.finditer(r'^([A-Z][A-Za-z. ]+?)[ .]*\s+((?:[\d,]+\.?\d*\s+){10}[\d,]+\.?\d*)(?:\s+\d+|\s+\.)?\s*$', t, re.M):
    name = m.group(1).strip().rstrip('.').strip(); x = [float(v.replace(',', '')) for v in m.group(2).split()]
    f = 'us' if name == 'U.S. total' else NM.get(name.upper()) or NM.get(name.upper() + '.')
    if f and f not in M.get('alc', {}).get('st', {}):
        put('alc', f, x[10]); put('alc_beer', f, x[2]); put('alc_wine', f, x[5]); put('alc_spir', f, x[8])

# Census County Business Patterns 2023: places per 100,000 people, and gambling jobs
CB = {'ff': '722513', 'bar': '722410', 'liq': '4453//', 'full': '722511'}
z = zipfile.ZipFile(P('cbp', 'cbp23st.zip')); cb = {}
for r in csv.DictReader(io.TextIOWrapper(z.open('cbp23st.txt'), encoding='latin1')):
    if r['lfo'] == '-' and r['naics'] in (*CB.values(), '7132//', '721120'): cb[(r['fipstate'], r['naics'])] = (int(r['est']), int(r['emp']))
for f in [*SFIPS, 'us']:
    fs = SFIPS if f == 'us' else [f]; p = pop[f][2023] if f != 'us' else sum(pop[x][2023] for x in SFIPS)
    for k, n in CB.items():
        e = sum(cb.get((x, n), (0, 0))[0] for x in fs); put('p_' + k, f, round(e / p * 1e5, 1), e)
    g = sum(cb.get((x, '7132//'), (0, 0))[1] + cb.get((x, '721120'), (0, 0))[1] for x in fs)
    put('p_gamb', f, round(g / p * 1e5, 1), g)

# State law, as of mid-2026 (compiled from state statutes; check current law before relying on it)
MJ = {'Recreational': 'AK AZ CA CO CT DE IL ME MD MA MI MN MO MT NV NJ NM NY OH OR RI VT VA WA DC',
      'Medical': 'AL AR FL HI KY LA MS NH ND OK PA SD UT WV NE',
      'Low-THC or CBD only': 'GA TX IA IN NC SC TN WI WY',
      'No program': 'ID KS'}
SB = {'Online and in person': 'AZ AR CO CT DE DC FL IL IN IA KS KY LA ME MD MA MI MO MT NV NH NJ NY NC OH OR PA RI TN VT VA WV WY',
      'In person only': 'MS NE NM ND SD WA WI',
      'Not legal': 'AL AK CA GA HI ID MN OK SC TX UT'}
law = {}
for k, d in (('mj', MJ), ('sb', SB)):
    cats = list(d); law[k] = {'k': cats, 'st': {FA[a]: i for i, c in enumerate(cats) for a in d[c].split()}}
    assert sorted(law[k]['st']) == sorted(SFIPS), (k, set(SFIPS) - set(law[k]['st']))
out = {'m': {k: {'us': v.get('us'), 'nus': v.get('nus'), 'st': [v['st'].get(f) for f in SFIPS], 'n': [v['n'].get(f) for f in SFIPS]} for k, v in M.items()},
       'cov': [cov.get(f) for f in SFIPS], 'law': {k: {'k': v['k'], 'st': [v['st'][f] for f in SFIPS]} for k, v in law.items()}}
for k, v in out['m'].items():
    miss = [AB[i] for i, x in enumerate(v['st']) if x is None]
    if miss: print(k, 'missing', miss, file=sys.stderr)
    if not any(v['n']): del v['n']
    if v.get('nus') is None: v.pop('nus', None)
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'))
print(len(out['m']), 'measures,', os.path.getsize(OUT), 'bytes')
