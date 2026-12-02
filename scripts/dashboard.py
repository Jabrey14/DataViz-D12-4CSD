"""Assemble a portable Tableau workbook from the calculated view tables."""
from pathlib import Path
import xml.etree.ElementTree as E
import zipfile, uuid
import pandas as pd
from contextlib import nullcontext
import argparse
import tempfile

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/"data"
OUT=ROOT/"dashboard"
OUT.mkdir(exist_ok=True)
def el(p,tag,**attrs): return E.SubElement(p,tag,{k.replace("_","-"):str(v) for k,v in attrs.items()})
def simple(p): el(p,"simple-id",uuid="{"+str(uuid.uuid5(uuid.NAMESPACE_URL,p.tag+p.get("name",""))).upper()+"}")
book=E.Element("workbook",{"original-version":"10.1","version":"10.1","source-platform":"win"})
el(book,"preferences")
sources=el(book,"datasources")
sheets=el(book,"worksheets")
frames={}
filters={}
def sheet(name,title,frame,x,y,detail=None,tips=(),mark="Bar",filter_field=None,selected=None,measure_y=False):
    ds="data"+str(len(frames)+1)
    frames[ds]=frame
    csvname=ds+".csv"
    source=el(sources,"datasource",caption=name,inline="true",name=ds,version="10.1")
    conn=el(source,"connection",**{"class":"textscan","directory":"Data","filename":csvname,"separator":",","text-qualifier":'"',"header":"yes"})
    rel=el(conn,"relation",name=ds,table="["+ds+".csv]",type="table")
    # Tableau resolves text relations by the physical CSV filename.
    rel.set("table","["+csvname+"]")
    cols=el(rel,"columns",header="yes",separator=",",**{"text-qualifier":'"'})
    dims={}
    for col in frame:
        numeric=pd.api.types.is_numeric_dtype(frame[col])
        dtype="real" if numeric else "string"
        el(cols,"column",datatype=dtype,name=col,ordinal=len(dims))
        dims[col]={"name":"["+col+"]","datatype":dtype,"role":"measure" if numeric else "dimension","type":"quantitative" if numeric else "nominal"}
        el(source,"column",**dims[col])
    ws=el(sheets,"worksheet",name=name)
    title_el=el(el(el(ws,"layout-options"),"title"),"formatted-text")
    el(title_el,"run",bold="true",fontsize="12").text=title
    table=el(ws,"table");view=el(table,"view");el(el(view,"datasources"),"datasource",caption=name,name=ds)
    dep=el(view,"datasource-dependencies",datasource=ds)
    for meta in dims.values():el(dep,"column",**meta)
    refs={}
    for col,meta in dims.items():
        numeric=meta["role"]=="measure"
        inst=("avg:"+col+":qk") if numeric else ("none:"+col+":nk")
        el(dep,"column-instance",column=meta["name"],derivation="Avg" if numeric else "None",name="["+inst+"]",pivot="key",type=meta["type"])
        refs[col]="["+ds+"].["+inst+"]"
    if filter_field:
        f=el(view,"filter",**{"class":"categorical","column":refs[filter_field]})
        if selected: el(f,"groupfilter",function="member",level=refs[filter_field].split("].",1)[1],member='"'+selected+'"')
        else:
            union=el(f,"groupfilter",function="union")
            for val in sorted(frame[filter_field].unique()):
                el(union,"groupfilter",function="member",level=refs[filter_field].split("].",1)[1],member='"'+val+'"')
        el(el(view,"slices"),"column").text=refs[filter_field]
        filters[name]=refs[filter_field]
    el(view,"aggregation",value="true")
    el(table,"style")
    pane=el(el(table,"panes"),"pane",id="1");el(el(pane,"view"),"breakdown",value="auto")
    el(pane,"mark",**{"class":mark})
    enc=el(pane,"encodings")
    if detail: el(enc,"lod",column=refs[detail])
    for k in tips:
        channel="tooltip" if dims[k]["role"]=="measure" else "lod"
        el(enc,channel,column=refs[k])
    if mark=="Bar":el(enc,"text",column=refs[x])
    style=el(el(pane,"style"),"style-rule",element="mark")
    el(style,"format",attr="mark-color",value="#14786f")
    if mark=="Bar": el(style,"format",attr="mark-labels-show",value="true")
    if mark=="Circle":el(style,"format",attr="size",value="0.55")
    el(table,"rows").text=refs[y];el(table,"cols").text=refs[x];simple(ws)
    return name

b=pd.read_csv(D/"snapshot.csv").rename(columns={"Country Name":"Economy","Income Group":"Income group","GDP":"GDP per person (current US dollars)","CO2":"CO2 per person (tonnes)"})
inc=pd.read_csv(D/"income.csv").rename(columns={"Income Group":"Income group","Median":"Median tonnes per person","Q1":"25th percentile","Q3":"75th percentile","N":"Economies"})
inc["Income group"]=["1  Low income","2  Lower middle income","3  Upper middle income","4  High income"]
j1=sheet("Income comparison","Median CO₂ per person by income group, 2024",inc[["Income group","Median tonnes per person","Economies","25th percentile","75th percentile"]].round(3),"Median tonnes per person","Income group",tips=["Economies","25th percentile","75th percentile"])
j2=sheet("Economy comparison","Each dot is one economy in 2024",b[["Economy","Region","Income group","GDP per person (current US dollars)","CO2 per person (tonnes)"]],"GDP per person (current US dollars)","CO2 per person (tonnes)",detail="Economy",tips=["Income group"],mark="Circle",filter_field="Region")
oc=pd.read_csv(D/"outcomes.csv").rename(columns={"N":"Economies","Outcome":"Endpoint comparison"})
p1=sheet("Endpoint groups","Direction of change in GDP and CO₂ per person",oc,"Economies","Endpoint comparison")
dc=pd.read_csv(D/"declines.csv").head(5).rename(columns={"Country Name":"Economy","GDP change (%)":"GDP increase (%)","CO212":"2012 tonnes per person","CO2":"2024 tonnes per person"})
dc["Decline (%)"]=-dc["CO2 change (%)"]
dc["Decline rank"]=[str(i+1)+"  "+s for i,s in enumerate(dc.Economy)]
p2=sheet("Largest declines","Five largest CO₂ declines with rising nominal GDP",dc[["Decline rank","Decline (%)","GDP increase (%)","2012 tonnes per person","2024 tonnes per person"]].round(2),"Decline (%)","Decline rank",tips=["GDP increase (%)","2012 tonnes per person","2024 tonnes per person"])
p=pd.read_csv(D/"panel.csv");p=p[p.Year.between(2012,2024)&p.CO2.notna()].copy()
p["Observation year"]=p.Year.astype(str)+" ";p=p.rename(columns={"Country Name":"Economy","CO2":"Tonnes of CO2e per person"})
p3=sheet("Annual emissions","Annual trajectory for the selected economy",p[["Observation year","Tonnes of CO2e per person","Economy"]],"Observation year","Tonnes of CO2e per person",mark="Line",filter_field="Economy",selected="Estonia")
dash=el(book,"dashboards")
def dashboard(name,headline,sub,entries,foot):
    d=el(dash,"dashboard",name=name)
    el(d,"style");el(d,"size",sizing_mode="fixed",minwidth="1100",maxwidth="1100",minheight="800",maxheight="800")
    zones=el(d,"zones")
    def zone(x,y,w,h,**attrs):
        return el(zones,"zone",id=len(zones)+1,x=round(x/1100*100000),y=round(y/800*100000),w=round(w/1100*100000),h=round(h/800*100000),**attrs)
    def label(x,y,w,h,txt,sz,bold=False):
        z=zone(x,y,w,h,type_v2="text");r=el(el(z,"formatted-text"),"run",fontcolor="#153D48",fontsize=sz,bold=str(bold).lower());r.text=txt
    label(20,12,1060,54,headline,22,True);label(20,69,1050,64,sub,12)
    for s,x,y,w,h,kind in entries:
        if kind=="view":zone(x,y,w,h,name=s,**{"show-title":"true"})
        else:zone(x,y,w,h,name=s,type_v2="filter",param=filters[s],mode="dropdown",values="database")
    label(20,741,1060,56,foot,10)
    simple(d)
dashboard("Journalist","Income groups and the emissions gap","In 2024 the median high-income economy emitted 5.36 tonnes per person, compared with 0.16 in the low-income group. Hover over a bar for the middle half of its economies.",[(j1,22,146,470,500,"view"),(j2,510,200,565,495,"view"),(j2,510,135,410,62,"filter")],"World Bank WDI  •  GDP in current US dollars  •  CO₂ excludes land use and forestry  •  Region filters the dots only. Hover over a dot to identify an economy.")
dashboard("Planner","67 of 191 economies had rising nominal GDP and falling CO₂ per person","Compare 2012 with 2024 across the matched economies. Use the annual series to check whether a decline was sustained before selecting a policy case.",[(p1,18,138,525,276,"view"),(p2,554,138,527,276,"view"),(p3,18,470,1062,252,"view"),(p3,18,410,475,60,"filter")],"World Bank WDI  •  GDP in current US dollars  •  CO₂ excludes land use and forestry. The economy selector changes the annual series. Bars summarize all 191 matched economies or the five leading declines.")
windows=el(book,"windows",**{"source-height":"30"})
for d in dash:
    w=el(windows,"window",**{"class":"dashboard","name":d.get("name")})
    vp=el(w,"viewpoints")
    for z in d.findall("./zones/zone"):
        if z.get("name") and z.get("type-v2") is None:el(el(vp,"viewpoint",name=z.get("name")),"zoom",type="entire-view")
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--extract-dir",type=Path,help="Use the five Hyper extracts already created in Tableau Prep.")
args=parser.parse_args()
if args.extract_dir:
    engine=nullcontext()
else:
    from tableauhyperapi import HyperProcess, Telemetry, Connection, TableDefinition, TableName, SqlType, Inserter, CreateMode
    engine=HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU)
with engine as server:
    with zipfile.ZipFile(OUT/"GDP and CO2.twbx","w",zipfile.ZIP_DEFLATED) as z:
        for ds,frame in frames.items():
            path=(args.extract_dir or OUT)/(ds+".hyper")
            if server:
                name=TableName("Extract","Extract")
                spec=TableDefinition(name,[(col,SqlType.double() if pd.api.types.is_numeric_dtype(frame[col]) else SqlType.text()) for col in frame])
                with Connection(server.endpoint,str(path),CreateMode.CREATE_AND_REPLACE) as connection:
                    connection.catalog.create_schema("Extract")
                    connection.catalog.create_table(spec)
                    with Inserter(connection,spec) as ins:
                        ins.add_rows(frame.itertuples(index=False,name=None))
                        ins.execute()
                    assert connection.execute_scalar_query('SELECT COUNT(*) FROM "Extract"."Extract"')==len(frame)
            source=sources.find("datasource[@name='"+ds+"']")
            ext=el(source,"extract",enabled="true")
            ec=el(ext,"connection",**{"class":"hyper","dbname":"Data/"+ds+".hyper","schema":"Extract","tablename":"Extract","access_mode":"readonly"})
            el(ec,"relation",name="Extract",table="[Extract].[Extract]",type="table")
            z.write(path,"Data/"+ds+".hyper")
            if server: path.unlink()
            z.writestr("Data/"+ds+".csv",frame.to_csv(index=False).encode("utf-8-sig"))
        E.indent(book)
        z.writestr("GDP and CO2.twb",E.tostring(book,encoding="utf-8",xml_declaration=True))

