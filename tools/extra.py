"""Additional material and two-way links between the main text and derivations."""
from pathlib import Path
import html
import re
from bs4 import BeautifulSoup

B=Path(__file__).resolve().parents[1]/'book'
EXTRA=[
 ('G','guide','阅读指南'),
 ('A','math','附录　数学、实验与推导'),
 ('B','python','附录　数学、实验与推导'),
 ('C','proofs','附录　数学、实验与推导'),
 ('D','history','附录　年表与索引'),
 ('E','glossary','附录　年表与索引'),
 ('F','references','附录　年表与索引')]
ROUTES={
 '1.2':'A.1','1.6':'C.1','1.7':'A.5','1.8':'A.2','2.4':'C.3','2.6':'A.4','2.7':'B.3',
 '3.1':'B.2','3.2':'A.5','3.3':'C.2','3.4':'A.6','3.5':'B.4','3.7':'B.5','4.4':'A.6',
 '5.3':'A.3','5.5':'C.2','5.8':'C.4','6.3':'C.5','6.6':'C.3','6.10':'B.4','6.7':'B.7','6.8':'B.8',
 '8.2':'C.6','8.3':'B.5','9.4':'A.3','10.2':'C.6','10.7':'B.6','10.3':'B.6','11.6':'C.6','11.4':'C.1',
 '12.2':'A.7','12.3':'A.7','12.7':'C.6','16.4':'A.7','16.5':'A.7','17.6':'C.7','20.2':'B.6'}
EQ={'1.3':2,'1.5':1,'1.7':1,'1.8':1,'2.5':1,'2.7':1,'2.8':2,
    '3.1':1,'3.3':2,'3.4':2,'3.6':2,'4.1':1,'4.3':1,'4.4':1,'4.5':1,'4.7':1,
    '5.1':1,'5.2':2,'5.3':2,'5.4':1,'5.5':2,'5.6':2,'5.7':1,'5.8':2,
    '6.2':1,'6.3':1,'6.5':1,'6.9':1,'7.5':2,'8.5':1,'8.6':4,'9.3':1,'9.4':3,
    '10.2':1,'10.4':1,'10.5':1,'10.6':2,'11.2':1,'11.3':2,'11.4':2,
    '11.5':2,'11.6':1,'11.7':1,'11.9':2,'12.2':1,'12.3':1,'13.2':1,'13.6':1,'14.6':1,'15.2':1,
    '16.4':1,'16.6':1,'17.3':1,'17.4':1,'17.6':2,'18.1':1,'18.5':2,'18.6':2,'20.3':1}
def supplement(n,letter,name,part,md):
    text=(B/(name+'.md')).read_text(encoding='utf-8')
    title=text.splitlines()[0][2:]
    prefix='导读' if letter=='G' else '附录 '+letter
    details=dict(n=n,title=title,part=part,sections=[],key='app'+letter,
                 prefix=prefix,counter=0)
    for i,sec in enumerate(re.split(r'^## ',text,flags=re.M)[1:],1):
        t,raw=sec.split('\n',1)
        label=f'{letter}.{i}' if letter not in 'GF' else ''
        heading=(f'<div class="strap">{prefix}　 /　 {title}</div>' if letter!='G'
                 else '<div class="strap">大语言模型　 /　 阅读指南</div>')
        body=heading+'<h2>'+('<span class="secno">'+label+' </span>' if label else '')+html.escape(t)+'</h2>'+md(raw,details,letter)
        cls={'F':'refs','E':'gloss','C':'extra-proof','G':'guide'}.get(letter,'supplement')
        details['sections'].append(dict(title=t,id=f'app{letter}-{i}',label=label,
                                        cls=cls,html=body,n=n,num=i))
    return details

def add(cs,md):
    for n,(letter,name,part) in enumerate(EXTRA):
        c=supplement(0 if n==0 else 20+n,letter,name,part,md)
        if n==0:cs.insert(0,c)
        else:cs.append(c)
    by_no={s['label']:s for c in cs for s in c['sections'] if s['label']}
    first={str(c['n']) if 1<=c['n']<=20 else c['key'][-1]:c['sections'][0] for c in cs}
    def into(sec,word):return f'<a class="local" href="#{sec["id"]}">{word}</a>'
    def convert(m):
        val=m[0];key=m[1] or m[2] or m[3];target=by_no.get(key) if '.' in key else first.get(key)
        return into(target,val) if target else val
    for c in cs:
        number=0
        for s in c['sections']:
            doc=BeautifulSoup(s['html'],'html.parser')
            n=s['label']
            if n in EQ:
                eqs=doc.select('.mathdisplay');idx=EQ[n]
                if idx>len(eqs):raise ValueError((n,idx,len(eqs)))
                number+=1
                # Equation locators use section and equation position to avoid confusing them with section numbers.
                loc=f'{n}.{idx}'
                a=doc.new_tag('span',attrs={'class':'eqtag'});a.string='('+loc+')';eqs[idx-1].append(a);s['eq']=loc
            for text in list(doc.find_all(string=True)):
                if text.parent.name in ('code','strong','a','pre') or text.find_parent('a') or '@@EQ' in text and text.strip().startswith('@@EQ') and len(text)<15:continue
                raw=html.escape(str(text),quote=False)
                if not raw.strip():continue
                if s['cls']=='gloss' and text.parent.name=='td' and re.match(r'^[\dA-F]+\.\d+',raw):
                    val=re.sub(r'(?:[0-9]{1,2}|[A-F])\.\d+',lambda m:into(by_no[m[0]],m[0]),raw)
                elif s['cls']=='refs':
                    val=re.sub(r'〔([0-9A-F、]+)〕',lambda m:'〔'+'、'.join(into(first[k],k) for k in m[1].split('、'))+'〕',raw)
                else:
                    val=re.sub(r'第\s?(\d{1,2})\s?章|附录\s?([A-F])|(?<![\d.])(\d{1,2}\.\d{1,2}|[A-E]\.\d+)(?=\s?节| 和 [0-9]+\.[0-9]+ 节|、[0-9]+\.[0-9]+\s?节|(?<=A\.1)）|(?<=[A-E]\.[0-9])[。，])',convert,raw) if '节'in raw or '章'in raw or '附录'in raw or s['cls']=='guide' else raw
                if val!=raw:text.replace_with(BeautifulSoup(val,'html.parser'))
            body=str(doc)
            if n in ROUTES:
                target=by_no[ROUTES[n]]
                body+=f'<div class="study"><a href="#{target["id"]}">延伸阅读　{target["label"]}　{target["title"]}</a></div>'
            if s['cls']=='extra-proof':
                body+='<div class="study">返回正文　'+'　'.join(into(by_no[m],m)for m,v in ROUTES.items()if v==n)+'</div>'
            s['html']=body
