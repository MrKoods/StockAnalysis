import json,glob,os,sys,datetime as dt
P=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[P+'/../p1']
from desk.deals.extract import _num,appears
from collections import Counter
R=[json.load(open(f)) for f in sorted(glob.glob(P+'/[BC][0-9]*.json'))]
def ok(d,k):
    a,b=_num(d['read']['a' if 'a' in d['read'] else 'terms'].get(k)),_num((d['read'].get('check') or d['read'].get('b')).get(k))
    return a if a and b and abs(a-b)<=.005*max(a,b) else None
def same(d,k): a=d['read'].get('terms',d['read'].get('a'));b=d['read'].get('check',d['read'].get('b')); return a.get(k) if a.get(k)==b.get(k) else None
rows=[]
for d in R:
    a=d['read'].get('terms') or d['read'].get('a')
    if not isinstance(a,dict): print('unreadable',d['name']); continue
    kind=same(d,'consideration'); cash=ok(d,'cash_per_share'); r=ok(d,'stock_ratio'); A=ok(d,'acquirer_recent_price')
    K=cash if kind=='cash' else (r*A if kind=='stock' and r and A and a.get('stock_issuer')=='acquirer' else (cash+r*A if kind=='cash_and_stock' and cash and r and A else None))
    D,Q=ok(d,'unaffected_price'),ok(d,'recent_price'); od=same(d,'outside_date')
    p=(Q-D)/(K-D) if K and D and Q and K>D else None
    rows.append(dict(id=d['id'],name=d['name'][:28],out=d['outcome'],target=same(d,'is_target'),kind=a.get('consideration'),K=K,D=D,Q=Q,Qd=same(d,'recent_price_date'),od=od,p=p,proxy=d['date'],end=(d.get('proof') or {}).get('date'),status=d['read']['status']))
print('deals read',len(rows),Counter((r['out'],r['target']) for r in rows))
T=[r for r in rows if r['target'] is True]
for g in('broken','closed'):
    t=[r for r in T if r['out']==g]; n=len(t); print(g,'targets',n,{k:sum(bool(r[k]) for r in t) for k in('K','D','Q','od','p')},Counter(r['kind'] for r in t))
c=[r for r in T if r['kind']=='cash']; print('cash targets',len(c),{k:sum(bool(r[k]) for r in c) for k in('K','D','Q','od','p')})
for r in sorted(T,key=lambda r:(r['out'],r['kind'] or '')): print({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items() if k!='target'})
print('non-target:',[(r['id'],r['name'],r['target']) for r in rows if r['target'] is not True])
