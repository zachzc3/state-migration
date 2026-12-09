"""Where each state's residents were born, by age: births_age.json, for the People and moves tab.
Usage: python -I build_births_age.py <acsdt1y2024-b06001.dat> births_age.json
Source: American Community Survey 2024 1-year, table B06001 (place of birth by age in the United States), table-based
summary file (Census Bureau, public domain), from
https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/1YRData/acsdt1y2024-b06001.dat
births_age.json: {"year": 2024, "ages": [age group names], "k": [birthplace groups],
  "s": [[[people in each birthplace group] per age group] per state, in FIPS order: the site's 51]}.
Birthplace groups: born in the state of residence (B06001 E013-E024), in another state (E025-E036), a U.S. citizen born
outside the U.S. (Puerto Rico, the territories, or abroad to American parents: E037-E048), and born abroad (E049-E060).
"""
import json, re, sys

SRC, OUT = sys.argv[1:3]
AGES = ['Under 18', '18–24', '25–34', '35–44', '45–64', '65 and older']
GRP = [[0, 1], [2], [3], [4], [5, 6, 7, 8], [9, 10]]   # B06001's 11 age groups: <5, 5-17, 18-24, 25-34, 35-44, 45-54, 55-59, 60-61, 62-64, 65-74, 75+
rows = {}
with open(SRC, encoding='latin1') as f:
    hd = next(f).rstrip('\n').split('|')
    for l in f:
        v = l.rstrip('\n').split('|')
        if v[0].startswith('0400000US') and v[0][9:] < '57': rows[v[0][9:]] = v
num = lambda x: int(x) if re.fullmatch(r'\d+', x or '') else 0
out = []
for fips in sorted(rows):
    v = rows[fips]; g = lambda e: num(v[hd.index(f'B06001_E{e:03d}')])
    blocks = [[g(start + 1 + a) for a in range(11)] for start in (13, 25, 37, 49)]   # each birthplace group: total, then its 11 ages
    out.append([[sum(b[i] for i in grp) for b in blocks] for grp in GRP])
assert len(out) == 51, len(out)
json.dump({'year': 2024, 'ages': AGES, 'k': ['Born in the state', 'Born in another state', 'U.S. citizen born outside the U.S.', 'Born abroad'], 's': out},
          open(OUT, 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
print('ok', len(out))
