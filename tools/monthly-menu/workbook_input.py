"""Read confirmed monthly display data without modifying workbook."""
import argparse, json, datetime
from openpyxl import load_workbook

def read_month(path,year,month):
    w=load_workbook(path,read_only=True,data_only=True)
    s=w[f'{year}年{month}月']; days=[]
    for base in (4,63):
        for i in range(11):
            r=base+i*5
            d=s.cell(r,1).value
            if d is None: continue
            day=int(str(d).splitlines()[0]); date=datetime.date(year,month,day)
            def val(col,offset=0): return str(s.cell(r+offset,col).value or '')
            if str(d).splitlines()[-1] != '月火水木金土日'[date.weekday()]: raise ValueError(f'曜日不一致 {date}')
            # The workbook is the confirmed display source. Never restore a deleted soup here.
            days.append(dict(day=day,chew=val(2),meal=val(3),snack12=val(4),snack345=val(4,3)))
    w.close()
    return dict(year=year,month=month,days=days)

def read_evaluations(path,year,month):
    """Keep existing monthly evaluation comments and marks on the PDF as well."""
    w=load_workbook(path,read_only=True,data_only=False)
    s=w[f'{year}年{month}月']; evaluations={}
    for base in (4,63):
        for i in range(11):
            r=base+i*5
            date=s.cell(r,1).value
            if date is None:continue
            day=int(str(date).splitlines()[0])
            values=[s.cell(r,6).value]+[s.cell(r+4,c).value for c in (6,7,8)]
            if any(v is not None and (not isinstance(v,str) or v.startswith('=')) for v in values):
                raise ValueError(f'評価欄の値または数式を安全に出力できない: {day}')
            evaluations[day]={'comment':values[0] or '', 'marks':[v or '' for v in values[1:]]}
    w.close()
    return evaluations
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('workbook');p.add_argument('year',type=int);p.add_argument('month',type=int);p.add_argument('output');a=p.parse_args();open(a.output,'w').write(json.dumps(read_month(a.workbook,a.year,a.month),ensure_ascii=False,indent=2))
