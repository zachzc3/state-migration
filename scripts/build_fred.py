"""Build everyday prices/inflation (prices.json) and American wealth/taxes (wealth.json) from FRED,
The Economist Big Mac Index, and Federal Reserve Distributional Financial Accounts (public domain).
Usage: python -I build_fred.py <folder of FRED/BigMac/DFA files> <out folder>
"""
import csv, io, json, os, sys, zipfile
from collections import defaultdict

SRC, OUT = sys.argv[1:3]

def read_fred_annual(sid):
    by_yr = defaultdict(list)
    with open(os.path.join(SRC, f'{sid}.csv'), encoding='utf-8-sig') as f:
        rd = csv.reader(f)
        next(rd)
        for row in rd:
            if len(row) < 2 or not row[1] or row[1] == '.':
                continue
            try:
                yr = int(row[0][:4])
                v = float(row[1])
                by_yr[yr].append(v)
            except ValueError:
                continue
    return sorted((yr, sum(vs) / len(vs)) for yr, vs in by_yr.items())

def read_fred_quarterly(sid):
    by_q = defaultdict(list)
    with open(os.path.join(SRC, f'{sid}.csv'), encoding='utf-8-sig') as f:
        rd = csv.reader(f)
        next(rd)
        for row in rd:
            if len(row) < 2 or not row[1] or row[1] == '.':
                continue
            try:
                yr = int(row[0][:4]); mo = int(row[0][5:7])
                q = f'{yr}:Q{(mo - 1)//3 + 1}'
                by_q[q].append(float(row[1]))
            except ValueError:
                continue
    return {q: sum(vs) / len(vs) for q, vs in by_q.items()}

# ---- 1. prices.json ----
cpi_yr = read_fred_annual('CPIAUCSL')
cpi_q = read_fred_quarterly('CPIAUCSL')
latest_cpi_yr, latest_cpi = cpi_yr[-1]
wage_yr = read_fred_annual('AHETPI')
minw_yr = read_fred_annual('FEDMINNFRWG')

# Big Mac Index (USA history + latest global comparison)
bm_us_by_yr = defaultdict(list)
bm_latest = {}
bm_max_date = ''
with open(os.path.join(SRC, 'big_mac.csv'), encoding='utf-8-sig') as f:
    rows = list(csv.DictReader(f))
    for r in rows:
        if r['iso_a3'] == 'USA' and r.get('local_price'):
            bm_us_by_yr[int(r['date'][:4])].append(float(r['local_price']))
        if r.get('date', '') > bm_max_date and r.get('dollar_price'):
            bm_max_date = r['date']
    KEEP_ISO = {'CHE','NOR','URY','EUZ','USA','GBR','CAN','AUS','SWE','KOR','BRA','ARG','SGP','POL','MEX','CHN','JPN','PHL','IND','TWN','ZAF'}
    for r in rows:
        if r.get('date') == bm_max_date and r.get('iso_a3') in KEEP_ISO and r.get('dollar_price'):
            bm_latest[r['iso_a3']] = [r['name'], round(float(r['dollar_price']), 2), round(float(r['USD_raw']) * 100, 1) if r.get('USD_raw') else 0]
bm_us = sorted((yr, round(sum(vs)/len(vs), 2)) for yr, vs in bm_us_by_yr.items())
bm_world = sorted(bm_latest.values(), key=lambda x: -x[1])

ITEMS_DEF = [
    ('bigmac', 'Big Mac', 'each', 'The Economist Big Mac Index', None, 2),
    ('gas', 'Regular gasoline', 'per gallon', 'FRED / BLS (APU000074714)', 'APU000074714', 2),
    ('eggs', 'Grade A eggs', 'per dozen', 'FRED / BLS (APU0000708111)', 'APU0000708111', 2),
    ('milk', 'Whole milk', 'per gallon', 'FRED / BLS (APU0000709112)', 'APU0000709112', 2),
    ('beef', 'Ground beef', 'per lb', 'FRED / BLS (APU0000703112)', 'APU0000703112', 2),
    ('bread', 'White bread', 'per lb', 'FRED / BLS (APU0000702111)', 'APU0000702111', 2),
    ('coffee', 'Roasted coffee', 'per lb', 'FRED / BLS (APU0000717311)', 'APU0000717311', 2),
    ('chicken', 'Whole chicken', 'per lb', 'FRED / BLS (APU0000706111)', 'APU0000706111', 2),
    ('elec', 'Electricity', 'per kWh', 'FRED / BLS (APU000072610)', 'APU000072610', 3),
    ('home', 'Median U.S. home', 'sale price', 'FRED / Census (MSPUS)', 'MSPUS', 0),
    ('mort', '30-year mortgage rate', '%', 'FRED / Freddie Mac (MORTGAGE30US)', 'MORTGAGE30US', 2),
]

items = {}
for key, name, unit, src, sid, dec in ITEMS_DEF:
    if sid is None:
        d = [[y, v] for y, v in bm_us]
    else:
        raw_d = read_fred_annual(sid)
        d = [[y, round(v, dec) if dec else int(round(v))] for y, v in raw_d]
    items[key] = {'n': name, 'u': unit, 's': src, 'd': d}

prices_out = {
    'base_yr': latest_cpi_yr,
    'cpi': [[y, round(v, 2)] for y, v in cpi_yr],
    'wage': [[y, round(v, 2)] for y, v in wage_yr],
    'minw': [[y, round(v, 2)] for y, v in minw_yr],
    'items': items,
    'bm_date': bm_max_date,
    'bm_world': bm_world,
}
p_path = os.path.join(OUT, 'prices.json')
json.dump(prices_out, open(p_path, 'w', encoding='utf8'), separators=(',', ':'))
print(f"Wrote prices.json: {os.path.getsize(p_path):,} bytes | CPI {cpi_yr[0][0]}-{latest_cpi_yr} | Big Mac world ({bm_max_date}): {len(bm_world)} countries")

# ---- 2. wealth.json (Federal Reserve DFA + FRED Top Tax Rate) ----
z = zipfile.ZipFile(os.path.join(SRC, 'dfa.zip'))
def read_dfa(fn):
    return list(csv.DictReader(io.StringIO(z.read(fn).decode('utf8'))))

def build_dfa_group(sh_fn, lv_fn, cats):
    sh_rows = read_dfa(sh_fn)
    lv_rows = read_dfa(lv_fn)
    qs = sorted({r['Date'] for r in sh_rows})
    sh_map = {(r['Date'], r['Category']): float(r['Net worth']) for r in sh_rows}
    lv_map = {(r['Date'], r['Category']): float(r['Net worth']) for r in lv_rows}
    # CPI per quarter for real (latest-quarter dollars)
    latest_q = qs[-1]
    base_c = cpi_q.get(latest_q) or latest_cpi
    sh_out, real_out, nom_out = [], [], []
    for c_key, _ in cats:
        sh_out.append([round(sh_map.get((q, c_key), 0), 2) for q in qs])
        nom_arr, real_arr = [], []
        for q in qs:
            v_tril = lv_map.get((q, c_key), 0) / 1e6  # $ millions -> $ trillions
            c_q = cpi_q.get(q) or base_c
            nom_arr.append(round(v_tril, 2))
            real_arr.append(round(v_tril * (base_c / c_q), 2))
        nom_out.append(nom_arr)
        real_out.append(real_arr)
    # Latest quarter asset mix per category ($ trillions)
    mix = []
    lv_last = {r['Category']: r for r in lv_rows if r['Date'] == latest_q}
    for c_key, _ in cats:
        r = lv_last.get(c_key, {})
        def g(col):
            try: return round(float(r.get(col, 0)) / 1e6, 2)
            except Exception: return 0.0
        mix.append({
            're': g('Real estate'),
            'eq': g('Corporate equities and mutual fund shares'),
            'biz': g('Unincorporated businesses'),
            'pen': round(g('DB pension entitlements') + g('DC pension entitlements'), 2),
            'oth': round(g('Consumer durables') + g('Other assets'), 2),
            'debt': g('Liabilities'),
        })
    return qs, [lbl for _, lbl in cats], sh_out, real_out, nom_out, mix

NW_CATS = [('TopPt1','Top 0.1%'), ('RemainingTop1','99th–99.9th %'), ('Next9','90th–99th %'), ('Next40','50th–90th %'), ('Bottom50','Bottom 50%')]
GEN_CATS = [('Silent','Silent (pre-1946)'), ('BabyBoom','Baby Boomers'), ('GenX','Gen X'), ('Millennial','Millennials')]
INC_CATS = [('pct99to100','Top 1% income'), ('pct80to99','80th–99th %'), ('pct60to80','60th–80th %'), ('pct40to60','40th–60th %'), ('pct20to40','20th–40th %'), ('pct00to20','Bottom 20%')]

qs, nw_k, nw_sh, nw_real, nw_nom, nw_mix = build_dfa_group('dfa-networth-shares.csv', 'dfa-networth-levels.csv', NW_CATS)
_, gen_k, gen_sh, gen_real, gen_nom, _ = build_dfa_group('dfa-generation-shares.csv', 'dfa-generation-levels.csv', GEN_CATS)
_, inc_k, inc_sh, inc_real, inc_nom, _ = build_dfa_group('dfa-income-shares.csv', 'dfa-income-levels.csv', INC_CATS)

# Historical top marginal federal income tax rate (FRED IITTRHB 1913-2018, 37.0% 2019-2026 under TCJA)
tax_raw = read_fred_annual('IITTRHB')
tax_top = [[y, round(v, 1)] for y, v in tax_raw]
for y in range(tax_top[-1][0] + 1, 2027):
    tax_top.append([y, 37.0])

# Current U.S. Federal Income Tax Brackets (2025/2026 IRS Rev. Proc. — Single & Married Filing Jointly, taxable income)
tax_brackets = [
    [10, 0, 11925, 0, 23850],
    [12, 11925, 48475, 23850, 96950],
    [22, 48475, 103350, 96950, 206700],
    [24, 103350, 197300, 206700, 394600],
    [32, 197300, 250525, 394600, 501050],
    [35, 250525, 626350, 501050, 751600],
    [37, 626350, None, 751600, None],
]

wealth_out = {
    'q': qs,
    'nw': {'k': nw_k, 'sh': nw_sh, 'real': nw_real, 'nom': nw_nom, 'mix': nw_mix},
    'gen': {'k': gen_k, 'sh': gen_sh, 'real': gen_real, 'nom': gen_nom},
    'inc': {'k': inc_k, 'sh': inc_sh, 'real': inc_real, 'nom': inc_nom},
    'tax_top': tax_top,
    'tax_br': tax_brackets,
}
w_path = os.path.join(OUT, 'wealth.json')
json.dump(wealth_out, open(w_path, 'w', encoding='utf8'), separators=(',', ':'))
print(f"Wrote wealth.json: {os.path.getsize(w_path):,} bytes | DFA {qs[0]}..{qs[-1]} ({len(qs)} qtrs) | Total real NW: ${sum(x[0] for x in nw_real):.1f}T (1989) -> ${sum(x[-1] for x in nw_real):.1f}T ({qs[-1]})")
