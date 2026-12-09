"""One small file of labor figures for all 100 metro areas: labor/metrics.json, for comparing metros' workdays, pay against
cost of living, and the Compare tab.
Usage: python -I build_labor_metrics.py history.json rush dots labor employers.json <MARPP.zip> <acsdt5y2024-b20002.dat> labor/metrics.json
- Workday curves: rush/<metro>.json "tot" (on the way to work, at work, on the way home, every 10 minutes), in tenths of a
  percent of the metro's commuters.
- Pay against cost of living: American Community Survey 2020-2024 5-year table B20002 (median earnings in the past 12 months,
  people 16 and older with earnings, E001) for the metropolitan statistical area, and BEA Regional Price Parities for metro
  areas, all items, 2024 (MARPP.zip, https://apps.bea.gov/regional/zip/MARPP.zip; U.S. = 100). Both use the 2023 metro
  definitions; they are matched to the site's 100 metros (2020 definitions) by their first named city and state.
- 'o': the metro's center (from dots/<metro>.json), for the Find map. The rest comes from labor/<metro>.json and employers.json (see build_labor.py and build_employers.py).
"""
import csv, io, json, re, sys, zipfile

HIST, RUSH, DOTS, LAB, EMPF, RPPZ, B20, OUT = sys.argv[1:9]
H = json.load(open(HIST, encoding='utf8')); EMP = json.load(open(EMPF, encoding='utf8'))
key = lambda n: (re.split(r'[-,]', n)[0].strip().lower(), n.split(', ')[1][:2])
ALIAS = {('poughkeepsie', 'NY'): ('kiryas joel', 'NY')}   # renamed in the 2023 definitions
z = zipfile.ZipFile(RPPZ); rows = csv.DictReader(io.StringIO(z.read(next(n for n in z.namelist() if n.startswith('MARPP_MSA'))).decode('latin1')))
RPP = {}
for r in rows:
    if (r['LineCode'] or '').strip() == '1' and 'Metropolitan Statistical Area' in (r['GeoName'] or ''):
        RPP[key(re.sub(r'\s*\(?Metropolitan Statistical Area\)?.*', '', r['GeoName']))] = (r['GeoFIPS'].strip().strip('"'), float(r['2024']))
EARN = {}
for l in open(B20, encoding='latin1'):
    f = l.split('|')
    if f[0].startswith('310M700US') and re.fullmatch(r'\d+', f[1]): EARN[f[0][9:]] = int(f[1])
out = {'m': [], 'note': 'curves: [to work, at work, heading home] per 10 minutes, tenths of a percent of commuters'}
miss = []
for mi, m in enumerate(H['metros']):
    rh = json.load(open(f'{RUSH}/{mi}.json', encoding='utf8')); lb = json.load(open(f'{LAB}/{mi}.json', encoding='utf8')); e = EMP[str(mi)]
    N = rh['commuters']; cur = [[round(1000 * v / N) for v in row] for row in rh['tot']]
    k = ALIAS.get(key(m['n']), key(m['n'])); cb, rpp = RPP.get(k, (None, None)); earn = EARN.get(cb) if cb else None
    if rpp is None or earn is None: miss.append(m['n'])
    mt = lb['modeT']; go = sum(mt[:6]); A = lb['ar']; best = max(A, key=lambda a: a[4] - a[3]) if A else None
    o = json.load(open(f'{DOTS}/{mi}.json', encoding='utf8'))['o']
    out['m'].append({'n': m['n'], 'o': [round(o[0], 3), round(o[1], 3)], 'c': N, 'cur': cur, 'jobs': e['jobs'], 'pay3': round(lb['pay'][2] / sum(lb['pay']), 4),
                     'wfh': round(lb['wfhT'][1] / lb['wfhT'][0], 4), 'cf': round((mt[2] + mt[3] + mt[4]) / go, 4) if go else None,
                     'alone': round(mt[0] / go, 4) if go else None,
                     'dt5': lb['dt'][-1][1] if lb['dt'] else None, 'dt5a': [lb['dt'][0][0], lb['dt'][0][1]] if lb['dt'] else None, 'dtc': lb['dtc'][0],
                     'gain': [best[0], best[4] - best[3]] if best else None, 'earn': earn, 'rpp': rpp,
                     'earnAdj': round(earn / (rpp / 100)) if earn and rpp else None})
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False, allow_nan=False)   # fail rather than write NaN, which browsers can't parse
print('no price level or earnings:', miss, file=sys.stderr)
