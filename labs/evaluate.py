"""第 16 章。只用 Python 标准库复算逐题与按年度分组的配对统计量。"""
import math
import json
from pathlib import Path
from itertools import product
from collections import Counter
from retrieval import evaluate, ROOT


def exact_mcnemar(gains, losses):
    n = gains+losses
    if not n:
        return 1.
    k = min(gains, losses)
    return min(1., 2*sum(math.comb(n,i) for i in range(k+1))/2**n)


def sign_test_groups(changes):
    """枚举每一组交换方法标签的可能性，用总净增量的绝对值作统计量。"""
    obs = abs(sum(changes))
    if len(changes) > 20:
        raise ValueError('教学程序只对 20 组以内的数据作穷举')
    count = 0
    for signs in product((-1,1), repeat=len(changes)):
        count += abs(sum(s*v for s,v in zip(signs,changes))) >= obs
    return count/2**len(changes)


def no_failure_limit(n, alpha=.05):
    if n<=0 or not 0 < alpha < 1:
        raise ValueError('样本数需为正，尾概率须在 0 与 1 之间')
    return 1-alpha**(1/n)


def compare():
    examples = evaluate()
    changes = []
    by_year = Counter()
    by_field = Counter()
    for row in examples:
        gold = row['expected']
        year, field = gold.split('-')
        diff = int(row['year']['first']==gold)-int(row['text']['first']==gold)
        changes.append(diff)
        by_year[year] += diff
        by_field[field] += diff
    pos, neg = changes.count(1), changes.count(-1)
    return dict(gains=pos, losses=neg, tied=changes.count(0),
                by_year=dict(by_year), by_field=dict(by_field),
                question_p=exact_mcnemar(pos,neg),
                year_p=sign_test_groups(list(by_year.values())),
                field_p=sign_test_groups(list(by_field.values())))


if __name__ == '__main__':
    print(json.dumps(compare(), ensure_ascii=False, indent=2))
    print('零错误的单侧 95% 上限', [(n, no_failure_limit(n)) for n in (12,100,1000)])
