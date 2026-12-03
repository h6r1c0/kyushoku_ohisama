"""Patch only approved blank display cells in an existing month; preserve all other ZIP members."""
import pathlib,zipfile,xml.etree.ElementTree as E,re,json,argparse,datetime
from workbook_input import read_month
NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def patch(source,output,data):
    source,output=map(pathlib.Path,(source,output)); y,m=data['year'],data['month']; name=f'{y}年{m}月'
    if output.exists() or source.resolve()==output.resolve():raise ValueError('新規出力のみ')
    incoming=[d['day'] for d in data['days']]
    if incoming!=sorted(set(incoming)) or len(incoming)>22:raise ValueError('日付の順序・重複・枠数不正')
    old=read_month(source,y,m); by={d['day']:d for d in old['days']}; changes={}; seen=set()
    # Read physical slots rather than assuming no gaps.
    from openpyxl import load_workbook
    w=load_workbook(source,read_only=True);s=w[name]; all_slots=[r for b in (4,63) for r in range(b,b+55,5)]
    slots={int(str(s.cell(r,1).value).splitlines()[0]):r for r in all_slots if s.cell(r,1).value is not None};w.close()
    if list(slots)!=sorted(slots):raise ValueError('既存日付の並びが不正')
    available=(r for r in all_slots if r>max(slots.values(),default=0) and r not in slots.values())
    for d in data['days']:
        day=d['day']
        datetime.date(y,m,day)
        if day not in slots:
            if day<=max(slots,default=0) or not all(k in d for k in ('chew','meal','snack12','snack345')):
                raise ValueError(f'途中への日付挿入または献立欄不足: {day}')
            try:slots[day]=next(available)
            except StopIteration:raise ValueError('22枠を超過') from None
        r=slots[day]
        if day in seen:raise ValueError('日付重複')
        seen.add(day)
        if day not in by:
            date=datetime.date(y,m,day)
            changes[f'A{r}']=f"{day}\n"+'月火水木金土日'[date.weekday()]
        for k,addr in [('chew',f'B{r}'),('meal',f'C{r}'),('snack12',f'D{r}'),('snack345',f'D{r+3}')]:
            if k not in d:continue
            v=d[k]
            if not isinstance(v,str) or v.startswith('='):raise ValueError('文字列不正')
            old_value=by[day][k] if day in by else ''
            if old_value==v:continue
            # Existing text can only change with an exact, approved before-value.
            expected=d.get('expected',{}).get(k)
            if old_value and expected!=old_value:raise ValueError(f'既存値の変更には変更前の一致が必要: {day} {k}')
            if v:changes[addr]=v
            elif old_value:changes[addr]=''
    from xml.sax.saxutils import escape
    with zipfile.ZipFile(source) as z:
        root=E.fromstring(z.read('xl/workbook.xml')); sh=next(x for x in root.findall('s:sheets/s:sheet',NS) if x.attrib['name']==name); rid=sh.attrib['{'+NS['r']+'}id']; rel=E.fromstring(z.read('xl/_rels/workbook.xml.rels')); target=next(x.attrib['Target'] for x in rel if x.attrib['Id']==rid); target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
        xml=z.read(target).decode(); original=xml
        for addr,v in changes.items():
            pattern=r'<c\b(?=[^>]*\br="'+addr+r'")[^>]*(?:/>|>.*?</c>)'
            def replace(match):
                cell=match.group(); opening=cell.split('>',1)[0].rstrip('/'); opening=re.sub(r'\s+t="[^"]*"','',opening)
                if '<f' in cell:raise ValueError('数式セル変更禁止')
                return opening+' t="inlineStr"><is><t xml:space="preserve">'+escape(v)+'</t></is></c>' if v else opening+'></c>'
            xml,n=re.subn(pattern,replace,xml,count=1,flags=re.S)
            if n!=1:raise ValueError('対象セルなし '+addr)
        with zipfile.ZipFile(output,'w') as out:
            for info in z.infolist():out.writestr(info,xml.encode() if info.filename==target else z.read(info.filename))
    try:
        with zipfile.ZipFile(source) as a,zipfile.ZipFile(output) as b:
            assert all(a.read(k)==b.read(k) for k in a.namelist() if k!=target)
        actual={d['day']:d for d in read_month(output,y,m)['days']}
        for d in data['days']:
            assert all(actual[d['day']][k]==v for k,v in d.items() if k!='expected')
    except Exception:output.unlink();raise
    return len(changes)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('data');p.add_argument('output');a=p.parse_args();print(patch(a.source,a.output,json.loads(pathlib.Path(a.data).read_text())))
