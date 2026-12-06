import pathlib,sys,tempfile,datetime,calendar,subprocess,json
from generate import generate
root=pathlib.Path(__file__).parent
with tempfile.TemporaryDirectory() as td:
 for year,month,n in [(2026,12,22),(2027,1,19),(2027,2,18),(2027,3,21)]:
  days=[dict(day=i,chew='昆布',meal='野菜の煮物\n味噌汁\nご飯\nりんご',snack12='焼き芋\nみそ汁',snack345='焼き芋') for i in range(1,n+1)]
  out=pathlib.Path(td)/f'{month}.pdf';generate(sys.argv[1],out,year,month,days);subprocess.run([sys.executable,str(root/'verify_geometry.py'),str(out)],check=True)
 print('PASS: 4 synthetic month geometry tests')
 wrong=pathlib.Path(td)/'wrong.pdf';wrong.write_bytes(b'not the approved PDF')
 try:generate(wrong,pathlib.Path(td)/'wrong-output.pdf',2026,12,[])
 except ValueError as e:assert '承認済み書式' in str(e)
 else:raise AssertionError('non-approved template passed')
 try:generate(sys.argv[1],pathlib.Path(td)/'too-long.pdf',2026,12,
              [dict(day=1,chew='昆布',meal='長文'*600,snack12='おにぎり',snack345='おにぎり')])
 except ValueError as e:assert '文字が収まらない' in str(e)
 else:raise AssertionError('overfull text passed')
