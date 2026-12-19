"""Scheduled cloud update: atomic publication, retains all earlier versions."""
import json, os, sys, time, urllib.request
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from official import BOOKS, workbook
from cci_api import fetch_all, EXPECTED
from update_support import coverage
ROOT=Path(__file__).resolve().parent
DEST=ROOT/'public/data.json'
KEYS=EXPECTED|{'total'}
def now():return datetime.now(ZoneInfo('Asia/Taipei')).isoformat(timespec='seconds')
def ident(r):return r['month'],r['key'],r['basis']
def initial():
 data=json.loads((ROOT/'seed.json').read_text());return dict(data=data,history=[],revisions=[],events=[],status='初始資料已核對；尚未執行雲端更新',mail_status='暫不啟用',coverage=coverage(data,KEYS),health=[],last_checked=None,updating=False)
def save(p):
 tmp=DEST.with_suffix('.tmp');tmp.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':')),encoding='utf-8');os.replace(tmp,DEST)
def total_fetch():
 for attempt in range(3):
  try:
   req=urllib.request.Request(BOOKS['total'],headers={'User-Agent':'CCI-project-monitor/1.0'})
   with urllib.request.urlopen(req,timeout=60) as resp: raw=resp.read(5000001)
   if len(raw)>5000000:raise ValueError('總指數檔案過大')
   return workbook(raw,'total',BOOKS['total'])
  except (OSError,TimeoutError):
   if attempt==2:raise
   time.sleep(10*(attempt+1))
def merge(p,special,total,stamp,end):
 # Validate all 28 series, matching most recent month, no regression or missing month.
 if not special or not total:raise ValueError('官方資料缺漏')
 if {r[1] for r in special}!=EXPECTED or {r[1] for r in total}!={'total'}:raise ValueError('指數組合不完整')
 if any(r[2]!='110年=100' for r in special+total):raise ValueError('統計基期變更，需人工確認後再匯入')
 sm=max(r[0] for r in special);tm=max(r[0] for r in total)
 if sm!=tm or sm>end or sm<p['coverage']['complete']:raise ValueError('官方資料月份不一致、超出查詢期或倒退')
 months={r[0] for r in special}; totalmonths={r[0] for r in total}
 if not months<=totalmonths:raise ValueError('總指數缺月份')
 new={};old={ident(r):r for r in p['data']}; history=list(p['history']); revisions={ident(r):r for r in p['revisions']}; added=changed=0
 for m,k,b,v,s in special+total:
  if not 0<v<10000:raise ValueError('指數值異常')
  r=dict(month=m,key=k,basis=b,value=v,source=s,time=stamp);i=ident(r)
  if i in new and new[i]['value']!=v:raise ValueError('同批來源衝突')
  new[i]=r
 if len([i for i in new if i[1]!='total'])!=len(months)*len(EXPECTED):raise ValueError('特殊指數缺月份')
 for i,r in new.items():
  prev=old.get(i)
  if prev and prev['value']==r['value']:continue
  if prev:
   if i not in revisions:history.append(prev)
   first=revisions.get(i,{}).get('first',prev['value']);revisions[i]=dict(month=r['month'],key=r['key'],basis=r['basis'],first=first,latest=r['value'],time=stamp);changed+=1
  else:added+=1
  history.append(r);old[i]=r
 data=[old[i] for i in sorted(old)]; cov=coverage(data,KEYS)
 if cov['latest']!=cov['complete'] or cov['complete']!=sm:raise ValueError('最新月份資料未齊備')
 msg=f'官方28種指數驗證通過；新增 {added} 筆、修正 {changed} 筆；最新完整月 {sm}'
 events=(p['events']+[dict(time=stamp,message=msg)])[-100:] if added or changed else p['events']
 return dict(data=data,history=history,revisions=list(revisions.values()),events=events,status=msg,mail_status='暫不啟用',coverage=cov,health=[dict(source='官方CCI 19組',rows=len(special),ok=True),dict(source='完整總指數Excel',rows=len(total),ok=True)],last_checked=stamp,updating=False)
def record(stamp, message, failed=False):
    line = f'{stamp} | {message}'
    print(line, file=sys.stderr if failed else sys.stdout)
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        try:
            with open(summary, 'a', encoding='utf-8') as out:
                out.write('### CCI 每日檢查（V6）\n\n' + line + '\n')
        except OSError as exc:
            print('無法寫入執行摘要', exc, file=sys.stderr)

def run():
    stamp = now()
    try:
        # Never silently regenerate a missing production history from the seed.
        current = json.loads(DEST.read_text(encoding='utf-8'))
        end = datetime.now(ZoneInfo('Asia/Taipei')).date().replace(day=1) - timedelta(days=1)
        special = fetch_all(end=end)
        total = total_fetch()
        candidate = merge(current, special, total, stamp, end.strftime('%Y-%m'))
        def values(snapshot):
            return {ident(r): r['value'] for r in snapshot['data']}
        if values(current) == values(candidate):
            record(stamp, candidate['status'] + '。數值無異動，未寫入網站資料。')
            return 0
        save(candidate)
        record(stamp, candidate['status'] + '。已更新 public/data.json，請另查 Git 推送及 Netlify 發布結果。')
        return 0
    except Exception as exc:
        record(stamp, '檢查失敗，未發布新資料。請查看執行紀錄。', failed=True)
        print(str(exc)[:500], file=sys.stderr)
        return 1

if __name__=='__main__':
 if '--init' in sys.argv:
  if DEST.exists():raise SystemExit('拒絕覆蓋既有資料')
  save(initial())
 else:raise SystemExit(run())
