"""Self-contained SVG; static counts always visible, animation only decorates actual flows."""
from html import escape
from model import NODES, STORES, LABEL, PARENT, demand, opening

POS={'Supplier':(96,250),'U':(315,250),'A':(555,126),'B':(555,374),'A1':(800,64),'A2':(800,188),'B1':(800,312),'B2':(800,436)}
for s in STORES: POS['C'+s]=(1055,POS[s][1])

def render(state, record=None, animate=True):
    w=record['week'] if record else state.week
    stock=record['stock'] if record else opening(state)[0]
    sent=record['sent'] if record else dict.fromkeys(NODES,0)
    arrived=record['arrived'] if record else opening(state)[1]
    direct=record['direct'] if record else dict.fromkeys(STORES,0)
    local=record['local'] if record else dict.fromkeys(STORES,0)
    lines=[]; labels=[]; nodes=[]
    def txt(x,y,t,size=13,color='#20354d',weight=500):
        return f'<text x="{x}" y="{y}" text-anchor="middle" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(t))}</text>'
    def edge(a,b,color,quantity,caption,offset=0,dashed=False):
        x,y=POS[a]; X,Y=POS[b]; x+=77; X-=77; y+=offset; Y+=offset
        mid=(x+X)/2; d=f'M{x} {y} C{mid} {y} {mid} {Y} {X} {Y}'
        active=quantity>0; c=color if active else '#cbd5e1'; width=5 if active else 2
        dash = 'stroke-dasharray="7 5"' if dashed else ''
        lines.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{width}" {dash}/>')
        lines.append(f'<path d="M{X-9} {Y-5} L{X} {Y} L{X-9} {Y+5}" fill="none" stroke="{c}" stroke-width="{width}" stroke-linejoin="round"/>')
        if active and animate:
            for delay in ('0s','-1.15s'):
                lines.append(f'<g><rect x="-9" y="-9" width="18" height="18" rx="4" fill="{color}" stroke="white" stroke-width="2"/><animateMotion path="{d}" dur="2.3s" begin="{delay}" repeatCount="indefinite"/></g>')
        if caption:
            ly=(y+Y)/2-20 if offset<=0 else (y+Y)/2+20
            parts=caption.split(" · ")
            labels.append(f'<rect x="{mid-32}" y="{ly-12}" width="64" height="{14*len(parts)+3}" rx="4" fill="white" opacity=".96"/>')
            for i,part in enumerate(parts): labels.append(txt(mid,ly+13*i,part,11,color if active else '#64748b',700))
    for n in NODES:
        q=sent[n]; r=arrived[n]; label=f'{q} sent · {r} in' if q or r else ''
        edge(PARENT[n],n,'#c36a16' if n=='U' else '#087f83',q+r,label,offset=-10 if n in STORES else 0)
        if n in STORES:
            if direct[n]: edge(PARENT[n],n,'#7450b9',direct[n],f'{direct[n]} order',offset=15,dashed=True)
            served=local[n]+direct[n]; edge(n,'C'+n,'#7450b9',served,f'{served} served' if record else '')
    for n,(x,y) in POS.items():
        if n=='Supplier': title='Supplier'; sub='New buying'; status='OPEN' if w<=state.plan.final_buy else 'CLOSED'; active=w<=state.plan.final_buy
        elif n.startswith('C'):
            s=n[1:]; title='Customer '+s; sub=f'Demand: {demand(s,w)}'; status=f'{record["missed"][s]} missed' if record else ('ORDER OPEN' if state.plan.customer[s].allows(w) else 'ORDER CLOSED'); active=state.plan.customer[s].allows(w)
        else:
            title=LABEL[n]; sub=f'{stock[n]} units on hand'; active=state.plan.stocking[n].allows(w); status='ROUTINE STOCK' if active else 'NO ROUTINE STOCK'
        fill='#e5f5f3' if active else '#f1f5f9'; border='#087f83' if active else '#94a3b8'
        nodes.append(f'<rect x="{x-76}" y="{y-37}" width="152" height="74" rx="10" fill="{fill}" stroke="{border}" stroke-width="1.5"/>')
        nodes.extend([txt(x,y-15,title,14,'#132b46',700),txt(x,y+5,sub,13,'#132b46',700),txt(x,y+23,status,10,border,700)])
    headings=''.join(txt(x,16,t,12,'#64748b',700) for x,t in [(96,'SOURCE'),(315,'UPSTREAM'),(555,'REGIONAL'),(800,'STORES'),(1055,'DEMAND')])
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 485" style="width:100%;height:auto;display:block;background:white">'+headings+''.join(lines+labels+nodes)+'</svg>'
