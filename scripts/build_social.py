"""Sex and age, education, household income, race and Hispanic origin, and religion for the "People" tab.
Usage: python -I build_social.py <folder> <religion folder> history.json <out folder>
<folder> holds, from https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/ (Census Bureau
American Community Survey 2020-2024 5-year estimates, public domain):
  data/5YRData/acsdt5y2024-<table>.dat for b01001 (sex by age), b01002 (median age), b15003 (educational attainment,
  25 and older), b19001 (household income), b19013 (median household income), b03002 (Hispanic or Latino origin by race),
  and for the Family tab b12001 (marital status by sex, 15 and older), b11005 (households by presence of people under
  18), b09001 (people under 18), b09019 (relationship to householder: spouses and partners, opposite- and same-sex),
  b13016 (women 15 to 50 by births in the past 12 months, by age), b13002 (the same by marital status), and, for the U.S.
  and states only, b12007 (median age at first marriage) and b11009 (coupled households by type);
  gaz_cousub.zip (Census 2020 Gazetteer county subdivisions), to sum Connecticut's towns into its old counties.
<religion folder> holds the Pew Research Center 2023-24 Religious Landscape Study pages, saved as us.html,
  state-<slug>.html and metro-<slug>.html from https://www.pewresearch.org/religious-landscape-study/ (its state/<slug>/
  and metro-area/<slug>/ pages); only the published percentages are kept.
Writes <out>/social.json {"us": S, "st": {state FIPS: S}, "mt": [S per metro in history.json], "rel": {"us": R,
"st": {FIPS: R}, "mt": {metro index: R}}} and <out>/social_cty.json {"f": [county FIPS], "s": [S]}, where
S = [men, women, men by age (18 five-year groups, 85+ last), women by age, median age, adults 25+ by education (less
than high school, high school or GED, some college, associate's, bachelor's, graduate), households by income (16 Census
brackets), median household income, people by race and Hispanic origin (White, Black, Hispanic or Latino, Asian or
Pacific Islander, American Indian or Alaska Native, other or two or more; all but Hispanic are non-Hispanic)];
a metro's (or summed Connecticut county's) medians are interpolated from its groups, the others are as published.
Also writes <out>/family.json {"us": Fm, "st": {FIPS: Fm}, "mt": [Fm per metro], "x": {"us": X, "st": {FIPS: X}}} and
<out>/family_cty.json {"f": [county FIPS], "s": [Fm]}, where Fm = [men 15+ never married, now married (not separated),
separated, widowed, divorced, the same five for women, households, households with someone under 18, of which
married-couple, single father, single mother, people under 18, opposite-sex spouses, same-sex spouses, opposite-sex
unmarried partners, same-sex unmarried partners, births in the past 12 months to women 15-19, 20-24, 25-29, 30-34,
35-39, 40-44 and 45-50, women in the same seven age groups, births to unmarried women] (all counts), and X = [median
age at first marriage, men, women; same-sex married couples, two men, two women; same-sex cohabiting couples, two men,
two women; opposite-sex married couples; opposite-sex cohabiting couples].
R = [[tradition, percent, [[family, percent], ...]], ...] for adults, from Pew.
"""
import csv, html, io, json, os, re, sys, zipfile

D, REL, HIST, OUT = sys.argv[1:5]
H = json.load(open(HIST, encoding='utf8'))
AGE = [[0], [1], [2], [3, 4], [5, 6, 7], [8], [9], [10], [11], [12], [13], [14], [15, 16], [17, 18], [19], [20], [21], [22]]
EDU = [range(2, 17), [17, 18], [19, 20], [21], [22], [23, 24, 25]]
RACE = [[3], [4], [12], [6, 7], [5], [8, 9]]
INC = [0, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 75, 100, 125, 150, 200]   # bracket floors, $1,000s

REMAP = {'46113': '46102', '02270': '02158', '51515': '51019', '02063': '02261', '02066': '02261'}
z = zipfile.ZipFile(os.path.join(D, 'gaz_cousub.zip'))
CTOWN = {}
for r in csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode('latin1')), delimiter='\t'):
    r = {k.strip(): v.strip() for k, v in r.items()}
    if r['USPS'] == 'CT': CTOWN[r['GEOID'][5:]] = r['GEOID'][:5]
def county(g):
    if g.startswith('0600000US09'): return CTOWN.get(g[-5:])
    if not g.startswith('0500000US'): return None
    f = REMAP.get(g[9:], g[9:])
    return None if f[:2] == '72' or f[:2] == '09' and f[2] == '1' else f
def key(g):    # the geographies kept: the U.S., states, counties (Connecticut's from its towns)
    if g == '0100000US': return 'us'
    if g.startswith('0400000US') and g[9:] != '72': return 's' + g[9:]
    c = county(g)
    return 'c' + c if c else None

def num(v):
    try: x = float(v)
    except ValueError: return None
    return x if x >= 0 else None   # the Census Bureau marks missing figures with negative codes
def read(t):   # table -> {key: [E001, E002, ...]}, summing Connecticut's towns
    rd = csv.reader(open(os.path.join(D, f'acsdt5y2024-{t}.dat'), encoding='latin1'), delimiter='|')
    hd = next(rd); cols = [i for i, h in enumerate(hd) if re.fullmatch(rf'{t.upper()}_E\d+', h)]
    out, ct = {}, set()
    for r in rd:
        k = key(r[0])
        if not k: continue
        v = [num(r[c]) for c in cols]
        if r[0].startswith('0600000US09'):
            ct.add(k); o = out.setdefault(k, [0] * len(v)); out[k] = [a + (b or 0) for a, b in zip(o, v)]
        else: out[k] = v
    return out, ct
T = {t: read(t) for t in ['b01001', 'b01002', 'b15003', 'b19001', 'b19013', 'b03002', 'b12001', 'b11005', 'b09001', 'b09019', 'b13016', 'b13002', 'b12007', 'b11009']}
CT = T['b01001'][1]   # summed Connecticut counties: their medians are interpolated

def median(counts, floors, top):   # linear interpolation inside the bracket holding the middle
    n = sum(counts)
    if not n: return None
    half, run = n / 2, 0
    for i, c in enumerate(counts):
        if run + c >= half and c:
            lo = floors[i]; hi = floors[i + 1] if i + 1 < len(floors) else top
            return lo + (hi - lo) * (half - run) / c
        run += c
    return floors[-1]
AGEF = [5 * i for i in range(18)]
def S(k=None, parts=None):   # one geography, or the sum of several
    ks = [k] if k else parts
    def tot(t, idx):
        return sum((T[t][0].get(q) or [0] * 60)[i] or 0 for q in ks for i in idx)
    b = lambda t, groups: [round(tot(t, [i - 1 for i in g])) for g in groups]
    men, women = round(tot('b01001', [1])), round(tot('b01001', [25]))
    am = [round(tot('b01001', [2 + i for i in g])) for g in AGE]
    af = [round(tot('b01001', [26 + i for i in g])) for g in AGE]
    edu = b('b15003', EDU); inc = b('b19001', [[i] for i in range(2, 18)]); race = b('b03002', RACE)
    if k and k not in CT:
        ma = (T['b01002'][0].get(k) or [None])[0]; mi = (T['b19013'][0].get(k) or [None])[0]
    else: ma = mi = None
    if ma is None: ma = median([a + b for a, b in zip(am, af)], AGEF, 95)
    if mi is None:
        m = median(inc, INC, 300); mi = m * 1000 if m is not None else None
    return [men, women, *am, *af, round(ma, 1) if ma is not None else None, *edu, *inc, round(mi) if mi is not None else None, *race]

def FAM(k=None, parts=None):   # the Family tab's counts for one geography, or the sum of several
    ks = [k] if k else parts
    def e(t, *idx): return round(sum((T[t][0].get(q) or [0] * 60)[i - 1] or 0 for q in ks for i in idx))
    mar = lambda o: [e('b12001', o + 3), e('b12001', o + 4) - e('b12001', o + 7), e('b12001', o + 7), e('b12001', o + 9), e('b12001', o + 10)]
    return [*mar(0), *mar(9), e('b11005', 1), e('b11005', 2), e('b11005', 4), e('b11005', 6), e('b11005', 7), e('b09001', 1),
            *[e('b09019', i) for i in (10, 11, 12, 13)], *[e('b13016', 3 + i) for i in range(7)],
            *[e('b13016', 3 + i, 11 + i) for i in range(7)], e('b13002', 7)]
def X(k):
    a = T['b12007'][0].get(k) or [None, None]; b = T['b11009'][0].get(k)
    return [a[0], a[1], *([round(b[i - 1] or 0) for i in (5, 6, 10, 11, 3, 8)] if b else [None] * 6)]

# ---- religion, Pew Research Center 2023-24 Religious Landscape Study
def pew(path):
    s = html.unescape(open(path, encoding='utf8').read())
    def arr(i):
        d = 0
        for j in range(i, len(s)):
            if s[j] == '[': d += 1
            elif s[j] == ']':
                d -= 1
                if d == 0: return json.loads(s[i:j + 1])
    out = []
    for m in re.finditer(r'"traditionHeading":"([^"]+)".{0,300}?"traditionPercentage":(\d+)', s):
        t = arr(s.find('"treeData":', m.end()) + 11)
        fam = [[n['label'], float(n['percent']['population'])] for n in t if n.get('percent') and n['percent'].get('population') not in (None, '')]
        out.append([{'Christians': 'Christian', 'Other religions': 'Other religions', 'Religiously unaffiliated': 'No religion'}.get(m.group(1), m.group(1)), int(m.group(2)), fam])
    return out
FIPS = {'alabama': '01', 'alaska': '02', 'arizona': '04', 'arkansas': '05', 'california': '06', 'colorado': '08', 'connecticut': '09', 'delaware': '10',
        'district-of-columbia': '11', 'florida': '12', 'georgia': '13', 'hawaii': '15', 'idaho': '16', 'illinois': '17', 'indiana': '18', 'iowa': '19',
        'kansas': '20', 'kentucky': '21', 'louisiana': '22', 'maine': '23', 'maryland': '24', 'massachusetts': '25', 'michigan': '26', 'minnesota': '27',
        'mississippi': '28', 'missouri': '29', 'montana': '30', 'nebraska': '31', 'nevada': '32', 'new-hampshire': '33', 'new-jersey': '34',
        'new-mexico': '35', 'new-york': '36', 'north-carolina': '37', 'north-dakota': '38', 'ohio': '39', 'oklahoma': '40', 'oregon': '41',
        'pennsylvania': '42', 'rhode-island': '44', 'south-carolina': '45', 'south-dakota': '46', 'tennessee': '47', 'texas': '48', 'utah': '49',
        'vermont': '50', 'virginia': '51', 'washington': '53', 'west-virginia': '54', 'wisconsin': '55', 'wyoming': '56'}
PEWM = {'new-york-city-ny': 'New York-Newark', 'washington-dc': 'Washington-Arlington', 'riverside-ca': 'Riverside-San Bernardino',
        'san-francisco-ca': 'San Francisco-Oakland', 'tampa-fl': 'Tampa-St. Petersburg', 'miami-fl': 'Miami-Fort Lauderdale',
        'honolulu-hi': 'Urban Honolulu', 'dallas-fort-worth-tx': 'Dallas-Fort Worth', 'portland-vancouver-or-wa': 'Portland-Vancouver',
        'providence-warwick-ri-ma': 'Providence-Warwick', 'minneapolis-st-paul-mn': 'Minneapolis-St. Paul'}
rel = {'us': pew(os.path.join(REL, 'us.html')), 'st': {}, 'mt': {}}
for f in sorted(os.listdir(REL)):
    m = re.fullmatch(r'(state|metro)-(.+)\.html', f)
    if not m: continue
    r = pew(os.path.join(REL, f))
    if not r: print('no data', f, file=sys.stderr); continue
    if m[1] == 'state': rel['st'][FIPS[m[2]]] = r
    else:
        pre = PEWM.get(m[2]) or m[2].rsplit('-', 1)[0].replace('-', ' ').title().replace('St ', 'St. ')
        hit = [i for i, x in enumerate(H['metros']) if x['n'].startswith(pre)]
        if len(hit) == 1: rel['mt'][hit[0]] = r
        else: print('no metro for', f, pre, hit, file=sys.stderr)

cty = sorted(k[1:] for k in T['b01001'][0] if k[0] == 'c')
out = {'y': '2020–2024', 'us': S('us'), 'st': {k[1:]: S(k) for k in sorted(T['b01001'][0]) if k[0] == 's'},
       'mt': [S(parts=['c' + c for c in m['c'] if 'c' + c in T['b01001'][0]]) for m in H['metros']], 'rel': rel}
os.makedirs(OUT, exist_ok=True)
json.dump(out, open(os.path.join(OUT, 'social.json'), 'w'), separators=(',', ':'))
json.dump({'f': cty, 's': [S('c' + c) for c in cty]}, open(os.path.join(OUT, 'social_cty.json'), 'w'), separators=(',', ':'))
print('U.S.:', out['us'][:2], 'median age', out['us'][38], 'median income', out['us'][61], file=sys.stderr)
print(len(out['st']), 'states,', len(cty), 'counties,', len(rel['st']), 'states and', len(rel['mt']), 'metros with religion', file=sys.stderr)
fam = {'us': FAM('us'), 'st': {k[1:]: FAM(k) for k in sorted(T['b01001'][0]) if k[0] == 's'},
       'mt': [FAM(parts=['c' + c for c in m['c'] if 'c' + c in T['b01001'][0]]) for m in H['metros']],
       'x': {'us': X('us'), 'st': {k[1:]: X(k) for k in sorted(T['b01001'][0]) if k[0] == 's'}}}
json.dump(fam, open(os.path.join(OUT, 'family.json'), 'w'), separators=(',', ':'))
json.dump({'f': cty, 's': [FAM('c' + c) for c in cty]}, open(os.path.join(OUT, 'family_cty.json'), 'w'), separators=(',', ':'))
print('U.S. family:', fam['us'], fam['x']['us'], file=sys.stderr)
for f in ('social.json', 'social_cty.json', 'family.json', 'family_cty.json'): print(f, os.path.getsize(os.path.join(OUT, f)), 'bytes')
