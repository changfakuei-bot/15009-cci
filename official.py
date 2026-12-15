"""Strict parsing for public time-series workbooks; never guesses a missing base year."""
import re, io, csv, math
from datetime import datetime,date
from decimal import Decimal, InvalidOperation
BASE='https://ws.dgbas.gov.tw/001/Upload/463/relfile/10315/'
BOOKS={'c':BASE+'2741/cciitem1.xls','r':BASE+'2741/cciitem2.xls','s':BASE+'2741/cciitem4.xls','m':BASE+'2741/ccimetal.xls','total':BASE+'2729/ccispl.xls'}
LABELS={'c':'預拌混凝土','r':'鋼筋','s':'鋼板','a':'瀝青混凝土','m':'金屬製品類','total':'營造工程物價'}
def norm(v):return re.sub(r'\s+','',str(v or ''))
def num(v):
 try:
  x=Decimal(str(v).replace(',','').strip());return float(x) if x.is_finite() and 0<x<10000 else None
 except (InvalidOperation,ValueError):return None
def year(v):
 m=re.fullmatch(r'(?:民國)?(\d{3,4})年?',norm(v));return (int(m[1])+1911 if len(m[1])==3 else int(m[1])) if m else None
def month(v):
 if isinstance(v,(date,datetime)):return v.strftime('%Y-%m')
 m=re.fullmatch(r'(?:民國)?(\d{3,4})[年/\-.](\d{1,2})月?(?:[rRpP＊*])?',norm(v))
 if not m:return None
 y=int(m[1])+(1911 if len(m[1])==3 else 0);n=int(m[2]);return f'{y:04}-{n:02}' if 1900<=y<=2100 and 1<=n<=12 else None
def basis(rows):
 text=' '.join(norm(v) for row in rows[:18] for v in row)
 m=re.search(r'(?:民國)?(\d{3,4})年?平均(?:為|=|＝)100|(?:民國)?(\d{3,4})年?(?:=|＝)100',text)
 if not m:raise ValueError('未辨識統計基期')
 y=int(m[1] or m[2]);y-=1911 if y>1911 else 0
 if not 50<=y<=200:raise ValueError('統計基期異常')
 return f'{y}年=100'
def parse_grid(rows,key,source):
 b=basis(rows);out={}; yr=None
 # Official annual-by-month workbook: require matching title, explicit basis, and all 12 month headers.
 title=''.join(norm(v) for row in rows[:2] for v in row)
 for i,row in enumerate(rows[:15]):
  if len(row)<13 or norm(row[0])!='民國年' or [norm(v) for v in row[1:13]]!=[f'{j}月' for j in range(1,13)]:continue
  if LABELS[key] not in title or '年增率' in title:raise ValueError('工作簿指數名稱不符或為年增率')
  for rr in rows[i+1:]:
   if not rr:continue
   yy=rr[0]
   if isinstance(yy,(int,float)) and 60<=yy<=200 and int(yy)==yy:yr=int(yy)+1911
   else:yr=year(yy)
   if not yr:continue
   for j in range(1,min(13,len(rr))):
    v=num(rr[j])
    if v is not None:out[f'{yr:04}-{j:02}']=v
  if out:return [(m,key,b,v,source) for m,v in sorted(out.items())]
 # Explicit index column; never treat a percent-change column as an index.
 for i,row in enumerate(rows[:35]):
  cols=[j for j,v in enumerate(row) if norm(v) in ('定基指數','指數','Index','FixedIndex','物價指數',LABELS[key]+'指數')]
  if len(cols)!=1:continue
  col=cols[0]
  for rr in rows[i+1:]:
   if not rr:continue
   lead=rr[:col];m=next((month(x) for x in lead if month(x)),None)
   if not m:
    for x in lead:
     yy=year(x)
     if yy:yr=yy
    mm=next((re.fullmatch(r'(\d{1,2})月(?:[rRpP＊*])?',norm(x)) for x in lead if re.fullmatch(r'(\d{1,2})月(?:[rRpP＊*])?',norm(x))),None)
    if yr and mm and 1<=int(mm[1])<=12:m=f'{yr:04}-{int(mm[1]):02}'
   v=num(rr[col]) if len(rr)>col else None
   if m and v is not None:out[m]=v
  if out:break
 if not out:raise ValueError('未辨識明確月份及定基指數欄；需核對官方工作簿格式')
 return [(m,key,b,v,source) for m,v in sorted(out.items())]
def workbook(raw,key,source):
 import xlrd
 book=xlrd.open_workbook(file_contents=raw);errors=[]
 for s in book.sheets():
  rows=[]
  for i in range(s.nrows):
   row=[]
   for cell in s.row(i):
    row.append(xlrd.xldate_as_datetime(cell.value,book.datemode) if cell.ctype==xlrd.XL_CELL_DATE else cell.value)
   rows.append(row)
  try:return parse_grid(rows,key,source)
  except ValueError as e:errors.append(str(e))
 raise ValueError('; '.join(errors) or '空白工作簿')
