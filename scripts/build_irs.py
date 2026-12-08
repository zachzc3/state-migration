"""State-to-state income migration flows from the IRS Statistics of Income (SOI) migration data (public domain).
Usage: python -I build_irs.py <folder of stateinflow/stateoutflow CSVs> irs.json
Reads stateinflowYYZZ.csv and stateoutflowYYZZ.csv (from https://www.irs.gov/statistics/soi-tax-stats-migration-data).
AGI is reported in thousands of dollars by the IRS; kept in $1,000s here.
irs.json:
  "y": ["2011-12", ..., "2023-24"]
  "s": [{in_n1, in_n2, in_agi, out_n1, out_n2, out_agi, st_n1, st_n2, st_agi}, ...] per state (SFIPS order)
  "py": [recent years with pairwise flows, e.g. last 5 years]
  "p": {year: [[dest_idx, orig_idx, n1, n2, agi], ...]}
"""
import csv, json, os, re, sys

SRC, OUT = sys.argv[1:3]
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25',
         '26', '27', '28', '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48',
         '49', '50', '51', '53', '54', '55', '56']
IDX = {f: i for i, f in enumerate(SFIPS)}

def fips2(v):
    s = re.sub(r'\D', '', str(v or '').strip())
    return s.zfill(2) if s else ''

def num(v):
    try:
        x = int(round(float(str(v).replace(',', '').strip())))
        return None if x < 0 else x
    except Exception:
        return None

def read_csv(path):
    with open(path, encoding='utf-8-sig', errors='latin1') as f:
        rd = csv.DictReader(f)
        rows = []
        for r in rd:
            rows.append({(k or '').strip().lower(): (v or '').strip() for k, v in r.items()})
        return rows

years = []
for fn in sorted(os.listdir(SRC)):
    m = re.fullmatch(r'stateinflow(\d{2})(\d{2})\.csv', fn, re.I)
    if m and os.path.exists(os.path.join(SRC, f'stateoutflow{m.group(1)}{m.group(2)}.csv')):
        years.append((f'20{m.group(1)}-{m.group(2)}', f'{m.group(1)}{m.group(2)}'))

S = [{'in_n1': [], 'in_n2': [], 'in_agi': [], 'out_n1': [], 'out_n2': [], 'out_agi': [], 'st_n1': [], 'st_n2': [], 'st_agi': []} for _ in SFIPS]
P = {}
keep_p = {lbl for lbl, _ in years[-5:]}

for lbl, yy in years:
    in_rows = read_csv(os.path.join(SRC, f'stateinflow{yy}.csv'))
    out_rows = read_csv(os.path.join(SRC, f'stateoutflow{yy}.csv'))
    in_tot = [[0, 0, 0] for _ in SFIPS]
    out_tot = [[0, 0, 0] for _ in SFIPS]
    stay = [[0, 0, 0] for _ in SFIPS]
    pairs = []
    # Inflow: y2_statefips = destination, y1_statefips = origin
    for r in in_rows:
        d = IDX.get(fips2(r.get('y2_statefips')))
        o_raw = fips2(r.get('y1_statefips'))
        if d is None:
            continue
        n1, n2, agi = num(r.get('n1')), num(r.get('n2')), num(r.get('agi'))
        if n1 is None or agi is None:
            continue
        n2 = n2 or 0
        if o_raw == SFIPS[d]:
            stay[d] = [n1, n2, agi]
        elif o_raw in IDX:
            o = IDX[o_raw]
            in_tot[d][0] += n1; in_tot[d][1] += n2; in_tot[d][2] += agi
            if lbl in keep_p and n1 > 0:
                pairs.append([d, o, n1, n2, agi])
    # Outflow: y1_statefips = origin, y2_statefips = destination (use domestic state-to-state rows so in & out sum identically)
    for r in out_rows:
        o = IDX.get(fips2(r.get('y1_statefips')))
        d_raw = fips2(r.get('y2_statefips'))
        if o is None or d_raw not in IDX or d_raw == SFIPS[o]:
            continue
        n1, n2, agi = num(r.get('n1')), num(r.get('n2')), num(r.get('agi'))
        if n1 is None or agi is None:
            continue
        out_tot[o][0] += n1; out_tot[o][1] += (n2 or 0); out_tot[o][2] += agi

    for i in range(len(SFIPS)):
        S[i]['in_n1'].append(in_tot[i][0]); S[i]['in_n2'].append(in_tot[i][1]); S[i]['in_agi'].append(in_tot[i][2])
        S[i]['out_n1'].append(out_tot[i][0]); S[i]['out_n2'].append(out_tot[i][1]); S[i]['out_agi'].append(out_tot[i][2])
        S[i]['st_n1'].append(stay[i][0]); S[i]['st_n2'].append(stay[i][1]); S[i]['st_agi'].append(stay[i][2])
    if lbl in keep_p:
        P[lbl] = pairs
    print(f"{lbl}: {sum(x[0] for x in in_tot):,} domestic returns moved, ${sum(x[2] for x in in_tot)/1e6:,.1f}B AGI, {len(pairs)} pairs")

out = {'y': [lbl for lbl, _ in years], 's': S, 'py': sorted(P.keys()), 'p': P}
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'))
print(f"Wrote {OUT}: {os.path.getsize(OUT):,} bytes")
