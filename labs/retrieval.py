"""第 13、20 章。中文检索、年份约束、证据片段与来源。只用 Python 标准库。"""
from collections import Counter
from datetime import date
from pathlib import Path
import re
import json
import csv
import math
from statistics import mean

ROOT = Path(__file__).resolve().parent
NOTICES = json.loads((ROOT/'notices.json').read_text(encoding='utf-8'))
FIELDS = ('registration', 'pre', 'exam')


def corpus():
    docs = []
    for d in NOTICES:
        if not isinstance(d,dict) or type(d.get('year')) is not int:
            continue
        for key in FIELDS:
            if d.get(key) is None:
                continue
            docs.append(dict(year=d['year'], field=key, text=d[key], url=d.get('url'),
                             article=d.get('exam_article' if key == 'exam' else 'enroll_article'),
                             id=str(d['year'])+'-'+key))
    return docs


def examples():
    with (ROOT/'questions.tsv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    return rows


def terms(text):
    """将连续汉字分成相邻字对，连续数字整体保留。"""
    for s in re.findall('[0-9]+|[一-鿿]+', text):
        if s.isdigit() or len(s) == 1:
            yield s
        else:
            for i in range(len(s)-1):
                yield s[i:i+2]


def rank(question, docs=None, year=None, k1=1.2, b=.75):
    """BM25。文档频率和平均长度按整个库计算，相同分数按初始次序。"""
    if docs is None:
        docs = corpus()
    if not docs:
        return []
    bags = [Counter(terms(d['text'])) for d in docs]
    df = Counter(t for bag in bags for t in bag)
    avg = mean(sum(bag.values()) for bag in bags)
    rows = []
    for doc, bag in zip(docs, bags):
        if year is not None and doc['year'] != year:
            continue
        value = 0.
        for t in sorted(set(terms(question))):
            if t not in bag:
                continue
            weight = math.log(1+(len(docs)-df[t]+.5)/(df[t]+.5))
            scale = k1*(1-b+b*sum(bag.values())/avg)
            value += weight*(k1+1)*bag[t]/(bag[t]+scale)
        rows.append(dict(**doc, score=value))
    return sorted(rows, key=lambda r: -r['score'])


def year_of(question):
    ys = re.findall(r'(?<!\d)([0-9]{4})年', question)
    return int(ys[0]) if len(ys) == 1 else None


def field_of(question):
    hits = [k for k, v in [('pre', '预报名'), ('exam', '初试'), ('registration', '正式报名')]
            if v in question]
    return hits[0] if len(hits) == 1 else None


def interval(text):
    """本书 12 个来源片段均在同一个自然年内。未匹配时抛错。"""
    match = re.fullmatch(r'[^0-9]*时间为(\d+)年(\d+)月(\d+)日至(?:(\d+)月)?(\d+)日', text)
    if not match:
        raise ValueError('不符合单年起止日期格式')
    year, month, day, other, last = match.groups()
    left = date(int(year), int(month), int(day))
    right = date(int(year), int(other or month), int(last))
    if left > right:
        raise ValueError('起止日期颠倒')
    return left, right


def retrieve(question, mode='text', docs=None):
    if mode not in ('text', 'year', 'structured'):
        raise ValueError('不支持的检索方法')
    year = None if mode == 'text' else year_of(question)
    if mode != 'text' and year is None:
        return []
    found = rank(question, docs=docs, year=year)
    if mode == 'structured':
        found = [r for r in found if r['field'] == field_of(question)]
    return found


def evaluate():
    report = []
    for trial in examples():
        expected = trial['year']+'-'+trial['field']
        row = dict(query=trial['query'], expected=expected)
        for mode in ['text', 'year', 'structured']:
            docs = retrieve(trial['query'], mode)
            row[mode] = dict(first=docs[0]['id'] if docs else None,
                             ranking=[(x['id'], x['score']) for x in docs],
                             rank=next((i for i,d in enumerate(docs, 1)
                                        if d['id'] == expected), None))
        report.append(row)
    return report


if __name__ == '__main__':
    print(json.dumps(evaluate(), indent=2, ensure_ascii=False))
