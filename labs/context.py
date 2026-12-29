"""第 7 章。固定文本，交换示例中的标签。对完整词表和候选分布分别计分。"""
import argparse
import json
from pathlib import Path
from real import load, rank

EXAMPLES = [('展览延期至下周', 0), ('展览取消', 1),
            ('报告会改在周五举行', 0), ('报告会不再举行', 1)]
QUERIES = [('研讨会推迟到下月', 0), ('研讨会取消', 1),
           ('比赛改在明年举办', 0), ('比赛不再举办', 1)]


def experiment(tok, model):
    result = []
    for order in ('AB', 'BA'):
        for perm in ('0123', '0213', '1032', '1302'):
            examples = [EXAMPLES[int(i)] for i in perm]
            demo = ''.join(s+' → '+order[y]+'\n' for s, y in examples)
            for s, y in QUERIES:
                # 空格和标签一起编码，并核对完整路径的边界。
                row = rank(tok, model, demo+s+' →', [' A', ' B'])
                for k, c in enumerate(row['choices']):
                    assert tok.encode(row['prefix']+c, add_special_tokens=False) == (
                        row['prefix_ids']+[row['ids'][k]])
                row.update(permutation=perm, order=order, query=s, expected=order[y],
                           chosen='AB'[int(row['restricted'][1] > .5)])
                result.append(row)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--local', type=Path)
    args = p.parse_args()
    print(json.dumps(experiment(*load(args.local)), ensure_ascii=False, indent=2))
