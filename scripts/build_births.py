"""State of birth by state of residence, 1900-2024, for the "where people were born" charts.
Usage:
  python build_births.py ipums <usa_XXXXX.csv[.gz]> births.json
      Census samples from IPUMS USA (Steven Ruggles et al., IPUMS USA, University of Minnesota, www.ipums.org): an extract
      with YEAR, STATEFIP (state of residence), BPL (birthplace) and PERWT (person weight). Weighted counts are added to
      births.json; the microdata itself is not redistributed.
  python build_births.py acs <census.key file> births.json [first year] [last year]
      American Community Survey public use microdata through the Census Bureau's API: place of birth (POBP) by state (ST),
      weighted by PWGTP, one tabulation request per state and year (2005-2024; no 2020 1-year release).
births.json: {"years": {YYYY: [[residence state index, birthplace, people], ...]}, "src": {YYYY: source}}, where state
index is 0-50 (alphabetical, which is also FIPS order, DC included) and birthplace is a state index, 51 for Puerto Rico
and the other U.S. territories, or 52 for abroad. People born at sea or with no stated birthplace are left out.
"""
import csv, gzip, io, json, os, sys, time, urllib.parse, urllib.request

FIPS = [1, 2, 4, 5, 6, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34,
        35, 36, 37, 38, 39, 40, 41, 42, 44, 45, 46, 47, 48, 49, 50, 51, 53, 54, 55, 56]
IX = {f: i for i, f in enumerate(FIPS)}
UA = 'state-migration-data-builder/1.0 (personal research script; one request at a time)'
mode, src, outp = sys.argv[1:4]
try: OUT = json.load(open(outp))
except Exception: OUT = {'years': {}, 'src': {}}

def put(year, tab, label):
    OUT['years'][str(year)] = [[r, b, round(v)] for (r, b), v in sorted(tab.items()) if v > 0]
    OUT['src'][str(year)] = label
    print(year, label, f'{sum(tab.values()):,.0f} people')

if mode == 'ipums':
    def ipums_bpl(b):                     # IPUMS BPL (general): 1-56 states, 100-120 U.S. outlying areas, 150-950 abroad
        if b in IX: return IX[b]
        if 100 <= b <= 120: return 51
        if 150 <= b <= 950: return 52
        return None                       # 90 Native American, 99 U.S. not specified, 999 missing
    fh = gzip.open(src, 'rt', encoding='utf8') if src.endswith('.gz') else open(src, encoding='utf8')
    tabs = {}
    for row in csv.DictReader(fh):
        r = IX.get(int(row['STATEFIP'])); b = ipums_bpl(int(row['BPL']))
        if r is None or b is None: continue
        t = tabs.setdefault(int(row['YEAR']), {}); t[(r, b)] = t.get((r, b), 0) + float(row['PERWT'])
    for y, t in sorted(tabs.items()): put(y, t, 'IPUMS USA census sample')
elif mode == 'acs':
    key = open(src).read().strip()
    a = int(sys.argv[4]) if len(sys.argv) > 4 else 2005; b = int(sys.argv[5]) if len(sys.argv) > 5 else 2024
    def acs_pob(p):                       # ACS POBP: 1-56 states, 60-78 U.S. territories, 100+ abroad
        if p in IX: return IX[p]
        if 60 <= p <= 78: return 51
        if p >= 100: return 52
        return None
    for y in range(a, b + 1):
        if y == 2020 or str(y) in OUT['years'] and OUT['src'].get(str(y)) == 'ACS': continue
        done = False
        for var in ('POBP', 'POBP05', 'POBP12'):     # the variable's name in the API differs in some early years
            tab = {}; ok = True
            for f in FIPS:                       # the API tabulates by geography one state at a time
                u = (f'https://api.census.gov/data/{y}/acs/acs1/pums?tabulate=weight(PWGTP)&row+{var}&for=state:{f:02d}&key='
                     + urllib.parse.quote(key))
                for attempt in range(3):
                    try:
                        d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=120)); break
                    except Exception as e:
                        d = None; err = str(e)[:120]; time.sleep(5)
                if d is None: print(y, var, f, 'failed:', err); ok = False; break
                for row in d[1:]:                # ["tabulate", var] header, then [weighted count, code]
                    p = acs_pob(int(row[1]))
                    if p is not None and row[0]: tab[(IX[f], p)] = tab.get((IX[f], p), 0) + float(row[0])
                time.sleep(1.5)
            if ok and tab: put(y, tab, 'ACS'); done = True; json.dump(OUT, open(outp, 'w'), separators=(',', ':')); break
        if not done: print(y, 'no data')
        time.sleep(3)
json.dump(OUT, open(outp, 'w'), separators=(',', ':'))
