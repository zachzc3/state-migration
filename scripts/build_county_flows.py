"""County-to-county moves from the IRS Statistics of Income migration data (public domain), one file per state:
countyflows/<state FIPS>.json, for the People and moves tab.
Usage: python -I build_county_flows.py <countyinflowYYZZ.csv> <countyoutflowYYZZ.csv> <out folder>
From https://www.irs.gov/statistics/soi-tax-stats-migration-data (here 2023-24: where tax filers lived when they filed for
2023 against 2024). Counts are people on the returns (n2: filers and their dependents) and adjusted gross income in $1,000s.
The IRS lists a county pair only when at least 20 returns moved; smaller moves are in the county's totals but not by place.
<out>/<st>.json: {"y": "2023-24", "c": {county FIPS: {"n": name, "t": [people in, people out, people who stayed, AGI in,
  AGI out, AGI of those who stayed], "i": [[origin FIPS, people, AGI], ...], "o": [[destination FIPS, people, AGI], ...]}}}
for every county in the state. Moves from or to abroad are left out.
"""
import csv, json, os, sys

INF, OUTF, OUT = sys.argv[1:4]
def rows(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f): yield r
num = lambda x: int(x) if x and x.lstrip('-').isdigit() and int(x) >= 0 else 0
C = {}
def rec(f):
    return C.setdefault(f, {'n': '', 't': [0, 0, 0, 0, 0, 0], 'i': [], 'o': []})
for r in rows(INF):
    d = r['y2_statefips'] + r['y2_countyfips']; os_, oc = r['y1_statefips'], r['y1_countyfips']; n2, agi = num(r['n2']), num(r['agi'])
    if r['y2_statefips'] > '56': continue
    c = rec(d)
    if os_ == '97' and oc == '000': c['t'][0] = n2; c['t'][3] = agi
    elif os_ + oc == d: c["t"][2] = n2; c["t"][5] = agi; c["n"] = r["y1_countyname"].replace(" Non-migrants", "")
    elif os_ <= '56' and oc != '000': c['i'].append([os_ + oc, n2, agi])
for r in rows(OUTF):
    o = r['y1_statefips'] + r['y1_countyfips']; ds, dc = r['y2_statefips'], r['y2_countyfips']; n2, agi = num(r['n2']), num(r['agi'])
    if r['y1_statefips'] > '56': continue
    c = rec(o)
    if ds == '97' and dc == '000': c['t'][1] = n2; c['t'][4] = agi
    elif ds + dc == o: c['n'] = c['n'] or r['y2_countyname']
    elif ds <= '56' and dc != '000': c['o'].append([ds + dc, n2, agi])
os.makedirs(OUT, exist_ok=True); by = {}
for f, c in C.items():
    c['i'].sort(key=lambda x: -x[1]); c['o'].sort(key=lambda x: -x[1]); by.setdefault(f[:2], {})[f] = c
for st, cs in by.items():
    json.dump({'y': '2023-24', 'c': cs}, open(os.path.join(OUT, f'{st}.json'), 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
print(len(C), 'counties in', len(by), 'states')
