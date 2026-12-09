"""Who works where in each metro area: jobs by industry, the biggest job sites, and big organizations based there.
Usage: python -I build_employers.py <lodes folder> <cb_2020_us_bg_500k.zip> history.json <dots folder> <areas folder> <out employers.json> [<wikidata cache folder>]
- Jobs by industry and job sites: Census Bureau LEHD Origin-Destination Employment Statistics (LODES 8) workplace area
  characteristics, primary jobs (JT01), 2024 (Michigan: 2021), <st>_wac_S000_JT01_<year>.csv.gz, by census block, summed to block
  groups. Federal statistics never name employers, so a job site is a block group with its two biggest industries and the
  share of its jobs paying over $3,333 a month (CE03).
  Workplace blocks reporting 10,000+ jobs that are 90%+ schools or public administration are head offices reporting for staff
  who work all over (see build_rushhour.py); they are left out of the job sites but kept in the industry totals.
- Organizations: Wikidata (CC0), organizations that are businesses, universities or hospitals, headquartered inside the metro
  area's counties, not marked dissolved, with their employee count where Wikidata has one (all their employees, anywhere)
  and the number of Wikipedia articles about them, which is used to rank those without an employee count.
"""
import csv, gzip, json, math, os, struct, sys, time, urllib.parse, urllib.request, zipfile
import numpy as np, pandas as pd

LO, BGZ, HIST, DOTS, AREAS, OUT = sys.argv[1:7]; WD = sys.argv[7] if len(sys.argv) > 7 else None

def centroids():
    """Block-group centroids (lon, lat) from the cartographic boundary file."""
    z = zipfile.ZipFile(BGZ); nm = lambda e: next(n for n in z.namelist() if n.endswith(e))
    dbf = z.read(nm('.dbf')); n, hl, rl = struct.unpack('<IHH', dbf[4:12]); flds = []
    for o in range(32, hl - 1, 32): flds.append((dbf[o:o + 11].split(b'\x00')[0].decode(), dbf[o + 16]))
    gi = [f[0] for f in flds].index('GEOID'); go = 1 + sum(f[1] for f in flds[:gi])
    shx, shp, out = z.read(nm('.shx')), z.read(nm('.shp')), {}
    for i in range(n):
        g = dbf[hl + i * rl + go: hl + i * rl + go + 12].decode()
        off = struct.unpack('>I', shx[100 + 8 * i:104 + 8 * i])[0] * 2; ln = struct.unpack('>I', shp[off + 4:off + 8])[0] * 2
        b = shp[off + 8:off + 8 + ln]
        if struct.unpack('<i', b[:4])[0] != 5: continue
        x0, y0, x1, y1 = struct.unpack('<4d', b[4:36]); out[g] = ((x0 + x1) / 2, (y0 + y1) / 2)
    return out
CEN = centroids()
H = json.load(open(HIST, encoding='utf8'))
ST = {'01': 'al', '04': 'az', '05': 'ar', '06': 'ca', '08': 'co', '09': 'ct', '10': 'de', '11': 'dc', '12': 'fl', '13': 'ga', '15': 'hi', '16': 'id',
      '17': 'il', '18': 'in', '19': 'ia', '20': 'ks', '21': 'ky', '22': 'la', '24': 'md', '25': 'ma', '26': 'mi', '27': 'mn', '28': 'ms',
      '29': 'mo', '31': 'ne', '32': 'nv', '33': 'nh', '34': 'nj', '35': 'nm', '36': 'ny', '37': 'nc', '39': 'oh', '40': 'ok', '41': 'or',
      '42': 'pa', '44': 'ri', '45': 'sc', '47': 'tn', '48': 'tx', '49': 'ut', '51': 'va', '53': 'wa', '54': 'wv', '55': 'wi'}
IND = ['Farming, forestry and fishing', 'Mining, oil and gas', 'Utilities', 'Construction', 'Manufacturing', 'Wholesale trade', 'Retail',
       'Transportation and warehousing', 'Information and media', 'Finance and insurance', 'Real estate', 'Professional and technical services',
       'Company headquarters', 'Office support and waste services', 'Education', 'Health care and social assistance',
       'Arts, entertainment and recreation', 'Hotels and restaurants', 'Other services', 'Public administration']
CNS = [f'CNS{i:02d}' for i in range(1, 21)]
YEAR = {}
def wacfile(s):
    for y in (2024, 2023, 2022, 2021):
        f = os.path.join(LO, f'{ST[s]}_wac_S000_JT01_{y}.csv.gz')
        if os.path.exists(f): YEAR[s] = y; return f
    raise FileNotFoundError(s)
WAC = {}
def wac(s):
    if s not in WAC:
        d = pd.read_csv(wacfile(s), usecols=['w_geocode', 'C000', 'CE03', *CNS], dtype={'w_geocode': str})
        admin = (d.C000 >= 10000) & ((d.CNS15 + d.CNS20) >= .9 * d.C000)
        d['bg'] = d.w_geocode.str[:12]; d['cty'] = d.w_geocode.str[:5]; d['admin'] = admin
        WAC[s] = d
    return WAC[s]

def sparql(q):
    url = 'https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': q})
    for wait in (0, 5, 20, 60):
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={'Accept': 'text/csv', 'User-Agent': 'census-atlas-build/1.0 (static site build script)'})
            return list(csv.DictReader(urllib.request.urlopen(req, timeout=120).read().decode('utf8').splitlines()))
        except Exception as e:
            print('  wikidata retry:', e, file=sys.stderr)
    return None
Q = '''SELECT ?c ?cLabel (MAX(?e) AS ?emp) (MAX(?sl) AS ?links) (SAMPLE(?hqL) AS ?hq) (SAMPLE(?indL) AS ?ind) (SAMPLE(?tL) AS ?type) (SAMPLE(?loc) AS ?pt) (GROUP_CONCAT(DISTINCT ?par) AS ?pars) WHERE {
  SERVICE wikibase:box { ?h wdt:P625 ?loc . bd:serviceParam wikibase:cornerSouthWest "Point(%f %f)"^^geo:wktLiteral ; wikibase:cornerNorthEast "Point(%f %f)"^^geo:wktLiteral . }
  ?c p:P159 ?st ; wikibase:sitelinks ?sl . ?st ps:P159 ?h . FILTER NOT EXISTS { ?st pq:P582 ?stEnd } FILTER NOT EXISTS { ?c p:P159 ?st2 . ?st2 wikibase:rank wikibase:PreferredRank . FILTER(?st2 != ?st) ?st wikibase:rank wikibase:NormalRank }
  OPTIONAL { ?c wdt:P749 ?par }
  ?c wdt:P31 ?t . ?t wdt:P279* ?root . VALUES ?root { wd:Q4830453 wd:Q3918 wd:Q16917 wd:Q891723 }
  FILTER NOT EXISTS { ?c wdt:P576 ?end }
  OPTIONAL { ?c wdt:P1128 ?e }
  OPTIONAL { ?c wdt:P452 ?i . ?i rdfs:label ?indL FILTER(lang(?indL)='en') }
  OPTIONAL { ?t rdfs:label ?tL FILTER(lang(?tL)='en') }
  OPTIONAL { ?h rdfs:label ?hqL FILTER(lang(?hqL)='en') }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} GROUP BY ?c ?cLabel ORDER BY DESC(?emp) DESC(?links) LIMIT 80'''
# Headquarters moves Wikidata has not caught up with: the organization is taken out of wherever Wikidata places it and
# added where it is now. Boeing moved its headquarters from Chicago to Arlington, Virginia in 2022 (929 Long Bridge Drive).
MOVED = {'Q66': {'c': 'http://www.wikidata.org/entity/Q66', 'cLabel': 'Boeing', 'emp': '171000', 'links': '107', 'hq': 'Arlington, Virginia',
                 'ind': 'aerospace industry', 'type': 'public company', 'pt': 'Point(-77.0508 38.8630)', 'pars': ''}}
SKIP = ('high school', 'school district', 'elementary', 'middle school', 'press', 'museum', 'library', 'church', 'charter school', 'k-12')

out = {'ind': IND}
for mi, m in enumerate(H['metros']):
    cs = set(m['c']); dz = json.load(open(os.path.join(DOTS, f'{mi}.json'), encoding='utf8'))
    lon0, lat0 = dz['o']; U = dz['u']; kx, ky = math.cos(math.radians(lat0)) * 111320 / U, 110574 / U
    fromLL = lambda lon, lat: ((lon - lon0) * kx - dz['x0'], (lat0 - lat) * ky - dz['y0'])
    toLL = lambda x, y: (lon0 + (x + dz['x0']) / kx, lat0 - (y + dz['y0']) / ky)
    ap = os.path.join(AREAS, f'{mi}.json')
    labels = [(a[0], a[5], a[6]) for a in json.load(open(ap, encoding='utf8'))['a']] if os.path.exists(ap) else []
    labels += [(p[0], p[2], p[3]) for p in dz['pl']]
    near = lambda x, y: min(labels, key=lambda l: (l[1] - x) ** 2 + (l[2] - y) ** 2)[0]
    # block-group centers of the metro (for placing job sites and checking headquarters are inside)
    cen = []
    for rs in dz['r']:
        a = rs[0]; xs, ys = [a[0]], [a[1]]
        for i in range(2, len(a), 2): xs.append(xs[-1] + a[i]); ys.append(ys[-1] + a[i + 1])
        cen.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
    cen = np.array(cen)
    d = pd.concat([wac(s) for s in sorted({c[:2] for c in cs})]); d = d[d.cty.isin(cs)]
    ind = d[CNS].sum().values; tot = int(d.C000.sum())
    # job sites: block groups, head-office blocks left out
    g = d[~d.admin].groupby('bg')[['C000', 'CE03', *CNS]].sum().sort_values('C000', ascending=False).head(12)
    sites = []
    for bg, r in g.iterrows():
        v = r[CNS].values; top = np.argsort(-v)[:2]; c = CEN.get(bg)
        if not c: continue
        x, y = fromLL(*c)
        sites.append([near(x, y), round(x), round(y), int(r.C000), [[int(k), round(float(v[k] / r.C000), 2)] for k in top], round(float(r.CE03 / r.C000), 2)])
    rec = {'jobs': tot, 'ind': [int(x) for x in ind], 'sites': sites, 'year': max(YEAR[s] for s in {c[:2] for c in cs})}
    # Wikidata organizations headquartered within the metro
    (w0, n0), (e0, s0) = toLL(0, 0), toLL(dz['w'], dz['h'])
    cp = os.path.join(WD, f'{mi}.json') if WD else None
    rows = json.load(open(cp, encoding='utf8')) if cp and os.path.exists(cp) else None
    if rows is None:
        rows = sparql(Q % (w0, s0, e0, n0))
        if rows is not None and cp: os.makedirs(WD, exist_ok=True); json.dump(rows, open(cp, 'w', encoding='utf8'))
        time.sleep(2)
    import re
    if rows is not None: rows = [r for r in rows if r['c'].rsplit('/', 1)[-1] not in MOVED] + list(MOVED.values())
    ids = {r['c'] for r in rows or []}
    orgs = []
    for r in rows or []:
        pt = r['pt'].replace('Point(', '').replace(')', '').split()
        if len(pt) != 2: continue
        x, y = fromLL(float(pt[0]), float(pt[1]))
        if len(cen) and np.min((cen[:, 0] - x) ** 2 + (cen[:, 1] - y) ** 2) > (3000 / U) ** 2: continue   # headquarters outside the metro's counties
        if re.fullmatch(r'Q\d+', r['cLabel']) or any(q in ids for q in (r.get('pars') or '').split()): continue   # no English name, or a subsidiary of one already listed
        t = (r['type'] or '').lower()
        if any(s in t for s in SKIP): continue
        emp = round(float(r['emp'])) if r['emp'] else None; links = int(r['links'] or 0)
        if (emp is None and links < 4) or (emp is not None and emp < 200): continue
        orgs.append([r['cLabel'], emp, links, r['hq'], r['ind'] or r['type'], r['c'].rsplit('/', 1)[-1]])
    orgs.sort(key=lambda o: (-(o[1] or 0), -o[2])); rec['orgs'] = orgs[:15]; rec['wd'] = rows is not None
    out[mi] = rec
    print(mi, m['n'], f'{tot:,} jobs', len(orgs), 'organizations', ('' if rows is not None else 'WIKIDATA FAILED'), file=sys.stderr)
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
print(os.path.getsize(OUT), 'bytes')
