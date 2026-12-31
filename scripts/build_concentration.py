"""Run from repo root with a cache directory argument: python -I scripts/build_concentration.py /tmp/centers
2000-2020: Census block-group mean centers. 1990: Summary Tape File 1A block groups at their internal points
(the Census Bureau published no 1990 block-group mean centers). Needs dbfread. Run build_concentration_early.py next."""
import csv, io, json, pathlib, re, sys, urllib.request, zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dbfread import DBF
cache = pathlib.Path(sys.argv[1])
cache.mkdir(exist_ok=True)
out = pathlib.Path('concentration')
out.mkdir(exist_ok=True)
STF = 'https://www2.census.gov/census_1990/'
def fetch(url):
    return urllib.request.urlopen(url, timeout=120).read()
def stf_file(item):                                               # table 0 of STF 1A: geography and total population
    ab, url = item
    path = cache/f'stf1a0{ab}.dbf'
    if not path.exists():
        data = fetch(url)
        if url.endswith('.zip'):
            z = zipfile.ZipFile(io.BytesIO(data))
            data = z.read(next(n for n in z.namelist() if n.lower().endswith('.dbf')))
        path.write_bytes(data)
    return path
def groups_1990(path):
    return [(r['STATEFP'], [round(int(r['INTPTLNG'])/10), round(int(r['INTPTLAT'])/10), r['POP100']])
            for r in DBF(path, encoding='latin1') if r['SUMLEV']=='150' and r['POP100']]

states = {}
def build_1990():
    urls = {}
    discs = sorted(set(re.findall(r'href="(CD90_1A_\d[^"]*/)"', fetch(STF).decode('latin1'))))
    for disc in discs:
        for name, ab, z in re.findall(r'href="(stf1a0([a-z]{2})\.dbf(\.zip)?)"', fetch(STF+disc).decode('latin1')):
            if ab not in urls or z: urls[ab] = STF+disc+name
    with ThreadPoolExecutor(6) as ex: paths = list(ex.map(stf_file, sorted(urls.items())))
    with ProcessPoolExecutor() as ex:
        for rows in ex.map(groups_1990, paths):
            for s, row in rows: states.setdefault(s, {}).setdefault(1990, []).append(row)
    total = sum(r[2] for v in states.values() for r in v[1990])
    print(1990, total)
    assert total == 248709873
if __name__ == '__main__': build_1990()
for year in (2000, 2010, 2020) if __name__ == '__main__' else ():
    base = f'https://www2.census.gov/geo/docs/reference/cenpop{year}/blkgrp/'
    names = sorted(set(re.findall(r'bg_\d\d_[a-z]+\.txt',urllib.request.urlopen(base).read().decode()))) if year==2000 else [f'CenPop{year}_Mean_BG.txt']
    total = 0
    for name in names:
        path = cache/name
        if not path.exists():
            urllib.request.urlretrieve(base+name,path)
        with path.open(encoding='utf-8-sig') as src:
            for row in csv.reader(src):
                if not row or not row[0].isdigit() or int(row[0])>56 or not int(row[4]): continue
                s = row[0].zfill(2)
                states.setdefault(s,{}).setdefault(year,[]).append([round(float(row[6])*1e5),round(float(row[5])*1e5),int(row[4])])
                total += int(row[4])
    print(year,total)
    assert total == {2000:281421906,2010:308745538,2020:331449281}[year]
assert len(states) in (0, 51)
for s, years in states.items():
    assert len(years)==4
    (out/(s+'.json')).write_text(json.dumps(years,separators=(',',':')))
