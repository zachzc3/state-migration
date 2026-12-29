"""Run from repo root with a cache directory argument. Census block-group mean centers."""
import csv, json, pathlib, re, sys, urllib.request
cache = pathlib.Path(sys.argv[1])
cache.mkdir(exist_ok=True)
out = pathlib.Path('concentration')
out.mkdir(exist_ok=True)
states = {}
for year in (2000, 2010, 2020):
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
assert len(states)==51
for s, years in states.items():
    assert len(years)==3
    (out/(s+'.json')).write_text(json.dumps(years,separators=(',',':')))
