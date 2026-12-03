"""Generate candidate PDF from a confirmed workbook, fail closed on geometry or text loss."""
import argparse, pathlib, tempfile, subprocess, sys, re
import fitz
from workbook_input import read_month
from generate import generate

def run(workbook, template, year, month, output):
    output=pathlib.Path(output)
    if output.exists(): raise ValueError('既存ファイル上書き禁止')
    data=read_month(workbook,year,month)
    if not data['days']: raise ValueError('献立なし')
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        candidate=pathlib.Path(tmp)/'candidate.pdf'
        generate(template,candidate,year,month,data['days'])
        subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('verify_geometry.py')),str(candidate)],check=True)
        norm=lambda s:re.sub(r'\s+','',s)
        with fitz.open(candidate) as doc:
            for pi,p in enumerate(doc):
                for i,d in enumerate(data['days'][pi*11:(pi+1)*11]):
                    y=78+i*66.171813
                    for k,rect in [('chew',(47,y,113,y+66)),('meal',(113,y,360,y+66)),('snack12',(360,y,470,y+33.1)),('snack345',(360,y+33.1,470,y+66))]:
                        actual=norm(p.get_textbox(fitz.Rect(*rect)))
                        if actual!=norm(d[k]):raise ValueError(f'文字照合不一致 {d["day"]} {k}: {actual!r} != {norm(d[k])!r}')
        candidate.rename(output)
    return len(data['days'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('workbook');p.add_argument('template');p.add_argument('year',type=int);p.add_argument('month',type=int);p.add_argument('output');a=p.parse_args();print(run(a.workbook,a.template,a.year,a.month,a.output))
