function mountQuiz(section, data, chapter){
 const [label,question,opts,correct,why,hints]=data;
 const root=document.createElement('div');
 root.className='quick';
 const h=document.createElement('strong');h.textContent='本章自测';
 const q=document.createElement('p');q.textContent=question;
 root.append(h,q);
 let box=document.createElement('div');box.className='opts';
 let msg=document.createElement('p');msg.setAttribute('aria-live','polite');msg.className='feedback';msg.hidden=true;
 const btns=opts.map((v,j)=>{
   let b=document.createElement('button');b.type='button';b.textContent='ABC'[j]+'　'+v;b.setAttribute('aria-pressed','false');
   b.onclick=()=>{
      btns.forEach(bb=>{bb.className='';bb.setAttribute('aria-pressed','false')});
      b.className=(j===correct?'right':'miss');b.setAttribute('aria-pressed','true');
      msg.hidden=false;msg.textContent=(j===correct?'正确。'+why:hints[j])+' ';
      const a=document.createElement('a');a.href='#c'+String(chapter).padStart(2,'0')+'-'+label.split('.')[1];a.textContent='复习 '+label+' 节';msg.append(a);
   };
   box.append(b);return b
 });
 root.append(box,msg);section.querySelector('h2').after(root);
}
all('.exercise').forEach((section,i)=>mountQuiz(section,chapterQuestions[i],i+1));
