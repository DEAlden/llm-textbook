'use strict';
const get=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s));
const store={read(k){try{return localStorage.getItem('llm-book-'+k)}catch{return null}},write(k,v){try{localStorage.setItem('llm-book-'+k,v)}catch{}}};
const small=()=>window.innerWidth<=1024;
const btn=get('#menu');
btn.onclick=()=>{document.body.classList.toggle(small()?'drawer':'no-nav')};
get('.nav').addEventListener('click',e=>{if(e.target.closest('a')&&small())document.body.classList.remove('drawer')});
document.querySelector('main').addEventListener('click',()=>{if(small())document.body.classList.remove('drawer')});
const sheets=all('.sheet');const find=get('#find'),toc=get('#toc'),hits=get('#hits');
let fontLevel=Number(store.read('font')||0);
function adjust(delta){fontLevel=Math.max(-1,Math.min(4,fontLevel+delta));document.body.style.fontSize=(window.innerWidth<=700?17:18)+2*fontLevel+'px';store.write('font',fontLevel)}
get('#bigger').onclick=()=>adjust(1);get('#smaller').onclick=()=>adjust(-1);adjust(0);
const derivations=all('.sheet.derivation');
function displayProof(el,open){
 const text=el.querySelector('.derivationText'),note=el.querySelector('.derivationNote'),sw=el.querySelector('button.proof-btn');
 text.hidden=!open;note.hidden=open;
 sw.textContent=open?'收起本节推导':'查看完整推导';sw.setAttribute('aria-expanded',String(open));
}
for(let el of derivations){
 const key=el.querySelector('.secno').textContent.trim();
 const note=document.createElement('div');note.className='derivationNote';
 const info=document.createElement('p');info.textContent=proofsBook[key];note.append(info);
 const sw=document.createElement('button');sw.className='proof-btn';
 const wrap=document.createElement('div');wrap.className='derivationText';
 const h=el.querySelector('h2');
 for(let n of Array.from(el.children))if(n!==h&&!n.classList.contains('linkrow'))wrap.append(n);
 if(key==='6.9')note.append(wrap.querySelector('figure').cloneNode(true));
 h.after(sw,note,wrap);
 sw.onclick=()=>displayProof(el,wrap.hidden);
}
let advanced=store.read('derivation')!=='hide';
function advancedView(v){
 advanced=v;get('#derive').textContent=v?'收起推导':'展开推导';get('#derive').setAttribute('aria-pressed',v?'true':'false');
 derivations.forEach(e=>displayProof(e,v));store.write('derivation',v?'show':'hide')
}
get('#derive').onclick=()=>{
 let here=sheets.find(x=>x.offsetHeight&&x.getBoundingClientRect().bottom>110),off=here?.getBoundingClientRect().top;
 advancedView(!advanced);if(here?.offsetHeight)window.scrollBy(0,here.getBoundingClientRect().top-off)
};
advancedView(advanced);
all('.lab').forEach(x=>{let k=x.dataset.key;if(labs[k])labs[k](x);else x.hidden=true});
all('.solution').forEach(x=>{
 let s=x.querySelector('h2');if(!s)return;
 let list=Array.from(x.children);let node;
 for(let y of list){
   if(y.tagName==='H3'){node=document.createElement('details');let u=document.createElement('summary');u.textContent=y.textContent;node.append(u);y.replaceWith(node)}
   else if(node&&y.className!=='linkrow')node.append(y)
 }
});
const asText=e=>{let c=e.cloneNode(true);c.querySelectorAll('.katex-mathml,.linkrow,.lab,.katex-html,.ui,.derivationNote').forEach(n=>n.remove());return c.textContent.replace(/\s+/g,' ').trim()};
const index=sheets.map(x=>[x,asText(x)]);
function search(){
 let k=find.value.trim().toLowerCase();toc.hidden=!!k;hits.textContent='';if(!k)return;
 let n=0;
 for(let [x,t]of index){
  let i=t.toLowerCase().indexOf(k);if(i<0)continue;n++;
  let a=document.createElement('a');a.className='hit';a.onclick=()=>{if(x.classList.contains('solution'))x.querySelectorAll('details').forEach(d=>d.open=true)};a.href='#'+x.id;a.textContent=x.querySelector('h2')?.textContent||x.dataset.title;
  let q=document.createElement('small');q.textContent=t.slice(Math.max(0,i-23),i+k.length+34);a.append(q);hits.append(a)
 }
 let a=document.createElement('small');a.textContent=n?'找到 '+n+' 节':'没有匹配内容，试试更短的词';hits.prepend(a)
}
find.oninput=search;
const links=new Map(all('#toc a').map(x=>[x.hash.slice(1),x]));
let active=null,scheduled=false;
function track(){
 scheduled=false;
 const h=document.documentElement;get('.progress').style.width=100*Math.min(1,scrollY/Math.max(1,h.scrollHeight-innerHeight))+'%';
 let now=null;for(let x of sheets)if(x.offsetHeight&&x.getBoundingClientRect().top<=innerHeight*.31)now=x;else if(x.offsetHeight)break;
 if(now===active)return;active=now;
 all('#toc .active').forEach(n=>n.classList.remove('active'));all('#toc .current').forEach(n=>n.classList.remove('current'));
 if(!now)return;
 let l=links.get(now.id);if(l){
  l.classList.add('active');l.closest('.navchap')?.classList.add('current');
  let nav=get('.nav'),r=l.getBoundingClientRect();if(!small()&&!toc.hidden&&(r.top<80||r.bottom>innerHeight-30))nav.scrollTop+=r.top-innerHeight*.42
 }
 store.write('last',now.id)
}
function scrollTrack(){if(!scheduled){scheduled=true;requestAnimationFrame(track)}}
window.addEventListener('scroll',scrollTrack,{passive:true});
window.addEventListener('resize',()=>{adjust(0);scrollTrack()});
function jump(id){let el=document.getElementById(id);if(!el)return;if(el.closest('.derivation'))displayProof(el.closest('.derivation'),true);el.scrollIntoView({block:'start'});scrollTrack()}
window.addEventListener('hashchange',()=>jump(location.hash.slice(1)));
document.addEventListener('click',e=>{let a=e.target.closest('a');if(a&&a.getAttribute('href')?.startsWith('#')&&a.hash){let target=document.getElementById(a.hash.slice(1));if(target?.classList.contains('derivation'))displayProof(target,true);if(a.hash===location.hash)jump(a.hash.slice(1))}});
let last=document.getElementById(store.read('last')||'_');if(last){let l=get('#resume');l.hidden=false;l.href='#'+last.id;l.textContent='续读 '+(last.querySelector('h2 .secno')?.textContent.trim()||last.dataset.title)}
const dialog=get('#zoom');
all('figure img').forEach(img=>{img.tabIndex=0;img.setAttribute('role','button');img.setAttribute('aria-label','放大 '+img.alt);img.onclick=()=>{dialog.querySelector('img').src=img.src;dialog.querySelector('img').alt=img.alt;dialog.querySelector('p').textContent=img.closest('figure').querySelector('figcaption').textContent;dialog.showModal()};img.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();img.click()}}});
dialog.onclick=e=>{if(e.target.tagName!=='IMG')dialog.close()};
document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(find.value){find.value='';search()}else document.body.classList.remove('drawer')}if(e.key==='/'&&e.target.tagName!=='INPUT'&&!dialog.open){e.preventDefault();document.body.classList.remove('no-nav');if(small())document.body.classList.add('drawer');find.focus()}});
document.fonts.ready.then(()=>{if(location.hash)jump(location.hash.slice(1));track()})
