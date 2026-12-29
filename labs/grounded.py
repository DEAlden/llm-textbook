"""第 13、20 章。来源相同、问题相同，仅改变交给模型的证据。"""
import json
from pathlib import Path
import argparse
from datetime import date
import re
from retrieval import examples, retrieve, interval, ROOT

SYSTEM = '请只输出所问日期，格式为YYYY-MM-DD。无法确定则输出未知。'


def material(d):
    return f"《{d['year']}年全国硕士研究生招生工作管理规定》第{d['article']}条节选：{d['text']}。"


def prompt(q, doc):
    return (('材料：'+material(doc)+'\n') if doc else '')+'问题：'+q


def valid_day(text):
    s = text.strip()
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', s):
        return None
    try:
        return date.fromisoformat(s).isoformat()
    except ValueError:
        return None


def run(local):
    from real import load, answer, MODEL, REVISION
    tok, model = load(local)
    results = []
    for example in examples():
        q = example['query']
        row = dict(query=q, date=example['date'], expected=example['year']+'-'+example['field'])
        for method in ('none', 'text', 'year'):
            doc = None if method=='none' else retrieve(q, method)[0]
            r = answer(tok, model, prompt(q, doc), system=SYSTEM, limit=24)
            r['selected'] = doc['id'] if doc else None
            row[method] = r
        results.append(row)
    return dict(model=MODEL, revision=REVISION, system=SYSTEM, rows=results)


def summarize(data):
    totals = {k:[0, 0, 0] for k in ('none','text','year','rule')}
    for sample,row in zip(examples(),data['rows'],strict=True):
        assert row['query']==sample['query'] and row['date']==sample['date']
        assert row['expected']==sample['year']+'-'+sample['field']
        for method in totals:
            doc = retrieve(row['query'], 'year' if method=='rule' else method)[0] if method!='none' else None
            if method == 'rule':
                day = interval(doc['text'])[int('截止' in row['query'])].isoformat()
            else:
                log = row[method]
                assert log['question'] == prompt(row['query'],doc)
                assert log['selected'] == (doc['id'] if doc else None)
                day = valid_day(log['answer'])
            hit = day == row['date']
            grounded = hit and doc is not None and doc['id']==row['expected']
            for j, v in enumerate([day is not None, hit, grounded]):
                totals[method][j] += int(v)
    return totals


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--generate', action='store_true')
    p.add_argument('--local', type=Path)
    a = p.parse_args()
    if a.generate:
        print(json.dumps(run(a.local), ensure_ascii=False, indent=2))
    else:
        data = json.loads((ROOT/'results/grounded.json').read_text(encoding='utf-8'))
        print('各列依次为合法日期数、日期正确数、日期与材料同时正确数。')
        print(summarize(data))
