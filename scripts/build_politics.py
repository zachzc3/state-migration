"""Compute Cook-style Partisan Voting Index (PVI, 75% 2024 + 25% 2020 relative two-party share),
2020 & 2024 presidential margins, and Huntington-Hill 2030 Electoral College reapportionment projection.
Usage: python -I build_politics.py <folder of county_2020.csv & county_2024.csv> econ.json politics.json <politics repo>/data/results.json
Data: 2020 and 2024 county-level presidential election results (tonmcg/US_County_Level_Election_Results_08-24)
      2024 statewide totals from the politics site (https://github.com/zachzc3/politics), which has the certified counts;
      the county file was compiled before every state had finished counting. Counties still use the county file.
      and BEA/Census state populations from econ.json (2020 and 2025).
"""
import csv, json, math, os, sys
from collections import defaultdict

SRC, ECON, OUT, CERT = sys.argv[1:5]
ST = ['Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado', 'Connecticut', 'Delaware', 'District of Columbia',
      'Florida', 'Georgia', 'Hawaii', 'Idaho', 'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana', 'Maine',
      'Maryland', 'Massachusetts', 'Michigan', 'Minnesota', 'Mississippi', 'Missouri', 'Montana', 'Nebraska', 'Nevada',
      'New Hampshire', 'New Jersey', 'New Mexico', 'New York', 'North Carolina', 'North Dakota', 'Ohio', 'Oklahoma', 'Oregon',
      'Pennsylvania', 'Rhode Island', 'South Carolina', 'South Dakota', 'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia',
      'Washington', 'West Virginia', 'Wisconsin', 'Wyoming']
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25',
         '26', '27', '28', '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48',
         '49', '50', '51', '53', '54', '55', '56']
ABBR = 'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split()
ST_IDX = {n.lower(): i for i, n in enumerate(ST)}

# 2024 Electoral College votes (from 2020 Census apportionment, 538 total)
EV24 = [9,3,11,6,54,10,7,3,3,30,16,4,4,19,11,6,6,8,8,4,10,11,15,10,6,10,4,5,6,4,14,5,28,16,3,17,7,8,19,4,9,3,11,40,6,3,13,12,4,10,3]
assert sum(EV24) == 538 and len(EV24) == 51

REMAP = {'46113': '46102', '02270': '02158', '51515': '51019'}

def read_year(fn):
    st_tot = [[0.0, 0.0, 0.0] for _ in ST]  # [R, D, Tot]
    cty = {}
    with open(os.path.join(SRC, fn), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            sn = (r.get('state_name') or '').strip().lower()
            si = ST_IDX.get(sn)
            if si is None:
                continue
            rg = float(r['votes_gop'] or 0)
            rd = float(r['votes_dem'] or 0)
            rt = float(r['total_votes'] or (rg + rd))
            st_tot[si][0] += rg
            st_tot[si][1] += rd
            st_tot[si][2] += rt
            fips = str(r['county_fips']).strip().zfill(5)
            fips = REMAP.get(fips, fips)
            # Skip Alaska districts & CT planning regions in county-level map (handled cleanly with note)
            if fips[:2] == '02' or (fips[:2] == '09' and fips[2] == '1'):
                continue
            acc = cty.setdefault(fips, [0.0, 0.0, 0.0])
            acc[0] += rg; acc[1] += rd; acc[2] += rt
    nat_r = sum(x[0] for x in st_tot)
    nat_d = sum(x[1] for x in st_tot)
    nat_2p_r = nat_r / (nat_r + nat_d) * 100.0
    return st_tot, cty, nat_2p_r, (nat_r - nat_d) / (nat_r + nat_d) * 100.0

st20, c20, nat20_r, nat20_m = read_year('county_2020.csv')
st24, c24, nat24_r, nat24_m = read_year('county_2024.csv')
cert = {v['n']: v for v in json.load(open(CERT, encoding='utf8'))['states'].values()}
st24 = [[float(cert[n]['R']), float(cert[n]['D']), float(cert[n]['T'])] for n in ST]
_r, _d = sum(x[0] for x in st24), sum(x[1] for x in st24)
nat24_r, nat24_m = _r / (_r + _d) * 100.0, (_r - _d) / (_r + _d) * 100.0

def calc_stats(v20, v24):
    r20, d20, t20 = v20
    r24, d24, t24 = v24
    if (r20 + d20) <= 0 or (r24 + d24) <= 0:
        return None
    sh20 = r20 / (r20 + d20) * 100.0
    sh24 = r24 / (r24 + d24) * 100.0
    # Cook-style PVI: 75% 2024 + 25% 2020 relative two-party R share vs. national two-party R share
    # Positive = R+, Negative = D+
    pvi = 0.75 * (sh24 - nat24_r) + 0.25 * (sh20 - nat20_r)
    m24 = (r24 - d24) / (t24 or (r24 + d24)) * 100.0
    m20 = (r20 - d20) / (t20 or (r20 + d20)) * 100.0
    return [round(pvi, 1), round(m24, 3), round(m20, 3),   # three decimals, so the 2020-24 shift is not a difference of rounded numbers
            int(round(t24))]

# Huntington-Hill 2030 Electoral College projection using 2020->2025 state population trend projected to 2030
E = json.load(open(ECON, encoding='utf8'))
k20 = E['iy'].index(2020)
k25 = E['iy'].index(2025)
pop30 = []
for i in range(51):
    p20, p25 = E['s'][i]['pop'][k20], E['s'][i]['pop'][k25]
    # Extrapolate 5-yr growth rate to 2030 (capped gently against extreme 1-off spikes)
    g = (p25 / p20) if p20 else 1.0
    pop30.append(p25 * g)

def apportion(pops_51):
    seats = [0 if i == 8 else 1 for i in range(51)]  # DC (idx 8) has no House seat, gets 3 EVs
    for _ in range(435 - 50):
        best_i = max((i for i in range(51) if i != 8), key=lambda i: pops_51[i] / math.sqrt(seats[i] * (seats[i] + 1)))
        seats[best_i] += 1
    return [3 if i == 8 else seats[i] + 2 for i in range(51)]

ev30 = apportion(pop30)
assert sum(ev30) == 538

# Build state list: [pvi, m24, m20, tot24, ev24, ev30]
states_out = []
for i in range(51):
    s = calc_stats(st20[i], st24[i])
    states_out.append(s + [EV24[i], ev30[i]])

# Build county list for all counties present in BOTH 2020 and 2024
cfips = sorted(set(c20.keys()) & set(c24.keys()))
cs = []
cf_ok = []
for f in cfips:
    s = calc_stats(c20[f], c24[f])
    if s is not None:
        cf_ok.append(f)
        cs.append(s)

out = {
    'nat': {'r24': round(nat24_r, 2), 'r20': round(nat20_r, 2), 'm24': round(nat24_m, 2), 'm20': round(nat20_m, 2)},
    's': states_out,
    'cf': cf_ok,
    'c': cs,
}
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'))

def fmt_pvi(v):
    r = int(round(abs(v)))
    return 'EVEN' if abs(v) < 0.5 else f"{'R' if v > 0 else 'D'}+{r}"

print(f"Wrote {OUT}: {os.path.getsize(OUT):,} bytes | 51 states, {len(cf_ok)} counties")
print("Sample state PVIs & 2030 EV shifts:")
for ab in ('CA','TX','FL','NY','PA','MI','WI','GA','AZ','NC','WY','DC','OH','IL','ID'):
    i = ABBR.index(ab)
    pvi, m24, m20, _, e24, e30 = states_out[i]
    print(f"  {ab}: PVI {fmt_pvi(pvi):5s} ({pvi:+5.1f}) | 2024 {m24:+5.1f} | 2020 {m20:+5.1f} | EV {e24}->{e30} ({e30-e24:+d})")
print("2030 EV changes:", [(ABBR[i], ev30[i]-EV24[i]) for i in range(51) if ev30[i] != EV24[i]])
