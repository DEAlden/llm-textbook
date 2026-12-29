"""第 1 章。核算前文、后继字符与候选集合。默认只读本地数据。"""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import argparse
import csv
import re
from urllib.request import urlopen

SOURCE = 'https://www.gov.cn/guoqing/2018-03/22/content_5276318.htm'
DATA = Path(__file__).with_name('contexts.tsv')


class Paragraphs(HTMLParser):
    """保留段落边界，将同一段中的多种排版标签合并。"""
    def __init__(self):
        super().__init__()
        self.parts = []
        self.buffer = None

    def handle_starttag(self, tag, attrs):
        if tag == 'p':
            self.buffer = []

    def handle_data(self, text):
        if self.buffer is not None:
            self.buffer.append(text)

    def handle_endtag(self, tag):
        if tag == 'p' and self.buffer is not None:
            self.parts.append(''.join(self.buffer))
            self.buffer = None


def articles(text):
    parser = Paragraphs()
    parser.feed(text)
    number = r'[一二三四五六七八九十百零]+'
    rows = []
    for p in parser.parts:
        t = re.sub(r'\s+', '', p)
        if not t:
            continue
        match = re.match('^第(' + number + ')条', t)
        if match:
            rows.append(t[match.end():])
        elif rows and not re.match('^第' + number + '[章节]', t):
            rows[-1] += t
        if t.endswith('中华人民共和国首都是北京。'):
            break
    if len(rows) != 143 or not all(rows):
        raise ValueError(f'找到 {len(rows)} 条，请检查来源网页的段落和条号。')
    return rows


def extract(rows):
    data = []
    for article, text in enumerate(rows, 1):
        for j, char in enumerate(text[:-1]):
            if char == '权':
                data.append((article, j + 1, text[max(0, j - 7):j + 1], text[j + 1]))
    return data


def load(path=DATA):
    with open(path, encoding='utf-8', newline='') as f:
        reader = csv.reader(f, delimiter='\t')
        next(reader)
        return [(int(a), int(p), h, y) for a, p, h, y in reader]


def count(data, suffix='权', choices=None):
    return Counter(y for _, _, h, y in data
                   if h.endswith(suffix) and (choices is None or y in choices))


def demo():
    data = load()
    for suffix in ('权', '的权', '家权', '国家权', '有权'):
        a = count(data, suffix)
        b = count(data, suffix, {'利', '力'})
        print(f'{suffix}   全部 {sum(a.values())}   两个候选合计 {sum(b.values())}'
              f'   利 {b["利"]}   力 {b["力"]}')
    print('全部后继', count(data).most_common())
    assert len(data) == 96
    assert count(data, '的权') == {'利': 20, '限': 6}
    assert count(data, '家权') == {'力': 10}
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify-source', action='store_true', help='联网比对来源')
    args = parser.parse_args()
    saved = demo()
    if args.verify_source:
        with urlopen(SOURCE, timeout=40) as r:
            text = r.read().decode('utf-8-sig')
        actual = extract(articles(text))
        if actual != saved:
            raise SystemExit('在线正文与随书记录存在差异，请按日期和条号核对。')
        print('网页提取记录与随书记录逐项相同。')
