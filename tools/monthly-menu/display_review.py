"""Lossless draft conversion. Exceptions require explicit display approval, never ledger edits."""
import json,argparse
FIELDS=('chew','meal','snack12','snack345')
MEAL=('サラダ','煮物','メイン','汁物','ご飯','果物')
def draft(data):
    days=[]; issues=list(data.get('issues',[]))
    for day in data['days']:
        groups={}
        for r in day['records']:
            cat=r['category']; v=r['text']; groups.setdefault(cat,[])
            if not any(token in str(r.get('status','')) for token in ('確認済','原本照合済')) or '要確認' in str(r.get('status','')):
                issues.append({'day':day['day'],'row':r.get('row'),'reason':'実績の確認状態を確認'})
            if not v: issues.append({'day':day['day'],'reason':'実績不明','category':cat});continue
            groups[cat].append(v)
            if cat not in (*MEAL,'咀嚼','0歳児食','0歳児おやつ','おやつ') or any(x in v for x in ('学童','歳','才','／')):issues.append({'day':day['day'],'reason':'区分・年齢別表記の確認','category':cat})
        def join(cat):return '・'.join(groups.get(cat,[]))
        chew=join('咀嚼'); snack=join('おやつ'); low=snack
        if low and not any(x in low for x in ('みそ汁','味噌汁','スープ')):low+='\nみそ汁'
        if join('0歳児食') or join('離乳食'):chew+='\n（0歳児：'+ '・'.join(v for v in (join('0歳児食'),join('離乳食')) if v)+'）'
        if join('0歳児おやつ'):low+='\n（0歳児：'+join('0歳児おやつ')+'）'
        days.append(dict(day=day['day'],chew=chew,meal='\n'.join(v for c in MEAL for v in groups.get(c,[])),snack12=low,snack345=snack))
    return dict(year=data['year'],month=data['month'],days=days,issues=issues,approved=False)
def approve(review,confirmed):
    if (review['year'],review['month'])!=(confirmed['year'],confirmed['month']):raise ValueError('対象月不一致')
    if [d['day'] for d in review['days']]!=[d['day'] for d in confirmed['days']]:raise ValueError('日付不一致')
    if any(set(d)!=set(('day',*FIELDS)) or any(not isinstance(d[k],str) for k in FIELDS) for d in confirmed['days']):raise ValueError('表示データ不正')
    return dict(year=confirmed['year'],month=confirmed['month'],days=confirmed['days'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');a=p.parse_args()
    with open(a.output,'x') as f:json.dump(draft(json.load(open(a.source))),f,ensure_ascii=False,indent=2)
