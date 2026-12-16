import streamlit as st
import plotly.express as px
from backend import load_data, dashboard_metrics, category_counts, temporal_counts, age_band_counts, department_allergy_counts, numeric_profile, categorical_profile, outlier_summary, state_map_data

st.set_page_config(page_title="HIMS | Doctor Dashboard", page_icon="?", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root{--bg:#080b12;--panel:#101722;--muted:#91a0b5;--cyan:#00f5d4;--pink:#ff3cac;--lime:#c6ff00;--violet:#9b5cff}
.stApp{background:radial-gradient(ellipse at 80% 0%,#132035 0%,#080b12 48%);color:#edf4ff;font-family:'Space Grotesk',sans-serif}
.block-container{padding-top:1.5rem;max-width:1500px}.hero{padding:22px 26px;border:1px solid #1e2a3a;border-radius:20px;background:linear-gradient(110deg,#101722ee,#0b111bea);margin-bottom:20px}.hero h1{margin:0;color:#f2f8ff;font-size:2.1rem}.hero p{margin:5px 0 0;color:#91a0b5}.eyebrow{color:#00f5d4;font:500 11px 'DM Mono';letter-spacing:2px}.kpi{background:linear-gradient(145deg,#121c2a,#0d131d);border:1px solid #243249;border-radius:16px;padding:17px 19px;min-height:108px}.kpi label{color:#91a0b5;font-size:12px}.kpi strong{display:block;font-size:28px;margin-top:8px;color:#f4f8ff}.kpi small{color:#00f5d4;font:11px 'DM Mono'}.stTabs [data-baseweb="tab-list"]{gap:8px}.stTabs [data-baseweb="tab"]{background:#111925;border-radius:10px;color:#9caec1;padding:10px 18px}.stTabs [aria-selected="true"]{color:#00f5d4!important;border:1px solid #00f5d455}.stSelectbox label,.stMultiSelect label{color:#91a0b5}
</style>""",unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def get_data(path): return load_data(path)

with st.sidebar:
    st.markdown('<span class="eyebrow">DATA CONNECTION</span>',unsafe_allow_html=True)
    db_path=st.text_input("SQLite database",value="hims.db",help="Set this to your local HIMS SQLite file. The database is not included in this project archive.")
    try: patients, doctors=get_data(db_path)
    except Exception as exc:
        st.error(f"Could not load database: {exc}")
        st.info("Use a SQLite file with patients and doctors tables, or follow README.md.")
        st.stop()
    st.caption(f"{len(patients):,} patient records ? {len(doctors):,} doctors")
    if not patients.empty:
        departments=sorted(patients.department.dropna().astype(str).unique()) if 'department' in patients else []
        selected=st.multiselect("Departments",departments,default=departments)
        data=patients[patients.department.astype(str).isin(selected)] if selected and 'department' in patients else patients.copy()
    else: data=patients.copy()

m=dashboard_metrics(data,doctors)
st.markdown('<div class="hero"><span class="eyebrow">CARE INTELLIGENCE / HIMS</span><h1>Doctor?s Dashboard</h1><p>Patient trends, service mix, and exploratory statistics in one view.</p></div>',unsafe_allow_html=True)
cols=st.columns(5)
for c,(label,value,sub) in zip(cols,[('PATIENTS',f"{m['patients']:,}",'unique records'),('AVG AGE',f"{m['average_age']:.0f}" if m['average_age']==m['average_age'] else '?','years'),('COVERAGE',f"{m['insurance_pct']:.1f}%",'insured patients'),('DEPARTMENTS',str(m['departments']),'in current view'),('DOCTORS',str(m['doctors']),'represented')]):
    c.markdown(f'<div class="kpi"><label>{label}</label><strong>{value}</strong><small>{sub}</small></div>',unsafe_allow_html=True)

colors=['#00f5d4','#ff3cac','#c6ff00','#9b5cff','#ff9f1c','#35a7ff','#ff6b6b','#7bf1a8']
def polish(fig,height=350):
    fig.update_layout(height=height,paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#dce7f4',family='Space Grotesk'),margin=dict(l=10,r=10,t=42,b=10),title_font=dict(size=16,color='#f2f8ff'),legend_title_text='',colorway=colors)
    fig.update_xaxes(gridcolor='#202a38',zerolinecolor='#202a38');fig.update_yaxes(gridcolor='#202a38',zerolinecolor='#202a38')
    return fig

tab1,tab2,tab3=st.tabs(['? Dashboard charts','? Statistical EDA','? Data overview'])
with tab1:
    cat_cols=['gender','marital_status','area','city','state','blood_group','symptoms','current_condition','allergies','previous_surgery','department']
    for row in range(0,len(cat_cols),2):
        cc=st.columns(2)
        for c,col in zip(cc,cat_cols[row:row+2]):
            if col in data:
                d=category_counts(data,col)
                if not d.empty:
                    fig=px.bar(d,x=col,y='patients',color=col,text='patients',title=f"Patients by {col.replace('_',' ').title()}")
                    c.plotly_chart(polish(fig,330),use_container_width=True)
    left,right=st.columns([1.1,.9])
    with left:
        states=state_map_data(data)
        if not states.empty:
            fig=px.scatter_geo(states,lat='lat',lon='lon',size='patients',color='patients',hover_name='state',hover_data={'patients':True,'lat':False,'lon':False},title='Patient distribution across India',color_continuous_scale=['#17344a','#00f5d4','#c6ff00'],size_max=40,projection='mercator')
            fig.update_geos(scope='asia',center={'lat':22.5,'lon':82.5},projection_scale=3,showland=True,landcolor='#151e2b',showocean=True,oceancolor='#090f18', showcountries=True,countrycolor='#39475a',showcoastlines=True,coastlinecolor='#39475a')
            st.plotly_chart(polish(fig,430),use_container_width=True)
    with right:
        d=department_allergy_counts(data)
        if not d.empty: st.plotly_chart(polish(px.sunburst(d,path=['department','allergies'],values='patients',title='Department and allergy mix'),430),use_container_width=True)
    months,days=temporal_counts(data)
    a,b=st.columns(2)
    if not months.empty: a.plotly_chart(polish(px.line(months,x='period',y='patients',markers=True,title='Patient registrations by month').update_traces(line_color='#00f5d4',fill='tozeroy',fillcolor='rgba(0,245,212,.10)'),340),use_container_width=True)
    if not days.empty: b.plotly_chart(polish(px.line(days,x='period',y='patients',markers=True,title='Patient registrations by day of month').update_traces(line_color='#ff3cac'),340),use_container_width=True)
    age=age_band_counts(data)
    if not age.empty: st.plotly_chart(polish(px.funnel(age,x='patients',y='age_band',title='Patients by age band',color='age_band'),360),use_container_width=True)

with tab2:
    st.markdown('### Statistical charts')
    st.caption('Distribution and outlier checks for numeric fields; categorical frequency charts for the EDA fields.')
    nums=[c for c in data.select_dtypes(include='number').columns if c.lower() not in ('patient_id',)]
    if not nums: st.info('No numeric fields are available in the current selection.')
    for col in nums:
        l,r=st.columns(2); d=data[col].dropna()
        if len(d):
            l.plotly_chart(polish(px.histogram(data,x=col,nbins=25,title=f'{col.replace("_"," ").title()} distribution',color_discrete_sequence=['#00f5d4']),320),use_container_width=True)
            r.plotly_chart(polish(px.box(data,y=col,title=f'{col.replace("_"," ").title()} ? outlier scan',points='outliers',color_discrete_sequence=['#ff3cac']),320),use_container_width=True)
    profile=numeric_profile(data)
    if not profile.empty:
        st.markdown('### Numeric summary');st.dataframe(profile,use_container_width=True,hide_index=True)
        out=outlier_summary(data)
        if not out.empty: st.markdown('### IQR outlier counts');st.dataframe(out,use_container_width=True,hide_index=True)
    cats=[c for c in ['gender','marital_status','blood_group','department','city','state','allergies','symptoms'] if c in data]
    for start in range(0,len(cats),2):
        cc=st.columns(2)
        for c,col in zip(cc,cats[start:start+2]):
            d=category_counts(data,col).head(20)
            if not d.empty: c.plotly_chart(polish(px.bar(d,x=col,y='patients',color=col,title=f'{col.replace("_"," ").title()} frequency'),300),use_container_width=True)
    cp=categorical_profile(data)
    if not cp.empty: st.markdown('### Categorical summary');st.dataframe(cp,use_container_width=True,hide_index=True)

with tab3:
    st.markdown('### Dataset overview')
    st.dataframe(numeric_profile(data),use_container_width=True,hide_index=True)
    st.caption('Only aggregate charts and summaries are shown. Direct identifiers are never displayed.')
