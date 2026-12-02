"""Draw print-quality vector figures from the repository tables."""
from pathlib import Path
import numpy as np
import pandas as pd
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

for label, win, linux in [('Plot', 'arial', 'DejaVuSans'), ('PlotBold', 'arialbd', 'DejaVuSans-Bold')]:
    candidates = [Path('C:/Windows/Fonts') / (win + '.ttf'), Path('/usr/share/fonts/truetype/dejavu') / (linux + '.ttf')]
    pdfmetrics.registerFont(TTFont(label, str(next(p for p in candidates if p.exists()))))

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/"data"
panel=pd.read_csv(D/"panel.csv")
snap=pd.read_csv(D/"snapshot.csv")
ends=pd.read_csv(D/"endpoints.csv")
cov=pd.read_csv(D/"coverage.csv")
incl=pd.read_csv(D/"income.csv");reg=pd.read_csv(D/"region.csv")
teal="#116B66";navy="#1E405D";gold="#A45A20";ink="#192F35";grey="#52646B";grid="#CDD7D7"
def txt(c,x,y,s,size=8,col=ink,font="Helvetica",align="left"):
    c.setFillColor(HexColor(col));c.setFont({'Helvetica':'Plot','Helvetica-Bold':'PlotBold'}.get(font,font),size)
    getattr(c,{"left":"drawString","right":"drawRightString","center":"drawCentredString"}[align])(x,y,str(s))
def line(c,x,y,X,Y,color=grid,weight=.6):
    c.setStrokeColor(HexColor(color));c.setLineWidth(weight);c.line(x,y,X,Y)
def dot(c,x,y,r=2,color=teal):
    c.setFillColor(HexColor(color));c.circle(x,y,r,fill=1,stroke=0)
def rect(c,x,y,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,y,w,h,stroke=0,fill=1)
def axis(c,l,b,w,h,xr,yr,xt,yt,xlab,ylab):
    xm=lambda v:l+(v-xr[0])*w/(xr[1]-xr[0])
    ym=lambda v:b+(v-yr[0])*h/(yr[1]-yr[0])
    for v,s in yt:line(c,l,ym(v),l+w,ym(v));txt(c,l-5,ym(v)-2,s,7,grey,align="right")
    for v,s in xt:line(c,xm(v),b,xm(v),b-3);txt(c,xm(v),b-13,s,7,grey,align="center")
    line(c,l,b,l+w,b,grey)
    txt(c,l,b+h+9,ylab,8,grey);txt(c,l+w/2,b-28,xlab,8,grey,align="center")
    return xm,ym
def seq(vals):return [(v,str(v)) for v in vals]
def curve(c,x,y,xx,yy,color):
    for x1,x2,y1,y2 in zip(xx,xx[1:],yy,yy[1:]):line(c,x(x1),y(y1),x(x2),y(y2),color,1.65)
def key(c,items,y=218):
    pos=18
    for name,color in items:
        line(c,pos,y+2,pos+13,y+2,color,2);txt(c,pos+17,y,name,8);pos+=27+c.stringWidth(name,"Helvetica",8)
def coverage(c):
    key(c,[("GDP reported",gold),("CO₂ reported",navy),("Both reported",teal)])
    x,y=axis(c,35,42,445,148,(1970,2024),(100,220),seq([1970,1980,1990,2000,2012,2024]),seq([100,140,180,220]),"Calendar year","Number of economies")
    for col,color in [("GDP",gold),("CO2",navy),("Paired",teal)]:curve(c,x,y,list(cov.Year),list(cov[col]),color)
def hist(c):
    # Equal-width bins through 20 tonnes, followed by an explicit overflow category.
    cuts=[0,2,4,6,8,10,12,14,16,18,20,np.inf]
    count=np.histogram(snap.CO2,cuts)[0]
    x,y=axis(c,34,42,445,146,(0,11),(0,100),[],seq([0,25,50,75,100]),"Reported tonnes of CO₂e per person (bin lower bound)","Number of economies")
    for i,n in enumerate(count):
        rect(c,x(i)+3,y(0),x(1)-x(0)-6,y(n)-y(0),teal);txt(c,x(i+.5),y(n)+4,n,8,align="center");txt(c,x(i+.5),30,str(i*2) if i<10 else "20+",8,align="center")
def raw(c):
    a=panel[panel.Year.eq(2012)&panel.Paired]
    x,y=axis(c,37,42,446,150,(0,120000),(0,215),[(v,str(v//1000)+"k") for v in [0,20000,40000,60000,80000,100000,120000]],seq([0,50,100,150,200]),"GDP per person (current US dollars)","CO₂e per person (tonnes)")
    for _,r in a.iterrows():dot(c,x(r.GDP),y(r.CO2),1.9,gold if r["Country Code"]=="PLW" else teal)
    a=a[a["Country Code"]=="PLW"].iloc[0];txt(c,x(a.GDP)+5,y(a.CO2)-1,"Palau  202.9",8,gold)
def rankplot(c):
    for i,(g,e,yr,rho) in enumerate([("GDP12","CO212","2012","0.823"),("GDP","CO2","2024","0.787")]):
        left=30+252*i
        txt(c,left,222,yr+"    Spearman ρ = "+rho,11,ink,"Helvetica-Bold")
        x,y=axis(c,left,43,202,147,(1,191),(1,191),seq([1,95,191]),seq([1,95,191]),"GDP rank","Emissions rank")
        line(c,x(1),y(1),x(191),y(191),"#C8C8BF",.7)
        for xx,yy in zip(ends[g].rank(),ends[e].rank()):dot(c,x(xx),y(yy),1.55,teal)
def ranges(c,df,field,limit,ticks):
    x=lambda v:165+v/limit*288
    for tick in ticks:
        line(c,x(tick),46,x(tick),206);txt(c,x(tick),33,tick,8,grey,align="center")
    for i,(_,r) in enumerate(df.iterrows()):
        y=192-i*(136/max(len(df)-1,1))
        txt(c,6,y-3,r[field],8.4);line(c,x(r.Q1),y,x(r.Q3),y,teal,3.5);dot(c,x(r.Median),y,3.8,navy);txt(c,494,y-3,f"{r.Median:.2f}",8.3,ink,"Helvetica-Bold","right")
    txt(c,165,14,"Tonnes of CO₂e per person",8,grey);txt(c,494,215,"Median",8,grey,align="right")
    key(c,[("Middle 50% of economies",teal)],220)
def outcomes(c):
    tab=pd.read_csv(D/"outcomes.csv")
    for i,(_,r) in enumerate(tab.iterrows()):
        y=196-i*33; name={"Both up":"GDP up, CO₂ up","GDP up, CO2 down":"GDP up, CO₂ down","Both down":"GDP down, CO₂ down","GDP down, CO2 up":"GDP down, CO₂ up","Tied endpoint":"GDP up, CO₂ unchanged"}[r.Outcome]
        txt(c,5,y,name,9);rect(c,147,y-3,r.N*3.65,13,teal if i==1 else "#6E8492");txt(c,154+r.N*3.65,y,int(r.N),9)
    txt(c,147,37,"Number of economies (191 in total)",8,grey)
def declines(c):
    d=pd.read_csv(D/"declines.csv").head(5)
    for i,(_,r) in enumerate(d.iterrows()):
        y=193-i*32;txt(c,8,y,r["Country Name"],9);v=-r["CO2 change (%)"];rect(c,105,y-3,5.2*v,13,teal);txt(c,111+5.2*v,y,f"{v:.1f}%",9)
    txt(c,105,35,"Reduction from the 2012 emissions rate (%)",8,grey)
def paths(c):
    key(c,[("Palau",gold),("Estonia",teal),("Ukraine",navy)])
    x,y=axis(c,33,41,450,151,(2012,2024),(0,120),seq([2012,2014,2016,2018,2020,2022,2024]),seq([0,25,50,75,100]),"Calendar year","Emissions per person, indexed to 2012 = 100")
    for code,col in [("PLW",gold),("EST",teal),("UKR",navy)]:
        d=panel[(panel["Country Code"]==code)&panel.Year.between(2012,2024)].sort_values("Year");v=100*d.CO2/d.CO2.iloc[0]
        curve(c,x,y,list(d.Year),list(v),col)
        for a,b in zip(d.Year,v):dot(c,x(a),y(b),1.7,col)
FIGS=[coverage,hist,raw,rankplot,lambda c:ranges(c,incl,"Income Group",9,[0,2,4,6,8]),lambda c:ranges(c,reg,"Region",20,[0,5,10,15,20]),outcomes,declines,paths]
TITLES=["How many economies report both indicators?","Most 2024 rates fall below six tonnes per person","The original 2012 comparison on its natural scales","Economic and emissions ranks remain closely associated","The income gradient in emissions per person","Regional medians conceal different degrees of dispersion","Direction of change between 2012 and 2024","Largest percentage declines with rising nominal GDP","Similar endpoint declines followed different paths"]
def figure(c,index,x,y,w=504,h=244):
    c.saveState();c.translate(x,y);c.scale(w/504,h/244);FIGS[index](c);c.restoreState()
if __name__=="__main__":
    out=ROOT/"figures";out.mkdir(exist_ok=True)
    for i,t in enumerate(TITLES):
        c=Canvas(str(out/f"Figure-{i+1:02}.pdf"),pagesize=(552,312))
        txt(c,24,282,t,13,ink,"Helvetica-Bold");figure(c,i,24,30);txt(c,24,14,"Source: World Bank WDI; team calculations from the archived Tableau Prep outputs.",8,grey);c.save()

