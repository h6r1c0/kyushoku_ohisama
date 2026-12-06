"""Generate candidate PDF from a confirmed workbook, fail closed on geometry or text loss."""
import argparse, pathlib, tempfile, subprocess, sys, re
import fitz
from workbook_input import read_month,read_evaluations
from generate import generate

def run(workbook, template, year, month, output):
    output=pathlib.Path(output)
    if output.exists(): raise ValueError('既存ファイル上書き禁止')
    data=read_month(workbook,year,month)
    evaluations=read_evaluations(workbook,year,month)
    if not data['days']: raise ValueError('献立なし')
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        candidate=pathlib.Path(tmp)/'candidate.pdf'
        generate(template,candidate,year,month,data['days'],evaluations)
        subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('verify_geometry.py')),str(candidate)],check=True)
        norm=lambda s:re.sub(r'\s+','',s)
        with fitz.open(candidate) as doc:
            for pi,p in enumerate(doc):
                spans=[s for b in p.get_text('dict')['blocks'] for line in b.get('lines',[]) for s in line['spans']]
                for i,d in enumerate(data['days'][pi*11:(pi+1)*11]):
                    y=78+i*66.171813
                    for k,rect in [('chew',(47,y,113,y+66)),('meal',(113,y,360,y+66)),('snack12',(360,y,470,y+33.1)),('snack345',(360,y+33.1,470,y+66))]:
                        actual=norm(p.get_textbox(fitz.Rect(*rect)))
                        if actual!=norm(d[k]):raise ValueError(f'文字照合不一致 {d["day"]} {k}: {actual!r} != {norm(d[k])!r}')
                        for s in spans:
                            x0,t0,x1,t1=s['bbox']
                            if rect[0]<=x0<rect[2] and rect[1]<=t0<rect[3] and (x1>rect[2]-0.5 or t1>rect[3]-0.5):
                                raise ValueError(f'献立文字が枠外: {d["day"]} {k}')
                    ev=evaluations[d['day']]
                    actual=norm(p.get_textbox(fitz.Rect(470,y,595,y+47)))
                    if actual!=norm(ev['comment']):raise ValueError(f'評価コメント照合不一致 {d["day"]}')
                    for s in spans:
                        x0,t0,x1,t1=s['bbox']
                        if x0>=470 and y<=t0<y+47 and (x1>594 or t1>y+47):
                            raise ValueError(f'評価コメントが枠外: {d["day"]}')
                    for j,mark in enumerate(ev['marks']):
                        actual=norm(p.get_textbox(fitz.Rect(470+j*32.6,y+47,502.6+j*32.6,y+66)))
                        if actual!=norm(mark):raise ValueError(f'評価記号照合不一致 {d["day"]} {j}')
        candidate.rename(output)
    return len(data['days'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('workbook');p.add_argument('template');p.add_argument('year',type=int);p.add_argument('month',type=int);p.add_argument('output');a=p.parse_args();print(run(a.workbook,a.template,a.year,a.month,a.output))
