"""Plan an append without touching the live ledger. Re-read it before applying the plan.

Input JSON has `records`, each with source, year, month, day, category,
text, status, order. Each record must cite a photo or an explicit user correction.
"""
import argparse, datetime, hashlib, json, pathlib

HEADERS = ('出典画像','年度','月','日','区分','原本の料理名・記載','確認状態','記載順（原本内）')

def key(r):
    return tuple(str(x or '') for x in (r[0], r[1], r[2], r[3], r[4], r[7]))

def plan(snapshot, incoming):
    rows=snapshot['values']; a1=snapshot['range']
    if not a1.startswith("'日別実績'!A1:I") or tuple(rows[0][:8])!=HEADERS:
        raise ValueError('台帳の全行スナップショットと見出しが必要')
    seen={}; conflicts=[]
    for index,row in enumerate(rows[1:],2):
        if not row or all(v in ('',None) for v in row):continue
        if len(row)<8:continue  # Historical rows may lack a sequence; never rewrite them.
        k=key(row)
        seen.setdefault(k,[]).append((index,row))
    appends=[]; incoming_seen=set()
    for record in incoming['records']:
        row=[record.get(k) for k in ('source','year','month','day','category','text','status','order')]
        if any(v in (None,'') for v in row) or not isinstance(row[5],str):
            conflicts.append({'record':record,'reason':'出典・確認状態・本文等が不完全'});continue
        try:datetime.date(int(row[1]),int(row[2]),int(row[3]))
        except (TypeError,ValueError):conflicts.append({'record':record,'reason':'日付が不正'});continue
        k=key(row)
        if k in incoming_seen:conflicts.append({'record':record,'reason':'今回の入力内で重複'});continue
        incoming_seen.add(k)
        if k in seen:
            existing=seen[k]
            if len(existing)!=1 or [str(v or '') for v in existing[0][1][:8]] != [str(v or '') for v in row]:
                conflicts.append({'rows':[n for n,_ in existing],'record':record,'reason':'既存値との差異または重複。自動上書き禁止'})
        else:appends.append(row)
    return {'source_range':a1,'source_sha256':hashlib.sha256(json.dumps(rows,ensure_ascii=False).encode()).hexdigest(),
            'existing_rows':len(rows)-1,'append_rows':appends,'conflicts':conflicts,
            'safe_to_append':not conflicts}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('snapshot');p.add_argument('incoming');p.add_argument('output');args=p.parse_args()
    result=plan(json.loads(pathlib.Path(args.snapshot).read_text()),json.loads(pathlib.Path(args.incoming).read_text()))
    pathlib.Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    if not result['safe_to_append']:raise SystemExit('衝突あり。台帳を変更しない')
