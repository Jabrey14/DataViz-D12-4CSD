from pathlib import Path
from math import *
from collections import Counter
from io import BytesIO
import json,csv,shutil
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader,PdfWriter
import pypdfium2 as pdfium
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
base=Path(__file__).resolve().parent;out=base.parent/'submission'
data={r['Country Code']:float(r['CO2']) for r in csv.DictReader((base.parent/'data/snapshot.csv').open(encoding='utf-8-sig'))}
features=json.loads((base/'countries.json').read_text(encoding='utf8'))['features']
features=[f for f in features if f['properties']['ADMIN']!='Antarctica']
join={}
for code in data:
    for key in ['WB_A3','ADM0_A3','ISO_A3_EH']:
        matches=[f for f in features if f['properties'][key]==code]
        if len(matches)==1:
            join[matches[0]['properties']['ADMIN']]=code
            break
assert set(join.values())==set(data) and len(join)==191
palette=['#f2c675','#dbf2ec','#a4daca','#62b3a1','#25867f','#114f58','#d2d3d5']
labels=['Reported zero','>0 to <1','1 to <3','3 to <6','6 to <12','12 or more','No paired record']
def band(v):return 0 if v==0 else 1 if v<1 else 2 if v<3 else 3 if v<6 else 4 if v<12 else 5
counts=Counter(band(x) for x in data.values())
fontroot=Path('C:/Windows/Fonts')
for name,f in [('Regular','segoeui'),('Bold','segoeuib'),('Body','times'),('BodyB','timesbd')]:
    pdfmetrics.registerFont(TTFont(name,str(fontroot/(f+'.ttf'))))
def txt(c,x,y,s,font='Regular',size=9,color='#1c3237'):
    c.setFillColor(HexColor(color));c.setFont(font,size);c.drawString(x,y,s)
def project(lon,lat):
    t=asin(sqrt(3)/2*sin(radians(lat)))
    a,b,g,d=1.340264,-.081106,.000893,.003796
    x=(2*sqrt(3)/3)*radians(lon)*cos(t)/(a+3*b*t*t+t**6*(7*g+9*d*t*t))
    y=t*(a+b*t*t+t**6*(g+d*t*t))
    return 252+x*86,144+y*86
w,h=504,314
chart=Canvas(str(base/'map.pdf'),pagesize=(w,h))
for f in features:
    p=f['properties'];geom=f['geometry'];code=join.get(p['ADMIN']);b=band(data[code]) if code else 6
    chart.setFillColor(HexColor(palette[b]));chart.setStrokeColor(HexColor('#819793'));chart.setLineWidth(.19)
    path=chart.beginPath()
    for poly in geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]:
        for ring in poly:
            for i,(lon,lat,*_) in enumerate(ring):
                (path.moveTo if i==0 else path.lineTo)(*project(lon,lat))
            path.close()
    chart.drawPath(path,fill=1,stroke=1,fillMode=0)
# Locate very small islands with symbols so the two true zeros remain visible.
for code,dx,dy in [('PLW',4,12),('NRU',-12,12),('TUV',-12,-16)]:
    f=next(f for f in features if join.get(f['properties']['ADMIN'])==code)
    p=f['properties'];x,y=project(p['LABEL_X'],p['LABEL_Y'])
    chart.setFillColor(HexColor(palette[band(data[code])]));chart.setStrokeColor(HexColor('#274247'));chart.setLineWidth(.65);chart.circle(x,y,2.3,fill=1)
    x1,y1=x+dx,y+dy
    chart.line(x,y+(2.3 if dy>0 else -2.3),x1+6,y1+(-1 if dy>0 else 6));txt(chart,x1,y1,p['ADMIN'],'Bold',6.4)
txt(chart,8,300,'CO₂ emissions per person in 2024','Bold',13)
txt(chart,8,284,'Tonnes CO₂e per person, excluding land use, land-use change and forestry','Regular',9)
for i,s in enumerate(labels):
    x=8+(i%4)*125;y=31-(i//4)*16
    chart.setFillColor(HexColor(palette[i]));chart.setStrokeColor(HexColor('#7e9490'));chart.setLineWidth(.4);chart.rect(x,y-1,12,8,stroke=1,fill=1)
    txt(chart,x+17,y,s,'Regular',8)
chart.save()
cap='Figure A1. Emissions per person across the 191 economies reporting both GDP and CO₂ in 2024. Color shows the per-person rate. Small circles locate Palau, Nauru and Tuvalu.'
title='APPENDIX A. GEOGRAPHIC PATTERNS IN 2024'
blocks=[('Where the regional median hides a contrast','In East Asia & Pacific, the Philippines recorded 1.50 tonnes per person and Palau recorded 82.84. Both belong to a region with a median of 2.87. Palau’s small land area makes the highest rate in the sample easy to overlook on a world map.'),('What the colors can tell a planner','South Africa recorded 6.88 tonnes per person against a Sub-Saharan African median of 0.41. A regional comparison gives a planner a starting point. Figure 6 shows the spread within each region, and the dashboard identifies individual peers.'),('Coverage and interpretation','All 191 paired economies were matched to Natural Earth boundaries by economy code. Gray areas have no matched record in this analytical sample. Nauru and Tuvalu each reported zero. Land area determines the size of a shape, so a colored area cannot be read as a share of global emissions.')]
credit='Sources: World Bank WDI, EN.GHG.CO2.PC.CE.AR5 and NY.GDP.PCAP.CD [6, 7]. Boundaries: Natural Earth, 1:50m Admin 0 countries. Equal Earth projection. Antarctica omitted.'
img=pdfium.PdfDocument(str(base/'map.pdf'))[0].render(scale=3).to_pil()
img.save(base/'map.png')
appendix=base/'appendix.pdf';c=Canvas(str(appendix),pagesize=(612,792))
def para(s,x,y,size=9.5,bold=False,width=504):
    p=Paragraph(s.replace('&','&amp;'),ParagraphStyle('p',fontName='BodyB' if bold else 'Body',fontSize=size,leading=size+3))
    _,hh=p.wrap(width,720);p.drawOn(c,x,y-hh);return y-hh-5
y=para(title,54,738,12,True);c.drawImage(str(base/'map.png'),54,y-h,504,h);y=para(cap,54,y-h-3,9,True)-5
for name,body in blocks:y=para(name,54,y,10.5,True);y=para(body,54,y)-5
y=para(credit,54,y,8.5);assert y>44
c.setFont('Body',8);c.drawCentredString(306,34,'11');c.save()
prefix='DataVizD12 Final Report';alt=out/(prefix+' - World Map Edition')
writer=PdfWriter();writer.append(base.parent/'base'/(prefix+'.pdf'));writer.append(appendix)
writer.write(alt.with_suffix('.pdf'))
doc=Document(base.parent/'base'/(prefix+'.docx'))
q=doc.add_paragraph(title,'Heading 1');q.paragraph_format.page_break_before=True
q=doc.add_paragraph();q.paragraph_format.space_after=Pt(2);q.paragraph_format.line_spacing=1
pic=q.add_run().add_picture(str(base/'map.png'),width=Pt(504));pic._inline.docPr.set('descr',cap)
q=doc.add_paragraph(cap,'Caption')
for name,body in blocks:doc.add_paragraph(name,'Heading 2');doc.add_paragraph(body)
q=doc.add_paragraph();r=q.add_run(credit);r.font.size=Pt(8.5)
doc.save(alt.with_suffix('.docx'))
print('Mapped:',len(join),'class counts',counts)

