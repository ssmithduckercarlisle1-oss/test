"""Fixed-layout SVG network. Flow arrows are qualitative, not volumes."""
from html import escape
from model import Controls, edge_states, trace_order

NAVY='#17304a'; TEAL='#087f82'; GRAY='#8795a4'; PALE='#e8f5f3'; AMBER='#b87317'
# Coordinates and paths are fixed, so selecting phases changes state, not layout.
EDGES = {
    'purchase': ('M 181 179 H 239', 'New buys', 210, 163),
    'inbound': ('M 181 207 H 239', '', 0, 0),
    'regional_replenishment': ('M 427 179 H 491', 'Replenish', 459, 163),
    'outlet_replenishment': ('M 679 163 H 743', 'Replenish', 711, 147),
    'regional_outlet_order': ('M 679 206 H 743', 'Order', 711, 229),
    'regional_independent': ('M 650 242 V 270 H 710 V 403 H 978', 'Regional customer supply', 780, 391),
    'upstream_approved': ('M 333 242 V 300', '', 0, 0),
    'approved_outlet': ('M 437 325 H 837 V 242', 'Approved outlet order', 755, 312),
    'approved_independent': ('M 437 342 H 460 V 441 H 978', 'Approved customer supply', 780, 429),
    'outlet_sale': ('M 931 179 H 978', '', 0, 0),
}

def t(x,y,s,size=14,weight=500,color=NAVY,anchor='middle'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(s)}</text>'

def rect(x,y,w,h,fill,stroke='none',r=12,sw=1.5,dash=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {dash}/>'

def warehouse(x,y,filled,store=False):
    color=TEAL if filled else GRAY; fill=TEAL if filled else '#fff'
    if store:
        return f'<path d="M{x-14} {y-5} h28 l4 9 h-36 z M{x-14} {y+4} v19 h28 v-19" fill="{fill}" stroke="{color}" stroke-width="2"/><path d="M{x-5} {y+23} v-12 h10 v12" stroke="{ "white" if filled else color}" fill="none" stroke-width="2"/>'
    return f'<path d="M{x-18} {y+3} L{x} {y-10} L{x+18} {y+3} V{y+23} H{x-18} Z" fill="{fill}" stroke="{color}" stroke-width="2"/><path d="M{x-9} {y+23} v-15 h18 v15 M{x-9} {y+13} h18" fill="none" stroke="{"white" if filled else color}" stroke-width="2"/>'

def network_svg(c: Controls, channel: str='outlet', animate: bool=True) -> str:
    order=trace_order(c,channel); states=edge_states(c)
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 500" role="img" aria-label="Illustrative part supply network. Stocking designations, customer offers and available supply paths are independent." font-family="Arial, sans-serif">',
           '<defs>']
    for name,color in [('active',TEAL),('pending',AMBER),('off','#bdc8d2'),('trace',NAVY)]:
        parts.append(f'<marker id="arrow-{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{color}"/></marker>')
    parts += ['</defs>',rect(0,0,1190,500,'#ffffff',r=0),rect(222,58,727,410,'#f7fafb','#d5e0e7',16),
              t(245,84,'COMPANY-CONTROLLED STOCKING',14,700,NAVY,'start'),t(1082,84,'CUSTOMER CHANNELS',14,700),t(95,84,'SUPPLY INPUT',14,700)]
    # Draw paths first so nodes stay legible. Hide inactive arrows rather than cluttering the diagram.
    for key,(d,label,x,y) in EDGES.items():
        state=states[key]; selected=key in order.path
        if state=='off': continue
        color=NAVY if selected else TEAL if state=='active' else AMBER
        marker='trace' if selected else state
        dash=' stroke-dasharray="7 6"' if state=='pending' else ''
        parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{4 if selected else 2.5}"{dash} marker-end="url(#arrow-{marker})" stroke-linejoin="round"/>')
        if label: parts.append(t(x,y,label,10,700 if selected else 500,color))
        if selected and animate:
            parts.append(f'<circle r="4" fill="#fff" stroke="{NAVY}" stroke-width="2"><animateMotion path="{d}" dur="2.8s" repeatCount="indefinite"/></circle>')
    parts.extend([rect(10,135,171,108,'#fff','#c6d4df'),t(95,157,'Supplier',17,700),t(95,188,'New buying permitted' if c.purchase else 'New buying stopped',12,700,TEAL if c.purchase else GRAY),t(95,210,'Available' if c.supplier_available else 'Not available',12,500),t(95,260,'Committed inbound exists' if c.committed_inbound else '',11,600,AMBER)])
    for node,x,title in [('upstream',239,'Upstream DC'),('regional',491,'Regional DC'),('outlet',743,'Company-owned outlets')]:
        stocked=getattr(c,'stock_'+node); inv=getattr(c,'inventory_'+node)
        parts.extend([rect(x,115,188,127,PALE if stocked else '#fff',TEAL if stocked else GRAY,12,2),warehouse(x+94,140,stocked,node=='outlet'),t(x+94,184,title,14,700),t(x+94,205,'Routine stocking' if stocked else 'No routine stocking',12,600,TEAL if stocked else GRAY),t(x+94,225,'Stock available' if inv else 'No available stock',12,700,NAVY if inv else GRAY)])
    route_active=states['upstream_approved']!='off'
    parts.extend([rect(239,300,198,62,'#fff',TEAL if route_active else '#c6d4df',10,1.5,'stroke-dasharray="5 4"'),t(338,323,'Approved fulfillment route',13,700,TEAL if route_active else GRAY),t(338,345,'Physical path not assumed',11,500,GRAY)])
    for target,y,title,opened in [('outlet',135,'Outlet customer orders',c.outlet_open),('independent',382,'Independent retailers',c.independent_open)]:
        result=trace_order(c,target)
        color=TEAL if opened else GRAY
        parts.extend([rect(978,y,202,96,'#fff',color,12,2),t(1079,y+23,title,15,700),t(1079,y+46,'SUPPLY OPEN' if opened else 'SUPPLY CLOSED',13,700,color),t(1079,y+68,'Order supported' if result.source else 'Fulfillment gap' if opened else 'No new orders',12,600,AMBER if opened and not result.source else NAVY)])
    parts.append(t(1079,493,'Own inventory decisions',11,500,GRAY))
    parts.append('</svg>')
    return ''.join(parts)
