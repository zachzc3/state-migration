"""Commuting and remote work (work from home, transit, driving, commute times) from Census ACS (public domain).
Usage: python -I build_commute.py <folder of acsdt .dat files and gaz_cousub.zip> history.json <out folder>
Reads:
  acsdt5y2024-b08301.dat (means of transportation to work, 2020-2024 5-year)
  acsdt5y2024-b08013.dat (aggregate travel time to work in minutes, 2020-2024 5-year)
  acsdt5y2024-b08303.dat (travel time to work brackets, 2020-2024 5-year)
  acsdt1y{2021..2024}-b08301.dat (annual state/US work-from-home & transit trend)
  gaz_cousub.zip (2020 Gazetteer county subdivisions, to sum Connecticut towns into its 8 old counties)
Writes commute.json and commute_cty.json.
Vector V (len 14): [total_workers, drove_alone, carpool, transit, bike, walk, other, wfh, agg_minutes,
                    t_lt15, t_15_29, t_30_44, t_45_59, t_60p]
County compact vector C (len 6): [total_workers, drove_alone, transit, wfh, mean_min_x10, share_60p_x1000]
"""
import csv, io, json, os, re, sys, zipfile

D, HIST, OUT = sys.argv[1:4]
H = json.load(open(HIST, encoding='utf8'))
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25',
         '26', '27', '28', '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48',
         '49', '50', '51', '53', '54', '55', '56']

REMAP = {'46113': '46102', '02270': '02158', '51515': '51019', '02063': '02261', '02066': '02261'}
z = zipfile.ZipFile(os.path.join(D, 'gaz_cousub.zip'))
CTOWN = {}
for r in csv.DictReader(io.StringIO(z.read(z.namelist()[0]).decode('latin1')), delimiter='\t'):
    r = {k.strip(): v.strip() for k, v in r.items()}
    if r['USPS'] == 'CT':
        CTOWN[r['GEOID'][5:]] = r['GEOID'][:5]

def county(g):
    if g.startswith('0600000US09'):
        return CTOWN.get(g[-5:])
    if not g.startswith('0500000US'):
        return None
    f = REMAP.get(g[9:], g[9:])
    return None if f[:2] == '72' or (f[:2] == '09' and f[2] == '1') else f

def gkey(g):
    if g == '0100000US':
        return 'us'
    if g.startswith('0400000US') and g[9:] != '72':
        return 's' + g[9:]
    c = county(g)
    return 'c' + c if c else None

def num(v):
    try:
        x = float(v)
        return x if x >= 0 else 0.0
    except Exception:
        return 0.0

def read_dat(fn, keep_counties=True):
    path = os.path.join(D, fn)
    rd = csv.reader(open(path, encoding='latin1'), delimiter='|')
    hd = next(rd)
    pref = fn.split('-')[-1].split('.')[0].upper()
    cols = [i for i, h in enumerate(hd) if re.fullmatch(rf'{pref}_E\d+', h)]
    out = {}
    for r in rd:
        g = r[0]
        if not keep_counties and not (g == '0100000US' or (g.startswith('0400000US') and g[9:] != '72')):
            continue
        k = gkey(g)
        if not k:
            continue
        v = [num(r[c]) for c in cols]
        if g.startswith('0600000US09'):
            o = out.setdefault(k, [0.0] * len(v))
            out[k] = [a + b for a, b in zip(o, v)]
        elif g.startswith('0500000US') and k in out:
            out[k] = [a + b for a, b in zip(out[k], v)]
        else:
            out[k] = v
    return out

B1 = read_dat('acsdt5y2024-b08301.dat', True)
B2 = read_dat('acsdt5y2024-b08013.dat', True)
B3 = read_dat('acsdt5y2024-b08303.dat', True)

def vec(k):
    a = B1.get(k); b = B2.get(k); c = B3.get(k)
    if not a or not a[0]:
        return None
    # B08301: 0=tot, 2=drove alone, 3=carpool, 9=transit, 17=bike, 18=walk, 19=other(taxi/moto/other), 20=wfh
    tot, da, cp, tr, bk, wk, oth, wfh = int(round(a[0])), int(round(a[2])), int(round(a[3])), int(round(a[9])), int(round(a[17])), int(round(a[18])), int(round(a[19])), int(round(a[20]))
    agg = int(round(b[0])) if b and b[0] else 0
    if c and len(c) >= 13:
        t1 = int(round(c[1] + c[2] + c[3]))          # <15 min
        t2 = int(round(c[4] + c[5] + c[6]))          # 15-29 min
        t3 = int(round(c[7] + c[8] + c[9]))          # 30-44 min
        t4 = int(round(c[10]))                       # 45-59 min
        t5 = int(round(c[11] + c[12]))               # 60+ min
    else:
        t1 = t2 = t3 = t4 = t5 = 0
    return [tot, da, cp, tr, bk, wk, oth, wfh, agg, t1, t2, t3, t4, t5]

us_v = vec('us')
st_v = {f: vec('s' + f) for f in SFIPS}

# Metros summed from counties
mt_v = []
for m in H['metros']:
    acc = [0] * 14
    ok = False
    for cf in m['c']:
        v = vec('c' + cf)
        if v:
            ok = True
            for j in range(14):
                acc[j] += v[j]
    mt_v.append(acc if ok else None)

# 1-year annual trend (2021-2024) for U.S. and states
yr_list = [2021, 2022, 2023, 2024]
wfh_us, tr_us = [], []
wfh_st = {f: [] for f in SFIPS}
tr_st = {f: [] for f in SFIPS}
for yr in yr_list:
    fn = f'acsdt1y{yr}-b08301.dat'
    if not os.path.exists(os.path.join(D, fn)):
        continue
    T1 = read_dat(fn, False)
    u = T1.get('us')
    wfh_us.append(round(u[20] / u[0], 4) if u and u[0] else None)
    tr_us.append(round(u[9] / u[0], 4) if u and u[0] else None)
    for f in SFIPS:
        x = T1.get('s' + f)
        wfh_st[f].append(round(x[20] / x[0], 4) if x and x[0] else None)
        tr_st[f].append(round(x[9] / x[0], 4) if x and x[0] else None)

comm = {
    'us': us_v,
    'st': st_v,
    'mt': mt_v,
    'yr': yr_list,
    'wfh': {'us': wfh_us, 'st': wfh_st},
    'tr': {'us': tr_us, 'st': tr_st},
}
out_main = os.path.join(OUT, 'commute.json')
json.dump(comm, open(out_main, 'w', encoding='utf8'), separators=(',', ':'))

# County compact file
cfips = sorted(k[1:] for k in B1 if k.startswith('c'))
cs = []
for f in cfips:
    v = vec('c' + f)
    if not v or not v[0]:
        cs.append(None)
        continue
    commuters = max(1, v[0] - v[7])
    mean_x10 = round((v[8] / commuters) * 10) if v[8] else None
    t_tot = v[9] + v[10] + v[11] + v[12] + v[13]
    s60 = round((v[13] / t_tot) * 1000) if t_tot else None
    cs.append([v[0], v[1], v[3], v[7], mean_x10, s60])

out_cty = os.path.join(OUT, 'commute_cty.json')
json.dump({'f': cfips, 's': cs}, open(out_cty, 'w', encoding='utf8'), separators=(',', ':'))
print(f"commute.json: {os.path.getsize(out_main):,} bytes; commute_cty.json ({len(cfips)} counties): {os.path.getsize(out_cty):,} bytes")
print(f"US 2020-24: WFH={us_v[7]/us_v[0]:.1%}, Transit={us_v[3]/us_v[0]:.1%}, Mean commute={us_v[8]/(us_v[0]-us_v[7]):.1f} min")
print(f"US 1yr WFH (2021-24): {[round(x*100,1) for x in wfh_us]}")
