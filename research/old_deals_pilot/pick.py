import json,re,os,sys
from concurrent.futures import ThreadPoolExecutor
from frame import S,_get,to_text,_ex99
fr=[o for o in json.load(open(S+'/frame.json')) if o.get('sic')!='6770']
def doc(cik,x): 
    r=_get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{x[3].replace('-','')}/{x[4]}"); return re.sub(r'\s+',' ',to_text(r.content)) if r else ''
MA=r'(agreement and plan of (merger|reorganization)|merger agreement|(purchase|transaction|business combination) agreement|arrangement agreement)'
def broke(o):
    for x in o['k102']:
        t=doc(o['cik'],x); i=t.find('1.02'); w=t[i:i+3500] if i>=0 else t[:3500]
        if re.search(MA,w,re.I) and re.search(r'terminat',w,re.I):
            o['proof']=dict(date=x[1],acc=x[3],text=w[:900]); return o
    return None
def closed(o):
    for x in o['k201']:
        t=doc(o['cik'],x); m=re.search(r'(completed|consummat\w+|effective time)[^.]{0,250}\bmerger|merger[^.]{0,250}(completed|consummat\w+|became effective)',t,re.I)
        if m: o['proof']=dict(date=x[1],acc=x[3],text=t[max(0,m.start()-200):m.start()+500]); return o
    return None
with ThreadPoolExecutor(6) as p:
    B=[o for o in p.map(broke,[o for o in fr if o['status']=='broken?']) if o]
    C=[o for o in p.map(closed,[o for o in fr if o['status']=='closed?'][:60]) if o]
print('broken confirmed by merger-agreement text',len(B),'of',sum(o['status']=='broken?' for o in fr),'| closed confirmed',len(C),'of first 60')
for o in B: o['outcome']='broken'
for o in C: o['outcome']='closed'
def proxy(o):
    u='https://www.sec.gov/Archives/'+o['path']; r=_get(u)
    if not r: return None
    s=r.content.decode('utf-8','replace'); m=re.search(r'(?s)<TYPE>DEFM14A.*?<TEXT>(.*?)</TEXT>',s)
    t=to_text(m.group(1) if m else s); o['chars']=len(t); o['id']=f"{o['outcome'][0].upper()}{int(o['cik'])}"
    open(f"{S}/{o['id']}.txt",'w',encoding='utf-8').write(t); return o
sel=B[:26]+C[:40]
with ThreadPoolExecutor(6) as p: sel=[o for o in p.map(proxy,sel) if o]
json.dump(sel,open(S+'/sel.json','w'),indent=1)
for o in sel: print(o['id'],o['name'][:38],o['date'],o['proof']['date'],o['chars'])
for o in sel[:26]: print('--',o['name'],o['proof']['text'][:330].encode('ascii','replace').decode())
