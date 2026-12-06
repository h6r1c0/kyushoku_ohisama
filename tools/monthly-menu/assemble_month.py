"""Assemble a reviewed month without writing to Google Drive or its ledger.

The AI prepares approval JSON from the photographed records and recorded display-only
exceptions. This script checks month coverage, patches an Excel copy, renders a PDF,
and emits a review manifest. It cannot itself certify the semantic transcription.
"""
import argparse,hashlib,json,pathlib,tempfile,shutil
from openpyxl import load_workbook
from ledger_input import extract
from display_review import draft,approve
from workbook_input import read_month
from workbook_write import write_month
from patch_month import patch
from run_month import run
from day_coverage import reconcile

def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()

def assemble(ledger,source,template,approval,year,month,outdir,calendar_file=None):
    ledger,source,template,approval,outdir=map(pathlib.Path,(ledger,source,template,approval,outdir))
    if not outdir.is_dir() or any(outdir.iterdir()):raise ValueError('出力先には空の既存ディレクトリが必要')
    review=draft(extract(ledger,year,month)); confirmed=json.loads(approval.read_text(encoding='utf-8'))
    coverage=None
    if calendar_file is not None:
        schedule=json.loads(pathlib.Path(calendar_file).read_text(encoding='utf-8'))
        coverage=reconcile(year,month,[d['day'] for d in review['days']],schedule)
        if not coverage['complete']:
            raise ValueError('給食実施日と実績が不一致: '+str(coverage))
    if not confirmed.get('approval_basis'):raise ValueError('提出用表示の承認根拠が必要')
    display=approve(review,confirmed)
    book=load_workbook(source,read_only=True)
    exists=f'{year}年{month}月' in book.sheetnames
    book.close()
    with tempfile.TemporaryDirectory(dir=outdir) as tmp:
        tmp=pathlib.Path(tmp); workbook=tmp/'month.xlsx';pdf=tmp/'month.pdf'
        if exists:
            previous={d['day']:d for d in read_month(source,year,month)['days']}
            edits=[]
            for day in display['days']:
                older=previous.get(day['day'],{})
                changed={k:day[k] for k in ('chew','meal','snack12','snack345') if older.get(k,'')!=day[k]}
                if changed:edits.append({'day':day['day'],'expected':{k:older[k] for k in changed if older.get(k)},**changed})
            patch(source,workbook,{'year':year,'month':month,'days':edits})
        else:write_month(source,workbook,display)
        assert read_month(workbook,year,month)==display
        count=run(workbook,template,year,month,pdf)
        manifest={'month':f'{year:04d}-{month:02d}','days':count,'ledger_range':json.loads(ledger.read_text()).get('range') if ledger.suffix=='.json' else 'Excel export',
                  'ledger_sha256':sha(ledger),'source_sha256':sha(source),'approval_sha256':sha(approval),
                  'calendar_sha256':sha(calendar_file) if calendar_file else None,'coverage':coverage,
                  'review_issues':review['issues'],'changed_days':[d['day'] for d in edits] if exists else [d['day'] for d in display['days']],
                  'workbook_sha256':sha(workbook),'pdf_sha256':sha(pdf),
                  'status':'候補。PDF画像・実物内容・正本の更新前確認が必要'+('（給食実施日未照合）' if coverage is None else '')}
        (tmp/'review.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
        for name in ('month.xlsx','month.pdf','review.json'):
            shutil.copy2(tmp/name,outdir/name)
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('ledger');p.add_argument('workbook');p.add_argument('template');p.add_argument('approval');p.add_argument('year',type=int);p.add_argument('month',type=int);p.add_argument('output_dir');p.add_argument('--calendar');a=p.parse_args()
    x=assemble(a.ledger,a.workbook,a.template,a.approval,a.year,a.month,a.output_dir,a.calendar)
    print(x['status'],x['days'],'days,',len(x['review_issues']),'source review issues')
