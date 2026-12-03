"""Create a candidate only; never overwrite the source. Input is approved display JSON."""
import argparse,json,datetime,pathlib
from copy import copy
from openpyxl import load_workbook
from workbook_input import read_month

def write_month(source,output,data):
    source,output=map(pathlib.Path,(source,output))
    if source.resolve()==output.resolve() or output.exists(): raise ValueError('出力先は新規ファイルに限定')
    y,m=data['year'],data['month']; days=data['days']; dates=[d['day'] for d in days]
    if dates!=sorted(set(dates)) or len(dates)>22: raise ValueError('日付・枠数不正')
    for d in days:
        datetime.date(y,m,d['day'])
        for k in ('chew','meal','snack12','snack345'):
            if not isinstance(d[k],str) or d[k].startswith('='): raise ValueError('文字列不正')
    w=load_workbook(source); name=f'{y}年{m}月'
    if name in w.sheetnames: raise ValueError('既存月の上書き禁止')
    s=w.copy_worksheet(w['原本']);s.title=name
    s.print_area=w['原本'].print_area.split('!')[-1];s.sheet_properties=copy(w['原本'].sheet_properties);s.row_breaks=copy(w['原本'].row_breaks);s.col_breaks=copy(w['原本'].col_breaks)
    for pi,base in enumerate((4,63)):
        s.cell(base-3,1).value=f'おひさま給食献立　≪{y if m>=4 else y-1}年度　{m}月'+('前半' if pi==0 else '後半')+'≫'
        for i in range(11):
            r=base+i*5
            for rr,cc in [(r,1),(r,2),(r,3),(r,4),(r+3,4)]:
                if s.cell(rr,cc).value is not None: raise ValueError('原本に既存データあり')
            if pi*11+i>=len(days):continue
            d=days[pi*11+i];dt=datetime.date(y,m,d['day'])
            for rr,cc,v in [(r,1,f"{dt.day}\n"+'月火水木金土日'[dt.weekday()]),(r,2,d['chew']),(r,3,d['meal']),(r,4,d['snack12']),(r+3,4,d['snack345'])]:s.cell(rr,cc).value=v or None
    w.save(output);w.close()
    if read_month(output,y,m)!=data: output.unlink();raise ValueError('再読込不一致')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('data');p.add_argument('output');a=p.parse_args();write_month(a.source,a.output,json.loads(pathlib.Path(a.data).read_text()))
