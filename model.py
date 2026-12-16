"""Deterministic single-part, weekly inventory planning game (synthetic scenario)."""
from dataclasses import dataclass, field
from copy import deepcopy
from math import floor

HORIZON = 24
STORES = ('A1','A2','B1','B2')
NODES = ('U','A','B',*STORES)
PARENT = {'U':'Supplier','A':'U','B':'U','A1':'A','A2':'A','B1':'B','B2':'B'}
LABEL = {'U':'Upstream DC','A':'Regional DC A','B':'Regional DC B','A1':'Store A1','A2':'Store A2','B1':'Store B1','B2':'Store B2'}
LEAD = {n: 2 if n=='U' else 1 for n in NODES}
DESC = {'U':STORES,'A':('A1','A2'),'B':('B1','B2'),**{s:(s,) for s in STORES}}
# Synthetic perfect forecast: deliberately staggered introductions and tails.
PROFILES = {'A1':(5,18,15),'A2':(6,20,11),'B1':(7,21,13),'B2':(8,22,9)}
def demand(s, w):
    start,end,peak=PROFILES[s]
    if not start<=w<=end: return 0
    return max(1, round(peak*min(1,(w-start+1)/3,(end-w+1)/4)))

@dataclass(frozen=True)
class Window:
    start:int
    end:int
    def allows(self,w): return self.start<=w<=self.end

@dataclass
class Plan:
    stocking:dict
    customer:dict
    final_buy:int=15
    fallback:dict=field(default_factory=lambda:{'A':True,'B':True})
    def validate(self):
        if set(self.stocking)!=set(NODES) or set(self.customer)!=set(STORES) or set(self.fallback)!={'A','B'}: raise ValueError('Incomplete plan')
        for win in [*self.stocking.values(),*self.customer.values()]:
            if not 1<=win.start<=win.end<=HORIZON: raise ValueError('Use valid inclusive week windows')
        if not 0<=self.final_buy<=HORIZON: raise ValueError('Invalid final buy week')

def default_plan():
    return Plan(dict(zip(NODES,[Window(3,20),Window(4,19),Window(6,21),Window(5,14),Window(6,16),Window(7,16),Window(8,17)])),{s:Window(PROFILES[s][0],PROFILES[s][1]) for s in STORES})

@dataclass(frozen=True)
class Shipment:
    node:str
    qty:int
    arrival:int

@dataclass
class State:
    plan:Plan
    week:int=1
    stock:dict=field(default_factory=lambda:dict.fromkeys(NODES,0))
    pipeline:list=field(default_factory=list)
    history:list=field(default_factory=list)
    def __post_init__(self): self.plan.validate()

def opening(state):
    stock=state.stock.copy(); arrived=dict.fromkeys(NODES,0)
    for sh in state.pipeline:
        if sh.arrival==state.week:
            stock[sh.node]+=sh.qty; arrived[sh.node]+=sh.qty
    return stock,arrived

def eligible(plan,node,w):
    return w<=HORIZON and plan.stocking[node].allows(w+LEAD[node]) and (node!='U' or w<=plan.final_buy)

def allocate(requests,available):
    """Proportional integer allocation, ties by stable node order."""
    total=sum(requests.values())
    if total<=available: return requests.copy()
    exact={n:available*q/total for n,q in requests.items()}
    result={n:floor(q) for n,q in exact.items()}
    for n in sorted(requests,key=lambda n:-(exact[n]-result[n]))[:available-sum(result.values())]: result[n]+=1
    return result

def advance(state, orders):
    """One week: receive, fulfill demand, dispatch replenishment, record close. No mutation."""
    if state.week>HORIZON: raise ValueError('Game complete')
    if set(orders)-set(NODES) or any(type(q)!=int or q<0 for q in orders.values()): raise ValueError('Orders must be nonnegative integers for known nodes')
    st=deepcopy(state); w=st.week; plan=st.plan
    stock,arrived=opening(st); st.pipeline=[s for s in st.pipeline if s.arrival!=w]
    demand_qty={s:demand(s,w) for s in STORES}; local=dict.fromkeys(STORES,0); direct=local.copy(); closed=local.copy()
    for s in STORES:
        if not plan.customer[s].allows(w): closed[s]=demand_qty[s]; continue
        local[s]=min(stock[s],demand_qty[s]); stock[s]-=local[s]
    for region in ('A','B'):
        if plan.fallback[region]:
            req={s:demand_qty[s]-local[s]-closed[s] for s in DESC[region]}
            for s,q in allocate(req,stock[region]).items(): direct[s]=q; stock[region]-=q
    sent=dict.fromkeys(NODES,0); requested={n:orders.get(n,0) for n in NODES}
    approved={n:requested[n] if eligible(plan,n,w) else 0 for n in NODES}
    sent['U']=approved['U']
    for source,children in [('U',('A','B')),('A',DESC['A']),('B',DESC['B'])]:
        for n,q in allocate({n:approved[n] for n in children},stock[source]).items(): sent[n]=q; stock[source]-=q
    for n,q in sent.items():
        if q: st.pipeline.append(Shipment(n,q,w+LEAD[n]))
    missed={s:demand_qty[s]-local[s]-direct[s] for s in STORES}
    st.stock=stock; st.week+=1
    st.history.append({'week':w,'opening':opening(state)[0],'arrived':arrived,'requested':requested,'approved':approved,'sent':sent,'local':local,'direct':direct,'demand':demand_qty,'closed':closed,'missed':missed,'stock':stock.copy(),'pipeline':sum(s.qty for s in st.pipeline)})
    return st

def suggest(state, coverage=2):
    """Transparent heuristic, not an optimizer: cover near-term descendant demand net of echelon stock."""
    if state.week>HORIZON: return dict.fromkeys(NODES,0)
    w=state.week; stock,_=opening(state); out={}
    for n in NODES:
        if not eligible(state.plan,n,w): out[n]=0; continue
        arrival=w+LEAD[n]; end=min(HORIZON,arrival+coverage-1)
        if n in STORES: end=min(end,state.plan.stocking[n].end)
        relevant=[k for k in NODES if set(DESC[k]).issubset(DESC[n]) and (n not in STORES or k==n)]
        # Inbound to descendants is already committed stock in the echelon; do not double count.
        available=sum(stock[k] for k in relevant)+sum(p.qty for p in state.pipeline if p.node in relevant and w<p.arrival<=arrival)
        forecast=sum(demand(s,t) for s in DESC[n] for t in range(w,end+1) if state.plan.customer[s].allows(t))
        out[n]=max(0,forecast-available)
    return out

def metrics(state):
    h=state.history; total=sum(sum(r['demand'].values()) for r in h); missed=sum(sum(r['missed'].values()) for r in h); served=total-missed
    holding=sum(sum(r['stock'].values()) for r in h); residual=sum(state.stock.values())+sum(p.qty for p in state.pipeline)
    return dict(demand=total,served=served,missed=missed,fill=served/total if total else None,holding=holding,residual=residual,bought=sum(r['sent']['U'] for r in h),score=round(served-2*missed-residual-.05*holding,1))
