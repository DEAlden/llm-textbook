"""第 14 章。把工具请求当成数据，校验后只访问随书材料。"""
from dataclasses import dataclass
from datetime import date
import json
from retrieval import corpus, interval, FIELDS


@dataclass(frozen=True)
class Request:
    year: int
    field: str
    action: str


def parse(payload):
    def reject_duplicate(items):
        obj = {}
        for k, v in items:
            if k in obj:
                raise ValueError('字段重复')
            obj[k] = v
        return obj
    data = json.loads(payload, object_pairs_hook=reject_duplicate)
    if type(data) is not dict or set(data) != {'year','field','action'}:
        raise ValueError('字段不符合工具定义')
    if type(data['year']) is not int:
        raise ValueError('招生年度须为整数')
    if data['field'] not in FIELDS or data['action'] not in ('start','end','days'):
        raise ValueError('工具只支持三类材料和三种操作')
    if data['field']=='exam' and data['action']!='start':
        raise ValueError('初试资料仅支持查询首日，其他问题需要核对特殊科目')
    return Request(**data)


def execute(payload, *, allowed_year, docs=None):
    # allowed_year 由应用从可信的选择控件中取得，独立于模型提出的年份。
    request = parse(payload)
    if request.year != allowed_year:
        raise ValueError('请求与选定招生年度不一致')
    pool = corpus() if docs is None else docs
    hits = [d for d in pool if d['year']==request.year and d['field']==request.field]
    if len(hits)!=1:
        raise ValueError('没有唯一的适用条款，需要复核')
    doc = hits[0]
    if doc['id'] != f'{request.year}-{request.field}':
        raise ValueError('片段编号与记录不一致')
    left, right = interval(doc['text'])
    day_count = (right-left).days+1
    value = {'start':left.isoformat(), 'end':right.isoformat(), 'days':day_count}[request.action]
    return dict(status='ok', value=value, id=doc['id'], source=doc['url'],
                article=doc['article'], text=doc['text'])


def run():
    r = execute('{"year":2027,"field":"registration","action":"days"}',allowed_year=2027)
    assert r['value']==10
    print('含起止日期的日历天数', r)
    e = execute('{"year":2027,"field":"registration","action":"end"}',allowed_year=2027)
    f = execute('{"year":2027,"field":"exam","action":"start"}',allowed_year=2027)
    gap = (date.fromisoformat(f['value']) - date.fromisoformat(e['value'])).days
    assert gap==56
    print('两日期相差',gap,'天')
    sample = '{"year":2027,"field":"exam","action":"start"}'
    invalid = [sample.replace('2027','2026'), sample.replace('2027','true'),
               sample.replace('start','end'), sample.replace('start','send'),
               sample.replace('2027','2027,"year":2026'),
               sample.replace('2027','2027,"extra":"abc"')]
    for item in invalid:
        try:
            execute(item, allowed_year=2027)
        except ValueError as err:
            print('未执行',err)
        else:
            raise AssertionError('输入校验失败')
    return r, gap


if __name__=='__main__':
    run()
