/* Each lab is an independent experiment. Nothing leaves the browser. */
const labs={};
const F=(v,n=3)=>Number(v).toFixed(n);
const sum=a=>a.reduce((r,v)=>r+v,0);
const norm=a=>a.map(x=>x/sum(a));
const softmax=a=>norm(a.map(x=>Math.exp(x-Math.max(...a))));
const bar=(name,v,txt,cl='')=>'<div class="barline '+cl+'"><span>'+name+'</span><i><u style="width:'+Math.min(100,Math.max(0,v*100))+'%"></u></i><b>'+txt+'</b></div>';
const bars=(keys,v)=>v.map((x,i)=>bar(keys[i],x,F(x))).join('');
function lab(key,name,fields,run){
  labs[key]=(el)=>{
    const head=document.createElement('header');
    head.innerHTML='<span>动手试一试</span><strong>'+name+'</strong><button type="button">复原</button>';
    el.append(head);
    let inputs=[],out=document.createElement('div');out.className='result';out.setAttribute('aria-live','polite');
    function update(){let x=inputs.map(o=>{let n=Number(o.input.value);o.number.textContent=o.input.tagName==='SELECT'?'':String(n);return n});out.innerHTML=run(...x)}
    for(let [label,min,max,step,d]of fields){
      let l=document.createElement('label'),t=document.createElement('span'),s=Array.isArray(min),input=document.createElement(s?'select':'input'),v=document.createElement('output');
      t.textContent=label;
      if(s){min.forEach((a,i)=>input.add(new Option(a,i)));d=max}
      else Object.assign(input,{type:'range',min,max,step});
      input.value=d;input.setAttribute('aria-label',label);input.addEventListener('input',update);
      l.append(t,input,v);el.append(l);inputs.push({input,number:v,d});
    }
    head.querySelector('button').onclick=()=>{inputs.forEach(o=>o.input.value=o.d);update()};
    el.append(out);update()
  };
}

lab('counts','选择上文和候选集合',[['上文末尾',['权','的权','家权','有权'],0],['候选集合',['全部字符','仅“利”和“力”'],0]],(k,b)=>{
 let a=[[28,11,57],[20,0,6],[0,10,0],[0,0,15]][k],c=a.slice(0,b?2:3);
 if(!sum(c))return '<p>两个候选在这一条件下均未出现，归一化常数为零。可以缩短上文，或先对原分布做平滑。</p>';
 return '<p>符合条件的记录共 '+c.join(' + ')+' = '+sum(c)+' 条。</p>'+bars(['利','力','其余'],norm(c))+'<p>固定上文，再改变候选集合。哪些记录从分母中消失了？</p>'
});
lab('loss','二分类交叉熵的极小值',[['“利”的概率',.001,.999,.001,.75]],q=>{
 let a=-Math.log(q),b=-Math.log(1-q),l=(28*a+11*b)/39;
 return bar('单次为“利”',a/6.91,F(a))+bar('单次为“力”',b/6.91,F(b),'warm')+'<p>平均损失 (28 × '+F(a)+' + 11 × '+F(b)+') / 39 ≈ <b>'+F(l)+'</b>，困惑度 <b>'+F(Math.exp(l))+'</b>。</p><p>'+(Math.abs(q-28/39)<.0005?'预测概率最接近经验频率。':q<28/39?'此处斜率为负。增大 q 可降低损失。':'此处斜率为正。减小 q 可降低损失。')+'</p>'
});
lab('merge','逐轮应用合并规则',[['合并轮数',0,3,1,2],['并列时优先',['国家＋权力','机＋关'],0]],(r,t)=>{
 let rows=['国家权力','国家机关','权力机关','公民权利','国家权力机关'].map(s=>Array.from(s)),n=[3,2,1,1];
 for(let [a,b] of [['国','家'],['权','力'],t?['机','关']:['国家','权力']].slice(0,r)){
  rows.forEach(s=>{for(let i=0;i+1<s.length;i++)if(s[i]===a&&s[i+1]===b)s.splice(i,2,a+b)})
 }
 let d=new Map();
 rows.slice(0,4).forEach((a,i)=>a.slice(1).forEach((b,j)=>{let k=a[j]+'＋'+b;d.set(k,(d.get(k)||0)+n[i])}));
 return '<p>'+rows.slice(0,4).map((a,i)=>a.join(' / ')+'　× '+n[i]).join('<br>')+'</p><p>当前相邻对计数前列　'+[...d.entries()].sort((a,b)=>b[1]-a[1]).slice(0,3).map(([k,v])=>k+'（'+v+'）').join('，')+'</p><p>新短语的切分　<b>'+rows[4].join(' / ')+'</b></p>'
});
lab('softmax','平移全部分数与改变一项分数',[['公共偏移',-1000,1000,1,0],['“力”的原分数',-4,4,.25,2]],(d,a)=>{
 let x=[a+d,1+d,-1+d],p=softmax(x);
 return '<p>分数为 ('+x.join(', ')+')，减去最大值后为 ('+x.map(z=>z-Math.max(...x)).join(', ')+')。</p>'+bars(['力','利','限'],p)+'<p>前两项的概率比为 '+F(p[0]/p[1])+'。</p>'
});
lab('step','改变学习率，观察连续更新',[['学习率',.01,1.2,.01,.2],['更新次数',1,10,1,5]],(a,k)=>{
 let v=[1];for(let i=0;i<k;i++)v.push(v[i]-2*a*(v[i]-2));
 return '<p>参数序列　'+v.map(x=>F(x)).join(' → ')+'</p><p>损失　'+v.map(x=>F((x-2)**2,4)).join(' → ')+'</p><p>每次更新后的距离变为原来的 <b>'+F(Math.abs(1-2*a),2)+'</b> 倍。</p>'
});
lab('recur','反向路径的连乘',[['局部导数',-1.3,1.3,.01,.8],['间隔步数',1,100,1,20]],(a,k)=>{
 const v=a**k;
 return '<p>'+a+' 的 '+k+' 次幂等于 <b>'+v.toExponential(5)+'</b>。</p><p>'+(v<0?'导数为负。':v>0?'导数为正。':'这条路径没有传递梯度。')+'在本例中，局部导数的绝对值决定信号是放大还是缩小。</p>'
});
lab('scale','维度与分数差',[['每个头的维度',[4,16,64,256,1024],2],['是否缩放',['除以维度的平方根','保留原分数'],0]],(k,a)=>{
 const n=[4,16,64,256,1024][k],s=Math.sqrt(n);
 return '<p>设两个未缩放分数恰好相差一个理论标准差，即 '+s+'。归一化后的概率为</p>'+bars(['较高分','较低分'],softmax([a?s:1,0]))+'<p>这是给定分数差的算例。随机样本的实际差值会变化。</p>'
});
lab('attention','同一组分数，不同的掩码',[['查询位置',['第一行','第二行','第三行'],0],['归一化顺序',['先遮挡再归一化','先归一化再清零','不遮挡'],0],['第三个键的首坐标',-5,5,.25,-1]],(i,m,k)=>{
 let s=i===1?[0,1,0]:[1,0,k];
 let a=softmax(s.map((v,j)=>m===0&&j>i?-Infinity:v)).map((v,j)=>m===1&&j>i?0:v);
 return bars(['位置 1','位置 2','位置 3'],a)+'<p>权重和 '+F(sum(a))+'，输出 <b>('+F(2*(a[0]+a[2]))+', '+F(2*(a[1]+a[2]))+')</b>。</p><p>固定第一行，改变第三个键，检查输出是否受未来位置影响。</p>'
});
lab('rope','用相对距离计算内积',[['查询位置',0,20,1,1],['键位置',0,20,1,3],['每步旋转角度',0,90,5,30]],(i,j,d)=>{
 const v=(j-i)*d;return '<p>两个初始向量都取 (1, 0)。相对角度为 '+v+'°，内积为 <b>'+F(Math.cos(v*Math.PI/180))+'</b>。'+(j>i?'键在未来，因果掩码将排除它。':'键可见。')+'</p>'
});
lab('prefix','根据前缀冲突求损失下界',[['甲出现次数',1,10,1,1],['乙出现次数',1,10,1,1],['能读到的内容',['全部前缀','只有当前编号'],0]],(a,b,t)=>{
 let p=a/(a+b),l=-(a*Math.log(p)+b*Math.log(1-p)),n=5*(a+b);
 return bars(['句首先接 4','句首先接 8'],[p,1-p])+'<p>有 '+(1+t)+' 处前缀冲突，各贡献 '+F(l,5)+' 纳特。共计 '+n+' 个位置，平均损失下界为 <b>'+F((t+1)*l/n,6)+'</b>。</p>'
});
lab('emerge','单步分数与整题分数',[['每步正确率',.5,1,.01,.9],['相互独立的步数',1,60,1,20]],(p,n)=>bar('按步骤计分',p,F(p))+bar('整题全对',p**n,F(p**n,6),'warm')+'<p>若各步骤的对错完全同步，整题正确率会变为 '+F(p)+'。</p>');
lab('budget','分配计算预算',[['预算增长倍数',[1,2,4,8,16,32,64],2],['参数项指数',.1,.6,.05,.3],['数据项指数',.1,.6,.05,.2]],(j,a,b)=>{
 let c=2**j,n=c**(b/(a+b)),d=c/n;
 return '<p>在拟合系数不变时，最优参数量为原来的 <b>'+F(n,2)+'</b> 倍，词元数为原来的 <b>'+F(d,2)+'</b> 倍。相乘得到 '+c+' 倍的计算预算。</p>'
});
lab('beam','第一步的选择与整条路径的概率',[['第一步选甲',.51,.95,.01,.6],['甲的最佳后继',.51,1,.01,.51],['乙的最佳后继',.51,1,.01,.9]],(a,u,v)=>bar('甲的最佳路径',a*u,F(a*u,4))+bar('乙的最佳路径',(1-a)*v,F((1-a)*v,4),'warm')+'<p>贪心从甲开始。'+(a*u+1e-10<(1-a)*v?'完整路径以乙开头更优。':'甲的最佳路径也是全局最优之一。')+'</p>');
lab('temperature','在固定分数上改变温度',[['温度',.1,3,.05,1]],t=>{
 let p=softmax([.5,.25,.15,.07,.03].map(v=>Math.log(v)/t));return bars(['甲','乙','丙','丁','戊'],p)+'<p>熵为 <b>'+F(-sum(p.map(x=>x*Math.log(x))),5)+'</b> 纳特。最大概率项仍为甲。</p>'
});
lab('nucleus','保留多大的概率质量',[['第一项初始概率',.4,.99,.01,.5],['温度',.25,2,.05,1],['阈值',.5,1,.01,.8]],(p,t,a)=>{
 const x=[p,...[.5,.3,.14,.06].map(v=>v*(1-p))];
 let q=softmax(x.map(v=>Math.log(v)/t)),m=0,k=0;while(m<a-1e-12&&k<q.length)m+=q[k++];
 return bars(['甲','乙','丙','丁','戊'],q.map((v,i)=>i<k?v/m:0))+'<p>截断前累计概率　'+q.map((_,i)=>F(sum(q.slice(0,i+1)))).join('，')+'。共保留 '+k+' 项。</p>'
});
lab('format','固定一个因素，改变另一个',[['集合总概率',.01,1,.01,.05],['集合内正确概率',.01,.99,.01,.4]],(m,p)=>{
 const f=-Math.log(m),g=-Math.log(p);
 return bar('进入集合',f/4.61,F(f))+bar('集合内选对',g/4.61,F(g),'warm')+'<p>正确标签的原始概率为 '+F(m*p,4)+'，总损失为 '+F(f+g,5)+'。'+(p>.5?'二选一时答对。':p<.5?'二选一时答错。':'两个标签并列。')+'</p>'
});
lab('reference','参考概率和奖励差',[['甲的参考概率',.01,.99,.01,.4],['甲比乙多得的奖励',-2,2,.1,1],['约束系数',.1,5,.1,1]],(p,r,b)=>{
 const v=softmax([Math.log(p)+r/b,Math.log(1-p)]);
 return bars(['甲','乙'],v)+'<p>两项奖励之差除以约束系数为 '+F(r/b)+'，它直接加到参考分布的对数概率比上。</p>'
});
lab('clip','正优势与负优势',[['新旧概率比',0,2,.05,1.5],['优势',-3,3,.5,2],['裁剪半宽',.05,.5,.05,.2]],(r,a,e)=>{
 const raw=r*a,b=Math.max(1-e,Math.min(1+e,r))*a;
 return '<p>原项为 '+F(raw)+'，用裁剪后的比值计算为 '+F(b)+'。取较小者 <b>'+F(Math.min(raw,b))+'</b>。</p>'
});
lab('group','组内全对与全部答错',[['每组回答数',2,8,1,4],['奖励为 1 的份数',0,8,1,1]],(n,k)=>{
 k=Math.min(k,n);let p=k/n,s=Math.sqrt(p*(1-p));
 return '<p>实际正确数为 '+k+'（至多为组大小），平均奖励 '+F(p)+'，标准差 '+F(s)+'。</p><p>各项优势　'+Array.from({length:n},(_,i)=>F(((i<k?1:0)-p)/(s+1e-8))).join('，')+'</p>'
});
lab('vote','至少一次答对与三次多数票',[['单次正确率',0,1,.01,.35]],p=>bar('单次',p,F(p))+bar('多数票',3*p*p-2*p**3,F(3*p*p-2*p**3),'warm')+bar('至少一次',1-(1-p)**3,F(1-(1-p)**3))+'<p>假设三次独立采样，答案仅有两种。最后一项只统计覆盖。系统最终交付一份回答时，才需要选择器。</p>');
lab('distill','比较软标签和硬标签的梯度',[['学生第一项',.05,.85,.05,.8],['监督来源',['教师完整分布','教师最高项'],0]],(a,i)=>{
 let p=i?[1,0,0]:[.6,.3,.1],q=[a,.9-a,.1];
 return '<p>学生分布　('+q.map(x=>F(x,2)).join(', ')+')<br>监督分布　('+p.map(x=>F(x,2)).join(', ')+')<br>分数梯度　<b>('+q.map((x,j)=>F(x-p[j],2)).join(', ')+')</b></p>'
});
lab('bm25','词项频率与文档长度',[['词频',0,20,1,1],['含该词的片段',1,12,1,4],['文档长度',10,80,1,12]],(f,n,l)=>{
 let a=Math.log(13/(n+.5)),k=1.2*(.25+.75*l/(44/3)),w=Math.min(f,l),v=2.2*w/(w+k);
 return '<p>固定平均长度为 44/3，按一个词项计算。实际使用词频 '+w+'。逆文档频率 '+F(a,4)+' × 词频因子 '+F(v,4)+' = <b>'+F(a*v,4)+'</b>。</p>'
});
lab('dates','区间长度与首尾计数',[['开始日（10 月）',1,24,1,15],['结束日（10 月）',1,31,1,24]],(a,b)=>{
 if(a>b)return '<p>结束日期早于开始日期，拒绝计算。</p>';return '<p>两日期相差 <b>'+(b-a)+'</b> 天。若起止日都计入，区间覆盖 <b>'+(b-a+1)+'</b> 个日历日。</p>'
});
lab('patches','分辨率和视觉序列长度',[['宽度（像素）',[384,768,1536],1],['高度（像素）',[256,512,1024],1],['图块边长',[8,16,32],1],['合并方式',['不合并','2 × 2','4 × 4'],1]],(a,b,c,d)=>{
 let w=384*2**a,h=256*2**b,p=8*2**c,m=2**d,n=w*h/(p*p),k=n/(m*m);
 return '<p>原有 '+(h/p)+' 行、'+(w/p)+' 列，共 '+n.toLocaleString()+' 个图块。合并后 <b>'+k.toLocaleString()+'</b> 个位置。若再作完整自注意力，每个头有 '+(k*k).toLocaleString()+' 个分数。</p>'
});
lab('confusion','少数类与复核代价',[['找到的错误',0,10,1,8],['误报数',0,90,1,12],['每次漏报的代价',1,60,1,20]],(t,f,c)=>{
 const p=t+f?t/(t+f):null,r=t/10;
 return '<p>精确率 '+(p===null?'无定义':F(p))+'，召回率 '+F(r)+'，准确率 '+F((t+90-f)/100)+'。</p><p>按当前规则复核需 '+(t+f+(10-t)*c)+' 单位。从不复核需 '+(10*c)+' 单位。全部复核需 100 单位。</p>'
});
lab('paired','相同的净改善，不同的配对结构',[['只被乙答对',0,50,1,10],['只被甲答对',0,50,1,0]],(a,b)=>{
 let n=a+b,x=2**(-n),s=x;
 for(let i=1;i<=Math.min(a,b);i++){x*=(n-i+1)/i;s+=x}
 const p=Math.min(1,2*s);
 return '<p>100 题中，乙净增 '+(a-b)+' 题。假设题间独立且零假设成立，双侧精确检验的 p 值为 <b>'+p.toPrecision(5)+'</b>。</p>'
});
lab('zero','连续成功与风险上限',[['独立尝试次数',1,1000,1,12],['单侧置信度',['90%','95%','99%'],1]],(n,i)=>{
 let a=[.10,.05,.01][i];return '<p>观察到零次失败。单侧上限为 <b>'+F(100*(1-a**(1/n)),3)+'%</b>。假设每次独立且有共同失败概率。</p>'
});
lab('cache','估算有效键值缓存',[['并发请求',1,16,1,1],['每条长度',[1024,2048,4096,8192,16384,32768],5],['键值头数',[1,2,7,14],1],['每个数的字节数',[1,2,4],1]],(b,t,h,z)=>{
 let length=1024*2**t,heads=[1,2,7,14][h],bytes=2*b*length*24*heads*64*(2**z);
 return '<p>按 24 层、头宽 64 计算，有效张量占 <b>'+F(bytes/2**20,2)+' MiB</b>，即 '+bytes.toLocaleString()+' 字节。这里未计元数据和分配器开销。</p>'
});
lab('speculate','用剩余概率修正拒绝样本',[['草稿第一项的概率',.05,.75,.05,.3]],a=>{
 let q=[a,.8-a,.2],p=[.6,.3,.1],k=q.map((v,i)=>Math.min(v,p[i])),r=1-sum(k);
 return '<p>草稿分布　('+q.map(x=>F(x,2)).join(', ')+')<br>直接接受　('+k.map(x=>F(x,2)).join(', ')+')<br>拒绝率　'+F(r,2)+'</p><p>发生拒绝时使用以下修正分布。</p>'+bars(['第一项','第二项','第三项'],p.map((v,i)=>Math.max(0,v-k[i])/r))
});
lab('experts','固定单个专家的大小',[['路由专家总数',[4,8,16,32,64],1],['每次选择数',1,4,1,2]],(n,k)=>{
 let e=4*2**n;return '<p>共享部分 2 亿，每个专家 1 亿。全模型 <b>'+(e+2)+' 亿</b>，单词元激活 <b>'+(k+2)+' 亿</b>。若全用 16 位存储，模型参数占 '+F((e+2)*.2,1)+' GB。</p>'
});
lab('project','重放 24 道题的检索与回答',[['招生年度',['2020','2021','2022','2023','2024','2025','2026','2027'],7],['问题',['正式报名截止日','预报名开始日','初试首日'],2]],(y,k)=>{
 const a=recordsBook[3*y+k];
 const safe=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
 const row=(k,v)=>'<tr><td>'+k+'</td><td>'+safe(v)+'</td></tr>';
 return '<p><strong>'+safe(a.query)+'</strong></p><p>只查正文时，首项来自 '+a.first_year+' 年度，内容为“'+safe(a.first)+'”。</p><p>指定招生年度后，<a href="'+a.source+'" target="_blank" rel="noopener noreferrer">原文第 '+a.article+' 条</a>写明“'+safe(a.excerpt)+'”。</p><table><thead><tr><th>方法</th><th>结果</th></tr></thead><tbody>'+row('不提供材料',a.closed)+row('只检索正文',a.plain)+row('筛选后自由生成',a.free)+row('模型选择',a.choice)+row('按字段读取',a.rule)+'</tbody></table><p>候选及对数概率　'+a.options.map((s,i)=>s+'（'+F(a.scores[i],3)+'）').join('，')+'。</p><p>参考日期　<b>'+a.gold+'</b>。这里重放固定版本模型的实测记录，切换选项不会联网调用模型。</p>'
});
lab('split','形状相同，内容是否相同',[['操作',['正确交换位置和头','只改变形状'],0],['读取第几个头',['第一头','第二头'],0]],(m,i)=>{
 const rows= m?[[[1,2],[3,4]],[[5,6],[7,8]]]:[[[1,2],[5,6]],[[3,4],[7,8]]];
 let [a,b]=rows[i];return '<p>第一行 ('+a.join(', ')+')，第二行 ('+b.join(', ')+')。查询与键均为零时，第二行对两行取平均，得到 <b>('+a.map((v,j)=>(v+b[j])/2).join(', ')+')</b>。</p><p>'+(m?'两个原始位置的特征混入错误的头，输出不再对应原先的行。':'第一项和第二项分别来自同一个头的两个位置。')+'</p>'
});
