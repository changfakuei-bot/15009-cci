"""Update helpers. Official raw CSVs only, no reconstructed indices."""
from pathlib import Path
from urllib.parse import urlparse
from hashlib import sha256
from collections import defaultdict
from import_official_csv import parse_bytes

def official_url(url):
    p=urlparse(url)
    if p.scheme!='https' or not p.hostname or not any(p.hostname==d or p.hostname.endswith('.'+d) for d in ('stat.gov.tw','dgbas.gov.tw')) or p.username or p.password or p.port not in (None,443):
        raise ValueError('須為主計總處 HTTPS 網址')
    return url

def csv_bundle(raw,filename,source=None):
    if source:official_url(source)
    return [(r['month'],r['key'],r['basis'],r['value'],r['source']) for r in parse_bytes(raw,filename,source)]

def coverage(data,keys,basis='110年=100'):
    sets=defaultdict(set)
    for row in data:
        if row['basis']==basis and row['key'] in keys:sets[row['month']].add(row['key'])
    latest=max(sets,default=None)
    complete=max((m for m,k in sets.items() if keys<=k),default=None)
    return dict(basis=basis,latest=latest,complete=complete,required=len(keys),available=len(sets[latest]) if latest else 0,missing=sorted(keys-sets[latest]) if latest else sorted(keys))

def inbox_files(path,seen):
    """Hash file contents; identical downloads do not replay old data."""
    path=Path(path);path.mkdir(parents=True,exist_ok=True)
    for p in sorted(path.glob('*.csv')):
        if p.is_symlink() or not p.is_file():continue
        if p.stat().st_size>30_000_000:raise ValueError('CSV 過大：'+p.name)
        raw=p.read_bytes();finger=sha256(raw).hexdigest()
        if finger not in seen:yield p.name,raw,finger
