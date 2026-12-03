"""Read an exported ledger, never modify it. Produce review data, not inferred menus."""
import argparse,json,datetime,pathlib
from openpyxl import load_workbook

def extract(path,year,month):
    path=pathlib.Path(path)
    if path.suffix.lower()=='.json':
        snapshot=json.loads(path.read_text(encoding='utf-8'))
        if 'range' not in snapshot or 'values' not in snapshot:raise ValueError('台帳の範囲情報なし')
        import re
        match=re.fullmatch(r"'?日別実績'?!A(\d+):I(\d+)",snapshot['range'])
        if not match or len(snapshot['values'])!=int(match[2])-int(match[1])+1:raise ValueError('台帳の行範囲が不完全')
        first=int(match[1]); rows=enumerate(snapshot['values'],first)
        if first!=1: header=('出典画像','年度','月','日','区分','原本の料理名・記載','確認状態','記載順（原本内）')
        else: _,header=next(rows)
    else:
        w=load_workbook(path,read_only=True,data_only=True)
        rows=enumerate(w['日別実績'].values,1); _,header=next(rows)
    expected=('出典画像','年度','月','日','区分','原本の料理名・記載','確認状態','記載順（原本内）')
    if tuple(header[:8])!=expected: raise ValueError('台帳の列構造が異なる')
    days={}; seen=set(); issues=[]
    for n,r in rows:
        if tuple(map(str,r[1:3]))!=(str(year),str(month)):continue
        if not r[3]:issues.append({'row':n,'reason':'日付なし'});continue
        datetime.date(year,month,int(r[3])); key=(r[0],year,month,int(r[3]),r[4],r[5],str(r[7]) if len(r)>7 else '')
        if key in seen:issues.append({'row':n,'reason':'重複候補'});continue
        seen.add(key)
        days.setdefault(int(r[3]),[]).append(dict(row=n,source=r[0],category=r[4],text=r[5],status=r[6],order=r[7] if len(r)>7 else None))
    if path.suffix.lower()!='.json':w.close()
    return dict(year=year,month=month,days=[dict(day=d,records=days[d]) for d in sorted(days)],issues=issues)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('ledger');p.add_argument('year',type=int);p.add_argument('month',type=int);p.add_argument('output');a=p.parse_args()
    with open(a.output,'x',encoding='utf-8') as f:json.dump(extract(a.ledger,a.year,a.month),f,ensure_ascii=False,indent=2)
