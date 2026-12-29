"""核对随书已摘录条款的版本、条号和内容。--online 可重新读取研招网原文。"""
from pathlib import Path
from html.parser import HTMLParser
from hashlib import sha256
import json
import re
import argparse
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parent
INDEX=ROOT/'source_index.json'


def digest(text):
    return sha256(text.encode('utf-8')).hexdigest()


def verify(doc):
    """来源清单固定于本书版本。若材料改版，需先核对原文并建立新清单。"""
    if not isinstance(doc,dict):
        return False
    try:
        table=json.loads(INDEX.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    if not isinstance(table,dict) or not isinstance(doc.get('id'),str):
        return False
    baseline=table.get(doc['id'])
    if not isinstance(baseline,dict) or not isinstance(doc.get('text'),str):
        return False
    for key in ('year','field','url','article'):
        if key not in baseline or doc.get(key)!=baseline[key]:
            return False
    return digest(doc['text']) == baseline.get('sha256')


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[]
        self.current=None

    def handle_starttag(self,tag,attrs):
        if tag=='p':
            self.current=[]

    def handle_data(self,data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self,tag):
        if tag=='p' and self.current is not None:
            self.rows.append(''.join(self.current).strip())
            self.current=None


def read_portions(text):
    html=Paragraphs()
    html.feed(text)
    keys={'十九':19,'二十二':22,'三十一':31,'三十三':33,'三十六':36}
    article=None
    data={}
    for line in html.rows:
        match=re.match(r'^第([一二三四五六七八九十百零]+)条',line)
        if match:
            article=keys.get(match[1])
        if article is None:
            continue
        for field,pat in [('pre',r'(?:网上)?预报名'),('registration',r'(?<!预)(?:网上)?报名'),
                          ('exam',r'初试')]:
            found=re.search(pat+r'时间为[0-9]+年[0-9]+月[0-9]+日至(?:[0-9]+月)?[0-9]+日',line)
            if found:
                if field in data:
                    raise ValueError('同一份规定存在多段匹配，需要人工确认字段范围')
                data[field]=(article,found[0])
    if set(data)!={'registration','pre','exam'}:
        raise ValueError('网页格式或条文已改变，请复查来源')
    return data


def check(documents, online=False):
    cache={}
    for doc in documents:
        assert verify(doc),doc.get('id')
        if online:
            url=doc['url']
            if not url.startswith('https://yz.chsi.com.cn/kyzx/'):
                raise ValueError('未登记的来源')
            if url not in cache:
                with urlopen(url,timeout=30) as r:
                    cache[url]=read_portions(r.read().decode('utf-8-sig'))
            assert cache[url][doc['field']]==(doc['article'],doc['text']),doc['id']
    assert len(documents)==len({r['id']for r in documents})==24
    print('已核对的片段数',len(documents),'本次联网核对的文件数',len(cache))


if __name__=='__main__':
    from retrieval import corpus
    from transfer import load_data
    p=argparse.ArgumentParser()
    p.add_argument('--online',action='store_true')
    check(corpus()+load_data()[0],p.parse_args().online)
