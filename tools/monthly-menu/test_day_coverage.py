import datetime
import tempfile
import pathlib
import json
from day_coverage import reconcile
from assemble_month import assemble

schedule = {'year': 2026, 'month': 12, 'weekdays': [0, 1, 2, 3, 4],
            'rule_basis': '合成試験の共通規則', 'holidays': [7],
            'holidays_basis': '合成試験の祝日', 'closures': list(range(26, 32)),
            'closures_basis': '合成試験の冬休み', 'extra_service_days': []}
expected = [d for d in range(1, 26)
            if datetime.date(2026, 12, d).weekday() < 5 and d != 7]
assert reconcile(2026, 12, expected, schedule)['complete']
result = reconcile(2026, 12, [d for d in expected if d != 15] + [26], schedule)
assert result['missing'] == [15] and result['unexpected'] == [26] and not result['complete']
try:
    reconcile(2026, 12, expected, {**schedule, 'holidays_basis': ''})
except ValueError: pass
else: raise AssertionError('根拠なしの祝日リストを許可')
try:
    reconcile(2026, 12, expected, {**schedule, 'closures': [26], 'extra_service_days': [26]})
except ValueError: pass
else: raise AssertionError('休みと給食日の重複を許可')
try:
    reconcile(2026, 12, expected, {**schedule, 'weekdays': list(range(7)), 'holidays': [], 'closures': []})
except ValueError: pass
else:
    assert reconcile(2026, 12, expected, {**schedule, 'weekdays': list(range(7)), 'holidays': [], 'closures': []})['over_capacity']

# Fail before any workbook/PDF is written when one expected day is absent.
with tempfile.TemporaryDirectory() as temp:
    root = pathlib.Path(temp)
    ledger = root/'ledger.json'; calendar = root/'calendar.json'; approval = root/'approval.json'
    ledger.write_text(json.dumps({'range': "'日別実績'!A1:I2", 'values': [
        ['出典画像','年度','月','日','区分','原本の料理名・記載','確認状態','記載順（原本内）','備考'],
        ['写真',2026,12,1,'おやつ','焼き芋','確認済',1,'']]}), encoding='utf-8')
    calendar.write_text(json.dumps(schedule), encoding='utf-8')
    approval.write_text(json.dumps({'approval_basis':'合成試験'}), encoding='utf-8')
    out = root/'output'; out.mkdir()
    try: assemble(ledger,root/'does-not-exist.xlsx',root/'does-not-exist.pdf',approval,2026,12,out,calendar)
    except ValueError as error: assert '給食実施日と実績が不一致' in str(error)
    else: raise AssertionError('欠落を通過')
    assert not list(out.iterdir())
print('PASS: explicit schedule, holidays, closure, missing/extra dates, fail before write')
