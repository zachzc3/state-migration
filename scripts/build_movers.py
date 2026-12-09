"""Who moves between states: age, schooling and income of each state's residents, of the people who moved in from another
state in the past year, and of those who moved out to another state. movers.json, for the People and moves tab.
Usage: python -I build_movers.py <folder> movers.json
The folder holds American Community Survey 2024 1-year table-based summary files (Census Bureau, public domain) from
https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/1YRData/:
  acsdt1y2024-b07001.dat, b07009, b07010   geographic mobility in the past year by age / educational attainment (25 and
      older) / individual income (15 and older), for the current residence: everyone, and those who moved from a different state
  acsdt1y2024-b07401.dat, b07409, b07410   the same for the residence one year ago: those who moved to a different state
movers.json: {"year": 2024, "age": [groups], "edu": [groups], "inc": [groups],
  "s": [{"age": [[residents], [moved in], [moved out]], "edu": [...], "inc": [...]} per state, in FIPS order]}.
"""
import json, os, re, sys

D, OUT = sys.argv[1:3]
def read(t):
    with open(os.path.join(D, f'acsdt1y2024-{t}.dat'), encoding='latin1') as f:
        hd = next(f).rstrip('\n').split('|'); cols = [i for i, h in enumerate(hd) if re.fullmatch(rf'{t.upper()}_E\d+', h)]
        num = lambda x: int(x) if re.fullmatch(r'\d+', x or '') else 0
        return {v[0][9:]: [num(v[c]) for c in cols] for v in (l.rstrip('\n').split('|') for l in f) if v[0].startswith('0400000US')}
AGE = (['Under 18', '18–24', '25–34', '35–44', '45–64', '65 and older'], 16, [[1, 2], [3, 4], [5, 6], [7, 8], [9, 10, 11, 12], [13, 14, 15]])
EDU = (['No high school diploma', 'High school or GED', 'Some college or associate’s', 'Bachelor’s degree', 'Graduate degree'], 6, [[1], [2], [3], [4], [5]])
INC = (['None, a loss or under $10,000', '$10,000–24,999', '$25,000–49,999', '$50,000–74,999', '$75,000 or more'], 11, [[1, 3], [4, 5], [6, 7], [8, 9], [10]])
# groups in each table: 0 everyone, then by where they lived a year ago (or live now); "different state" is the fifth (index 4)
T = {'age': ('b07001', 'b07401', AGE), 'edu': ('b07009', 'b07409', EDU), 'inc': ('b07010', 'b07410', INC)}
R = {t: read(t) for k in T.values() for t in k[:2]}
fips = sorted(R['b07001'])
assert len(fips) == 51, len(fips)
out = {'year': 2024, 's': [{} for _ in fips]}
for k, (cur, ago, (names, per, grp)) in T.items():
    out[k] = names
    for i, f in enumerate(fips):
        a, b = R[cur][f], R[ago][f]
        pick = lambda v, g: [sum(v[g * per + j] for j in js) for js in grp]
        out['s'][i][k] = [pick(a, 0), pick(a, 4), pick(b, 4)]
        assert sum(out['s'][i][k][0]) <= a[0] + 1
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
print('ok', os.path.getsize(OUT))
