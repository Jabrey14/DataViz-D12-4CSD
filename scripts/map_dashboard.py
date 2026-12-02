"""Add the world reference map and an economy lookup to the base Tableau workbook."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import uuid
from io import BytesIO
from PIL import Image
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

parser = ArgumentParser(description=__doc__)
for field in ('base', 'map', 'output'):
    parser.add_argument(field,type=Path)
args=parser.parse_args()
with ZipFile(args.base) as z:
    members={n:z.read(n) for n in z.namelist()}
twb=next(n for n in members if n.endswith('.twb'))
book=ET.fromstring(members[twb])
sheets=book.find('worksheets')
name='Selected economy'
ws=deepcopy(sheets.find("worksheet[@name='Economy comparison']"))
sheets.append(ws);ws.set('name',name)
ws.find('.//formatted-text/run').text='2024 emissions per person'
table=ws.find('table');v=table.find('view')
economy='[data2].[none:Economy:nk]';rate='[data2].[avg:CO2 per person (tonnes):qk]'
flt=v.find('filter');flt.clear();flt.attrib.update({'class':'categorical','column':economy})
ET.SubElement(flt,'groupfilter',function='member',level='[none:Economy:nk]',member='"Palau"')
v.find('slices/column').text=economy
table.find('rows').text=economy;table.find('cols').text=None
pane=table.find('panes/pane');pane.find('mark').set('class','Text')
enc=pane.find('encodings');enc.clear();ET.SubElement(enc,'text',column=rate)
ET.SubElement(enc,'lod',column='[data2].[none:Income group:nk]')
ET.SubElement(enc,'lod',column='[data2].[none:Region:nk]')
ET.SubElement(enc,'tooltip',column='[data2].[avg:GDP per person (current US dollars):qk]')
style=pane.find('style/style-rule');style.clear();style.set('element','mark')
for attr,value in [('mark-color','#116B66'),('mark-labels-show','true')]:ET.SubElement(style,'format',attr=attr,value=value)
def setid(element):
    e=element.find('simple-id')
    if e is None:e=ET.SubElement(element,'simple-id')
    e.set('uuid','{'+str(uuid.uuid5(uuid.NAMESPACE_URL,element.tag+element.get('name'))).upper()+'}')
setid(ws)
d=ET.SubElement(book.find('dashboards'),'dashboard',name='World map')
ET.SubElement(d,'style');ET.SubElement(d,'size',{'sizing-mode':'fixed','minwidth':'1100','maxwidth':'1100','minheight':'800','maxheight':'800'})
zones=ET.SubElement(d,'zones')
def zone(x,y,w,h,**attrs):
    return ET.SubElement(zones,'zone',dict(id=str(len(zones)+1),x=str(round(x/1100*100000)),y=str(round(y/800*100000)),w=str(round(w/1100*100000)),h=str(round(h/800*100000)),**attrs))
def label(x,y,w,h,txt,size,bold=False):
    zz=zone(x,y,w,h,**{'type-v2':'text'})
    ET.SubElement(ET.SubElement(zz,'formatted-text'),'run',fontsize=str(size),bold=str(bold).lower(),fontcolor='#153D48').text=txt
label(18,10,1060,50,'How do emissions per person vary across economies?',22,True)
label(18,66,1040,57,'Compare the color bands across the world. Choose an economy below for its exact rate in tonnes per person.',12)
asset='Image/World map.png'
zone(10,117,830,518,**{'type-v2':'bitmap','param':asset,'is-scaled':'true'})
label(849,187,235,72,'East Asia & Pacific',15,True)
label(849,245,227,260,'Palau recorded 82.84 tonnes per person. The Philippines recorded 1.50. Both are in a region with a median of 2.87.',13)
label(849,452,228,140,'Gold marks a reported zero. Gray marks an area without a paired 2024 observation.',11)
zone(18,644,257,60,name=name,**{'type-v2':'filter','param':economy,'mode':'dropdown','values':'database'})
zone(290,630,782,106,name=name,**{'show-title':'true'})
label(18,744,1064,48,'Source: World Bank WDI, 2024. CO₂ excludes land use and forestry. Natural Earth boundaries (1:50m), Equal Earth projection. The selector updates the value below the map.',10)
setid(d)
win=ET.SubElement(book.find('windows'),'window',{'class':'dashboard','name':'World map'})
ET.SubElement(ET.SubElement(ET.SubElement(win,'viewpoints'),'viewpoint',name=name),'zoom',type='entire-view')
image=Image.open(args.map)
image.thumbnail((824,512),Image.Resampling.LANCZOS)
buf=BytesIO();image.save(buf,format='PNG')
members[asset]=buf.getvalue();ET.indent(book)
members[twb]=ET.tostring(book,encoding='utf-8',xml_declaration=True)
with ZipFile(args.output,'w',ZIP_DEFLATED) as z:
    for n,b in members.items(): z.writestr(n,b)

