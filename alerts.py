"""Optional deployment-side email delivery. No credentials in source or browser."""
import os, smtplib, ssl, json, hashlib
from decimal import Decimal
from email.message import EmailMessage
CODES='crasm'
N=dict(c='預拌混凝土',r='鋼筋',a='瀝青混凝土',s='鋼板',m='金屬製品類',total='營造工程物價總指數')
def total_key(keys):
    k=''.join(x for x in CODES if x in keys and not ('m' in keys and x in 'rs'))
    return 'total-'+k if k else 'total'
def name(k):
    if k in N:return N[k]
    prefix,keys=k.split('-');return N[prefix]+'（不含'+'、'.join(N[x] for x in keys)+'）'
def summary(data,base,basis,threshold):
    rows={(r['month'],r['key']):r for r in data if r['basis']==basis}
    months=sorted({m for m,k in rows if m>=base})
    if not months:return None
    m=months[-1];t=Decimal(str(threshold));details=[]
    def calc(k):
        a,b=rows.get((base,k)),rows.get((m,k))
        if not a or not b:return None
        x,y=Decimal(str(a['value'])),Decimal(str(b['value']));d=(y/x-1)*100
        active=abs(d)-t>Decimal('0.000000001');rate=(abs(d)-t)*(1 if d>0 else -1) if active else Decimal(0)
        return x,y,d,active,rate
    for k in CODES:
        v=calc(k);details.append(f'{name(k)}：'+(f'{v[0]} → {v[1]}；漲跌 {v[2]:+.4f}%；'+('超過' if v[3] else '未超過')+'門檻' if v else '缺資料'))
    complete=all(calc(k) is not None for k in CODES);active=''.join(k for k in CODES if calc(k) and calc(k)[3]);selected=[]
    if complete:
        sc={'crasm':'情境一','cm':'情境二','cras':'情境三','':'情境四'}.get(active,'推導情境（待確認）')
        selected=[k for k in active if k!='m']
        if 'm' in active:
            rs=''.join(k for k in 'rs' if k in active);selected.append('m-'+rs if rs else 'm')
        selected.append(total_key(active))
    else:sc='基本指數不足，未判定'
    for role,k in [('附表內／',k) for k in selected]+[('附表外固定／','total-cam')]:
        v=calc(k);details.append(role+name(k)+'：'+(f'調整幅度 {v[4]:+.4f}%' if v else '缺資料，不可核算'))
    text=f'施工月 {m}｜基準月 {base}｜{basis}｜門檻 {t}%\n{sc}\n'+'\n'.join(details)+'\n指定契約口徑，正式估驗前請核對；缺資料不得替代。'
    return m,text

def deliver(data,previous,send=None):
    """Returns fingerprint after successful delivery only. Caller persists it."""
    if not os.getenv('CCI_SMTP_HOST') or not os.getenv('CCI_MAIL_TO') or not os.getenv('CCI_MAIL_BASE'):return previous,'未設定郵件通知'
    result=summary(data,os.environ['CCI_MAIL_BASE'],os.getenv('CCI_MAIL_BASIS','110年=100'),os.getenv('CCI_MAIL_LIMIT','2.5'))
    if not result:return previous,'尚無符合月份的資料'
    m,body=result;finger=hashlib.sha256(body.encode()).hexdigest()
    if finger==previous:return previous,'通知內容無變化'
    msg=EmailMessage();msg['Subject']='楠梓匝道物價指數更新 '+m;msg['From']=os.getenv('CCI_MAIL_FROM') or os.getenv('CCI_SMTP_USER','');msg['To']=os.environ['CCI_MAIL_TO'];msg.set_content(body)
    if send:send(msg)
    else:
        with smtplib.SMTP_SSL(os.environ['CCI_SMTP_HOST'],int(os.getenv('CCI_SMTP_PORT','465')),timeout=30,context=ssl.create_default_context()) as s:
            if os.getenv('CCI_SMTP_USER'):s.login(os.environ['CCI_SMTP_USER'],os.environ['CCI_SMTP_PASSWORD'])
            s.send_message(msg)
    return finger,'郵件已送出'
