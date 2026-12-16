import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.graph_objects as go
from model import *
from diagram import render

st.set_page_config(page_title='Part Lifecycle | Inventory Game',layout='wide')
st.markdown('''<style>.block-container{padding-top:1.5rem;max-width:1550px} [data-testid="stMetricValue"]{font-size:1.8rem} h1{letter-spacing:-.04em} </style>''',unsafe_allow_html=True)
st.title('Part lifecycle | Inventory planning game')
st.caption('One part. Seven inventory locations. Four demand streams. A synthetic 24-week planning challenge.')
if 'game' not in st.session_state: st.session_state.game=State(default_plan())
if 'round_id' not in st.session_state: st.session_state.round_id=0
if 'game_started' not in st.session_state: st.session_state.game_started=False
state=st.session_state.game

with st.sidebar:
    st.header('1 · Configure your challenge')
    st.caption('Dates are inclusive simulation weeks, not calendar dates. Configure before starting; restart to change the plan.')
    if st.session_state.game_started:
        st.info('Plan locked for this game.')
        if st.button('Restart / edit plan',use_container_width=True):
            st.session_state.game=State(state.plan); st.session_state.game_started=False; st.session_state.round_id+=1; st.rerun()
    else:
        with st.form('setup'):
            p=state.plan
            stocks={}
            st.write('**Routine stocking / receipt windows**')
            for n in NODES:
                a,b=st.slider(LABEL[n],1,HORIZON,(p.stocking[n].start,p.stocking[n].end),key=f'win_{n}_{st.session_state.round_id}')
                stocks[n]=Window(a,b)
            final=st.slider('Final new supplier purchase week',0,HORIZON,p.final_buy,help='0 = never purchase. Previously dispatched purchases still arrive.')
            st.write('**Customer ordering windows**')
            customers={}
            for s in STORES:
                a,b=st.slider(s,1,HORIZON,(p.customer[s].start,p.customer[s].end),key=f'customer_{s}_{st.session_state.round_id}')
                customers[s]=Window(a,b)
            fb={r:st.checkbox(f'Regional DC {r}: permit customer-order fulfillment',p.fallback[r],key=f'fb_{r}_{st.session_state.round_id}') for r in ('A','B')}
            if st.form_submit_button('Start game',type='primary',use_container_width=True):
                st.session_state.game=State(Plan(stocks,customers,final,fb)); st.session_state.game_started=True; st.session_state.round_id+=1; st.rerun()
    st.divider()
    st.markdown('**How to win**\n\n- Cover forecast demand.\n- Build inventory ahead of introduction.\n- Stop buying and replenishing in time.\n- Finish with minimal leftover stock.')
    st.caption('Lead times: supplier → upstream 2 weeks; every DC/store replenishment 1 week. Regional customer-order fulfillment, if enabled, is modeled within the week.')

w=state.week; complete=w>HORIZON; m=metrics(state)
cols=st.columns(5)
cols[0].metric('Planning week',f'{min(w,HORIZON)} / {HORIZON}')
cols[1].metric('Demand served',f'{m["fill"]:.1%}' if m['fill'] is not None else '—')
cols[2].metric('Missed demand',f'{m["missed"]:,} units')
cols[3].metric('Stock + in transit',f'{m["residual"]:,} units')
cols[4].metric('Game score',f'{m["score"]:,.1f}')
st.progress(min((w-1)/HORIZON,1.0))
if complete: st.success('Game complete. Review your service, final residual inventory, and score. Restart to compare a different introduction or withdrawal plan.')
elif not st.session_state.game_started: st.info('Review the full demand forecast below, choose stocking and customer-order dates in the sidebar, then select Start game.')

st.subheader('2 · See the future demand')
colors={'A1':'#087f83','A2':'#51b5b0','B1':'#315ca6','B2':'#86a9df'}
fig=go.Figure()
for s in STORES:
    fig.add_bar(x=list(range(1,HORIZON+1)),y=[demand(s,t) for t in range(1,HORIZON+1)],name=s,marker_color=colors[s],hovertemplate='Week %{x}<br>%{y} units<extra>'+s+'</extra>')
fig.add_vline(x=min(w,HORIZON)+(-.5 if not complete else .5),line_dash='dash',line_color='#c36a16',line_width=3)
fig.update_layout(barmode='stack',height=260,margin=dict(l=10,r=10,t=12,b=5),legend=dict(orientation='h',y=1.16),xaxis=dict(title='Simulation week',dtick=1),yaxis_title='Demand (units)',hovermode='x unified',paper_bgcolor='white',plot_bgcolor='white')
st.plotly_chart(fig,use_container_width=True)
st.caption('Perfect foresight for this training exercise: the displayed synthetic forecast equals realized demand. Demand remains in the score even if you close a customer ordering window early.')
with st.expander('View stocking and customer-order windows',expanded=False):
    fig2=go.Figure()
    for n in NODES:
        win=state.plan.stocking[n]; fig2.add_bar(y=[LABEL[n]],x=[win.end-win.start+1],base=[win.start-.5],orientation='h',marker_color='#087f83',name='Routine stocking',showlegend=n=='U',hovertemplate=f'Weeks {win.start}–{win.end}<extra></extra>')
    for s in STORES:
        win=state.plan.customer[s]; fig2.add_bar(y=[f'Customer {s}'],x=[win.end-win.start+1],base=[win.start-.5],orientation='h',marker_color='#7450b9',name='Customer supply',showlegend=s=='A1',hovertemplate=f'Weeks {win.start}–{win.end}<extra></extra>')
    fig2.add_vline(x=state.plan.final_buy+.5,line_color='#c36a16',line_dash='dot'); fig2.add_vline(x=min(w,HORIZON)+(-.5 if not complete else .5),line_color='#172d46',line_dash='dash')
    fig2.update_layout(height=390,barmode='overlay',margin=dict(l=10,r=10,t=10,b=10),xaxis=dict(range=[.5,24.5],dtick=1,title='Week (orange dotted = final-buy boundary)'),yaxis=dict(autorange='reversed'),legend=dict(orientation='h',y=1.12))
    st.plotly_chart(fig2,use_container_width=True)

st.subheader('3 · Watch the network')
view_col,anim_col=st.columns([3,1]); record=None
with view_col:
    if state.history:
        opts=['Current opening position']+[f'Week {r["week"]} · completed flows' for r in reversed(state.history)] if not complete else [f'Week {r["week"]} · completed flows' for r in reversed(state.history)]
        chosen=st.selectbox('Network view',opts,index=1 if not complete else 0,key=f'view_{w}_{st.session_state.round_id}')
        if chosen.startswith('Week '): record=state.history[int(chosen.split()[1])-1]
    else: st.caption('Opening position — no flows have occurred yet.')
with anim_col: animate=st.toggle('Animate actual flows',True)
if record: st.markdown(f'**Week {record["week"]} actual movement · closing inventory**')
else: st.markdown(f'**Week {w} opening inventory (including arrivals due now)**')
st.markdown('🟠 **Supplier inbound** &nbsp;&nbsp; 🟦 **Stock replenishment** &nbsp;&nbsp; 🟣 **Customer fulfillment** &nbsp;&nbsp; Gray = no movement')
components.html(render(state,record,animate),height=520,scrolling=False)
st.caption('Moving squares mark links with actual dispatch or receipt. “Sent” = dispatched this week; “in” = arrived this week. Dashed purple DC-to-store links represent approved same-week customer-order support, not routine shelf replenishment. Static labels remain visible with animation off.')
if record:
    r=record
    movement=pd.DataFrame([{'Receiving location':LABEL[n],'Requested':r['requested'][n],'Sent':r['sent'][n],'Arrived':r['arrived'][n],'Not sent':r['requested'][n]-r['sent'][n]} for n in NODES])
    with st.expander('Actual movement and customer service details'):
        st.dataframe(movement,hide_index=True,use_container_width=True)
        st.dataframe(pd.DataFrame([{'Store':s,'Demand':r['demand'][s],'Served from shelf':r['local'][s],'Served by regional DC':r['direct'][s],'Missed':r['missed'][s],'Demand outside supply window':r['closed'][s]} for s in STORES]),hide_index=True,use_container_width=True)

if not complete:
    st.subheader(f'4 · Make week {w} inventory decisions')
    st.caption('Choose dispatch quantities by destination. The engine receives due inventory, serves customer demand, then dispatches your replenishment orders. Source shortages are allocated proportionally; unfilled orders do not carry forward.')
    stock,arrived=opening(state)
    st.markdown('**Planning position**')
    st.dataframe(pd.DataFrame([{'Location':LABEL[n],'Opening units':stock[n],'In transit (future)':sum(p.qty for p in state.pipeline if p.node==n and p.arrival>w),'Receipt window':f'{state.plan.stocking[n].start}–{state.plan.stocking[n].end}','Next arrival':w+LEAD[n],'Dispatch allowed': 'Yes' if eligible(state.plan,n,w) else 'No'} for n in NODES]),hide_index=True,use_container_width=True)
    hint_col,coverage_col=st.columns([3,1])
    with coverage_col: coverage=st.selectbox('Suggested coverage (weeks)',[1,2,3,4],index=1)
    with hint_col:
        st.write('Optional: load a simple forecast-based suggested order, then adjust it yourself.')
        load=st.button('Load suggested orders',disabled=not st.session_state.game_started)
    defaults=suggest(state,coverage)
    keys={n:f'qty_{st.session_state.round_id}_{w}_{n}' for n in NODES}
    if load:
        for n in NODES: st.session_state[keys[n]]=defaults[n]
    with st.form(f'orders_{st.session_state.round_id}_{w}'):
        orders={}
        for title,group in [('Supplier → upstream DC',('U',)),('Upstream → regional DCs',('A','B')),('Regional DCs → stores',STORES)]:
            st.markdown('**'+title+'**'); c=st.columns(len(group))
            for col,n in zip(c,group):
                with col:
                    allowed=eligible(state.plan,n,w)
                    orders[n]=int(st.number_input(LABEL[n],min_value=0,step=1,value=0,key=keys[n],disabled=not allowed or not st.session_state.game_started,help=f'Arrives week {w+LEAD[n]}. '+('Dispatch permitted.' if allowed else 'Receipt window or final-buy boundary blocks new dispatch.')))
                    st.caption(f'Arrives W{w+LEAD[n]}' if allowed else 'Dispatch closed')
        commit=st.form_submit_button(f'Execute week {w} →',type='primary',disabled=not st.session_state.game_started,use_container_width=True)
    if commit:
        st.session_state.game=advance(state,orders); st.rerun()

if state.history:
    st.subheader('5 · Review performance')
    rows=[]
    for r in state.history:
        total=sum(r['demand'].values()); missed=sum(r['missed'].values())
        rows.append({'Week':r['week'],'Demand':total,'Served':total-missed,'Missed':missed,'Inventory':sum(r['stock'].values()),'In transit':r['pipeline'],'New purchases':r['sent']['U'],**{LABEL[n]:r['stock'][n] for n in NODES}})
    hist=pd.DataFrame(rows); f=go.Figure()
    for name,color in [('Demand','#64748b'),('Served','#087f83'),('Missed','#c36a16'),('Inventory','#315ca6'),('In transit','#7450b9')]:
        f.add_scatter(x=hist.Week,y=hist[name],mode='lines+markers',name=name,line=dict(color=color))
    f.update_layout(height=300,margin=dict(l=10,r=10,t=10,b=10),xaxis_title='Week',yaxis_title='Units',legend=dict(orientation='h',y=1.12)); st.plotly_chart(f,use_container_width=True)
    st.download_button('Export weekly results (CSV)',hist.to_csv(index=False),'lifecycle-game-results.csv','text/csv')
    st.caption(f'Purchased: {m["bought"]} units · Cumulative holding: {m["holding"]} unit-weeks. Score = served − 2 × missed − residual units (including transit) − 0.05 × cumulative closing on-hand unit-weeks. These are synthetic game points, not money.')
    if complete:
        st.dataframe(pd.DataFrame([{'Location':LABEL[n],'Final residual units':state.stock[n]} for n in NODES]),hide_index=True,use_container_width=True)
        if m['residual'] or m['missed']: st.warning('Review residual inventory and missed demand before treating this part as closed. The model does not simulate real-world disposition or obligation verification.')
st.divider(); st.caption('Illustrative proposed model. Stocking windows, buying permission, and customer supply are distinct operating controls. No actual company, products, dates, volumes, or service commitments are represented.')
