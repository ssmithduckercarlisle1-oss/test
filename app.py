"""Streamlit UI for the illustrative part lifecycle simulator."""
from dataclasses import asdict
import json
import streamlit as st
import streamlit.components.v1 as components
from model import (Controls, PHASES, PRESETS, DESCRIPTIONS, trace_order, business_status,
                   stocking_footprint, supply_offer, warnings, unresolved, closure_complete)
from diagram import network_svg

st.set_page_config(page_title='Part Lifecycle Simulator', page_icon='◈', layout='wide')
st.markdown('''<style>
.block-container {padding-top:2rem; padding-bottom:2rem; max-width:1450px;}
[data-testid="stMetric"] {background:#f4f7f9; border-radius:10px; padding:12px 16px;}
[data-testid="stMetricValue"] {font-size:1.3rem; white-space:normal;}
</style>''', unsafe_allow_html=True)

CONTROL_GROUPS = {
    'Supplier & purchase rules': [('purchase','Allow new supplier purchases'),('supplier_available','Supplier availability assumed'),('committed_inbound','Committed inbound remains')],
    'Routine stocking designation': [('stock_upstream','Upstream DC'),('stock_regional','Regional DC'),('stock_outlet','Company-owned outlets')],
    'Routine replenishment rules': [('replenish_regional','Upstream → regional replenishment'),('replenish_outlet','Regional → outlet replenishment')],
    'Available inventory (scenario assumption)': [('inventory_upstream','Upstream stock available'),('inventory_regional','Regional stock available'),('inventory_outlet','Outlet stock available')],
    'Customer supply offer': [('outlet_open','Allow company-owned outlet customer orders'),('independent_open','Allow independent retailer orders')],
    'Validated fulfillment routes': [('regional_to_outlet','Regional → outlet customer orders'),('regional_to_independent','Regional → independent customer orders'),('upstream_to_outlet','Approved upstream route → outlet orders'),('upstream_to_independent','Approved upstream route → independent orders')],
    'Closure evidence': [('outstanding_obligations','Outstanding commitments / orders / obligations'),('closure_verified','Closure verification recorded')],
}


def reset_controls():
    for k,v in asdict(PRESETS[st.session_state.phase]).items():
        st.session_state['control_'+k]=v

if 'phase' not in st.session_state:
    st.session_state.phase='Phase down'
if 'control_purchase' not in st.session_state:
    reset_controls()

st.title('How a part is supported across its lifecycle')
st.caption('Interactive, illustrative proposed model · No actual company data or implemented-system claims')
st.radio('Choose a lifecycle scenario', PHASES, key='phase', horizontal=True, on_change=reset_controls)
phase=st.session_state.phase
st.write(DESCRIPTIONS[phase])

with st.sidebar:
    st.header('Operating controls')
    st.caption('Each phase loads a starting scenario. Override individual rules to explore alternatives. No universal sequence is assumed.')
    st.button('Reset to phase defaults', on_click=reset_controls, use_container_width=True)
    for group, fields in CONTROL_GROUPS.items():
        with st.expander(group, expanded=group in ('Supplier & purchase rules','Customer supply offer')):
            for field,label in fields:
                st.checkbox(label, key='control_'+field)
    st.caption('Available inventory is a qualitative assumption, not a measured balance or guaranteed service level.')

c=Controls(**{k:st.session_state['control_'+k] for k in asdict(Controls())})
modified=c!=PRESETS[phase]
if modified:
    st.caption('Custom scenario · phase defaults have been overridden.')

# Business status comes from operating controls, not from the selected phase name.
cols=st.columns(3)
cols[0].metric('Derived business status',business_status(c))
cols[1].metric('Stocking footprint',stocking_footprint(c))
cols[2].metric('Customer supply offer',supply_offer(c))

st.subheader('Trace a customer order')
a,b=st.columns([3,1])
with a:
    customer=st.radio('Customer channel', ('outlet','independent'), format_func=lambda x: 'Company-owned outlet' if x=='outlet' else 'Independent retailer', horizontal=True, label_visibility='collapsed')
with b:
    animate=st.checkbox('Animate order flow',value=True)
order=trace_order(c,customer)
source_names={'upstream':'Upstream DC','regional':'Regional DC','outlet':'Company-owned outlet'}
if order.source:
    st.success(f'{order.status} · Source: {source_names[order.source]}. {order.explanation}')
elif order.status=='Ordering closed':
    st.info(order.explanation)
else:
    st.warning(order.explanation)
svg=network_svg(c,customer,animate)
components.html(f'''<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{{margin:0;background:white}}svg{{display:block;width:100%;height:auto;max-height:490px}}</style></head><body>{svg}</body></html>''',height=500,scrolling=False)
st.markdown('**Teal node:** routine stocking · **Outlined node:** no routine stocking · **Teal arrow:** enabled flow · **Amber dashed arrow:** enabled, source unavailable · **Navy moving arrow:** selected order path · **No arrow:** flow not permitted in scenario')
st.caption('Customer orders and routine replenishment are separate. Independent retailers control their own inventory. Approved fulfillment routes abstract the physical path; the simulator does not assume bypass or direct shipping.')

st.subheader('Decision boundaries')
columns=st.columns(3)
columns[0].markdown('**New supplier purchases**')
columns[0].write('Permitted' if c.purchase else 'Stopped')
columns[1].markdown('**Outlet routine replenishment**')
columns[1].write('Permitted' if c.replenish_outlet and c.stock_outlet else 'Stopped / not designated')
columns[2].markdown('**Customer supply**')
columns[2].write(supply_offer(c))
st.caption('These decisions may have different effective dates; no calendar dates or mandatory sequence are assumed.')

if warnings(c):
    with st.expander('Scenario checks', expanded=True):
        for message in warnings(c): st.warning(message)
with st.expander('Closure readiness', expanded=phase=='Close'):
    if closure_complete(c): st.success('Verified closure: no modeled unresolved support or obligations.')
    else:
        st.write('Closure is not verified in this scenario.')
        for message in unresolved(c): st.write('• '+message)
        if not c.closure_verified: st.write('• Closure verification has not been recorded.')

with st.expander('Model assumptions and limitations'):
    st.markdown('''- Presets are illustrative starting conditions, not mandatory phases or actual operating rules.
- This is a qualitative, single-order path simulation. It assumes the inventory flag represents stock available to fulfill the order and does not calculate quantities, allocate stock, model lead times, or decrement balances.
- Source preference is outlet stock, then regional stock via an approved order route, then upstream stock via an explicitly approved route. Independent orders never route through outlets.
- An open supply offer is not proof that inventory or fulfillment capacity exists. New purchasing ending does not stop existing stock from supporting orders.
- Closure requires recorded verification and resolution of modeled inventory, supply, purchasing, replenishment and outstanding obligations. Additional real-world checks may be required.
- Business status is derived from controls. The phase selector loads an example only; it is not a maintained lifecycle code.''')

x,y=st.columns(2)
with x:
    st.download_button('Export scenario JSON', data=json.dumps({'illustrative':True,'phase_preset':phase,'controls':asdict(c),'selected_channel':customer,'derived_status':business_status(c),'order':asdict(order)},indent=2),file_name='lifecycle-scenario.json',mime='application/json')
with y:
    st.download_button('Export editable network SVG', data=network_svg(c,customer,False),file_name='lifecycle-network.svg',mime='image/svg+xml')
