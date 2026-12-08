"""State Regional Price Parities (cost of living index, U.S. = 100) from BEA SARPP.zip (public domain).
Usage: python -I build_rpp.py <path to SARPP.zip> rpp.json
Source: https://apps.bea.gov/regional/zip/SARPP.zip (2008-2024).
rpp.json: {"y": [2008..2024], "s": [{"all": [...], "g": goods_latest, "h": housing_latest, "u": util_latest, "o": other_latest}, ...]}
"""
import csv, io, json, os, re, sys, zipfile

ZIP, OUT = sys.argv[1:3]
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25',
         '26', '27', '28', '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48',
         '49', '50', '51', '53', '54', '55', '56']

z = zipfile.ZipFile(ZIP)
name = next(x for x in z.namelist() if x.startswith('SARPP_STATE_') and x.endswith('.csv'))
rows = [r for r in csv.DictReader(io.StringIO(z.read(name).decode('latin1'))) if r.get('LineCode')]
years = sorted([int(k) for k in rows[0] if re.fullmatch(r'\d{4}', k or '')])

def val(s):
    try:
        return round(float(s), 2)
    except (TypeError, ValueError):
        return None

by = {}
for r in rows:
    f = r['GeoFIPS'].strip().strip('"').strip()
    lc = r['LineCode'].strip()
    by[(f, lc)] = [val(r[str(y)]) for y in years]

out_s = []
for f in SFIPS:
    k = f + '000'
    out_s.append({
        'all': by[(k, '1')],
        'g': by[(k, '2')][-1],
        'h': by[(k, '3')][-1],
        'u': by[(k, '4')][-1],
        'o': by[(k, '5')][-1],
    })

out = {'y': years, 's': out_s}
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'))
print(f"RPP {years[0]}-{years[-1]}, 51 states; {os.path.getsize(OUT):,} bytes")
