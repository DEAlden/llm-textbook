"""第 20 章。先确定流程，再给定其他四份原文的节选与独立日期标签。"""
from pathlib import Path
import argparse
import json
import math
import csv
from retrieval import ROOT, retrieve, interval, FIELDS, field_of, year_of
from sources import verify
from grounded import prompt, SYSTEM, valid_day


def load_data():
    docs = []
    for d in json.loads((ROOT/'archive.json').read_text(encoding='utf-8')):
        if not isinstance(d,dict) or type(d.get('year')) is not int:
            continue
        for k in FIELDS:
            if d.get(k) is None:
                continue
            docs.append(dict(year=d['year'],field=k,text=d[k],url=d.get('url'),
                             article=d.get('exam_article' if k=='exam' else 'enroll_article'),
                             id=str(d['year'])+'-'+k))
    with (ROOT/'archive.tsv').open(encoding='utf-8') as f:
        labels=list(csv.DictReader(f, delimiter='\t'))
    return docs, labels



def check_fragment(doc, docs):
    """检查实际取回的记录。保留原来的名次，不将下一条补上来。"""
    if not isinstance(doc,dict):
        return '找不到可读取的材料'
    year,key=doc.get('year'),doc.get('field')
    if type(year) is not int or key not in FIELDS or doc.get('id')!=f'{year}-{key}':
        return '片段编号、年度或类别无效'
    count=sum(isinstance(r,dict) and r.get('year')==year and r.get('field')==key
              for r in docs)
    if count!=1:
        return '同一年度和类别的条款重复或冲突' if count else '缺少对应年度和类别的条款'
    try:
        interval(doc['text'])
    except (TypeError, ValueError, KeyError):
        return '片段中的日期无效或格式不符合约定'
    if not verify(doc):
        return '片段与来源登记不符或清单不可用'
    return None


def material_error(question,docs):
    # 按问题中的年度和字段检验题目的资料条件，未使用参考日期或正确排名。
    key, year = field_of(question), year_of(question)
    if not key or not year:
        return '无法从问题唯一确定年度和材料类别'
    hits = [d for d in docs if isinstance(d,dict)
            and d.get('year')==year and d.get('field')==key]
    return check_fragment(hits[0],docs) if hits else '缺少对应年度和类别的条款'


def selected(question,mode,docs):
    if mode=='none':
        return None,None
    try:
        ranked=retrieve(question,mode,docs)
    except (TypeError,KeyError,ValueError,AttributeError,ZeroDivisionError):
        return None,'资料库格式异常，无法生成可信排名'
    doc=ranked[0] if ranked else None
    return doc,check_fragment(doc,docs)


def source_id(doc):
    return doc.get('id') if isinstance(doc,dict) else None


def generate(local):
    from real import load, answer, MODEL, REVISION
    from choose import choose
    docs, questions=load_data()
    tok, model=None,None
    rows=[]
    for e in questions:
        question=e['query']
        row={'query':question}
        reason=material_error(question,docs)
        if reason:
            rows.append(dict(query=question,material_error=reason,choose_error=reason,choose=None))
            continue
        if model is None:
            tok, model=load(local)
        for method in ('none','text','year'):
            doc,failure=selected(question,method,docs)
            if failure:
                row[method]={'selected':source_id(doc),'error':failure,'answer':None}
                continue
            rec=answer(tok,model,prompt(question,doc),system=SYSTEM,limit=24)
            rec['selected']=source_id(doc)
            row[method]=rec
        # 此处 doc 只能来自最后一次年度筛选，先拒绝材料错误，再构造日期。
        if failure:
            row['material_error_selected']=failure
            row['choose_error']=failure
            row['choose']=None
        else:
            try:
                opts=[d.isoformat() for d in interval(doc['text'])]
                messages=[{'role':'system','content':SYSTEM},
                          {'role':'user','content':prompt(question,doc)}]
                row['choose']=choose(tok,model,messages,opts)
            except (ValueError,AssertionError) as err:
                row['choose_error']=str(err) or '候选切分或长度检查失败'
                row['choose']=None
        rows.append(row)
    return dict(model=MODEL,revision=REVISION,rows=rows)


def score_date(row, method, question, doc):
    """复核原始记录与当前实际证据的绑定，不能用另一版本的资料计算原始成绩。"""
    if method=='rule':
        return interval(doc['text'])[int('截止' in question)].isoformat()
    record=row.get(method)
    if not isinstance(record,dict) or record.get('error'):
        raise ValueError(row.get('choose_error') if method=='choose' and row.get('choose_error')
                         else '缺少可验证的输出记录')
    raw=prompt(question,doc)
    if method=='choose':
        options=[x.isoformat()for x in interval(doc['text'])]
        if (record.get('choices')!=options or raw not in record.get('prompt','')
                or row['year'].get('selected')!=source_id(doc)):
            raise ValueError('候选计分与当前材料不匹配')
        scores=record['scores']
        if len(scores)!=2 or any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in scores):
            raise ValueError('候选分数无效')
        if record['chosen']!=options[int(scores[1]>scores[0])]:
            raise ValueError('选出的日期与分数不匹配')
        return valid_day(record['chosen'])
    if record.get('question')!=raw or record.get('selected')!=source_id(doc):
        raise ValueError('归档与当前检索结果不一致')
    return valid_day(record['answer'])


def evaluate(data,questions,docs):
    stats={k:[0,0,0,0]for k in ('none','text','year','choose','rule')}
    errors=[]
    for row,query in zip(data['rows'],questions,strict=True):
        q=query['query']
        reason=material_error(q,docs) or row.get('material_error')
        if row.get('query')!=q:
            reason='归档问题与试题不一致'
        if reason:
            errors.append({'query':q,'reason':reason})
            continue
        expected=query['year']+'-'+query['field']
        for key in stats:
            mode='year' if key in ('rule','choose') else key
            doc,reason=selected(q,mode,docs)
            if reason:
                errors.append(dict(query=q,method=key,selected=source_id(doc),reason=reason))
                continue
            try:
                day=score_date(row,key,q,doc)
            except (KeyError,ValueError,TypeError,IndexError,AttributeError) as err:
                errors.append(dict(query=q,method=key,reason=str(err) or '归档字段异常'))
                continue
            supported=bool(doc) and source_id(doc)==expected
            good=day==query['date']
            for i,b in enumerate((supported,day is not None,good,good and supported)):
                stats[key][i]+=int(b)
    if errors:
        stats['total_questions']=len(questions)
        stats['errors']=errors
    return stats


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--local',type=Path)
    cli.add_argument('--generate',action='store_true')
    args=cli.parse_args()
    if args.generate:
        print(json.dumps(generate(args.local),ensure_ascii=False,indent=2))
    else:
        docs,labels=load_data()
        result=json.loads((ROOT/'results/transfer.json').read_text(encoding='utf-8'))
        print('正确片段数、有效日期数、日期正确数、日期与材料均对数')
        print(evaluate(result,labels,docs))
