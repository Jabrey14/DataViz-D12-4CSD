"""Build auditable country-year, endpoint, group and visualization tables."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
KEY = ["Country Name", "Country Code", "Region", "Income Group"]
V = ["GDP", "CO2"]

def tidy(stem, value):
    frame = pd.read_csv(ROOT / "inputs" / (stem + ".csv"))
    assert frame["Country Code"].is_unique and frame["Country Code"].notna().all()
    frame = frame.melt(id_vars=KEY, var_name="Year", value_name=value)
    frame["Year"] = frame.Year.astype(int)
    frame[value] = pd.to_numeric(frame[value], errors="raise")
    return frame

g = tidy("GDP_per_capita_USD", "GDP")
c = tidy("CO2_per_capita", "CO2")
def economy_metadata(frame):
    return frame[KEY].drop_duplicates().sort_values(KEY).reset_index(drop=True)

assert economy_metadata(g).equals(economy_metadata(c))
panel = c.merge(g, on=KEY+["Year"], validate="one_to_one", how="left")
assert len(panel) == 217*55
panel["Paired"] = panel[V].notna().all(axis=1)
panel.to_csv(DATA/"panel.csv",index=False)
paired = panel.loc[panel.Paired].copy()
def year(y): return paired.loc[paired.Year.eq(y)].set_index("Country Code")
a,b=year(2012),year(2024)
m=b.join(a[V].add_suffix("12"),how="inner")
for v in V:
    m[v+" change (%)"] = 100*(m[v]/m[v+"12"].replace(0,np.nan)-1)
assert (m[V+["GDP12","CO212"]] >= 0).all().all()
m["Outcome"] = np.select([(m.GDP>m.GDP12)&(m.CO2<m.CO212),(m.GDP>m.GDP12)&(m.CO2>m.CO212),(m.GDP<m.GDP12)&(m.CO2<m.CO212),(m.GDP<m.GDP12)&(m.CO2>m.CO212)],["GDP up, CO2 down","Both up","Both down","GDP down, CO2 up"],default="Tied endpoint")
m.to_csv(DATA/"endpoints.csv")
b.to_csv(DATA/"snapshot.csv")
def rho(df): return df[V].rank().corr().iloc[0,1]
corr=[]
for y,f in [(2012,a),(2024,b)]:
    for group,df in [("Annual",f),("Matched",f.loc[m.index])]:
        corr.append([y,group,len(df),rho(df)])
pd.DataFrame(corr,columns=["Year","Cohort","N","Spearman"]).to_csv(DATA/"association.csv",index=False)
for field,stem in [("Income Group","income"),("Region","region")]:
    tab=b.groupby(field)["CO2"].agg(N="count",Q1=lambda s:s.quantile(.25),Median="median",Q3=lambda s:s.quantile(.75),Minimum="min",Maximum="max").sort_values("Median")
    tab.to_csv(DATA/(stem+".csv"))
cov=panel.groupby("Year").agg(GDP=("GDP","count"),CO2=("CO2","count"),Paired=("Paired","sum"))
cov.to_csv(DATA/"coverage.csv")
m.Outcome.value_counts().rename_axis("Outcome").rename("N").to_csv(DATA/"outcomes.csv")
winners=m[m.Outcome.eq("GDP up, CO2 down")].sort_values("CO2 change (%)")
winners.to_csv(DATA/"declines.csv")
print("Counts",len(paired),len(a),len(b),len(m),m.Outcome.value_counts().to_dict())
print("Correlation",corr)
print("Unclassified",b[b['Income Group'].isna()].index.tolist())
for name in ["income","region"]:print(pd.read_csv(DATA/(name+".csv")).round(3).to_string(index=False))
print(winners[["Country Name","GDP12","GDP","CO212","CO2","CO2 change (%)","GDP change (%)"]].head(10).round(2).to_string(index=False))
print(b[V].describe().round(3))
print("Coverage",cov.loc[[1970,1990,2000,2012,2024]])
print("High",b.nlargest(5,"CO2")[V])
print("Cases",m.loc[m.index.intersection(["PHL","DEU","GBR","PLW","SWE","USA","FRA","QAT","UKR","SGP"]),V+["CO212","GDP12","Outcome","CO2 change (%)"]].round(3))
print("IQR flags",len(b.loc[b.CO2>b.CO2.quantile(.75)+1.5*(b.CO2.quantile(.75)-b.CO2.quantile(.25))]))
print("Missing",panel[V].isna().sum().to_dict(),b["Income Group"].value_counts(dropna=False).to_dict(),a.index.difference(b.index).tolist(),b.index.difference(a.index).tolist())

