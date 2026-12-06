import argparse,calendar,datetime,json,io,pathlib,hashlib
import fitz
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
FONT='HeiseiKakuGo-W5';pdfmetrics.registerFont(UnicodeCIDFont(FONT))
def wrap(text,width,size):
 out=[]
 for para in text.splitlines():
  line=''
  for ch in para:
   if line and pdfmetrics.stringWidth(line+ch,FONT,size)>width:out.append(line);line=''
   line+=ch
  if line:out.append(line)
 return out
def generate(template,output,year,month,days,evaluations=None):
 reference=json.loads(pathlib.Path(__file__).with_name('geometry.json').read_text(encoding='utf-8'))
 if hashlib.sha256(pathlib.Path(template).read_bytes()).hexdigest()!=reference['sha256']:
  raise ValueError('承認済み書式のPDFと一致しない')
 dates=[x['day'] for x in days]
 if dates!=sorted(set(dates)) or len(dates)>22 or any(not 1<=d<=calendar.monthrange(year,month)[1] for d in dates):raise ValueError('日付または枠数不正')
 doc=fitz.open(template); assert len(doc)==2
 for pi,p in enumerate(doc):
  p.add_redact_annot(fitz.Rect(0,0,p.rect.width,47),fill=False)
  p.add_redact_annot(fitz.Rect(0,78,p.rect.width,p.rect.height),fill=False)
  p.apply_redactions(images=0,graphics=0,text=0)
  buf=io.BytesIO();c=canvas.Canvas(buf,pagesize=(p.rect.width,p.rect.height)); H=p.rect.height
  c.setFont(FONT,12.6);c.drawCentredString(p.rect.width/2,H-41,f'おひさま給食献立　≪{year if month>=4 else year-1}年度　{month}月'+('前半' if pi==0 else '後半')+'≫')
  def field(text,x,y,w,h,initial):
   # Never shrink below the smallest font observed in the approved November PDF.
   for k in range(int(initial*10),50,-1):
    s=k/10; lines=wrap(text,w,s)
    if len(lines)*s*1.05+2<=h:break
   else:raise ValueError(f'文字が収まらない: {text}')
   c.setFont(FONT,s)
   for j,line in enumerate(lines):c.drawString(x,H-y-s-j*s*1.05,line)
  for i,row in enumerate(days[pi*11:(pi+1)*11]):
   y=78+i*66.171813; day=row['day'];c.setFont(FONT,8);c.drawCentredString(37.35,H-y-12,str(day));c.drawCentredString(37.35,H-y-22,'月火水木金土日'[datetime.date(year,month,day).weekday()])
   field(row['chew'],48.2,y+3,61,60,7.2);field(row['meal'],114.2,y+3,243,60,7.5)
   field(row['snack12'],361.5,y+1.5,105,31,7.1);field(row['snack345'],361.5,y+34.5859,105,31,7.1)
  if evaluations:
   for i,row in enumerate(days[pi*11:(pi+1)*11]):
    y=78+i*66.171813;value=evaluations.get(row['day'],{})
    field(value.get('comment',''),471,y+2,90,45,7.7)
    c.setFont(FONT,8.5)
    for x,mark in zip((480.4,513.1,545.7),value.get('marks',[])):
     if mark and len(mark)>2:raise ValueError('評価欄の記号が長すぎる')
     if mark:c.drawString(x,H-(y+63),mark)
  c.save();overlay=fitz.open(stream=buf.getvalue(),filetype='pdf');p.show_pdf_page(p.rect,overlay,0)
 doc.save(output)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('template');a.add_argument('data');a.add_argument('output');args=a.parse_args();d=json.loads(pathlib.Path(args.data).read_text());generate(args.template,args.output,d['year'],d['month'],d['days'])
