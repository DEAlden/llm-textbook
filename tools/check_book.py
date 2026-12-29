"""Reader regression tests. No external services or model downloads."""
from pathlib import Path
from xml.etree import ElementTree
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import json
import os
import pymupdf
import re

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs'
sources=list(sorted((ROOT/'book').glob('[0-9][0-9].md')))


def manuscript():
    assert len(sources)==20
    quiz=json.loads((ROOT/'book/quiz.json').read_text(encoding='utf-8'))
    assert len(quiz)==20
    a=[q[3]for q in quiz]
    assert all(a!=[a[k%p] for k in range(20)] for p in range(1,8))
    assert all(not q[5][q[3]] and sum(bool(s)for s in q[5])==2 for q in quiz)
    assert len({q[0]for q in quiz})==20
    for file in sources:
        s=file.read_text(encoding='utf-8')
        assert r'\n\n' not in s, file
        assert s.count('\n## 习题\n')==s.count('\n## 题解\n')==1,file
        left,right=s.split('\n## 题解\n')
        tasks=left.split('\n## 习题\n')[1]
        assert re.findall('^### ([0-9])',tasks,re.M)==re.findall('^### ([0-9])',right,re.M)==list('12345'),file
    files=sources+list((ROOT/'book').glob('[a-z]*.md'))+[ROOT/'README.md',ROOT/'TEACHING.md',
        ROOT/'NOTICE.md',ROOT/'CONTRIBUTING.md',ROOT/'labs/README.md',ROOT/'tools/README.md']
    pictures=[]
    for f in files:
        raw=f.read_text(encoding='utf-8')
        for ref in re.findall(r'\]\(([^)]+)\)',raw):
            if ref.startswith(('http:','https:','#')): continue
            path=f.parent/unquote(ref.split('#')[0])
            assert path.exists(),(f,ref)
            if path.suffix=='.svg':pictures.append(path.resolve())
    assert len(pictures)==len(set(pictures))
    for svg in pictures:
        root=ElementTree.parse(svg).getroot()
        assert root.attrib['viewBox'] and root.attrib['role']=='img'
    return len(pictures)


def print_edition():
    with pymupdf.open(OUT/'llm-textbook.pdf')as d:
        assert len(d)>200
        toc=d.get_toc()
        assert len(toc)>240
        links=[l for p in d for l in p.get_links()]
        for l in links:
            if l['kind']==pymupdf.LINK_GOTO:
                assert 0<=l['page']<len(d)
            elif l['kind']==pymupdf.LINK_URI:
                assert l['uri'].startswith(('http://','https://')) and not 'book.invalid' in l['uri']
            else:
                raise AssertionError(l)
        for i,p in enumerate(d):
            assert len(p.get_text().strip())>50, i+1
        print('PDF pages, bookmarks, links',len(d),len(toc),len(links))


def reader(fig_count):
    errors=[]
    with sync_playwright()as pw:
        opts={'headless':True}
        if os.environ.get('BOOK_BROWSER'):opts['channel']=os.environ['BOOK_BROWSER']
        elif Path('/Applications/Microsoft Edge.app').exists():opts['channel']='msedge'
        b=pw.chromium.launch(**opts)
        p=b.new_page(viewport={'width':1440,'height':920})
        p.on('pageerror',lambda err:errors.append(str(err)))
        p.on('request',lambda req:errors.append('external request: '+req.url) if req.url.startswith('http') else None)
        p.goto((OUT/'index.html').as_uri(),timeout=120000)
        p.evaluate('async()=>{await document.fonts.ready;await Promise.all([...document.images].filter(i=>i.src).map(i=>i.decode()))}')
        assert p.locator('.katex-error').count()==0
        assert p.locator('.sheet figure img:not(.derivationNote img)').count()==fig_count
        assert p.locator('.solution details').count()==100
        assert p.locator('.quick').count()==20
        assert p.locator('.lab[hidden]').count()==0
        assert p.locator('.lab').count()>=31
        results=p.evaluate("""()=>{
           let cases=0,all=s=>Array.from(document.querySelectorAll(s));
           for(let lab of all('.lab')){
             const output=lab.querySelector('.result');
             const orig=output.innerHTML;
             for(let input of lab.querySelectorAll('input,select')){
                const curr=input.value;
                const values=input.tagName==='SELECT'?[...input.options].map(o=>o.value):[input.min,input.max];
                for(let v of values){
                    input.value=v;input.dispatchEvent(new Event('input'));cases++;
                    if(!output.textContent.trim()||/NaN|undefined|Infinity/.test(output.innerHTML))throw Error('invalid result '+lab.dataset.key);
                }
                input.value=curr;input.dispatchEvent(new Event('input'))
             }
             lab.querySelector('button').click();
             if(output.innerHTML!==orig)throw Error('reset failed: '+lab.dataset.key)
           }
           for(let block of all('.quick')){
             let pass=0;
             for(let btn of block.querySelectorAll('button')){
                 btn.click();if(btn.classList.contains('right'))pass++;
                 if(block.querySelector('.feedback').hidden)throw Error('missing feedback')
             }
             if(pass!==1)throw Error('answer count')
           }
           let missing=all('a[href^="#"]').filter(a=>a.hash&&!document.getElementById(a.hash.slice(1)));
           if(missing.length)throw Error('missing target: '+missing[0].hash);
           document.getElementById('derive').click();
           if(!document.querySelector('.derivationText[hidden]'))throw Error('unable to hide');
           if(!document.querySelector('#c06-9 .derivationNote img'))throw Error('missing sequence');
           if(!document.querySelector('#c03-2 a[href="#c03-5"]'))throw Error('consecutive proofs');
           if(!document.querySelector('#c11-2 a[href="#c11-7"]'))throw Error('consecutive proofs');
           document.querySelector('#c03-3 .proof-btn').click();
           if(document.querySelectorAll('.derivationText:not([hidden])').length!==1)throw Error('single proof');
           if(all('.derivationNote p').some(x=>!x.textContent.trim()))throw Error('missing summary');
           document.getElementById('derive').click();
           let f=document.querySelector('#find');f.value='梯度';f.dispatchEvent(new Event('input'));
           if(all('#hits a').length===0)throw Error('unable to search');
           f.value='';f.dispatchEvent(new Event('input'));
           return [cases,all('.quick').length,all('a[href^="#"]').length]
        }""")
        for width in (1440,768,390,360):
            p.set_viewport_size({'width':width,'height':860})
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),width
            assert p.evaluate("()=>[...document.querySelectorAll('p,table,h2,.lab,figure')].every(e=>e.scrollWidth<=e.clientWidth+4||!e.clientWidth)"),width
        assert not errors,errors
        print('Widget variations, quizzes, internal links',results)
        b.close()


if __name__=='__main__':
    count=manuscript()
    print('Figures',count)
    print_edition()
    reader(count)
