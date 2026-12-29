import sys,os,json,re
P=os.path.dirname(os.path.abspath(__file__)); S=os.path.dirname(P); sys.path[:0]=[P,S+'/p1',S+'/p1/tools']
from concurrent.futures import ThreadPoolExecutor
from desk.deals import extract as ex
from frame import _get,to_text
ex.FIELDS=dict(ex.FIELDS, recent_price="target's closing price on the most recent practicable date before this document was filed (NOT the pre-announcement price), else null",
  recent_price_date="date of that recent price, YYYY-MM-DD", acquirer_recent_price="the buyer's closing price on that same recent date if any stock is received, else null")
ex.KEY_NUMBERS=ex.KEY_NUMBERS+('recent_price','acquirer_recent_price')
ex.KEY_PHRASES=(r'latest practicable',r'most recent practicable',r'last practicable')+ex.KEY_PHRASES
names='STEWART INFO|KLA TENCOR|TEGNA|IROBOT|MCGRATH|BAKER HUGHES|PARTNERS BANCORP|BATTALION|Medley Capital|Southcross|Sunworks|MONEYGRAM|MAGNACHIP|Vivint Solar|Inuvo|HAWAIIAN ELECTRIC|BIOCRYST|COFFEE HOLDING'
fr=json.load(open(P+'/frame.json')); sel=json.load(open(P+'/sel.json')); have={o['id'] for o in sel}
B=[o for o in fr if o['status']=='broken?' and re.search(names,o['name'],re.I)]
for o in B: o.update(outcome='broken',id='B'+str(int(o['cik'])))
deals=B+[o for o in sel if o['outcome']=='closed']
def go(o):
    f=f"{P}/{o['id']}.txt"
    if not os.path.exists(f):
        s=_get('https://www.sec.gov/Archives/'+o['path']).content.decode('utf-8','replace'); m=re.search(r'(?s)<TYPE>DEFM14A.*?<TEXT>(.*?)</TEXT>',s)
        open(f,'w',encoding='utf-8').write(to_text(m.group(1) if m else s))
    t=open(f,encoding='utf-8').read(); c=f"{P}/{o['id']}.json"
    if os.path.exists(c): return
    try: r=ex.extract(o['name'],'DEFM14A',t)
    except Exception as e: print(o['id'],repr(e)[:200],flush=True); return
    json.dump(dict(o,read=r),open(c,'w'),indent=1); print(o['id'],o['name'][:30],r['status'],r['problems'],flush=True)
if __name__=='__main__':
    print(len(B),'broken',len(deals),'total',flush=True)
    with ThreadPoolExecutor(5) as p: list(p.map(go,deals))
    print('DONE')
