"""Data loading and chart-ready aggregations for the HIMS dashboard."""
from pathlib import Path
import re, sqlite3
import pandas as pd

REQUIRED=('patients','doctors')
def load_data(db_path='hims.db'):
    path=Path(db_path).expanduser()
    if not path.exists(): raise FileNotFoundError(f"Database not found: {path.resolve()}")
    with sqlite3.connect(str(path)) as conn:
        tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing=set(REQUIRED)-tables
        if missing: raise ValueError('Missing required table(s): '+', '.join(sorted(missing)))
        patients=pd.read_sql_query('SELECT * FROM patients',conn)
        doctors=pd.read_sql_query('SELECT * FROM doctors',conn)
    patients.columns=[c.strip().lower() for c in patients.columns]; doctors.columns=[c.strip().lower() for c in doctors.columns]
    for c in patients.select_dtypes(include='object'): patients[c]=patients[c].astype('string').str.strip().replace({'':pd.NA})
    for c in ('age',):
        if c in patients: patients[c]=pd.to_numeric(patients[c],errors='coerce')
    for c in ('created_at','appointment_date'):
        if c in patients: patients[c]=pd.to_datetime(patients[c],errors='coerce',dayfirst=False)
    return patients,doctors

def dashboard_metrics(df,doctors):
    age=pd.to_numeric(df.get('age',pd.Series(dtype=float)),errors='coerce')
    insurance=df.get('has_insurance',pd.Series(dtype='string')).astype('string').str.lower().eq('yes')
    ids=df.patient_id.nunique() if 'patient_id' in df else len(df)
    doctors_n=df.preferred_doctor.nunique() if 'preferred_doctor' in df else len(doctors)
    return {'patients':ids,'average_age':age.mean(),'insurance_pct':insurance.mean()*100 if len(insurance) else 0,'departments':df.department.nunique() if 'department' in df else 0,'doctors':doctors_n}

def category_counts(df,col):
    if col not in df:return pd.DataFrame()
    d=df[col].dropna().astype(str).str.strip().str.title().value_counts().rename_axis(col).reset_index(name='patients')
    return d.sort_values('patients',ascending=False)

def temporal_counts(df):
    if 'created_at' not in df:return pd.DataFrame(),pd.DataFrame()
    dt=pd.to_datetime(df.created_at,errors='coerce').dropna()
    monthly=dt.dt.to_period('M').astype(str).value_counts().sort_index().rename_axis('period').reset_index(name='patients')
    daily=dt.dt.day.value_counts().sort_index().rename_axis('period').reset_index(name='patients')
    return monthly,daily

def age_band_counts(df):
    if 'age' not in df:return pd.DataFrame()
    age=pd.to_numeric(df.age,errors='coerce')
    bins=[0,20,35,50,65,120];labels=['0?20','21?35','36?50','51?65','66+']
    return pd.cut(age,bins=bins,labels=labels,include_lowest=True).value_counts(sort=False).rename_axis('age_band').reset_index(name='patients').dropna()

def department_allergy_counts(df):
    if not {'department','allergies'}<=set(df.columns):return pd.DataFrame()
    d=df[['department','allergies']].dropna().copy()
    d['department']=d.department.astype(str).str.title();d['allergies']=d.allergies.astype(str).str.title()
    return d.groupby(['department','allergies'],as_index=False).size().rename(columns={'size':'patients'})

def numeric_profile(df):
    x=df.select_dtypes(include='number')
    if x.empty:return pd.DataFrame()
    return x.describe().T.reset_index(names='field').round(2)

def categorical_profile(df):
    rows=[]
    for col in df.select_dtypes(include=['object','string','category']).columns:
        if col in {'patient_id','fullname','mobile','email','aadhaar','address','emergency_name','emergency_number','policy_number','password'}:continue
        s=df[col].dropna().astype(str)
        rows.append({'field':col,'count':len(s),'unique':s.nunique(),'most_common':s.mode().iloc[0] if not s.empty else '','frequency':int(s.value_counts().iloc[0]) if not s.empty else 0})
    return pd.DataFrame(rows)

def outlier_summary(df):
    rows=[]
    for col in df.select_dtypes(include='number'):
        s=df[col].dropna()
        if s.empty:continue
        q1,q3=s.quantile([.25,.75]);iqr=q3-q1;low=q1-1.5*iqr;high=q3+1.5*iqr
        rows.append({'field':col,'lower_bound':round(low,2),'upper_bound':round(high,2),'outliers':int(((s<low)|(s>high)).sum()),'outlier_pct':round(((s<low)|(s>high)).mean()*100,2)})
    return pd.DataFrame(rows)

# Approximate city-level state centroids for a readable India overview map.
STATE_COORDS={'Andhra Pradesh':(15.9,79.7),'Arunachal Pradesh':(28.2,94.7),'Assam':(26.2,92.9),'Bihar':(25.9,85.6),'Chhattisgarh':(21.3,81.8),'Delhi':(28.6,77.2),'Goa':(15.3,74.0),'Gujarat':(22.3,71.2),'Haryana':(29.0,76.1),'Himachal Pradesh':(31.1,77.2),'Jharkhand':(23.6,85.3),'Karnataka':(15.3,75.7),'Kerala':(10.5,76.3),'Madhya Pradesh':(23.5,78.5),'Maharashtra':(19.5,75.5),'Manipur':(24.7,93.9),'Meghalaya':(25.5,91.4),'Mizoram':(23.2,92.8),'Nagaland':(26.0,94.5),'Odisha':(20.5,84.4),'Punjab':(31.1,75.3),'Rajasthan':(26.6,73.8),'Sikkim':(27.5,88.5),'Tamil Nadu':(11.0,78.5),'Telangana':(18.1,79.0),'Tripura':(23.8,91.3),'Uttar Pradesh':(26.8,80.9),'Uttarakhand':(30.0,79.0),'West Bengal':(23.0,87.5)}
def state_map_data(df):
    if 'state' not in df:return pd.DataFrame()
    d=category_counts(df,'state').rename(columns={'state':'state'})
    d['state']=d.state.str.title();d['lat']=d.state.map(lambda x:STATE_COORDS.get(x,(None,None))[0]);d['lon']=d.state.map(lambda x:STATE_COORDS.get(x,(None,None))[1])
    return d.dropna(subset=['lat','lon'])
