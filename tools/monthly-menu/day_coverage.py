"""Compare actual ledger dates with an explicitly sourced service calendar.

No weekday or holiday rule is assumed. The caller records the verified recurring
rule, the month-specific closures, and the source of each in a private JSON file.
"""
import calendar
import datetime
import json


def reconcile(year, month, observed, schedule):
    if (schedule.get('year'), schedule.get('month')) != (year, month):
        raise ValueError('給食実施日の対象月が異なる')
    weekdays = schedule.get('weekdays')
    if (not isinstance(weekdays, list) or not weekdays or
            any(type(x) is not int or x not in range(7) for x in weekdays) or
            len(set(weekdays)) != len(weekdays)):
        raise ValueError('確認済みの共通曜日ルールが必要')
    if not all(schedule.get(k) for k in ('rule_basis', 'holidays_basis', 'closures_basis')):
        raise ValueError('曜日・祝日・月固有の休みの根拠が必要')
    last = calendar.monthrange(year, month)[1]

    def dates(key):
        values = schedule.get(key)
        if not isinstance(values, list) or any(type(x) is not int or x < 1 or x > last for x in values):
            raise ValueError(f'{key}は対象月の日付リストが必要')
        if len(values) != len(set(values)):
            raise ValueError(f'{key}の日付が重複')
        return set(values)

    holidays, closures, extra = dates('holidays'), dates('closures'), dates('extra_service_days')
    if extra & (holidays | closures):
        raise ValueError('給食実施日と休みが重複')
    if not isinstance(observed, list) or len(observed) != len(set(observed)):
        raise ValueError('実績日付の重複')
    if any(type(d) is not int or d < 1 or d > last for d in observed):
        raise ValueError('実績日付が対象月外')
    expected = {d for d in range(1, last + 1) if datetime.date(year, month, d).weekday() in weekdays}
    expected = (expected - holidays - closures) | extra
    actual = set(observed)
    return {'expected': sorted(expected), 'recorded': sorted(actual),
            'missing': sorted(expected - actual), 'unexpected': sorted(actual - expected),
            'over_capacity': len(expected) > 22, 'complete': actual == expected and len(expected) <= 22}


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('calendar_json'); p.add_argument('observed_json'); a = p.parse_args()
    schedule = json.load(open(a.calendar_json, encoding='utf-8'))
    observed = json.load(open(a.observed_json, encoding='utf-8'))
    print(json.dumps(reconcile(schedule['year'], schedule['month'], observed, schedule), ensure_ascii=False, indent=2))
