"""Health and life expectancy by state, from CDC NCHS open datasets (public domain).
Usage: python -I build_health.py <folder of CDC CSVs> econ.json health.json
Reads:
  le_2018.csv (a5a8-jsrq), le_2019.csv (ncvk-7amm), le_2020.csv (ss2j-8ajj), le_2021.csv (it4f-frdc)
  us_le.csv (w9j2-ggv5, U.S. historical life expectancy 1900-2018)
  leading_causes.csv (bi63-dtpu, NCHS Leading Causes of Death by State, age-adjusted rate per 100k, 1999-2017)
Writes health.json.
"""
import csv, json, os, sys

D, ECON, OUT = sys.argv[1:4]
ST = ['Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado', 'Connecticut', 'Delaware', 'District of Columbia',
      'Florida', 'Georgia', 'Hawaii', 'Idaho', 'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana', 'Maine',
      'Maryland', 'Massachusetts', 'Michigan', 'Minnesota', 'Mississippi', 'Missouri', 'Montana', 'Nebraska', 'Nevada',
      'New Hampshire', 'New Jersey', 'New Mexico', 'New York', 'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma', 'Oregon',
      'Pennsylvania', 'Rhode Island', 'South Carolina', 'South Dakota', 'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia',
      'Washington', 'West Virginia', 'Wisconsin', 'Wyoming']
IDX = {s.lower(): i for i, s in enumerate(ST)}

# 1. State life expectancy 2018-2021
ley = [2018, 2019, 2020, 2021]
le_us = {'T': [None]*4, 'M': [None]*4, 'F': [None]*4}
le_st = [{'T': [None]*4, 'M': [None]*4, 'F': [None]*4} for _ in ST]
sex_map = {'total': 'T', 'both sexes': 'T', 'male': 'M', 'female': 'F'}

for yi, yr in enumerate(ley):
    p = os.path.join(D, f'le_{yr}.csv')
    for r in csv.DictReader(open(p, encoding='utf-8-sig')):
        st = (r.get('state') or r.get('area') or '').strip()
        sx = sex_map.get((r.get('sex') or '').strip().lower())
        val = r.get('leb') or r.get('le') or ''
        if not sx or not val:
            continue
        v = round(float(val), 1)
        if st.lower() in ('united states', 'us', 'u.s.'):
            le_us[sx][yi] = v
        else:
            i = IDX.get(st.lower())
            if i is not None:
                le_st[i][sx][yi] = v

# Fill any missing U.S. summary year (2021 state table omits the U.S. row) using population-weighted state average from econ.json
E = json.load(open(ECON, encoding='utf8'))
for yi, yr in enumerate(ley):
    if le_us['T'][yi] is None and yr in E['iy']:
        ki = E['iy'].index(yr)
        pops = [E['s'][i]['pop'][ki] for i in range(51)]
        for sx in ('T', 'M', 'F'):
            vals = [le_st[i][sx][yi] for i in range(51)]
            if all(v is not None for v in vals):
                le_us[sx][yi] = round(sum(v * p for v, p in zip(vals, pops)) / sum(pops), 1)
print("US LE 2018-2021:", le_us)
for yi, yr in enumerate(ley):
    miss = [ST[i] for i in range(51) if le_st[i]['T'][yi] is None]
    if miss:
        print(f"LE {yr} missing:", miss)

# 2. Historical U.S. life expectancy 1900-2024 (by sex and by race/Hispanic origin)
# From us_le.csv (1900-2018: All Races, White, Black) + nvsr/nvsr_2019_2024.json (NCHS NVSR 70-19 through 75-05, 2019-2024)
hist_by_yr = {}
for r in csv.DictReader(open(os.path.join(D, 'us_le.csv'), encoding='utf-8-sig')):
    rc = r.get('race')
    sx = sex_map.get((r.get('sex') or '').strip().lower())
    if not sx or not r.get('average_life_expectancy'):
        continue
    yr = int(r['year'])
    v = round(float(r['average_life_expectancy']), 1)
    d = hist_by_yr.setdefault(yr, {})
    if rc == 'All Races':
        d[sx] = v
    elif rc == 'White' and sx == 'T':
        d['W'] = v
    elif rc == 'Black' and sx == 'T':
        d['B'] = v

nvsr_p = os.path.join(D, 'nvsr', 'nvsr_2019_2024.json')
if os.path.exists(nvsr_p):
    nvsr = json.load(open(nvsr_p, encoding='utf8'))
    for y_s, vals in nvsr.items():
        d = hist_by_yr.setdefault(int(y_s), {})
        for k, v in vals.items():
            if v is not None:
                d[k] = round(float(v), 1)
else:
    for yi, yr in enumerate(ley):
        if le_us['T'][yi] is not None:
            hist_by_yr.setdefault(yr, {}).update({'T': le_us['T'][yi], 'M': le_us['M'][yi], 'F': le_us['F'][yi]})

# [year, T, M, F, W, B, H, A, N]
us_hist = [[yr, d.get('T'), d.get('M'), d.get('F'), d.get('W'), d.get('B'), d.get('H'), d.get('A'), d.get('N')]
           for yr, d in sorted(hist_by_yr.items()) if d.get('T') is not None]

# 3. Leading causes of death by state (NCHS bi63-dtpu, age-adjusted death rate per 100k, latest year 2017 + 1999 comparison)
CAUSES = ['Heart disease', 'Cancer', 'Unintentional injuries', 'CLRD', 'Stroke', "Alzheimer's disease", 'Diabetes', 'Influenza and pneumonia', 'Kidney disease', 'Suicide']
CLAB = ['Heart disease', 'Cancer', 'Accidents & overdoses', 'Chronic lower respiratory', 'Stroke', "Alzheimer's disease", 'Diabetes', 'Flu & pneumonia', 'Kidney disease', 'Suicide']
lc_2017 = {c: {'us': None, 'st': [None]*51} for c in CAUSES}
lc_all = {'us': {}, 'st': [{} for _ in ST]}
for r in csv.DictReader(open(os.path.join(D, 'leading_causes.csv'), encoding='utf-8-sig')):
    yr = int(r['year'])
    c = r['cause_name']
    st = r['state'].strip()
    aadr = round(float(r['aadr']), 1) if r.get('aadr') else None
    if aadr is None:
        continue
    if c == 'All causes' and yr in (1999, 2005, 2010, 2015, 2017):
        if st == 'United States':
            lc_all['us'][yr] = aadr
        elif st.lower() in IDX:
            lc_all['st'][IDX[st.lower()]][yr] = aadr
    if yr == 2017 and c in lc_2017:
        if st == 'United States':
            lc_2017[c]['us'] = aadr
        elif st.lower() in IDX:
            lc_2017[c]['st'][IDX[st.lower()]] = aadr

out = {
    'ley': ley,
    'le': {'us': le_us, 'st': le_st},
    'us_hist': us_hist,
    'ck': CLAB,
    'lc': [lc_2017[c] for c in CAUSES],
    'aadr17': {'us': lc_all['us'].get(2017), 'st': [d.get(2017) for d in lc_all['st']]},
    'aadr99': {'us': lc_all['us'].get(1999), 'st': [d.get(1999) for d in lc_all['st']]},
}
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'))
print(f"Wrote {OUT}: {os.path.getsize(OUT):,} bytes; us_hist {us_hist[0][0]}-{us_hist[-1][0]} ({len(us_hist)} yrs)")
