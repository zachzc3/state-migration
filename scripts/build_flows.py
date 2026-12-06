"""State-to-state migration flows from the Census Bureau's American Community Survey tables (public domain).
Usage: python build_flows.py <dir with the Census State-to-State Migration Flows tables> <out.json>
Reads every single-year table (state_to_state_migrations_table_YYYY.xls / State_to_State_Migration_Table_YYYY*.xlsx; the
multi-year 2005-2007 etc. tables are skipped) and writes, per year, how many people living in each state had lived in each
other state (or abroad) a year earlier: {"states": [...], "from": [...origins], "years": {YYYY: {"pop": {state: people
1 year and over}, "f": [[current index, origin index, movers, margin of error], ...]}}}.
"""
import json, os, re, sys
import pandas as pd

src, outp = sys.argv[1:3]
ST = ['Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado', 'Connecticut', 'Delaware', 'District of Columbia',
      'Florida', 'Georgia', 'Hawaii', 'Idaho', 'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana', 'Maine',
      'Maryland', 'Massachusetts', 'Michigan', 'Minnesota', 'Mississippi', 'Missouri', 'Montana', 'Nebraska', 'Nevada',
      'New Hampshire', 'New Jersey', 'New Mexico', 'New York', 'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma', 'Oregon',
      'Pennsylvania', 'Rhode Island', 'South Carolina', 'South Dakota', 'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia',
      'Washington', 'West Virginia', 'Wisconsin', 'Wyoming']
FROM = ST + ['Puerto Rico', 'U.S. Island Areas', 'Foreign Country']
def clean(x):
    if not isinstance(x, str): return None
    x = re.sub(r'[\d,]+$', '', x.strip()).strip()          # footnote numbers
    x = {'Foreign country': 'Foreign Country', 'U.S. Island Area': 'U.S. Island Areas', 'U.S. Island areas': 'U.S. Island Areas'}.get(x, x)
    return x
def num(x):
    try: return int(round(float(str(x).replace(',', '').replace('+/-', '').strip())))
    except Exception: return None

def wide(d):
    """Current residence down the side, residence a year ago across the top (estimate, MOE pairs)."""
    hr = max(range(15), key=lambda r: sum(clean(v) in FROM for v in d.iloc[r]))
    cols = {}
    for j, v in enumerate(d.iloc[hr]):
        c = clean(v)
        if c in FROM and c not in cols: cols[c] = j
    pop = None
    for r in range(hr - 2, hr + 1):                          # 2009 on: a "Population 1 year and over" column
        for j, v in enumerate(d.iloc[r]):
            if isinstance(v, str) and v.startswith('Population 1 year'): pop = j
    out, pops = [], {}
    for r in range(hr + 1, len(d)):
        cur = clean(d.iat[r, 0])
        if cur not in ST: continue
        if cur in pops: continue                             # some tables repeat the block
        if pop is not None: pops[cur] = num(d.iat[r, pop])
        for o, j in cols.items():
            if o == cur: continue
            e = num(d.iat[r, j])
            if e: out.append([ST.index(cur), FROM.index(o), e, num(d.iat[r, j + 1])])
    return out, pops

def long(x):
    """2023 on: one row per pair (current residence, residence a year ago, estimate, MOE)."""
    d = x.parse(x.sheet_names[0], header=None)
    out = []
    for r in range(len(d)):
        cur, o = clean(d.iat[r, 0]), clean(d.iat[r, 1])
        if cur in ST and o in FROM and o != cur:
            e = num(d.iat[r, 2])
            if e: out.append([ST.index(cur), FROM.index(o), e, num(d.iat[r, 3])])
    pops = {}
    for sh in x.sheet_names:
        if 'Current Res' in sh:
            s = x.parse(sh, header=None)
            for r in range(len(s)):
                c = clean(s.iat[r, 0])
                if c in ST and c not in pops:
                    v = next((num(s.iat[r, j]) for j in range(1, s.shape[1]) if num(s.iat[r, j])), None); pops[c] = v
    return out, pops

Y = {}
for fn in sorted(os.listdir(src)):
    m = re.match(r'state_to_state_migrations?_table_(\d{4})(?:_t13.*)?\.xlsx?$', fn, re.I)
    if not m: continue
    x = pd.ExcelFile(os.path.join(src, fn))
    d = x.parse(x.sheet_names[0], header=None)
    f, p = wide(d) if d.shape[1] > 20 else long(x)
    Y[m.group(1)] = {'pop': {ST.index(k): v for k, v in p.items() if v}, 'f': f}
    tot = sum(e for c, o, e, _ in f if o < 51)
    print(m.group(1), fn, len(f), 'flows,', f'{tot:,}', 'moved between states;', len(p), 'populations')
json.dump({'states': ST, 'from': FROM, 'years': Y}, open(outp, 'w'), separators=(',', ':'))
