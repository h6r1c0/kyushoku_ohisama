from display_review import draft,approve
from copy import deepcopy
r=lambda c,t:dict(category=c,text=t,status='ユーザー確認済')
s=dict(year=2026,month=11,days=[dict(day=20,records=[r('咀嚼','昆布'),r('汁物',None),r('ご飯',None),r('果物',None),r('おやつ','焼き芋')]),dict(day=25,records=[r('咀嚼','梅ごぼう'),r('0歳児食','鯛'),r('おやつ','梅酢人参（0、2、3歳）'),r('0歳児おやつ','おむすび')])]); old=deepcopy(s); d=draft(s);assert s==old;assert d['days'][0]['meal']=='';assert len(d['issues'])==4;assert d['days'][1]['chew'].endswith('（0歳児：鯛）');assert 'みそ汁' in d['days'][1]['snack12'];assert not d['approved'];c=deepcopy(d);c['days'][0]['meal']='具だくさん味噌汁・おむすび・りんご';assert approve(d,c)['days'][0]['meal']==c['days'][0]['meal'];assert s==old;print('変換・補完分離・年齢別警告: 合格')
