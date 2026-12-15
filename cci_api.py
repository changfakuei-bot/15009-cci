"""Replay public CCI query captured in a sanitized HAR. No browser credentials."""
import csv, io, json, re, urllib.request, urllib.error, time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from html.parser import HTMLParser
from itertools import combinations
from import_official_csv import parse_bytes, MAP
from alerts import total_key, CODES

URL='https://www.stat.gov.tw/CCI/CCI_Site/CCIPrice/PartialPriceClassesList.aspx'
ITEM={'c':'2','r':'16','s':'18','a':'71'}
EXPECTED=set(CODES)|{'m-r','m-s','m-rs'}|{total_key([k for j,k in enumerate(CODES) if i&(1<<j)]) for i in range(32)}-{'total'}
class Table(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.rows=[];self.row=None;self.cell=None
 def handle_starttag(self,tag,attrs):
  if tag=='tr':
   # Official HTML may omit </tr> before the next row.
   if self.row is not None:self.rows.append(self.row)
   self.row=[]
  if tag in ('td','th') and self.row is not None:self.cell=[]
 def handle_data(self,data):
  if self.cell is not None:self.cell.append(data)
 def handle_endtag(self,tag):
  if tag in ('td','th') and self.cell is not None:
   self.row.append(''.join(self.cell).strip());self.cell=None
  if tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None

def query_plan():
 # First replay exact observed combination; other combinations need live validation.
 out=[('ca',True)]
 out += [(''.join(c),False) for n in range(1,5) for c in combinations('crsa',n)]
 out += [(c,True) for c in ('','c','a')]
 return out

def make_body(items,metal,end=None):
 end=end or (datetime.now(ZoneInfo('Asia/Taipei')).date().replace(day=1)-timedelta(days=1))
 data={'CategoriesId':','.join(ITEM[x] for x in 'crsa' if x in items),'CategoryIds':'7' if metal else '', 'CategoryType':'PCLS','CorrespondsBYr':2013,'CorrespondsBMn':1,'CorrespondsEYr':end.year,'CorrespondsEMn':end.month}
 return json.dumps({'cmd':'DwExL','data':json.dumps(data,separators=(',',':'))},separators=(',',':')).encode()

def post(body):
 req=urllib.request.Request(URL,data=body,method='POST',headers={'Content-Type':'application/json; charset=UTF-8','Accept':'application/json, text/javascript, */*; q=0.01','X-Requested-With':'XMLHttpRequest','Origin':'https://www.stat.gov.tw','Referer':'https://www.stat.gov.tw/CCI/CCI_Site/index.aspx','User-Agent':'CCI-project-monitor/1.0'})
 with urllib.request.urlopen(req,timeout=60) as r:
  if r.geturl()!=URL:raise ValueError('官方端點重新導向，拒絕匯入')
  raw=r.read(5_000_001)
 if len(raw)>5_000_000:raise ValueError('官方回應過大')
 return raw

def post_retry(body, send=post, sleep=time.sleep):
 # Retry only transient network failures, never invalid response data.
 for attempt in range(3):
  try:return send(body)
  except urllib.error.HTTPError as e:
   if e.code not in (408,429,500,502,503,504) or attempt==2:raise
  except (urllib.error.URLError,TimeoutError,ConnectionError):
   if attempt==2:raise
  sleep(10*(attempt+1))

def parse_response(raw,items,metal):
 obj=json.loads(raw)
 if not isinstance(obj,dict) or not isinstance(obj.get('PageHtml'),str):raise ValueError('官方回應未含 PageHtml')
 t=Table();t.feed(obj['PageHtml'])
 if not t.rows or t.rows[0][0]!='年/月':raise ValueError('官方表頭不符')
 head=t.rows[0];cols=[i for i,h in enumerate(head) if h in MAP]
 if len({MAP[head[i]] for i in cols})!=len(cols):raise ValueError('官方欄名重複')
 # Confirm response corresponds to the exclusion actually requested.
 target=total_key(list(items)+(['m'] if metal else []))
 need={target}|set(items)|({'m'} if metal else set())
 # Steel exclusion queries also provide reduced metal subindices (verify at batch level).
 if not need<=set(MAP[head[i]] for i in cols):raise ValueError('官方回傳欄位與指定排除組合不符：'+target)
 if any(len(r)!=len(head) for r in t.rows):raise ValueError('官方資料表欄數不一致')
 out=io.StringIO();csv.writer(out).writerows(t.rows)
 parsed=parse_bytes(out.getvalue().encode(),'CCI-API-'+target+'.csv',URL)
 result=[(r['month'],r['key'],r['basis'],r['value'],r['source'].replace('官方匯出CSV','官方CCI查詢回應')) for r in parsed if r['key'] in EXPECTED]
 # Reject missing month inside any returned series; no interpolation.
 groups={}
 for m,k,b,v,s in result:groups.setdefault(k,set()).add(m)
 reference=groups[target]
 if any(g!=reference for g in groups.values()):raise ValueError('官方回應月份不一致')
 for a,b in zip(sorted(reference),sorted(reference)[1:]):
  y,n=map(int,a.split('-'));expected=f'{y+(n==12):04}-{n%12+1:02}'
  if b!=expected:raise ValueError('官方回應中間月份缺漏')
 if min(reference)!='2013-01':raise ValueError('官方回應歷史起始月不符')
 return result

def fetch_all(send=post_retry,end=None):
 import time
 rows={};months=None
 for i,(items,metal) in enumerate(query_plan()):
  if i:time.sleep(1)
  got=parse_response(send(make_body(items,metal,end)),items,metal)
  current={r[0] for r in got}
  if months is None:months=current
  if months!=current:raise ValueError('各組官方回應期間不同，暫不匯入')
  for m,k,b,v,s in got:
   key=(m,k,b)
   if key in rows and rows[key][3]!=v:raise ValueError('同批官方回應數值衝突：'+str(key))
   rows[key]=(m,k,b,v,s)
 if {r[1] for r in rows.values()}!=EXPECTED:raise ValueError('官方特殊指數組合未齊備')
 if len(rows)!=len(months)*len(EXPECTED):raise ValueError('官方特殊指數月份未齊備')
 return list(rows.values())

if __name__=='__main__':
 import sys
 try:
  if '--all' in sys.argv:
   rows=fetch_all();print('全部特殊指數查詢成功：',len(rows),'筆；最新月份',max(x[0] for x in rows))
  else:
   rows=parse_response(post_retry(make_body('ca',True)),'ca',True)
   latest=max(x[0] for x in rows);print('單一組合查詢成功；最新月份',latest)
   for m,k,b,v,s in rows:
    if m==latest:print(k,v)
 except Exception as e:
  print('官方連線或格式驗證失敗：',e);sys.exit(1)
