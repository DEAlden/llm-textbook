"""Build the reader and the print edition from the same chapter files."""
from pathlib import Path
import base64, html, json, math, re, subprocess, shutil, sys, os, functools, argparse, importlib
from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/'tools';TMP=ROOT/'build';TMP.mkdir(exist_ok=True)
OUT=ROOT/'docs';OUT.mkdir(exist_ok=True)
KATEX=Path(os.getenv('KATEX_DIR',ROOT/'node_modules/katex'))
TITLE='大语言模型';SUBTITLE='原理、推导与实践'
PARTS=['语言怎样成为预测问题','从注意力到预训练','模型怎样学习回答','用证据完成任务','从模型到可靠的系统']
CN='一二三四五六七八九十'
SITE='https://github.com/DEAlden/llm-textbook'
def read(path):return Path(path).read_text(encoding='utf8')
def save(path,s):Path(path).write_text(s,encoding='utf8')
def esc(s):return html.escape(str(s),quote=True)
def url(p):
    p=Path(p)
    typ={'.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.jpg':'image/jpeg'}[p.suffix]
    return 'data:'+typ+';base64,'+base64.b64encode(p.read_bytes()).decode()
def part(n):return '第'+CN[(n-1)//4]+'篇　'+PARTS[(n-1)//4]
def typeset(texts):
    src=r"""
const k=require(process.argv[1]), fs=require('fs');
const inp=JSON.parse(fs.readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(inp.map(([s,b])=>k.renderToString(s,{displayMode:b,throwOnError:true,strict:'ignore',trust:false,output:'htmlAndMathml'}))));
"""
    a=subprocess.run(['node','-e',src,str(KATEX.resolve())],input=json.dumps(texts,ensure_ascii=False),text=True,capture_output=True)
    if a.returncode:
        print(a.stderr[-2200:]);raise SystemExit(1)
    return json.loads(a.stdout)
def css():
    d=KATEX/'dist'
    def font(m):
        u=url(d/m[1]);return 'src:url('+u+') format("woff2")'
    k=re.sub(r'src:url\((fonts/[^)]*?\.woff2)\)[^;}]+',font,read(d/'katex.min.css'))
    assert 'url(fonts/' not in k
    return k+'\n'+read(TOOLS/'book.css')
MD=MarkdownIt('commonmark',{'html':True,'typographer':False}).enable('table').use(dollarmath_plugin,allow_space=False,allow_digits=True)
equations=[]
def formula(self,tokens,i,opts,env):
    t=tokens[i];s=t.content.strip();b=t.type.startswith('math_block')
    equations.append([s,b])
    m='@@EQ'+str(len(equations)-1)+'@@'
    return ('<div class="mathdisplay">'+m+'</div>\n')if b else m
MD.add_render_rule('math_inline',formula);MD.add_render_rule('math_block',formula)
def addfig(d,s,n):
    d['counter']+=1;num=d['counter']
    f=ROOT/'book'/s['src']
    if not f.exists():raise FileNotFoundError(f)
    return f'<figure><img src="{url(f)}" width="960" alt="{esc(s["alt"])}"><figcaption><b>图 {n}.{num}</b>{esc(s["alt"])}</figcaption></figure>'
def md(s,d,n):
    h=MD.render(s)
    # Keep a closing mark next to the preceding inline equation in Chinese text.
    h=re.sub(r'(@@EQ[0-9]+@@)([，。？！：、；）”》】]+)',r'<span class="endmark">\1\2</span>',h)
    h=re.sub(r'<p>(<img [^\n]+?/?>)</p>',lambda m:addfig(d,BeautifulSoup(m[1],'html.parser').img,n),h)
    h=re.sub('<!-- lab:([a-zA-Z0-9_-]+) -->',r'<aside class="lab" data-key="\1"></aside>',h)
    h=re.sub(r'href="\.\./(labs|assets|tools|tests)/',r'href="'+SITE+r'/tree/main/\1/',h)
    h=re.sub(r'href="(?:\./)?(\d\d)\.md"',r'href="#c\1-1"',h)
    return h
def chapters():
    equations.clear();cs=[]
    for p in sorted((ROOT/'book').glob('[0-9][0-9].md')):
        n=int(p.stem);s=read(p)
        t,lead=s.split('\n',1);t=t.removeprefix('# ').strip()
        blocks=re.split(r'^## ',lead,flags=re.M);intro=blocks.pop(0)
        d=dict(n=n,title=t,counter=0,sections=[],part=part(n),key='c'+p.stem)
        for i,b in enumerate(blocks,1):
            title,raw=b.split('\n',1);title=title.strip();cls=''
            if title.startswith('推导'):cls='derivation'
            elif title.startswith('题解'):cls='solution'
            elif title=='习题':cls='exercise'
            id=d['key']+'-'+str(i); label=f'{n}.{i}' if cls not in ('solution','exercise') else ''
            h=''
            if i==1:
                h=f'<div class="chaptertitle"><div class="strap">{d["part"]}　 /　 第 {n} 章</div><h1>{esc(t)}</h1>{md(intro,d,n)}</div>'
            h+='<h2>'+('<span class="secno">'+label+' </span>' if label else '')+esc(title)+'</h2>'+md(raw,d,n)
            d['sections'].append(dict(title=title,id=id,label=label,cls=cls,html=h,n=n,num=i))
        cs.append(d)
    if (TOOLS/'extra.py').exists():
        import extra
        extra.add(cs,md)
    eq=typeset(equations)
    for c in cs:
        for s in c['sections']:
            s['html']=re.sub(r'@@EQ(\d+)@@',lambda m:eq[int(m[1])],s['html'])
    return cs
def cover():
    return f'<img src="{url(ROOT/"assets/cover.png")}" alt="海边的图书馆在暮色中亮起了灯"><div class="covertext"><div class="coveren">Large Language Models</div><div class="covername">{TITLE}</div><div class="coverline">{SUBTITLE}</div><div class="credit">DEAlden　 /　 2026 年版</div></div>'
def start(css):
    return '<!DOCTYPE html>\n<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="author" content="DEAlden"><title>'+TITLE+'　'+SUBTITLE+'</title><style>'+css+'</style></head><body>'
def link(s,label):return '<a href="#'+s['id']+'">'+esc(label)+'</a>'
def linear(cs):return [(c,s)for c in cs for s in c['sections']]
def reader(cs,style):
    sys.path.insert(0,str(ROOT/'labs'))
    from project import replay
    replay_json=json.dumps(replay(),ensure_ascii=False).replace('<',r'\u003c')
    proofs=json.dumps(json.loads(read(ROOT/'book/derivations.json')),ensure_ascii=False).replace('<',r'\u003c')
    assert set(json.loads(proofs))=={s['label'] for _,s in linear(cs) if s['cls']=='derivation'}
    quiz=json.dumps(json.loads(read(ROOT/'book/quiz.json')),ensure_ascii=False).replace('<',r'\u003c')
    toc='';prev='';body=''
    for c in cs:
        if prev!=c['part'] and c['n']!=0:toc+='<small>'+esc(c['part'])+'</small>';prev=c['part']
        no=f'{c["n"]:02}' if 1<=c['n']<=20 else c.get('prefix','')
        toc+=f'<div class="navchap"><a href="#{c["sections"][0]["id"]}"><b>{no}</b>'+esc(c['title'])+'</a><div class="children">'
        for s in c['sections']:toc+=link(s,(s['label']+' '+s['title']).strip())
        toc+='</div></div>'
    sections=linear(cs)
    for i,(c,s)in enumerate(sections):
        more=''
        if s['cls']=='exercise':
            more=link(c['sections'][s['num']],'查看题解')
        elif s['cls']=='solution':
            more=link(next(q for q in c['sections'] if q['cls']=='exercise'),'回到习题')
        if s['cls']=='derivation' and i:more+=' '+link(sections[i-1][1],'回到前文')
        if i+1<len(sections):
            a,b=sections[i+1]
            if b['cls']=='derivation':
                nxt=next(t for _,t in sections[i+2:] if t['cls']!='derivation')
                more+=' '+link(b,'读推导')+' '+link(nxt,'先读下文')
            if c!=a:more+=' '+link(b,'接着读　'+a['title'])
        title=c['title']+' '+s['title']
        body+=f'<section class="sheet {s["cls"]}" id="{s["id"]}" data-title="{esc(title)}">'+s['html']+(f'<div class="linkrow">{more}</div>' if more.strip()else '')+'</section>\n'
    a=start(style)+f"""
<div class="top"><button id="menu" aria-label="显示或隐藏目录和搜索">目录</button><a href="#start">{TITLE}<span class="short">　{SUBTITLE}</span></a><div class="grow"></div><button id="derive">收起推导</button><button id="smaller" aria-label="缩小字号">字−</button><button id="bigger" aria-label="放大字号">字＋</button><div class="progress"></div></div>
<nav class="nav" aria-label="章节导航"><input id="find" type="search" aria-label="检索正文" placeholder="搜索正文 或按 /"><div id="hits"></div><div id="toc">{toc}</div></nav>
<main><div id="start" class="front"><div class="cover">{cover()}</div><div><div class="strap">2026 年版</div><h1>大语言模型<br>原理、推导与实践</h1>
<p>同音词“权利”和“权力”怎样区分？从真实语料里的 96 个位置出发，学习序列概率、神经网络与 Transformer，进而研究大模型的训练、推理与评测。</p>
<a class="btn" href="#{sections[0][1]['id']}">开始阅读</a><a hidden class="btn" id="resume"></a>
<div class="linkrow"><a href="#c01-1">直达第 1 章</a><a href="{SITE}">源代码与勘误</a></div></div></div>
{body}</main><dialog id="zoom"><button>关闭</button><img alt=""><p></p></dialog>
<script>const recordsBook={replay_json},chapterQuestions={quiz},proofsBook={proofs};\n{read(TOOLS/'widgets.js')}\n{read(TOOLS/'reader.js')}\n{read(TOOLS/'quiz.js')}</script></body></html>"""
    notices='\n'.join(read(ROOT/f) for f in ('LICENSE','assets/KATEX-LICENSE.txt','licenses/font-notices.txt','licenses/OFL-1.1.txt'))
    a=a.replace('</body>', '<div hidden id="third-party-licenses"><pre>'+esc(notices)+'</pre></div></body>')
    save(OUT/'index.html',a)
def toc_groups(cs):
    groups=[]
    for c in cs:
        if not groups or groups[-1][0]['part']!=c['part']:groups.append([])
        groups[-1].append(c)
    return groups
def printable(cs,style):
    groups=toc_groups(cs)
    secs=linear(cs)
    startat=2+len(groups)
    lookup={s['id']:i+startat for i,(c,s) in enumerate(secs)}
    pages=[];bookmarks=[[1,'封面',1],[1,'目录',2]]
    def page(pid,cls,t,u,sname,h,menu):
        n=len(pages)+1
        pages.append(f'<div class="page {cls}" id="{pid}" data-name="{esc(sname)}"><div class="running"><a href="#{menu}">{esc(t)}</a><span>{esc(u)}</span></div><div class="pagebody">{h}</div><div class="folio"><a href="#toc1">{TITLE}　 /　 {SUBTITLE}</a><span>{n}</span></div></div>')
    pages.append('<div class="page cover" id="cover">'+cover()+'</div>')
    for j,g in enumerate(groups,1):
        body='<div class="strap">目录　 /　 '+str(j)+'　</div><h1>'+g[0]['part']+'</h1>'
        for c in g:
            key=c['sections'][0]['id']
            id=c.get('prefix',f'{c["n"]:02}')
            body+=f'<h2><a href="#{key}"><b>{id}</b>{esc(c["title"])}<i></i><span>{lookup[key]}</span></a></h2><div class="sections">'
            body+='　'.join(link(s,(s['label']+' '+s['title']).strip()) for s in c['sections'])+'</div>'
        if j==1:
            body='<div class="strap">大语言模型　 /　 2026 年版</div><h1>总目录</h1>'
            for pos,grp in enumerate(groups,1):
                k0=grp[0]['sections'][0]['id']
                title=grp[0]['part']
                explanation=''.join('<span>'+esc(x['title'])+'</span>'for x in grp)
                if pos==1:
                    explanation=''.join('<span>'+esc(x['title'])+'</span>'for x in grp[0]['sections'])
                body+=f'<div class="mrow"><a href="#{k0 if pos==1 else "toc"+str(pos)}"><b>{pos-1:02}</b>{title}<i></i><span>{lookup[k0]}</span></a><p>{explanation}</p></div>'
            body+='<p class="toptext">右列为各篇正文的起始页。点击篇名可查看分章目录，点击页脚可返回本页。</p>'
        page('toc'+str(j),'toc','全书目录','2026 年版',g[0]['part'],body,'toc1')
        for c in g:c['toc']='toc'+str(j)
    prev=None
    for i,(c,s)in enumerate(secs):
        n=len(pages)+1
        prefix='第 '+str(c["n"])+' 章' if 1<=c['n']<=20 else c.get('prefix','')
        if prev!=c['part']:
            bookmarks.append([1,c['part'],n]);prev=c['part']
        if s['num']==1:bookmarks.append([2,prefix+'　'+c['title'],n])
        bookmarks.append([3,s['label']+' '+s['title'],n])
        head=prefix+'　'+c['title']
        page(s['id'],s['cls'],c['part'],head,s['title'],s['html'],c['toc'])
    h=start(style+'\n'+read(TOOLS/'print.css'))+''.join(pages)+'</body></html>'
    save(TMP/'print.html',h)
    save(TMP/'outline.json',json.dumps(bookmarks,ensure_ascii=False))
    return pages
def pdf():
    import pymupdf
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        config={'headless':True}
        if os.environ.get('BOOK_BROWSER'):config['channel']=os.environ['BOOK_BROWSER']
        elif Path('/Applications/Microsoft Edge.app').exists():config['channel']='msedge'
        b=p.chromium.launch(**config)
        pg=b.new_page(viewport={'width':710,'height':980})
        pg.emulate_media(media='print')
        pg.goto((TMP/'print.html').as_uri(),timeout=180000)
        pg.evaluate('async()=>{await Promise.all([...document.images].map(i=>i.decode()));await document.fonts.ready}')
        res=pg.evaluate(read(TOOLS/'fit.js'))
        save(TMP/'pages.json',json.dumps(res,indent=1,ensure_ascii=False))
        for v in res:
            if v['over']>1 or v['fill']<.64 or v['font']<15 or v['wide']:print(v)
        # Chromium may reject long print jobs. Encode internal destinations as
        # temporary URIs so they survive even when two ends land in different files.
        ids=pg.evaluate("""()=>{
           const ids=[...document.querySelectorAll('.page')].map(e=>e.id);
           for(let a of document.querySelectorAll('a[href^="#"]')){
              let id=a.getAttribute('href').slice(1);
              if(!ids.includes(id))throw Error('missing page: '+id);
              a.href='https://book.invalid/'+id;
           }
           return ids;
        }""")
        merged=pymupdf.open()
        first=1
        while first<=len(ids):
            chunk=32
            while True:
                last=min(len(ids),first+chunk-1)
                try:
                    payload=pg.pdf(prefer_css_page_size=True,page_ranges=f'{first}-{last}',
                                  print_background=True,tagged=False,display_header_footer=False)
                    with pymupdf.open(stream=payload,filetype='pdf')as excerpt:
                        assert len(excerpt)==last-first+1
                        merged.insert_pdf(excerpt)
                    break
                except Exception:
                    if chunk<=4:raise
                    chunk//=2
            first=last+1
        b.close()
        for p in merged:
            for a in p.get_links():
                uri=a.get('uri','')
                if uri.startswith('https://book.invalid/'):
                    dest=ids.index(uri.split('/')[-1])
                    p.delete_link(a)
                    p.insert_link({'kind':pymupdf.LINK_GOTO,'from':a['from'],'page':dest,
                                   'to':pymupdf.Point(0,0),'zoom':0.0})
        merged.save(TMP/'draft.pdf',garbage=4,deflate=True)
        merged.close()
    with pymupdf.open(TMP/'draft.pdf')as doc:
        assert len(doc)==len(res)+1,(len(doc),len(res)+1)
        doc.set_metadata({'title':TITLE+'　'+SUBTITLE,'author':'DEAlden','subject':'2026 年版','keywords':'语言模型, Transformer, 深度学习, 自然语言处理'})
        doc.set_toc(json.loads(read(TMP/'outline.json')),collapse=2)
        doc.save(OUT/'llm-textbook.pdf',garbage=4,deflate=True)
        print('PDF',len(doc),'pages')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--html-only',action='store_true');ap.add_argument('--skip-figures',action='store_true')
    args=ap.parse_args()
    if not args.skip_figures:subprocess.run([sys.executable,str(TOOLS/'figures.py')],check=True)
    cs=chapters();style=css()
    reader(cs,style);p=printable(cs,style)
    print('Sections',len(linear(cs)),'Equations',len(equations),'Figures',sum(c['counter']for c in cs))
    if not args.html_only:pdf()
if __name__=='__main__':main()
