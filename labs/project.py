"""第 20 章。查询归档日期或重放多种方法。程序仅处理规定的字段。"""
from pathlib import Path
from datetime import date
import argparse
import csv
import json
import re
from retrieval import ROOT, examples, corpus, retrieve, interval
from transfer import load_data
from tools_demo import execute
from sources import verify

ALLOWED_YEARS = range(2020, 2028)
TITLES = {'registration':'正式报名截止日期', 'pre':'预报名开始日期','exam':'初试首日'}
FORMATS = {
    '正式报名截止日期是哪天':'registration', '正式报名截止日期':'registration',
    '预报名从哪天开始':'pre', '预报名开始日期':'pre',
    '初试第一天是哪天':'exam','初试首日':'exam'
}


def query(text):
    """用完整匹配支持明示的两组问法。超出范围返回可操作的说明。"""
    t = text.strip().removesuffix('？').removesuffix('?')
    if len(re.findall(r'[0-9]{4}年',t))>1:
        return {'status':'clarify','reason':'问题包含多个年度，请指定要查询的一个招生年度。'}
    m = re.fullmatch(r'([0-9]{4})年(?:全国硕士研究生招生考试|研考)(.+)', t)
    if not m:
        return {'status':'clarify','reason':'请指明一个招生年度，如“2026年研考初试首日”。'}
    y, name = int(m[1]),m[2]
    if y not in ALLOWED_YEARS:
        return {'status':'missing','reason':'已收录的招生年度为 2020 至 2027。'}
    if any(k in name for k in ('特殊科目','画板','小时')):
        return {'status':'clarify','reason':'请补充科目和考试时长，并核对该年度的特殊科目限定句。'}
    if name not in FORMATS:
        return {'status':'clarify','reason':'可查正式报名截止日期、预报名开始日期或初试首日。'}
    try:
        docs = load_data()[0] if y < 2024 else corpus()
    except (KeyError, TypeError, ValueError, OSError):
        return {'status':'invalid','reason':'无法读取完整资料，请先核对数据文件与字段。'}
    key = FORMATS[name]
    payload = {'year':y,'field':key,'action':'end' if key=='registration' else 'start'}
    hits = [d for d in docs if d.get('year')==y and d.get('field')==key]
    if len(hits)==0:
        return {'status':'missing','reason':f'资料库缺少{y}年度{TITLES[key]}条款，请补充原文。'}
    if len(hits)>1:
        return {'status':'conflict','reason':'查到多条记录，请核对发布日期和适用版本。'}
    try:
        d=hits[0]
        if not verify(d):
            return {'status':'invalid','reason':'来源、条号或日期片段与已登记的版本不符，请复核原始规定。'}
        if not str(d['url']).startswith('https://yz.chsi.com.cn/kyzx/'):
            raise ValueError('来源不属于收录的研招网资料')
        if type(d['article']) is not int or d['article']<1:
            raise ValueError('条号缺失或无效')
        return execute(json.dumps(payload),allowed_year=y,docs=docs)
    except (ValueError,TypeError,KeyError,OSError) as err:
        return {'status':'invalid','reason':'请核对原始条款和日期格式。'+str(err)}


def row_source_valid(choice, selected, query, actual_prompt):
    # 迁移归档保留的是完整提示，必须和逐字重建的材料一致。
    from grounded import prompt
    return prompt(query,selected)==actual_prompt and actual_prompt in choice['prompt']


def passes(row, method):
    return row[method].strip()==row['gold'] and row[method+'_id']==row['expected']


def replay():
    """把两个实验分开读取，原始模型输出按原样保存，不需要下载模型。"""
    def read(name):
        return json.loads((ROOT/('results/'+name+'.json')).read_text(encoding='utf-8'))['rows']
    cases = []
    for archive in (True,False):
        if archive:
            docs, items = load_data()
            answers = read('transfer')
        else:
            docs, items = corpus(), examples()
            answers = read('grounded')
            for entry, choice in zip(answers,read('choose'),strict=True):
                assert choice['query']==entry['query']
                entry['choose']=choice
        for src, trial in zip(items, answers, strict=True):
            q=trial['query']
            assert q==src['query']
            ranked = retrieve(q, 'text', docs)
            selected = retrieve(q, 'year', docs)[0]
            choice=trial['choose']
            assert choice and choice['choices']==[d.isoformat() for d in interval(selected['text'])]
            assert choice['chosen']==choice['choices'][int(choice['scores'][1]>choice['scores'][0])]
            assert trial['text']['selected']==ranked[0]['id']
            assert trial['year']['selected']==selected['id']
            rule = query(q)
            assert rule['status']=='ok'
            expected=src['year']+'-'+src['field']
            assert expected in [d['id']for d in docs]
            if archive:
                assert row_source_valid(choice,selected,q,trial['year']['question'])
                candidate_id=selected['id']
            else:
                candidate_id=choice['selected']
            cases.append(dict(year=int(src['year']), field=src['field'], query=q,
                        gold=src['date'], expected=expected, free_id=trial['year']['selected'],
                        choice_id=candidate_id, rule_id=rule['id'],
                        source=selected['url'], article=selected['article'],
                        excerpt=selected['text'], first=ranked[0]['text'],
                        first_year=ranked[0]['year'], first_field=ranked[0]['field'],
                        closed=trial['none']['answer'], plain=trial['text']['answer'],
                        free=trial['year']['answer'], options=choice['choices'],
                        scores=choice['scores'], choice=choice['chosen'], rule=rule['value']))
    return cases


def table():
    data = replay()
    print('招生年度组   正文首位  年度首位  筛选后生成  模型二选一  程序取值')
    for group in [data[:12],data[12:]]:
        n=sum(r['first_year']==r['year'] and r['first_field']==r['field'] for r in group)
        h=sum(r['free_id']==r['expected'] for r in group)
        acc=[sum(passes(r,k) for r in group) for k in ('free','choice','rule')]
        print(f"{group[0]['year']}–{group[-1]['year']}     {n}/12     {h}/12        {acc[0]}/12         {acc[1]}/12      {acc[2]}/12")


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('question',nargs='?')
    args=p.parse_args()
    if args.question:
        print(json.dumps(query(args.question),ensure_ascii=False,indent=2))
    else:
        table()
