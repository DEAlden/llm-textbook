async()=>{
 const ans=[];
 for(let p of document.querySelectorAll('.page:not(.cover)')){
   let e=p.querySelector('.pagebody');
   const avail=p.querySelector('.folio').getBoundingClientRect().top-e.getBoundingClientRect().top-15;
   function apply(f,l){p.style.fontSize=f+'px';p.style.lineHeight=l;return e.getBoundingClientRect().height}
   let f=16.6,l=1.7,sz=apply(f,l);
   if(sz>avail){while(sz>avail&&l>1.57)sz=apply(f,l-=.035);while(sz>avail&&f>14.05)sz=apply(f-=.12,l)}
   if(sz<avail*.89){while(sz<avail*.89&&l<1.86)sz=apply(f,l+=.04);while(sz<avail*.88&&f<17.75)sz=apply(f+=.1,l)}
   function lastWidth(x){
      let r=document.createRange(); r.selectNodeContents(x);
      let arr=Array.from(r.getClientRects()).filter(e=>e.width>0&&e.height>7);
      if(arr.length<2)return 1e6;
      let row=arr.filter(a=>Math.abs(a.y-arr[arr.length-1].y)<5);
      return Math.max(...row.map(a=>a.right))-x.getBoundingClientRect().left;
   }
   if(!p.classList.contains('refs'))for(let x of e.querySelectorAll('p,figcaption')){
       if(lastWidth(x)>=3.2*f)continue;
       for(let v of [-.08,-.14,-.23,.1,.22,.31]){
          x.style.letterSpacing=v+'px';
          if(lastWidth(x)>=3.2*f&&e.getBoundingClientRect().height<=avail+1)break;
          x.style.letterSpacing='';
       }
       if(lastWidth(x)<3.2*f){
          x.classList.add('shortend');
          if(e.getBoundingClientRect().height>avail+1)x.classList.remove('shortend');
       }
   }
   sz=e.getBoundingClientRect().height;
   let wide=[];
   for(let node of e.querySelectorAll('pre,table, .katex-display>.katex, .katex-html, p, img, h1, h2, blockquote')){
    if(node.scrollWidth>node.clientWidth+3&&node.clientWidth)wide.push([node.tagName,(node.textContent||'').slice(0,25),node.scrollWidth-node.clientWidth])
   }
   ans.push({id:p.id,title:p.dataset.name,font:+f.toFixed(2),line:+l.toFixed(2),fill:+(sz/avail).toFixed(3),over:Math.round(sz-avail),wide})
 }
 return ans
}
