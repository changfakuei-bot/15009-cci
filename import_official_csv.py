import csv, re, statistics, json, sys
from pathlib import Path
from decimal import Decimal
MAP={"2.預拌混凝土指數":"c","16.鋼筋指數":"r","18.鋼板指數":"s","71.瀝青混凝土指數":"a","金屬製品類指數":"m","(四)金屬製品類":"m","營造工程總指數":"total","不含16.鋼筋、18.鋼板之[金屬製品類]指數":"m-rs","不含2.預拌混凝土、16.鋼筋、18.鋼板、71.瀝青混凝土之總指數":"total-cras","不含[金屬製品類]之總指數":"total-m"}
MAP.update({'不含2.預拌混凝土、71.瀝青混凝土、[金屬製品類]之總指數': 'total-cam', '不含2.預拌混凝土、[金屬製品類]之總指數': 'total-cm', '不含71.瀝青混凝土、[金屬製品類]之總指數': 'total-am'})
# Exact official headers for all canonical exclusion combinations.
from itertools import combinations
ITEMS={'c':'2.預拌混凝土','r':'16.鋼筋','s':'18.鋼板','a':'71.瀝青混凝土','m':'[金屬製品類]'}
for n in range(1,6):
    for group in combinations('crsam',n):
        if 'm' in group and any(k in group for k in 'rs'):continue
        MAP['不含'+'、'.join(ITEMS[k] for k in group)+'之總指數']='total-'+''.join(k for k in 'crasm' if k in group)
MAP.update({'不含16.鋼筋之[金屬製品類]指數':'m-r','不含18.鋼板之[金屬製品類]指數':'m-s'})
LINKS={"年/月":"https://www.stat.gov.tw/CCI/CCI_Site/index.aspx","統計期":"https://nstatdb.dgbas.gov.tw/dgbasAll/webMain.aspx?funid=A030502015&sys=210"}
def parse(path):
    path=Path(path); return parse_bytes(path.read_bytes(),path.name)

def parse_bytes(raw, filename, origin=None):
    path=Path(filename)
    try: text=raw.decode("utf-8-sig")
    except UnicodeError: text=raw.decode("cp950")
    rows=list(csv.reader(text.splitlines(),skipinitialspace=True)); idx=next((i for i,r in enumerate(rows) if r and r[0] in LINKS),None)
    if idx is None: raise ValueError(f"{path.name}: 無法辨識表頭")
    header=rows[idx]; cols=[(i,MAP[h]) for i,h in enumerate(header) if h in MAP]; out=[]
    for i,k in cols:
        vals={}
        for r in rows[idx+1:]:
            if not r: continue
            m=re.fullmatch(r"(\d{3})(?:/|年)(\d{1,2})月?",r[0].strip())
            if not m:continue
            y,mo=map(int,m.groups()); assert 1<=mo<=12
            dt=f"{y+1911}-{mo:02}"; v=Decimal(r[i]); assert v.is_finite() and v>0
            if dt in vals and vals[dt]!=v: raise ValueError(f"{path.name}: 重複月份衝突")
            vals[dt]=v
        explicit=bool(re.search(r"民國110年\s*=\s*100",text))
        if not explicit:
            base=[v for m,v in vals.items() if m.startswith("2021-")]
            if len(base)!=12 or abs(statistics.mean(base)-100)>Decimal("0.01"): raise ValueError(f"{path.name}: 無法確認110年基期")
        note="原檔明示110年=100" if explicit else "原檔未標基期；110年12個月平均約100，暫認110年基期，須核對平台設定"
        source=f"官方匯出CSV：{path.name}｜{header[i]}｜{note}｜{origin or LINKS[header[0]]}"
        out += [dict(month=m,key=k,basis="110年=100",value=float(v),source=source) for m,v in sorted(vals.items())]
    if not out: raise ValueError(f"{path.name}: 無本案可辨識的定基指數")
    return out
def merge(paths):
    out={}
    for path in paths:
        for r in parse(path):
            k=(r['month'],r['key'],r['basis']); old=out.get(k)
            if old and old['value']!=r['value']:raise ValueError(f"來源衝突：{k}")
            if not old or '原檔明示' in r['source']:out[k]=r
    return [out[k] for k in sorted(out)]
if __name__=='__main__':
    rows=merge(sys.argv[1:]); w=csv.DictWriter(sys.stdout,fieldnames=['month','key','basis','value','source']);w.writeheader();w.writerows(rows)
