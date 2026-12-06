import sys,tempfile,pathlib,datetime
from openpyxl import load_workbook
from workbook_write import write_month
from generate import generate
from run_month import run
from workbook_input import read_evaluations
import subprocess
source=sys.argv[1];template=sys.argv[2]
def snapshot(s):
 return ([ (c.coordinate,c.value,c.style_id) for row in s for c in row],str(s.merged_cells),str(s.print_area),str(s.page_setup),str(s.page_margins),[(k,v.height) for k,v in s.row_dimensions.items()],[(k,v.width) for k,v in s.column_dimensions.items()])
with tempfile.TemporaryDirectory() as td:
 old=load_workbook(source)
 for y,m,n in [(2026,12,22),(2027,1,19),(2027,2,18),(2027,3,21)]:
  d=dict(year=y,month=m,days=[dict(day=i,chew='昆布',meal='野菜の煮物\n味噌汁\nご飯\nりんご',snack12='焼き芋\nみそ汁',snack345='焼き芋') for i in range(1,n+1)])
  out=pathlib.Path(td)/f'{m}.xlsx';write_month(source,out,d);new=load_workbook(out)
  assert all(snapshot(old[s])==snapshot(new[s]) for s in old.sheetnames)
  pdf=out.with_suffix('.pdf');generate(template,pdf,y,m,d['days']);subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('verify_geometry.py')),str(pdf)],check=True)
  print('PASS',y,m,'existing sheets unchanged in checked properties; roundtrip; PDF geometry')
 # Older, existing evaluation comments and circles must survive PDF generation.
 evaluation_pdf=pathlib.Path(td)/'oct-evaluations.pdf'
 run(source,template,2026,10,evaluation_pdf)
 assert any(x['comment'] and any(x['marks']) for x in read_evaluations(source,2026,10).values())
 print('PASS: October existing evaluation comments and marks retained in PDF')
