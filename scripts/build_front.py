"""The front page's figures, gathered from the site's other data files, so the page doesn't have to load them all.
Usage: python -I build_front.py <folder with flows.json, births.json, econ.json, rpp.json, social.json, home.json, health.json,
politics.json> front.json   (run it again after any of those change)
front.json: {"y": {figure: its year}, "s": [one {figure: value} per state, in the site's order], "us": {...}}
  net, rate: moves in from other states minus moves out, a year over the last five surveys, and that per 1,000 residents; hg: share of residents born in the state;
  kp: share of people born there who still live there; rpp: cost of living (U.S. = 100); pci: income per person after cost of living;
  inc: median household income; rent: median rent; le: life expectancy; pvi: partisan lean (+ Republican); m24: 2024 margin (+ Republican)
The formulas match stateMetrics in extras.js and rkStats and drawNation in index.html.
"""
import json, os, sys

SRC, OUT = sys.argv[1:3]
load = lambda n: json.load(open(os.path.join(SRC, n + '.json'), encoding='utf-8'))
SFIPS = ['01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25',
         '26', '27', '28', '29', '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46', '47', '48',
         '49', '50', '51', '53', '54', '55', '56']
N = range(51)
flows, births, econ, rpp, soc, home, health, pol = map(load, ['flows', 'births', 'econ', 'rpp', 'social', 'home', 'health', 'politics'])

ys = sorted(flows['years'])[-5:]
net = [0] * 51
for y in ys:
    for c, o, e, *_ in flows['years'][y]['f']:
        if o < 51:
            net[c] += e / len(ys)
            net[o] -= e / len(ys)

def pop(i):   # the survey tables give no population for some years
    v = [p for p in (flows['years'][y]['pop'].get(str(i)) for y in ys) if p]
    return sum(v) / len(v)

by = max(births['years'])
res, native, born = [0] * 51, [0] * 51, [0] * 51
for r, b, v in births['years'][by]:
    if r < 51:
        res[r] += v
        if b < 51:
            born[b] += v
        if b == r:
            native[r] += v

ry = rpp['y'][-1]
ei = econ['iy'].index(ry)
ly = len(health['ley']) - 1
S = []
for i, f in enumerate(SFIPS):
    e, k = econ['s'][i], rpp['s'][i]['all'][-1]
    S.append({'net': round(net[i]), 'rate': round(net[i] / pop(i) * 1000, 2),
              'hg': round(native[i] / res[i], 4), 'kp': round(native[i] / born[i], 4), 'rpp': k,
              'pci': round(e['pi'][ei] * 1e6 / e['pop'][ei] / (k / 100)), 'inc': soc['st'][f][61], 'rent': home['st'][f][37],
              'le': health['le']['st'][i]['T'][ly], 'pvi': pol['s'][i][0], 'm24': pol['s'][i][1]})
assert len(S) == 51 and abs(sum(net)) < 1
us = {'hg': round(sum(native) / sum(res), 4), 'le': health['le']['us']['T'][ly]}
Y = {'move': f'{ys[0]}–{ys[-1]}', 'born': int(by), 'rpp': ry, 'acs': soc['y'], 'le': health['ley'][ly], 'pvi': 2024}
json.dump({'y': Y, 's': S, 'us': us}, open(OUT, 'w'), separators=(',', ':'), ensure_ascii=False)
print(Y, us, os.path.getsize(OUT), 'bytes')
