"""Other categories for the dot map: household income, schooling, age, and owning or renting, block group by block group.
Usage: python -I build_dotcats.py <pl folder> <acs folder> history.json <dots folder> <out folder>
<pl folder> holds what build_dots.py read: <st>2020.pl.zip (2020 Census Redistricting Data) and cb_2020_us_bg_500k.zip,
so the block groups come out in the same order as in <dots folder>/<metro index>.json (checked against its counts).
<acs folder> holds American Community Survey 2020-2024 5-year table-based summary files (Census Bureau, public domain):
acsdt5y2024-b19001.dat (household income), b15003 (educational attainment, 25 and older), b01001 (sex by age) and
b25003 (tenure), from https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/.
Connecticut's 2022-on block group codes use its planning regions instead of its old counties; they are matched to the
2020 codes by tract and block group number.
Writes <out>/<category>/<metro index>.json {"k": [group names], "b": [[estimate in each group] per block group]}.
"""
import csv, io, json, os, re, struct, sys, zipfile

PL, ACSD, HIST, DOTS, OUT = sys.argv[1:6]
H = json.load(open(HIST, encoding='utf8'))
CTY = {c: i for i, m in enumerate(H['metros']) for c in m['c']}
ABBR = {'01': 'al', '04': 'az', '05': 'ar', '06': 'ca', '08': 'co', '09': 'ct', '10': 'de', '11': 'dc', '12': 'fl', '13': 'ga', '15': 'hi', '16': 'id',
        '17': 'il', '18': 'in', '19': 'ia', '20': 'ks', '21': 'ky', '22': 'la', '24': 'md', '25': 'ma', '26': 'mi', '27': 'mn', '28': 'ms',
        '29': 'mo', '31': 'ne', '32': 'nv', '33': 'nh', '34': 'nj', '35': 'nm', '36': 'ny', '37': 'nc', '39': 'oh', '40': 'ok', '41': 'or',
        '42': 'pa', '44': 'ri', '45': 'sc', '47': 'tn', '48': 'tx', '49': 'ut', '51': 'va', '53': 'wa', '54': 'wv', '55': 'wi'}

# the same block groups as build_dots.py: 2020 block groups with people, in the metros' counties, with an outline
BG = {}
for s in sorted({c[:2] for c in CTY}):
    z = zipfile.ZipFile(os.path.join(PL, f'{ABBR[s]}2020.pl.zip')); want = {}
    for l in io.TextIOWrapper(z.open(f'{ABBR[s]}geo2020.pl'), encoding='latin1'):
        f = l.rstrip('\r\n').split('|')
        if f[4] == '00' and f[2] == '150' and f[9][:5] in CTY: want[f[7]] = f[9]
    for l in io.TextIOWrapper(z.open(f'{ABBR[s]}000012020.pl'), encoding='latin1'):
        f = l.rstrip('\r\n').split('|')
        if f[4] in want:
            p = [int(x) for x in f[76:87]]; BG[want[f[4]]] = [p[4], p[5], p[1], p[7] + p[8], p[6], p[9] + p[10]]
z = zipfile.ZipFile(os.path.join(PL, 'cb_2020_us_bg_500k.zip')); dbf = z.read(next(n for n in z.namelist() if n.endswith('.dbf')))
n, hl, rl = struct.unpack('<IHH', dbf[4:12]); flds, o = [], 1
for p in range(32, hl - 1, 32): flds.append((dbf[p:p + 11].split(b'\x00')[0].decode(), dbf[p + 16]))
gi = [f[0] for f in flds].index('GEOID'); go = 1 + sum(f[1] for f in flds[:gi])
SHP = {dbf[hl + i * rl + go: hl + i * rl + go + flds[gi][1]].decode().strip() for i in range(n)}

def num(v):
    try: x = float(v)
    except ValueError: return 0
    return x if x >= 0 else 0
def read(t):
    rd = csv.reader(open(os.path.join(ACSD, f'acsdt5y2024-{t}.dat'), encoding='latin1'), delimiter='|')
    hd = next(rd); cols = [i for i, h in enumerate(hd) if re.fullmatch(rf'{t.upper()}_E\d+', h)]
    return {r[0][9:]: [num(r[c]) for c in cols] for r in rd if r[0].startswith('1500000US')}
A = {t: read(t) for t in ['b19001', 'b15003', 'b01001', 'b25003']}
CTN = {}   # Connecticut: tract + block group -> the 2022-on code, when unique
for g in A['b25003']:
    if g[:2] == '09': CTN.setdefault(g[5:], []).append(g)
def acs(t, g):
    if g[:2] == '09':
        c = CTN.get(g[5:]); g = c[0] if c and len(c) == 1 else None
    return A[t].get(g) if g else None
G = lambda v, idx: [round(sum(v[i - 1] for i in grp)) for grp in idx]
AGE = lambda v: [round(sum(v[i - 1] for i in r)) for r in ([*range(3, 8), *range(27, 32)], [*range(8, 13), *range(32, 37)], [*range(13, 20), *range(37, 44)], [*range(20, 26), *range(44, 50)])]
CAT = {'inc': (['Under $25,000', '$25,000–49,999', '$50,000–99,999', '$100,000–199,999', '$200,000 or more'], 'b19001', lambda v: G(v, [range(2, 6), range(6, 11), range(11, 14), range(14, 17), [17]])),
       'edu': (['No high school diploma', 'High school or GED', 'Some college or associate’s', 'Bachelor’s degree', 'Graduate degree'], 'b15003', lambda v: G(v, [range(2, 17), [17, 18], [19, 20, 21], [22], [23, 24, 25]])),
       'age': (['Under 20', '20–34', '35–64', '65 and older'], 'b01001', AGE),
       'ten': (['Owners', 'Renters'], 'b25003', lambda v: G(v, [[2], [3]]))}
miss = {}
for mi, m in enumerate(H['metros']):
    cs = set(m['c']); ids = sorted(g for g in BG if g[:5] in cs and g in SHP and BG[g] and sum(BG[g]))
    d = json.load(open(os.path.join(DOTS, f'{mi}.json'), encoding='utf8'))
    assert d['b'] == [BG[g] for g in ids], f'block groups differ from dots/{mi}.json'
    for c, (k, t, f) in CAT.items():
        rows = []
        for g in ids:
            v = acs(t, g)
            if v is None: miss[c] = miss.get(c, 0) + 1; rows.append([0] * len(k))
            else: rows.append(f(v))
        os.makedirs(os.path.join(OUT, c), exist_ok=True)
        json.dump({'k': k, 'b': rows}, open(os.path.join(OUT, c, f'{mi}.json'), 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
    print(mi, m['n'], len(ids), 'block groups', file=sys.stderr)
print('block groups without ACS figures:', miss, file=sys.stderr)
print('total', sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs), 'bytes')
