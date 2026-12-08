"""Compact index of all cities/towns (10,000+) and neighborhoods (across 19 major cities) for Compare, Matcher & Search.
Usage: python -I build_places.py history.json dots areas places.json
Reads existing repo files (areas/*.json, dots/*.json, history.json) — no external downloads needed.
Each entry vector (len 26):
  0:name, 1:st_abbr_or_city_idx, 2:metro_idx, 3:area_key ('c:j' or 'a:j'),
  4:lon (round 3), 5:lat (round 3), 6:pop, 7:medAge,
  8:ba_x1000, 9:grad_x1000, 10:medInc,
  11:white_x1000, 12:black_x1000, 13:hisp_x1000, 14:asian_x1000,
  15:mar_x1000, 16:kids_x1000, 17:own_x1000,
  18:medVal, 19:medRent, 20:burd_x1000, 21:medYr, 22:sfd_x1000, 23:nocar_x1000,
  24:eng_x1000, 25:spa_x1000
"""
import json, math, os, sys

HIST, DOTS, AREAS, OUT = sys.argv[1:5]
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25',
         '26', '27', '28', '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48',
         '49', '50', '51', '53', '54', '55', '56']
ABBR = 'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split()
F2AB = dict(zip(SFIPS, ABBR))

def r1k(num, den):
    return round(num / den * 1000) if den else None

def pack_vec(name, tag, mi, akey, lon, lat, S, Fm, Hm):
    if not S or not (S[0] + S[1]):
        return None
    pop = int(round(S[0] + S[1]))
    med_age = round(S[38], 1) if S[38] is not None else None
    edu = S[39:45]; et = sum(edu)
    ba = r1k(edu[4] + edu[5], et)
    grad = r1k(edu[5], et)
    med_inc = int(round(S[61])) if S[61] is not None else None
    rc = S[62:68]; rt = sum(rc)
    wh, bl, hi, as_ = r1k(rc[0], rt), r1k(rc[1], rt), r1k(rc[2], rt), r1k(rc[3], rt)

    mar = kids = None
    if Fm:
        ad = sum(Fm[:10])
        mar = r1k(Fm[1] + Fm[6], ad)
        kids = r1k(Fm[11], Fm[10])

    own = val = rent = burd = yr = sfd = nocar = eng = spa = None
    if Hm:
        sp = sum(Hm[:13])
        eng = r1k(Hm[0], sp); spa = r1k(Hm[1], sp)
        ten = Hm[16] + Hm[17]
        own = r1k(Hm[16], ten)
        val = int(round(Hm[28])) if Hm[28] is not None else None
        rent = int(round(Hm[37])) if Hm[37] is not None else None
        rb = sum(Hm[38:42])
        burd = r1k(Hm[40] + Hm[41], rb)
        yr = int(round(Hm[53])) if Hm[53] is not None else None
        ut = sum(Hm[54:61])
        sfd = r1k(Hm[54], ut)
        hh = sum(Hm[66:70])
        nocar = r1k(Hm[66], hh)

    return [name, tag, mi, akey, round(lon, 3) if lon is not None else None, round(lat, 3) if lat is not None else None,
            pop, med_age, ba, grad, med_inc, wh, bl, hi, as_, mar, kids, own, val, rent, burd, yr, sfd, nocar, eng, spa]

H = json.load(open(HIST, encoding='utf8'))
cities = []
nbs = []
nb_city_names = []
nb_city_idx = {}

for mi in range(len(H['metros'])):
    ap = os.path.join(AREAS, f'{mi}.json')
    dp = os.path.join(DOTS, f'{mi}.json')
    if not os.path.exists(ap):
        continue
    A = json.load(open(ap, encoding='utf8'))
    lon0 = lat0 = kx = ky = x0 = y0 = None
    if os.path.exists(dp):
        D = json.load(open(dp, encoding='utf8'))
        lon0, lat0 = D['o']
        kx = math.cos(lat0 * math.pi / 180) * 111320 / D['u']
        ky = 110574 / D['u']
        x0, y0 = D['x0'], D['y0']
    def to_ll(lx, ly):
        if lon0 is None or lx is None or ly is None:
            return None, None
        return lon0 + (lx + x0) / kx, lat0 - (ly + y0) / ky

    # Major cities split into neighborhoods (A['city'])
    for j, c in enumerate(A.get('city', [])):
        nm, S, sf, Fm, Hm = c[0], c[1], c[2], c[3], c[4]
        ab = F2AB.get(sf, sf)
        # Approximate city centroid from its neighborhoods
        c_nbs = [e for e in A['a'] if e[1] == 1 and e[2] == nm]
        if c_nbs:
            lx = sum(e[5] for e in c_nbs) / len(c_nbs)
            ly = sum(e[6] for e in c_nbs) / len(c_nbs)
            lon, lat = to_ll(lx, ly)
        else:
            lon, lat = lon0, lat0
        v = pack_vec(nm, ab, mi, f'c:{j}', lon, lat, S, Fm, Hm)
        if v:
            cities.append(v)

    # Cities/towns (k==0) and Neighborhoods (k==1) in A['a']
    for j, e in enumerate(A['a']):
        nm, k, city_nm, _, _, lx, ly, S, sf, Fm, Hm = e
        lon, lat = to_ll(lx, ly)
        if k == 0:
            ab = F2AB.get(sf, sf)
            v = pack_vec(nm, ab, mi, f'a:{j}', lon, lat, S, Fm, Hm)
            if v:
                cities.append(v)
        else:
            ab = F2AB.get(sf, sf)
            ckey = f'{city_nm}, {ab}'
            if ckey not in nb_city_idx:
                nb_city_idx[ckey] = len(nb_city_names)
                nb_city_names.append(ckey)
            v = pack_vec(nm, nb_city_idx[ckey], mi, f'a:{j}', lon, lat, S, Fm, Hm)
            if v:
                nbs.append(v)

# Deduplicate any city with exact same (name, st) keeping larger pop, then sort by pop desc
seen = {}
for v in cities:
    k = (v[0], v[1])
    if k not in seen or v[6] > seen[k][6]:
        seen[k] = v
cities = sorted(seen.values(), key=lambda x: -x[6])
nbs = sorted(nbs, key=lambda x: (nb_city_names[x[1]], x[0]))

out = {'nc': nb_city_names, 'c': cities, 'n': nbs}
json.dump(out, open(OUT, 'w', encoding='utf8'), separators=(',', ':'))
print(f"Wrote {OUT}: {len(cities)} cities, {len(nbs)} neighborhoods across {len(nb_city_names)} cities; {os.path.getsize(OUT):,} bytes")
print("Top 5 cities:", [(x[0], x[1], x[6], x[10], x[19]) for x in cities[:5]])
print("Sample neighborhoods:", [(x[0], nb_city_names[x[1]], x[6], x[10], x[19]) for x in nbs if any(t in x[0] for t in ('Williamsburg','Silver Lake','Lincoln Park','Mission','Capitol Hill','Back Bay'))][:10])
