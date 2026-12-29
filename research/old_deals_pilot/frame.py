"""Random frame of merger proxies 2015-2024 -> outcome from the filer's own later SEC filings."""
import sys,gzip,json,random,re,os,datetime as dt
from concurrent.futures import ThreadPoolExecutor
S=os.path.dirname(os.path.abspath(__file__)); T='.'
sys.path[:0]=[T,T+'/tools']
from edgar_text import _get,to_text,_ex99
def index():
    f=S+'/index.json'
    if os.path.exists(f): return json.load(open(f))
    rows=[]
    for y in range(2015,2025):
        for q in range(1,5):
            r=_get(f'https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.gz')
            for l in gzip.decompress(r.content).decode('latin-1').splitlines():
                if l.startswith('DEFM14A '):
                    m=re.match(r'DEFM14A\s+(.*?)\s{2,}(\d+)\s+(\d{4}-\d\d-\d\d)\s+(\S+)',l)
                    if m: rows.append(m.groups())
    json.dump(rows,open(f,'w')); return rows
def D(s): return dt.date.fromisoformat(s)
def classify(row):
    name,cik,date,path=row
    try:
        j=_get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json').json()
        parts=[j['filings']['recent']]
        for x in j['filings']['files']:
            if x['filingTo']>=date: parts.append(_get('https://data.sec.gov/submissions/'+x['name']).json())
    except Exception as e: return dict(name=name,cik=cik,date=date,path=path,status='error '+repr(e)[:80])
    f=[]
    for p in parts: f+=list(zip(p['form'],p['filingDate'],p['items'],p['accessionNumber'],p['primaryDocument']))
    d0=D(date); after=sorted([x for x in f if D(x[1])>=d0],key=lambda x:x[1])
    win=[x for x in after if (D(x[1])-d0).days<=600]
    gone=[x for x in win if x[0] in('15-12B','15-12G','25','25-NSE','15-15D')]
    k201=[x for x in win if x[0]=='8-K' and ('2.01' in x[2] or '5.01' in x[2])]
    k102=[x for x in win if x[0].startswith('8-K') and '1.02' in x[2]]
    later=[x for x in after if x[0] in('10-K','10-Q') and (D(x[1])-d0).days>400]
    st='closed?' if gone and k201 else 'broken?' if k102 and later else 'other'
    return dict(name=name,cik=cik,date=date,path=path,sic=j.get('sic'),status=st,gone=gone[:2],k201=k201[:3],k102=k102[:4],later=len(later))
if __name__=='__main__':
    rows=index(); print('DEFM14A filings 2015-24:',len(rows))
    seen=set(); u=[]
    for r in sorted(rows,key=lambda r:(r[2],r[1])):
        k=(r[1],r[2][:4])
        if k not in seen: seen.add(k); u.append(r)
    random.Random(20261228).shuffle(u); print('unique company-years:',len(u))
    with ThreadPoolExecutor(6) as p: out=list(p.map(classify,u[:900]))
    json.dump(out,open(S+'/frame.json','w'),indent=0)
    from collections import Counter
    print(Counter((('SPAC' if o.get('sic')=='6770' else 'co'),o['status'][:7]) for o in out))
