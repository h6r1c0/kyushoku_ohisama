import json,tempfile,pathlib
from openpyxl import Workbook
from openpyxl.styles import Border, Side
from workbook_input import read_month
from patch_month import patch
from ledger_plan import plan,HEADERS

with tempfile.TemporaryDirectory() as td:
    td=pathlib.Path(td)
    w=Workbook();s=w.active;s.title='2026年11月';s['A4']='26\n木';s['B4']='梅ごぼう';s['C4']='ご飯';s['D4']='ソーメンラーメン\nみそ汁';s['D7']='ソーメンラーメン'
    for addr in ('A9','B9','C9','D9','D12'):s[addr].border=Border(left=Side(style='thin'))
    src=td/'src.xlsx';w.save(src)
    before=read_month(src,2026,11)['days'][0]
    change={'year':2026,'month':11,'days':[{'day':26,'expected':{'snack12':before['snack12']},'snack12':'ソーメンラーメン'}]}
    out=td/'out.xlsx';assert patch(src,out,change)==1
    assert read_month(out,2026,11)['days'][0]['snack12']=='ソーメンラーメン'
    assert patch(out,td/'again.xlsx',change)==0
    try:patch(src,td/'bad.xlsx',{'year':2026,'month':11,'days':[{'day':26,'snack12':'別の料理'}]})
    except ValueError:pass
    else:raise AssertionError('unapproved replacement passed')
    assert not (td/'bad.xlsx').exists()
    added=td/'added.xlsx'
    assert patch(out,added,{'year':2026,'month':11,'days':[{'day':27,'chew':'昆布','meal':'ご飯','snack12':'芋','snack345':'芋'}]})==5
    assert [d['day'] for d in read_month(added,2026,11)['days']]==[26,27]
    snapshot={'range':"'日別実績'!A1:I2",'values':[list(HEADERS),['photo',2026,11,26,'おやつ','ソーメンラーメン','確認済',1]]}
    rec={'source':'photo','year':2026,'month':11,'day':26,'category':'おやつ','text':'ソーメンラーメン','status':'確認済','order':1}
    assert not plan(snapshot,{'records':[rec]})['append_rows']
    assert not plan(snapshot,{'records':[{**rec,'text':'別の料理'}]})['safe_to_append']
    assert plan(snapshot,{'records':[{**rec,'source':'newphoto'}]})['safe_to_append']
print('PASS: workbook faithful reading, approved exact-value patch, rerun, ledger duplicate and conflict')
