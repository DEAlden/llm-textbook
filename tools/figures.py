"""Draw the teaching diagrams as reusable, editable SVG. Python standard library."""
from pathlib import Path
from html import escape
import math, json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets'/'figures'
OUT.mkdir(exist_ok=True,parents=True)
INK='#123345'; SUB='#455E6A'; TEAL='#006F71'; SEA='#188384'; ORANGE='#B34812'
BLUE='#365DA3'; RED='#AC3841'; VIOLET='#77498B'; LINE='#B5C7C9'
MINT='#DCF1EB'; PEACH='#FDE8D4'; SKY='#E4ECFB'; PINK='#FBE3E2'; GRAY='#EEF2F3'
PAPER='#FAF9F4'; WHITE='#FFFFFF'; YELLOW='#F4CC78'
def num(x): return ('%.3f'%x).rstrip('0').rstrip('.') if isinstance(x,float) else str(x)
def blend(a,b,t):
    t=max(0,min(1,t))
    return '#'+''.join('%02X'%round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t)for i in (1,3,5))
def path(points):
    return 'M'+' L'.join(f'{num(x)} {num(y)}'for x,y in points)
class Canvas:
    def __init__(self,name,title,h=300,w=960):
        self.name,self.w,self.h=name,w,h
        self.a=[f'<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><title>{escape(title)}</title>',f'<rect width="{w}" height="{h}" fill="{PAPER}" rx="12"/>']
        self.add=self.a.append
    def text(self,x,y,t,size=25,c=INK,weight=500,align='middle',maxw=None,rotate=None):
        if str(t)=='': return
        tr=f' transform="rotate({rotate} {x} {y})"'if rotate else ''
        limit=f' data-w="{maxw}"'if maxw else ''
        self.add(f'<text x="{num(x)}" y="{num(y+size*.35)}" font-family="Arial, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{align}" fill="{c}"{tr}{limit}>{escape(str(t))}</text>')
    def rect(self,x,y,w,h,fill=WHITE,stroke='none',sw=1.5,r=7):
        self.add(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def dot(self,x,y,r=6,c=TEAL,stroke='none',sw=2):
        self.add(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>')
    def draw(self,d,c=INK,sw=3,dash='',fill='none'):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{dash or "none"}"/>')
    def line(self,x,y,X,Y,c=LINE,sw=2,dash=''):
        self.draw(path([(x,y),(X,Y)]),c,sw,dash)
    def arrow(self,x,y,X,Y,c=TEAL,sw=3,dash='',tip=12):
        a=math.atan2(Y-y,X-x)
        self.line(x,y,X-tip/2*math.cos(a),Y-tip/2*math.sin(a),c,sw,dash)
        self.draw(path([(X-tip*math.cos(a-.48),Y-tip*math.sin(a-.48)),(X,Y),(X-tip*math.cos(a+.48),Y-tip*math.sin(a+.48))])+' Z',c,1,'',c)
    def box(self,x,y,w,h,t,fill=MINT,c=TEAL,size=25,weight=600,stroke='none',r=8):
        self.rect(x,y,w,h,fill,stroke,1.6,r)
        if isinstance(t,(list,tuple)):lines=t
        else:lines=str(t).split('\n')
        for i,l in enumerate(lines):self.text(x+w/2,y+h/2+(i-(len(lines)-1)/2)*size*1.28,l,size,c,weight,maxw=w-8)
    def matrix(self,x,y,rows,cw=74,ch=46,colors=None,fs=24,headers=None,labels=None):
        for j,r in enumerate(rows):
            if labels:self.text(x-14,y+(j+.5)*ch,labels[j],fs,SUB,500,'end')
            for i,v in enumerate(r):
                if j==0 and headers:self.text(x+(i+.5)*cw,y-23,headers[i],fs,SUB,500,maxw=cw-1)
                bg=colors(j,i,v) if callable(colors)else colors[j][i] if colors else WHITE
                if isinstance(bg,tuple):bg,fg=bg
                else:fg=INK
                self.box(x+i*cw,y+j*ch,cw-4,ch-4,v,bg,fg,fs,500,r=4)
    def save(self):
        (OUT/(self.name+'.svg')).write_text('\n'.join(self.a+['</svg>'])+'\n',encoding='utf-8')
class Plot:
    def __init__(self,c,frame,bounds,xt,yt,xlabel='',ylabel=''):
        self.c,self.box,self.bounds=c,frame,bounds
        x,y,w,h=frame
        for i in yt:
            val,lab=i if isinstance(i,tuple) else (i,i)
            Y=self.xy(0,val)[1]
            c.line(x,Y,x+w,Y,'#D8E1E0',1.7)
            c.text(x-13,Y,lab,22,SUB,500,'end')
        for i in xt:
            val,lab=i if isinstance(i,tuple) else (i,i)
            X=self.xy(val,0)[0]
            c.line(X,y+h,X,y+h+6,SUB)
            c.text(X,y+h+25,lab,22,SUB)
        c.line(x,y,x,y+h,SUB);c.line(x,y+h,x+w,y+h,SUB)
        if xlabel:c.text(x+w/2,y+h+62,xlabel,23,INK)
        if ylabel:c.text(x,y-28,ylabel,23,INK,600,'start')
    def xy(self,a,b):
        x,y,w,h=self.box;l,r,m,M=self.bounds
        return (x+(a-l)/(r-l)*w,y+h-(b-m)/(M-m)*h)
    def curve(self,pts,c=TEAL,sw=4.5,dash=''):self.c.draw(path([self.xy(a,b)for a,b in pts]),c,sw,dash)
    def func(self,f,start,end,c=TEAL,sw=4.5,dash=''):
        pts=[]
        for i in range(401):
            a=start+(end-start)*i/400;b=f(a)
            if self.bounds[2]<=b<=self.bounds[3]:pts.append((a,b))
            elif pts:
                self.curve(pts,c,sw,dash);pts=[]
        if pts:self.curve(pts,c,sw,dash)
    def pt(self,a,b,t=None,dx=8,dy=-23,clr=ORANGE,anchor='middle'):
        x,y=self.xy(a,b);self.c.dot(x,y,7,clr,WHITE,2)
        if t is not None:self.c.text(x+dx,y+dy,t,23,clr,600,anchor)
def flow(name,title,nodes,arrows=None,h=230):
    c=Canvas(name,title,h);n=len(nodes);w=(900-52*(n-1))/n
    for i,(label,detail)in enumerate(nodes):
        x=30+i*(w+52)
        c.box(x,37,w,66,label,[MINT,SKY,PEACH,GRAY][i%4],[TEAL,BLUE,ORANGE,INK][i%4],26)
        if i<n-1:c.arrow(x+w+5,70,x+w+46,70,SUB)
        for j,s in enumerate(detail.split('\n')):c.text(x+w/2,141+j*34,s,22,SUB,500,maxw=w+26)
    if arrows:c.text(480,h-26,arrows,23,TEAL,600)
    c.save()

def chapter01():
    c=Canvas('01-1','同一末字和不同长度的上文',255)
    for x,t in [(200,'完整片段的末五字'),(488,'取末字'),(675,'取末两字'),(866,'原文后继')]:
        c.text(x,38,t,23,SUB)
    for i,row in enumerate(['民行使国家权','有受教育的权']):
        row=row[-5:]
        y=74+i*88
        for j,ch in enumerate(row):c.box(33+j*69,y,62,58,ch,[GRAY,GRAY,GRAY,PEACH,MINT][j],ORANGE if j==3 else TEAL if j==4 else INK,28)
        c.arrow(389,y+29,427,y+29,SUB)
        c.box(443,y,90,58,'权',MINT,TEAL,27)
        c.text(577,y+29,'或',22,SUB)
        c.box(612,y,60,58,row[-2],PEACH,ORANGE,28);c.box(678,y,60,58,'权',MINT,TEAL,28)
        c.box(810,y,112,58,['力','利'][i],SKY,BLUE,28)
    c.save()
    c=Canvas('01-2','改变样本空间后的相对频率',244)
    for j,(label,n,vals)in enumerate([('全部后继',96,[28,11,57]),('两个候选',39,[28,11])]):
        x=209;y=29+j*107
        c.text(29,y+14,label,25,INK,600,'start');c.text(29,y+51,'共 '+str(n)+' 处',23,SUB,500,'start')
        for i,k in enumerate(vals):
            w=715*k/n
            c.box(x,y,w-3,62,['利','力','其余'][i]+' '+str(k),[TEAL,ORANGE,GRAY][i],WHITE if i<2 else INK,22,r=4)
            c.text(x+w/2,y+82,f'{k/n:.1%}',22,[TEAL,ORANGE,SUB][i],600)
            x+=w
    c.save()
    c=Canvas('01-3','二元和三元语言模型的后继分布',250)
    for i,(model,prefix,n,a,b) in enumerate([('二元','权',96,28,11),('三元','的权',26,20,0),('三元','家权',10,0,10)]):
        y=53+63*i
        c.text(78,y+28,model,23,SUB)
        c.box(152,y+3,102,49,prefix,MINT,TEAL,25)
        for j,k in enumerate([a,b,n-a-b]):
            x=310+217*j
            c.rect(x,y+6,160,14,'#DDE4E3',r=3)
            if k:c.rect(x,y+6,160*k/n,14,[TEAL,ORANGE,BLUE][j],r=3)
            c.text(x+80,y+40,str(k)+' / '+str(n),22,INK,600)
    for x,t in [(78,'模型'),(202,'上文'),(390,'利'),(607,'力'),(824,'其余字符')]:c.text(x,26,t,22,SUB)
    c.save()
    c=Canvas('01-4','负对数函数',352)
    p=Plot(c,(82,55,817,220),(0,1,0,5),[0,.2,.4,.6,.8,1],[0,1,2,3,4,5],'真答案的概率','单次损失（纳特）')
    p.func(lambda t:-math.log(t),.0068,1)
    p.pt(.01,-math.log(.01),'0.01 对应 4.605',31,-3,ORANGE,'start')
    p.pt(.25,-math.log(.25),'0.25 对应 1.386',24,-24,ORANGE,'start')
    p.pt(.75,-math.log(.75),'0.75 对应 0.288',0,-35,TEAL)
    c.save()
    c=Canvas('01-5','二分类交叉熵的最低点',331)
    p=Plot(c,(74,56,831,197),(0,1,0,2.7),[0,.25,.5,.75,1],[0,.5,1,1.5,2,2.5],'后继为“利”的概率 q','平均损失（纳特）')
    f=lambda q:-(28*math.log(q)+11*math.log(1-q))/39
    p.func(f,.01,.99995)
    c.line(*p.xy(28/39,0),*p.xy(28/39,f(28/39)),ORANGE,2,'5 5')
    p.pt(28/39,f(28/39),'最低点  (0.718, 0.595)',-48,-40)
    p.pt(.25,f(.25),'增大 q，损失减小',15,-33,TEAL)
    c.save()

def chapter02():
    c=Canvas('02-1','国家权力的编码',268)
    for i,t in enumerate(['12 个字节','4 个字符','2 个词元']):c.text(84,52+83*i,t,23,INK,600)
    for i,ch in enumerate('国家权力'):
        x=177+i*190
        c.box(x,22,182,58,ch.encode().hex(' ').upper(),GRAY,SUB,23)
        c.box(x,104,182,58,ch,SKY,BLUE,27)
    for i,t in enumerate(['国家    99599','权力    105430']):c.box(177+i*380,186,372,58,t,MINT,TEAL,26)
    c.save()
    c=Canvas('02-2','用七个短语实例学习合并次序',338)
    for i,t in enumerate(['初始切分','合并“国家”','合并“权力”']):
        c.text(221+i*288,36,t,24,INK,650)
    for j,(s,n)in enumerate([('国家权力',3),('国家机关',2),('权力机关',1),('公民权利',1)]):
        y=74+j*65;c.text(41,y+22,'× '+str(n),23,SUB)
        for i,seq in enumerate([s,s.replace('国家','A'),s.replace('国家','A').replace('权力','B')]):
            x=109+288*i
            for ch in seq:
                t={'A':'国家','B':'权力'}.get(ch,ch);w=len(t)*57
                c.box(x,y,w-4,46,t,MINT if ch=='A' else PEACH if ch=='B' else GRAY,TEAL if ch=='A' else ORANGE if ch=='B' else SUB,23,r=4);x+=w
            if i<2:c.arrow(x+10,y+23,x+44,y+23,SUB,2)
    c.save()
    c=Canvas('02-3','两条路径解码为同一文本',252)
    for j,title in enumerate(['先编码前缀，再追加','直接编码完整文本']):
        y=26+j*111;c.text(22,y+39,title,23,INK,600,'start')
        c.box(248,y,155,78,['国家','99599'],MINT,TEAL,23)
        if j:c.box(417,y,314,78,['权力','105430'],PEACH,ORANGE,23,600,ORANGE)
        else:
            c.box(417,y,150,78,['权','40981'],PEACH,ORANGE,23,600,ORANGE)
            c.box(581,y,150,78,['力','47534'],PEACH,ORANGE,23,600,ORANGE)
        c.arrow(748,y+39,797,y+39);c.text(871,y+39,'国家权力',25,TEAL,650)
    c.save()
    c=Canvas('02-4','独热向量左乘嵌入矩阵',304)
    c.text(174,40,'独热向量',24,SUB);c.text(546,40,'嵌入矩阵 E',24,SUB);c.text(819,40,'词元向量',24,SUB)
    c.matrix(35,154,[[0,1,0,0]],70,57,lambda j,i,v:MINT if v else GRAY,25)
    c.text(354,182,'×',32,INK)
    c.matrix(474,78,[[2,1],[1,2],[1,1],[2,0]],75,52,lambda j,i,v:(MINT,TEAL) if j==1 else WHITE,25,labels=['国家','公民','法律','部门'])
    c.text(672,182,'=',32,INK);c.matrix(745,154,[[1,2]],75,57,lambda j,i,v:(MINT,TEAL),25)
    c.save()
    c=Canvas('02-5','向量方向与投影',326)
    for i in range(5):
        c.line(78,270-i*54,379,270-i*54,'#D9E0E0',1.5)
        c.text(55,270-i*54,i,21,SUB)
    for i in range(1,5):
        c.line(78+69*i,270,78+69*i,42,'#D9E0E0',1.5);c.text(78+i*69,296,i,21,SUB)
    c.arrow(78,270,397,270,INK,2);c.arrow(78,270,78,23,INK,2)
    c.line(285,54,285,270,ORANGE,2,'6 6');c.arrow(78,270,285,54,ORANGE,4)
    c.text(297,31,'c = (3, 4)',23,ORANGE)
    c.arrow(78,270,216,270,BLUE,7,tip=16);c.arrow(78,270,147,270,TEAL,6,tip=15)
    c.text(133,238,'a',26,TEAL,700);c.text(215,238,'b',26,BLUE,700)
    c.line(445,33,445,292)
    for i,(t,color,widths)in enumerate([('与 a 的内积',INK,(2/3,1)),('与 a 的余弦相似度',INK,(1,.6))]):
        y=40+i*142;c.text(502,y,t,24,color,600,'start')
        for j,r in enumerate(widths):
            cl=BLUE if not j else ORANGE;Y=y+39+j*41
            c.text(512,Y,'bc'[j],23,cl);c.rect(541,Y-11,290*r,22,cl,r=4);c.text(557+290*r,Y,([2,3]if not i else[1,.6])[j],23,cl,600,'start')
    c.save()
    c=Canvas('02-6','行向量乘输出矩阵',256)
    c.text(128,47,'上文 h',24,SUB);c.text(438,33,'输出矩阵 W',24,SUB);c.text(806,33,'分数 z',24,SUB)
    c.matrix(43,132,[[2,1]],87,62,lambda j,i,v:MINT,26);c.text(256,163,'×',30)
    colors=[MINT,SKY,PEACH]
    c.matrix(300,103,[[1,0,-1],[0,1,1]],93,62,lambda j,i,v:colors[i],26,['力','利','限'])
    c.text(621,163,'=',30);c.matrix(665,132,[[2,1,-1]],93,62,lambda j,i,v:colors[i],26,['力','利','限'])
    c.save()

def chapter03():
    c=Canvas('03-1','逐位置的预测目标',264)
    for j,t in enumerate(['模型输入','训练目标']):c.text(86,64+135*j,t,25,INK,600)
    for i,t in enumerate(['句首','人民','行使','国家','权力','结束']):
        x=167+154*i
        if i<5:
            c.box(x,35,141,58,t,GRAY if i==0 else MINT,SUB if i==0 else TEAL)
            c.arrow(x+70,104,x+70,159)
        if i>0:c.box(x-154,170,141,58,t,GRAY if i==5 else PEACH,SUB if i==5 else ORANGE)
    c.save()
    c=Canvas('03-2','梯度下降的步长',341)
    p=Plot(c,(66,55,533,210),(0,4,0,4),[0,1,2,3,4],[0,1,2,3,4],'参数 w','损失')
    p.func(lambda x:(x-2)**2,0,4)
    p.pt(1,1,'起点',-26,-36,INK);p.pt(2,0,'',0,0,TEAL);p.pt(3.5,2.25,None,clr=ORANGE)
    c.arrow(*p.xy(1,.75),*p.xy(2,.75),TEAL,3)
    c.arrow(*p.xy(1,1.68),*p.xy(3.5,1.68),ORANGE,3)
    for i,(t,v,co)in enumerate([('学习率 0.5','到达 w = 2，损失为 0',TEAL),('学习率 1.25','到达 w = 3.5，损失为 2.25',ORANGE)]):
        c.text(645,88+106*i,t,26,co,650,'start');c.text(645,130+106*i,v,22,SUB,500,'start')
    c.save()
    c=Canvas('03-3','交叉熵的梯度',245)
    for j,(label,t)in enumerate([('预测概率 p',['0.7054','0.2595','0.0351']),('独热标签',['1','0','0']),('分数梯度 g',['−0.2946','0.2595','0.0351'])]):
        x=26+319*j;c.text(x+126,31,label,23,INK,650)
        for i,k in enumerate(t):
            y=61+58*i;c.text(x+30,y+22,['力','利','限'][i],23,SUB)
            c.box(x+62,y,175,46,k,[MINT,SKY,PEACH][j],[TEAL,BLUE,ORANGE][j],24)
        if j<2:c.text(x+278,139,'−='[j],31,INK)
    c.save()
    c=Canvas('03-4','线性映射的反向传播',239)
    for x,t,l in [(35,'输入 h','1 × d'),(368,'分数 z','1 × V'),(703,'梯度 g','1 × V')]:
        c.box(x,28,220,61,t);c.text(x+110,116,l,21,SUB)
    c.arrow(264,59,359,59);c.arrow(694,59,598,59,ORANGE)
    c.text(311,30,'乘 W',21,TEAL);c.text(644,30,'反传',21,ORANGE)
    c.box(44,153,397,59,'输入梯度    gWᵀ        1 × d',SKY,BLUE,24)
    c.box(521,153,396,59,'参数梯度    hᵀg        d × V',PEACH,ORANGE,24)
    c.save()
    c=Canvas('03-5','中心差分误差随步长变化',336)
    vals=json.loads((ROOT/'labs/results/gradients.json').read_text())['errors']
    p=Plot(c,(100,57,810,200),(-13,-1,-12,-2),[-13,-11,-9,-7,-5,-3,-1],[-12,-10,-8,-6,-4,-2],'步长的常用对数','最大绝对误差的常用对数')
    xy=[(-int(k),math.log10(v))for k,v in vals.items()]
    p.curve(xy)
    for x,y in xy:c.dot(*p.xy(x,y),5,TEAL)
    p.pt(-5,xy[4][1],'步长 0.00001',-34,-66,ORANGE,'end')
    c.line(*p.xy(-5,-10.8),*p.xy(-5.55,-9.0),ORANGE,1.6,'4 5')
    c.save()

def chapter04():
    c=Canvas('04-1','从两个词元到条件概率',273)
    for j,word in enumerate(['国家','权力']):
        y=53+104*j
        c.box(34,y,111,58,word)
        c.arrow(153,y+29,193,y+29)
        for i in range(2):c.box(204+i*61,y,56,58,['2','1','1','0'][j*2+i],SKY if not j else PEACH,INK)
        c.arrow(331,y+29,386,131+j*12,SUB)
    for i,num in enumerate(['2','1','1','0']):c.box(400,27+i*56,75,49,num,PEACH if i>1 else SKY,INK)
    c.text(548,84,'仿射变换',22,SUB);c.arrow(488,138,609,138);c.text(548,191,'激活函数',22,SUB)
    for i in range(3):c.dot(653,60+76*i,20,TEAL)
    c.text(653,260,'',21);c.arrow(692,138,789,138)
    c.text(744,87,'输出层',22,SUB)
    for i,x in enumerate([.95,.72,.2,.12,.45]):c.rect(803,48+i*40,119*x,23,ORANGE if i==0 else SEA)
    c.save()
    c=Canvas('04-2','异或分类与非线性变换',317)
    for j,t in enumerate(['原始坐标 (x, n)','变换后的坐标 (r₁, r₂)']):
        dx=480*j;c.text(237+dx,32,t,24,INK,650)
        c.arrow(105+dx,254,398+dx,254,SUB,2);c.arrow(105+dx,254,105+dx,58,SUB,2)
        c.text(87+dx,270,'0',21,SUB);c.text(334+dx,280,'1',21,SUB);c.text(82+dx,93,'1',21,SUB)
        if j:
            c.line(105+dx,173.5,219.5+dx,254,INK,3,'7 6');c.text(322+dx,135,'允许',22,TEAL)
            c.text(183+dx,103,'允许',22,TEAL)
            c.text(145+dx,282,'两点重合',21,ORANGE,500,'start')
        else:
            c.line(105,254,334,93,ORANGE,2,'5 6');c.line(105,93,334,254,TEAL,2,'5 6')
            c.text(331,67,'禁止',22,ORANGE);c.text(164,92,'允许',22,TEAL)
            c.text(150,275,'禁止',22,ORANGE);c.text(343,223,'允许',22,TEAL)
        for a,b in [(0,0),(1,0),(0,1)]+([] if j else [(1,1)]):
            if a==b:c.rect(105+dx-10+229*a,254-10-b*161,20,20,ORANGE,r=2)
            else:c.dot(105+dx+229*a,254-b*161,11,TEAL,WHITE)
    c.line(474,34,474,278)
    c.save()
    c=Canvas('04-3','循环状态与位置之间的依赖',282)
    c.box(19,105,100,58,'h₀ = 0',GRAY,SUB,23)
    for i in range(4):
        x=209+i*204
        c.arrow(x-83,134,x-9,134)
        c.text(x-46,108,'R',22,TEAL)
        c.box(x,105,109,58,'h'+'₁₂₃₄'[i],MINT,TEAL)
        c.box(x,212,109,50,'x'+'₁₂₃₄'[i],SKY,BLUE,24)
        c.arrow(x+54,207,x+54,168,BLUE);c.text(x+80,189,'U',22,BLUE)
        c.arrow(x+54,98,x+54,54,ORANGE)
        c.text(x+54,28,'预测第 '+str(i+2)+' 项',22,ORANGE)
    c.save()
    c=Canvas('04-4','梯度沿时间方向的放大与衰减',335)
    p=Plot(c,(112,56,631,198),(0,30,-3,3),[0,5,10,15,20,25,30],[(-3,'0.001'),(-2,'0.01'),(-1,'0.1'),(0,'1'),(1,'10'),(2,'100'),(3,'1000')],'间隔步数','乘积的绝对值')
    for v,col,dsh in [(1.2,ORANGE,''),(1,BLUE,'7 6'),(.8,TEAL,'')]:
        p.func(lambda x:math.log10(v)*x,0,30,col,4,dsh)
        c.text(768,p.xy(30,math.log10(v)*30)[1],f'每步 × {v}',22,col,600,'start')
    c.save()
    c=Canvas('04-5','长短期记忆的直接路径和门控过程',322)
    c.box(22,44,128,54,'旧记忆',MINT,TEAL,23);c.arrow(160,71,280,71)
    c.box(254,164,120,60,'遗忘门',PEACH,ORANGE,23)
    c.dot(313,71,27,TEAL);c.text(313,70,'×',30,WHITE,650)
    c.arrow(313,154,313,106,ORANGE)
    c.box(387,164,118,60,'输入门',PEACH,ORANGE,23)
    c.box(526,164,117,60,'候选值',SKY,BLUE,23)
    c.dot(515,123,21,INK);c.text(515,122,'×',24,WHITE)
    c.arrow(448,154,487,130,ORANGE);c.arrow(584,154,542,130,BLUE)
    c.arrow(344,71,479,71);c.dot(515,71,24,TEAL);c.text(515,70,'+',26,WHITE)
    c.arrow(515,102,515,94,INK,2,tip=7);c.arrow(545,71,778,71);c.box(791,44,142,54,'新记忆',MINT,TEAL,23)
    c.box(660,164,115,60,'输出门',PEACH,ORANGE,23)
    c.line(863,98,863,139,TEAL);c.arrow(863,139,863,163,TEAL);c.text(815,130,'tanh',22,TEAL)
    c.dot(863,194,24,TEAL);c.text(863,194,'×',26,WHITE)
    c.arrow(785,194,832,194,ORANGE);c.arrow(863,225,863,257);c.text(863,282,'新隐藏状态',22,INK,600)
    c.box(252,262,523,44,'上一隐藏状态与本步输入',GRAY,SUB,22)
    for x in [313,448,584,718]:c.arrow(x,258,x,231,SUB,2,tip=9)
    c.text(26,179,'逐坐标相乘',22,SUB,500,'start');c.text(26,217,'逐坐标相加',22,SUB,500,'start')
    c.text(178,179,'×',26,TEAL,600);c.text(178,217,'+',25,TEAL,600)
    c.save()
    c=Canvas('04-6','编码器与解码器的两种连接方式',316)
    for j in range(2):
        y=27+j*150
        c.text(96,y+47,['最终状态','注意力'][j],23,INK,650)
        for i in range(4):
            x=200+i*91;c.box(x,y+18,69,59,'h'+'₁₂₃₄'[i],MINT,TEAL,24)
            if i<3:c.arrow(x+71,y+47,x+88,y+47,SUB,2,tip=8)
            if j:
                c.draw(f'M{x+34} {y+77} Q{x+38} {y+126} 623 {y+76}',[LINE,ORANGE,TEAL,LINE][i],[2,5,3,2][i])
        if j:
            c.box(590,y+15,95,65,'加权和',PEACH,ORANGE,23);c.arrow(692,y+48,749,y+48,ORANGE)
        else:c.arrow(552,y+48,749,y+48,TEAL)
        c.box(759,y+18,171,59,'解码器',SKY,BLUE,25)
        c.text(843,y+105,['初始化状态','逐步更新'][j],22,SUB)
    c.line(34,157,918,157)
    c.save()

def chapter05():
    c=Canvas('05-1','自注意力的数据流',344)
    c.box(20,132,122,75,['输入 H','T × d'],GRAY,INK,23)
    for i,(n,l) in enumerate([('查询 Q','T × dₖ'),('键 K','T × dₖ'),('值 V','T × dᵥ')]):
        y=22+i*113
        c.arrow(152,163+i*7,236,y+37,SUB)
        c.box(247,y,153,74,[n,l],[MINT,SKY,PEACH][i],[TEAL,BLUE,ORANGE][i],23)
        if i<2:c.arrow(409,y+37,486,89+56*i,TEAL)
    c.box(496,58,228,113,['缩放点积','逐行归一化','权重 A    T × T'],MINT,TEAL,24)
    c.arrow(736,115,783,115);c.box(791,71,144,89,['乘 V','T × dᵥ'],PEACH,ORANGE,24)
    c.draw('M413 285 H861 V237',ORANGE,3);c.arrow(861,237,861,170,ORANGE)
    c.text(578,258,'按对应行汇集',22,ORANGE)
    c.save()
    c=Canvas('05-2','计算第三行的加权和',276)
    for i,t in enumerate(['权重 a₃ⱼ','值 vⱼ','各自的贡献','相加后的输出']):c.text([98,314,584,839][i],37,t,23,INK,600)
    for i,(w,v,r)in enumerate([(.6652,'(2, 0)','(1.3305, 0)'),(.2447,'(0, 2)','(0, 0.4895)'),(.09,'(2, 2)','(0.1801, 0.1801)')]):
        y=72+65*i
        c.box(22,y,152,51,f'{w:.4f}',MINT,TEAL,24);c.text(201,y+26,'×',24,SUB)
        c.box(235,y,144,51,v,PEACH,ORANGE,24);c.text(418,y+26,'=',24,SUB)
        c.box(469,y,224,51,r,GRAY,INK,23)
    c.draw('M701 96 H717 V226 H701',SUB,2);c.arrow(717,161,747,161,SUB)
    c.box(754,116,183,92,['第一维  1.5105','第二维  0.6695'],SKY,BLUE,23)
    c.save()
    c=Canvas('05-3','独立同方差时的点积标准差',317)
    p=Plot(c,(86,55,630,184),(0,256,0,16),[0,16,64,128,192,256],[0,4,8,12,16],'单个头的键维度','标准差')
    p.func(math.sqrt,1,256,ORANGE);p.func(lambda t:1,1,256,TEAL,4,'8 6')
    for k in [16,64,256]:p.pt(k,math.sqrt(k))
    c.text(756,65,'未缩放',22,ORANGE,600,'start')
    c.text(756,218,'除以平方根',22,TEAL,600,'start')
    c.save()
    c=Canvas('05-4','掩码和逐行归一化',294)
    data=[[[1,0,'−1'],[0,1,0],[1,0,'−1']],[[1,'屏蔽','屏蔽'],[0,1,'屏蔽'],[1,0,'−1']],[['1','0','0'],['.269','.731','0'],['.665','.245','.090']]]
    def col(j,i,v):
        if i>j:return (GRAY,'#536773')
        return (blend('#EDF6F2',TEAL,float(v)),WHITE if float(v)>.58 else INK)
    for r,(x,t)in enumerate([(39,'分数 S'),(373,'加掩码'),(705,'权重 A')]):
        c.text(x+106,36,t,24,INK,650)
        c.matrix(x,98,data[r],74,58,col if r==2 else (lambda j,i,v:(GRAY,SUB)if v=='屏蔽'else (MINT,TEAL)),22,[1,2,3],labels=[1,2,3]if not r else None)
        if r<2:c.arrow(x+232,178,x+307,178,SUB)
    c.save()
    c=Canvas('05-5','按列拼接注意力头',309)
    for i,t in enumerate(['头 1','头 2']):
        c.text(93+168*i,40,t,23,INK,600)
        for j in range(3):
            for k in range(2):c.box(26+i*168+k*69,76+j*61,63,55,'',MINT if not i else PEACH)
    c.arrow(344,162,399,162,SUB);c.text(372,114,'拼接',21,SUB)
    for j in range(3):
        for k in range(4):c.box(420+k*57,76+j*61,52,55,'',MINT if k<2 else PEACH)
    c.text(530,40,'行数保持不变',23,INK,600)
    c.arrow(657,162,760,162,SUB);c.text(707,114,'乘 Wₒ',21,SUB)
    for j in range(3):
        for k in range(3):c.box(775+k*56,76+j*61,52,55,'',SKY)
    c.text(855,40,'输出',23,INK,600)
    for x,t in [(93,'3 × 2'),(261,'3 × 2'),(530,'3 × 4'),(855,'3 × 3')]:c.text(x,279,t,23,SUB)
    c.save()
    c=Canvas('05-6','旋转位置与相对距离',337)
    for j in range(2):
        x=229+481*j;y=177;c.dot(x,y,102,'none',LINE,2);c.line(x-119,y,x+119,y,LINE,1.6,'5 4');c.line(x,y-118,x,y+118,LINE,1.6,'5 4')
        for t,col in [(1+3*j,TEAL),(3+3*j,ORANGE)]:
            a=t*math.pi/6;c.arrow(x,y,x+102*math.cos(a),y-102*math.sin(a),col,4)
            c.text(x+134*math.cos(a),y-130*math.sin(a),f'位置 {t}',22,col,600)
        a=(1+3*j)*math.pi/6;b=a+math.pi/3
        c.draw(path([(x+40*math.cos(a+(b-a)*i/25),y-40*math.sin(a+(b-a)*i/25))for i in range(26)]),INK,2.5)
        c.text(x,y+134,'夹角 60°，内积 0.5',23,INK,600)
    c.line(466,41,466,292)
    c.save()

def chapter06():
    c=Canvas('06-1','三种可见范围',300)
    for idx,(title,r,cl)in enumerate([('编码器自注意力',4,TEAL),('解码器自注意力',4,BLUE),('交叉注意力',3,ORANGE)]):
        x=52+320*idx;c.text(x+108,35,title,23,INK,650)
        for j in range(4):
            for i in range(r):
                on=idx!=1 or j>=i
                c.rect(x+i*55+(4-r)*27,68+j*42,49,36,cl if on else GRAY,r=3)
                if on:c.dot(x+24+i*55+(4-r)*27,86+j*42,4,WHITE)
        c.text(x+108,262,['原句内部全部可见','译文只读到当前位置','译文读取 3 个原词元'][idx],22,SUB)
    c.save()
    c=Canvas('06-2','残差前向计算与反向计算',276)
    for k in range(2):
        x=15+k*476
        c.text(x+222,31,['前向计算','反向传播'][k],24,INK,650)
        c.box(x+12,128,70,55,'X' if not k else 'gₓ',MINT,TEAL)
        c.box(x+368,128,72,55,'Y' if not k else 'gᵧ',SKY,BLUE)
        c.box(x+135,128,131,55,'F(X)' if not k else 'Jᵀ gᵧ',PEACH,ORANGE,24)
        if not k:
            c.arrow(x+86,156,x+129,156);c.arrow(x+273,156,x+295,156);c.dot(x+320,156,22,TEAL);c.text(x+320,155,'+',25,WHITE,650)
            c.arrow(x+345,156,x+363,156)
            c.draw(f'M{x+102} 156 V85 H{x+320} V111',TEAL,3);c.arrow(x+320,111,x+320,129)
        else:
            c.arrow(x+357,156,x+274,156,ORANGE);c.arrow(x+131,156,x+85,156,ORANGE)
            c.draw(f'M{x+334} 156 V85 H{x+47} V110',TEAL,3);c.arrow(x+47,110,x+47,123)
        c.text(x+226,233,['两路结果逐项相加','上游接收两路梯度之和'][k],22,SUB)
    c.line(472,31,472,247)
    c.save()
    c=Canvas('06-3','两种归一化的平移性质',258)
    for i,t in enumerate(['输入','LayerNorm','RMSNorm']):c.text(145+329*i,39,t,24,INK,650)
    for j in range(2):
        y=76+j*86
        c.box(25,y,237,62,['(1, 3)','(3, 5)'][j],GRAY,INK)
        c.arrow(270,y+31,327,y+31,SUB)
        c.box(339,y,265,62,'(−1, 1)',MINT,TEAL)
        c.box(663,y,276,62,['(0.447, 1.342)','(0.728, 1.213)'][j],PEACH,ORANGE,24)
    c.line(630,24,630,229)
    c.save()
    c=Canvas('06-4','普通前馈层与门控前馈层',292)
    c.text(240,34,'普通前馈层',24,INK,650);c.text(714,34,'门控前馈层',24,INK,650)
    c.box(25,124,70,55,'x',GRAY,INK);c.arrow(102,151,144,151)
    c.box(151,111,166,80,['投影后激活','宽度 f'],MINT,TEAL,23)
    c.arrow(326,151,366,151);c.box(372,124,73,55,'输出',SKY,BLUE,23)
    c.line(472,31,472,266)
    c.box(488,124,54,55,'x',GRAY,INK);c.arrow(550,151,592,103);c.arrow(550,151,592,205)
    for i,t in enumerate(['投影与门控','线性投影']):
        c.box(599,76+102*i,146,58,t,MINT if not i else PEACH,TEAL if not i else ORANGE,23)
        c.arrow(750,105+102*i,783,144+21*i,SUB)
    c.dot(810,155,21,TEAL);c.text(810,154,'×',24,WHITE,650)
    c.arrow(835,155,859,155);c.box(865,128,78,55,'输出',SKY,BLUE,23)
    c.text(234,252,'两个矩阵',22,SUB);c.text(722,263,'三个矩阵',22,SUB)
    c.save()
    c=Canvas('06-5','预归一化层的两条残差路径',272)
    for i,t in enumerate(['输入','中间表示','层输出']):
        x=[46,468,903][i];c.text(x,152,['X','U','Y'][i],28,INK,700);c.text(x,203,t,21,SUB)
    for i,t in enumerate(['注意力','前馈网络']):
        x=66+435*i;c.arrow(x,152,x+36,152)
        c.box(x+40,123,113,58,'归一化',MINT,TEAL,23);c.arrow(x+157,152,x+181,152)
        c.box(x+185,123,121,58,t,PEACH,ORANGE,23);c.arrow(x+311,152,x+333,152)
        c.dot(x+358,152,22,TEAL);c.text(x+358,151,'+',26,WHITE,650)
        c.draw(f'M{x+12} 150 V55 H{x+358} V90',TEAL,3);c.arrow(x+358,89,x+358,122)
        c.text(x+181,31,'保留输入',21,TEAL)
    c.arrow(448,152,454,152,tip=6);c.arrow(883,152,889,152,tip=6)
    c.text(480,245,'每次相加的两项均为 B × T × d',22,SUB)
    c.save()
    c=Canvas('06-6','相同起点与相同当前词元',264)
    for i,seq in enumerate([[0,4,5,6,7,1],[0,8,9,6,10,1]]):
        y=75+i*78;c.text(68,y+27,['序列甲','序列乙'][i],23,SUB)
        for j,v in enumerate(seq):
            x=155+j*135
            c.box(x,y,101,54,v,[GRAY,PEACH,MINT,GRAY,SKY,GRAY][j],[INK,ORANGE,TEAL,INK,BLUE,INK][j],26)
            if j<5:c.arrow(x+106,y+27,x+129,y+27,SUB,2,tip=9)
    for i,(x,t) in enumerate([(268,'前缀相同，目标不同'),(679,'当前相同，历史不同')]):
        c.text(x,33,t,22,[ORANGE,BLUE][i],600);c.line(x,55,x,209,[ORANGE,BLUE][i],2,'4 4')
    c.text(479,234,'0 表示句首，1 表示结束',21,SUB)
    c.save()
def chapter07():
    c=Canvas('07-1','迁移时可以选择更新哪些参数',278)
    for i,(name,t,co,fg)in enumerate([('固定特征','预训练网络保持不变',GRAY,SUB),('继续微调','预训练网络参与更新',MINT,TEAL)]):
        y=40+i*124;c.text(89,y+33,name,24,INK,650)
        c.box(182,y,102,62,'文本',GRAY,SUB,22);c.arrow(291,y+31,347,y+31)
        c.box(356,y,283,62,t,co,fg,22);c.arrow(647,y+31,706,y+31)
        c.box(716,y,201,62,'训练分类器',MINT,TEAL,23)
        if i:c.draw('M814 234 V254 H494 V244',ORANGE,2);c.arrow(494,246,494,232,ORANGE,2,tip=8)
    c.save()
    c=Canvas('07-2','因果模型分类读出位置',252)
    for j,label in enumerate(['在“行”处','在句末']):
        y=35+j*106;c.text(92,y+27,label,23,INK,650)
        for i,s in enumerate(['该','行','缩进','两个','字符','句末符']):
            ok=i<=1 or j;c.box(184+122*i,y,109,56,s,MINT if ok else GRAY,TEAL if ok else SUB,24)
        x=184+(5 if j else 1)*122+54
        c.arrow(x,y+90,x,y+62,ORANGE)
        c.text(x-20,y+78,'读取',21,ORANGE,600,'end')
    c.save()
    c=Canvas('07-3','选中为目标和替换为掩码符的差别',275)
    c.text(32,33,'1 000 个候选位置',23,INK,650,'start')
    c.box(31,65,754,52,'未选中  850',GRAY,SUB,24)
    c.box(791,65,137,52,'选中 150',TEAL,WHITE,23)
    c.line(793,124,33,171,TEAL,1.8,'5 5');c.line(926,124,926,171,TEAL,1.8,'5 5')
    c.box(31,180,707,54,'掩码符  120',MINT,TEAL,23)
    c.box(743,180,89,54,'15',PEACH,ORANGE,23);c.box(838,180,90,54,'15',SKY,BLUE,23)
    c.text(785,253,'随机',21,ORANGE);c.text(884,253,'原样',21,BLUE)
    c.save()
    c=Canvas('07-4','占位符与缺失片段',272)
    for j,t in enumerate(['原文','模型输入','目标序列']):
        y=25+85*j;c.text(88,y+26,t,23,INK,650)
        for i,v in enumerate([['报告会','改在','周五','下午','举行'],['占位符甲','改在','占位符乙','下午','举行'],['占位符甲','报告会','占位符乙','周五','末尾占位符']][j]):
            a=1 if v in ['报告会','占位符甲']else 2 if v in ['周五','占位符乙']else 0
            c.box(174+i*152,y,145,53,v,[GRAY,MINT,PEACH][a],[SUB,TEAL,ORANGE][a],23)
    c.save()
    c=Canvas('07-5','示例排列与标签对应关系的联合影响',288)
    a=json.loads((ROOT/'labs/results/context.json').read_text())
    c.text(87,32,'示例顺序',23,SUB)
    for i,(p,t)in enumerate([('0123','1  2  3  4'),('0213','1  3  2  4'),('1032','2  1  4  3'),('1302','2  4  1  3')]):
        c.text(267+182*i,32,t,23,INK,600)
        for j,o in enumerate(['AB','BA']):
            b=[r for r in a if r['permutation']==p and r['order']==o];n=sum(u['expected']==u['chosen']for u in b)
            c.box(185+182*i,65+91*j,166,81,[str(n)+' / 4',' '.join(u['chosen']for u in b)],{2:GRAY,3:MINT,4:TEAL}[n],WHITE if n==4 else INK,23)
    for i,t in enumerate(['原标签','交换标签']):c.text(87,106+91*i,t,23,INK,650)
    c.text(480,262,'各格第二行按表中查询的次序列出实际预测',21,SUB)
    c.save()
    c=Canvas('07-6','评分规则改变观测曲线',346)
    p=Plot(c,(97,55,710,204),(.5,1,0,1),[.5,.6,.7,.8,.9,1],[0,.25,.5,.75,1],'独立步骤的单步正确率','预期得分')
    p.func(lambda p:p,.5,1,TEAL);p.func(lambda p:p**20,.5,1,ORANGE)
    for q in [.8,.9,.99]:p.pt(q,q**20,None)
    c.text(400,84,'按步骤计分',23,TEAL,650);c.text(600,181,'全对才得分',23,ORANGE,650)
    c.text(836,99,'单步',22,TEAL,600,'start');c.text(836,146,'20 步',22,ORANGE,600,'start')
    c.save()

def chapter08():
    c=Canvas('08-1','先划分来源，再生成训练块',251)
    for j,t in enumerate(['原文 A','转载 A′','原文 B']):
        y=22+j*76;c.box(19,y,141,55,t,SKY if j<2 else PEACH,BLUE if j<2 else ORANGE,23)
        c.arrow(166,y+27,267,[64,106,200][j],SUB)
    c.box(278,39,149,91,['同组','保留一份'],MINT,TEAL,24);c.box(278,173,149,55,'独立来源',PEACH,ORANGE,23)
    for j in range(2):
        y=83+117*j;c.arrow(437,y,523,y,SUB)
        c.box(534,y-27,135,55,['训练集','验证集'][j],[MINT,PEACH][j],[TEAL,ORANGE][j],24)
        c.arrow(681,y,730,y,SUB)
        for k in range([4,3][j]):c.rect(744+49*k,y-27,42,55,[TEAL,ORANGE][j],r=4)
    c.text(839,26,'分别分块',22,SUB)
    c.save()
    c=Canvas('08-2','按文档与按词元抽样',248)
    for i,(title,u,v)in enumerate([('文档长度','100','900'),('均匀抽词元','10%','90%'),('均匀抽文档','50%','50%')]):
        y=21+i*76;c.text(103,y+25,title,24,INK,600)
        w=70 if i<2 else 350
        c.box(215,y,w,51,u,TEAL,WHITE,22);c.box(220+w,y,700-w,51,v,SKY,BLUE,23)
    c.save()
    c=Canvas('08-3','小型字符模型的训练曲线',382)
    d=json.loads((ROOT/'labs/results/train.json').read_text())
    x=Plot(c,(59,58,353,210),(0,12,1,7),[0,3,6,9,12],[1,3,5,7],'训练轮次','平均损失（纳特）')
    for j,cl in enumerate([TEAL,ORANGE]):
        x.curve([(i,sum(a['history'][i][1+j] for a in d)/3)for i in range(13)],cl,4)
    c.text(139,353,'训练集',22,TEAL,650);c.text(332,353,'验证集',22,ORANGE,650)
    y=Plot(c,(537,58,367,210),(5,12,3.07,3.36),[5,7,9,12],[3.1,3.2,3.3],'训练轮次','各次运行的验证损失（纳特）')
    y.curve([(5,d[0]['bigram'][1]),(12,d[0]['bigram'][1])],INK,2,'5 5')
    for j,r in enumerate(d):
        pts=[(i,v)for i,t,v in r['history']if i>=5]
        col=[TEAL,ORANGE,BLUE][j];y.curve(pts,col,3)
        for t,v in pts:c.dot(*y.xy(t,v),4,col)
        c.text(585+j*137,353,'种子 '+str(r['seed']),21,col,600)
    y.c.text(646,92,'二元模型 3.186',21,INK);y.c.line(610,111,*y.xy(6.3,3.186),INK,1.5)
    c.save()
    c=Canvas('08-4','数据、张量与流水线并行',337)
    for r,t in enumerate(['数据并行','张量并行','流水线并行']):
        x=14+r*317;c.text(x+146,38,t,24,INK,650)
        for j in range(4):
            for i in range(4):
                col=[MINT,SKY,PEACH,'#EDE4F1'][i if r==2 else j];fg=[TEAL,BLUE,ORANGE,VIOLET][i if r==2 else j]
                c.box(x+8+i*70,82+j*47,65,42,str(1+(i if r==2 else j)),col,fg,22,r=3)
        c.text(x+147,289,['各行处理不同样本','各行保存矩阵分片','各列承担连续层'][r],22,SUB)
    c.text(480,321,'数字表示设备编号',20,SUB)
    c.save()

def chapter09():
    c=Canvas('09-1','局部最优和序列最优',307)
    c.box(34,122,117,58,'起点',GRAY,INK)
    for j,t in enumerate(['甲','乙']):
        y=80+147*j;cl=[ORANGE,TEAL][j];f=[PEACH,MINT][j]
        c.arrow(160,152,322,y,cl);c.text(233,85+129*j,['0.60','0.40'][j],23,cl,600)
        c.box(336,y-24,95,48,t,f,cl,23)
        for k in range(2):
            Y=y-32+64*k;c.arrow(441,y,610,Y,cl);c.text(516,Y-10+24*k,[['0.51','0.49'],['0.90','0.10']][j][k],22,cl)
            c.box(623,Y-25,135,50,[['0.306','0.294'],['0.360','0.040']][j][k],f,cl,24)
            if not k:c.text(854,Y,['贪心结果','最大概率'][j],23,cl,650)
    c.save()
    c=Canvas('09-2','温度改变概率分布',283)
    for j,t in enumerate([.5,1,2]):
        probs=[x**(1/t) for x in (.5,.25,.15,.07,.03)]
        x=29+316*j
        c.text(x+132,33,'温度 '+str(t),24,INK,650)
        for k,u in enumerate(probs):
            u=u/sum(probs);X=x+51*k;h=198*u
            c.rect(X,213-h,39,h,[ORANGE,TEAL,BLUE,VIOLET,SUB][k],r=2)
            c.text(X+19,241,'甲乙丙丁戊'[k],21,SUB)
            if k==0:c.text(X+32,192-h,f'{u:.3f}',20,ORANGE,600)
        c.line(x,214,x+250,214)
    c.save()
    c=Canvas('09-3','核采样的保留数量',267)
    for j,p in enumerate([[.85,.07,.04,.03,.01],[.3,.22,.2,.18,.1]]):
        c.text(92,80+108*j,['保留 1 项','保留 4 项'][j],22,INK,600)
        x=185
        for k,v in enumerate(p):
            width=729*v;cl=TEAL if (not j and k==0)or (j and k<4)else '#C7D5D6'
            c.rect(x,56+108*j,width-2,53,cl,r=3)
            if v>=.1:c.text(x+width/2,82+108*j,str(v),22,WHITE if cl==TEAL else INK,600)
            x+=width
        c.line(185,118+108*j,914,118+108*j,SUB,1.4)
    for x,t in [(185,'0'),(914,'1'),(768,'0.8')]:c.text(x,26,t,22,SUB)
    c.line(768,43,768,232,ORANGE,3,'5 5')
    c.save()
    c=Canvas('09-4','允许内部结点同时作为终点',304)
    c.box(22,113,105,64,'开始',GRAY,INK,22)
    for j in range(2):
        y=54+125*j
        c.arrow(132,145,226,y,SUB);c.box(236,y-24,93,52,'通退'[j],MINT,TEAL,23)
        c.arrow(343,y,422,y);c.box(430,y-24,93,52,'过回'[j],MINT,TEAL,23)
        c.arrow(477,y+32,477,y+65,ORANGE);c.text(477,y+85,'可结束',22,ORANGE,600)
    c.arrow(531,54,616,54);c.box(625,30,93,52,'复',MINT,TEAL,23)
    c.arrow(727,54,794,54);c.box(802,30,93,52,'核',MINT,TEAL,23)
    c.arrow(849,86,849,119,ORANGE);c.text(849,139,'可结束',22,ORANGE,600)
    c.text(748,229,'“通过”也能继续生成',22,TEAL,600)
    c.save()

def chapter10():
    c=Canvas('10-1','掩码与标签左移',262)
    for i,t in enumerate(['输入','预测目标','是否计分']):c.text(80,55+i*77,t,23,SUB,600)
    seq=['用户标记','问题','助手标记','答案','结束']
    for j in range(4):
        x=164+193*j
        c.box(x,27,178,53,seq[j],SKY,BLUE,24)
        c.arrow(x+88,83,x+88,99,SUB,2,tip=9)
        c.box(x,105,178,53,seq[j+1],MINT if j>=2 else GRAY,TEAL if j>=2 else SUB,24)
        c.text(x+88,207,'是' if j>=2 else '否',24,TEAL if j>=2 else SUB,600)
    c.save()
    c=Canvas('10-2','低秩适配',266)
    c.box(20,105,110,57,'输入 X',GRAY,INK,24)
    c.draw('M145 134 H170 V58 H288',SUB,2.6);c.arrow(285,58,335,58,SUB)
    c.box(342,26,276,62,'固定矩阵 W₀',GRAY,SUB,24)
    c.draw('M628 58 H766 V92',SUB,2.6);c.arrow(766,90,766,103,SUB,2.6,tip=9)
    c.draw('M170 134 V196 H204',TEAL,3);c.arrow(204,196,255,196)
    c.box(261,161,153,70,['A','d × r'],MINT,TEAL,23);c.arrow(425,196,482,196)
    c.box(491,161,153,70,['B','r × k'],MINT,TEAL,23)
    c.draw('M650 196 H766 V177',TEAL,3);c.arrow(766,178,766,162,TEAL,2.8)
    c.text(692,227,'乘 s',22,SUB);c.dot(766,133,23,TEAL);c.text(766,132,'+',27,WHITE)
    c.arrow(794,133,842,133);c.box(849,103,93,59,'输出',SKY,BLUE,23)
    c.text(483,120,'可训练分支',21,TEAL)
    c.save()
    c=Canvas('10-3','集合质量和类别选择',282)
    for j,(t,vals)in enumerate([('初始',[.01,.03,.96]),('增加合法概率',[.24,.72,.04]),('改变两项比值',[.72,.24,.04])]):
        x=198;y=28+j*73
        c.text(95,y+25,t,22,INK,600)
        for i,v in enumerate(vals):
            wid=718*v
            c.rect(x,y,wid-1,50,[TEAL,ORANGE,'#D9E0E3'][i],r=2)
            if v>.1:c.text(x+wid/2,y+25,[f'A   {v:.2f}',f'B   {v:.2f}',f'其他   {v:.2f}'][i],23,WHITE if i<2 else INK,600)
            x+=wid
    c.text(472,249,'初始分布中 A 占 0.01，B 占 0.03',22,SUB)
    c.save()
    c=Canvas('10-4','分解一次低秩适配的损失',301)
    rows=[]
    for i,key in enumerate(['lora','lora-pair']):
        h=json.loads((ROOT/f'labs/results/{key}.json').read_text())['runs'][0]['history']
        for r in ([h[0],h[-1]]if i==0 else[h[-1]]):
            p=r['dev']['full']
            rows.append((-sum(math.log(sum(v))for v in p)/4,-sum(math.log(v[k%2]/sum(v))for k,v in enumerate(p))/4))
    for j,(a,b)in enumerate(rows):
        y=32+j*73
        c.text(94,y+26,['训练前','完整词表','两个候选'][j],22,INK,600)
        x=193
        for k,v in enumerate((a,b)):
            wid=142*v;c.rect(x,y,wid,51,[TEAL,ORANGE][k],r=2)
            if wid>65:c.text(x+wid/2,y+26,f'{v:.3f}',21,WHITE,600)
            x+=wid
        c.text(max(x+16,340),y+26,f'总计 {a+b:.3f}',22,INK,600,'start')
    c.text(283,265,'进入标签集合的代价',22,TEAL,650);c.text(676,265,'集合内选对的代价',22,ORANGE,650)
    c.save()

def chapter11():
    c=Canvas('11-1','对照日期与长度',270)
    for i,t in enumerate(['简短回答','补充说明']):c.text(318+405*i,33,t,23,INK,600)
    for j,t in enumerate(['有依据','无依据']):
        y=74+96*j;c.text(88,y+38,t,23,SUB,600)
        for i in range(2):
            msg=['恢复日期未定','下周恢复'][j]
            c.box([178,522][i],y,[309,412][i],76,msg if not i else ['通知仅说明暂停举办，',msg+'。'],[MINT,PEACH][j],[TEAL,ORANGE][j],23)
    c.save()
    c=Canvas('11-2','成对比较的逻辑斯蒂曲线',340)
    p=Plot(c,(91,53,811,207),(-5,5,0,1),[-5,-3,-1,0,1,3,5],[0,.25,.5,.75,1],'甲的分数减去乙的分数','选择甲的概率')
    p.func(lambda x:1/(1+math.exp(-x)),-5,5)
    p.pt(0,.5,'同分时选甲  0.50',-124,-13,INK);p.pt(math.log(3),.75,'差为 ln 3，概率 0.75',139,19,ORANGE)
    c.save()
    c=Canvas('11-3','正负优势下的概率比裁剪',340)
    for j in range(2):
        x=75+469*j;a=1 if j==0 else -1
        p=Plot(c,(x,55,363,192),(0,2,0,2)if not j else (0,2,-2,0),[0,.5,1,1.5,2],[0,1,2]if not j else [-2,-1,0],'概率比',['优势 = 1','优势 = −1'][j])
        p.func(lambda r:r*a,0,2,LINE,3,'7 5')
        p.func(lambda r:min(r*a,min(1.2,max(.8,r))*a),0,2,[TEAL,ORANGE][j],4)
        t=1.2 if not j else .8
        p.pt(t,t*a,str(t),0,-22,[TEAL,ORANGE][j])
    c.text(480,322,'虚线为未裁剪的延长部分',20,SUB)
    c.save()
    c=Canvas('11-4','组内相对奖励',278)
    for x,t in [(92,'组别'),(399,'每个回答的奖励'),(717,'均值'),(861,'标准差')]:c.text(x,32,t,22,SUB)
    for i,n in enumerate([0,1,4]):
        y=64+67*i;c.text(93,y+24,['全错','一个对','全对'][i],23,INK,650)
        for k in range(4):c.box(191+105*k,y,96,49,int(k<n),MINT if k<n else GRAY,TEAL if k<n else SUB,24)
        c.text(717,y+24,f'{n/4:.2f}',23,INK,600);c.text(861,y+24,f'{math.sqrt(n/4*(1-n/4)):.3f}',23,ORANGE,600)
    c.save()

def chapter12():
    c=Canvas('12-1','三条解题路径',285)
    for i,t in enumerate(['直接生成','分步生成','程序计算']):
        y=27+85*i;c.text(89,y+29,t,23,INK,600)
        c.box(174,y,137,56,'513，64',GRAY,INK,23)
        if i:
            c.arrow(320,y+28,395,y+28)
            c.box(405,y,302,56,['8 × 64 还少 1 份','(513 + 63) 整除 64'][i-1],[MINT,SKY][i-1],[TEAL,BLUE][i-1],23)
        c.arrow(715 if i else 320,y+28,783,y+28);c.box(790,y,135,56,'答案',PEACH,ORANGE)
    c.save()
    c=Canvas('12-2','五个候选中选两个的全部组合',300)
    c.text(478,33,'第 1 份正确，第 2 至第 5 份都错',24,INK,600)
    import itertools
    for n,(a,b)in enumerate(itertools.combinations(range(1,6),2)):
        x=23+(n%5)*184;y=72+n//5*85
        c.rect(x,y,167,69,MINT if a==1 else GRAY)
        for i,j in enumerate([a,b]):
            c.dot(x+53+i*62,y+34,22,TEAL if j==1 else WHITE)
            c.text(x+53+i*62,y+34,j,22,WHITE if j==1 else SUB,650)
    c.text(480,264,'包含正确项的组合为 4 个，其余为 6 个',23,TEAL,600)
    c.save()
    c=Canvas('12-3','可行条件和最小性条件的交集',273)
    for x in range(6):
        v=x+6;X=341+109*x
        c.text(X+47,37,str(v),24,INK,650)
        for i,yes in enumerate([v*64>=513,(v-1)*64<513,v==9]):
            c.box(X,68+63*i,95,51,'是'if yes else '否',([MINT,SKY,PEACH][i]if yes else GRAY),([TEAL,BLUE,ORANGE][i]if yes else SUB),23)
    for i,t in enumerate(['候选批数 y','64y 至少为 513','64(y − 1) 小于 513','同时满足']):c.text(38,33+62*i,t,23,INK,600,'start')
    c.save()
    c=Canvas('12-4','DeepSeek-R1-Zero 与 DeepSeek-R1 的训练流程',300)
    c.text(36,34,'DeepSeek-R1-Zero',23,INK,650,'start')
    c.box(35,66,186,57,'预训练模型',GRAY,SUB,23)
    c.arrow(228,95,350,95);c.box(359,66,312,57,'直接进行强化学习',MINT,TEAL,23)
    c.text(36,163,'DeepSeek-R1',23,INK,650,'start')
    for j,t in enumerate(['示范微调','推理强化学习','筛选样本','监督训练','强化学习']):
        x=34+j*182;c.box(x,197,153,66,t,[SKY,MINT,PEACH,SKY,MINT][j],[BLUE,TEAL,ORANGE,BLUE,TEAL][j],21)
        if j<4:c.arrow(x+156,230,x+179,230,SUB,2,tip=8)
    c.save()

def chapter13():
    c=Canvas('13-1','招生年度和初试日期的对应关系',276)
    for x,t in [(153,'材料标题中的招生年度'),(499,'条文中的初试日期'),(820,'初试首日')]:c.text(x,34,t,23,INK,650)
    for i in range(2):
        y=78+i*94;cl=TEAL if not i else BLUE;bg=MINT if not i else SKY
        c.box(47,y,205,55,str(2026+i)+' 年',bg,cl,25);c.arrow(269,y+26,315,y+26,cl)
        c.box(331,y,335,55,['2025 年 12 月 20 至 21 日','2026 年 12 月 19 至 20 日'][i],bg,cl,23)
        c.arrow(674,y+26,716,y+26,cl)
        c.box(729,y,191,55,['2025-12-20','2026-12-19'][i],bg,cl,24)
    c.text(482,254,'两行都有“2026”，它们指向不同的时间概念。',21,SUB)
    c.save()
    c=Canvas('13-2','BM25 词频饱和曲线',326)
    p=Plot(c,(75,52,554,200),(0,12,0,2.4),[0,2,4,6,8,10,12],[0,.5,1,1.5,2.2],'词频','词频因子')
    for j,a in enumerate([.5,1,2]):
        cl=[TEAL,BLUE,ORANGE][j];p.func(lambda x:2.2*x/(x+1.2*(.25+.75*a)),0,12,cl,3.6)
        c.line(663,99+53*j,697,99+53*j,cl,4)
        c.text(710,99+53*j,['平均长度的一半','平均长度','平均长度的两倍'][j],22,cl,600,'start')
    p.curve([(0,2.2),(12,2.2)],SUB,2.4,'6 5')
    c.save()
    c=Canvas('13-3','初试日期的正文与带年份检索',336)
    data=json.loads((ROOT/'labs/results/retrieval.json').read_text())[8]
    for j,key in enumerate(['text','year']):
        x=24+j*477;c.text(x+209,28,['只检索正文','限制招生年度'][j],24,INK,650)
        for i,(doc,s)in enumerate(data[key]['ranking'][:6]):
            y=76+i*43;yy,t=doc.split('-');label=yy+' '+{'registration':'报名','pre':'预报名','exam':'初试'}[t]
            cl=TEAL if doc=='2026-exam' else ORANGE if i==0 else SUB
            c.text(x,y,f'{i+1}   '+label,21,cl,600,'start');w=s*76
            if w:c.rect(x+155,y-10,w,20,cl,r=3)
            c.text(x+165+w,y,f'{s:.3f}',21,cl,500,'start')
    c.line(472,32,472,302);c.box(539,224,361,68,'目标为 2026 年招生的初试',MINT,TEAL,22)
    c.save()
    c=Canvas('13-4','向量检索与联合重排',286)
    c.box(27,28,127,56,'查询',SKY,BLUE);c.box(27,192,127,56,'资料库',GRAY,SUB)
    for j in range(2):
        y=56+164*j
        c.arrow(163,y,214,y);c.box(222,y-28,154,56,['查询编码','文档编码'][j],MINT,TEAL,23)
        c.arrow(386,y,479,120+36*j,SUB)
    c.box(489,90,130,97,['向量','相似度'],MINT,TEAL,24)
    c.arrow(626,138,707,138)
    c.box(717,93,205,90,['问题与候选','联合重排'],PEACH,ORANGE,24)
    c.draw('M94 22 V12 H821 V65',BLUE,2,'6 6');c.arrow(821,59,821,85,BLUE,2)
    c.text(663,104,'候选',20,SUB);c.text(576,234,'文档向量可预先算好',22,SUB)
    c.save()
    c=Canvas('13-5','保留例外条款',253)
    c.box(32,26,890,58,'2025 年全国硕士研究生招生工作管理规定    第三十六条',GRAY,INK,24)
    for j,(t,v) in enumerate([('初试时间','2024 年 12 月 21 日至 22 日'),('考试时长为 6 小时的科目','2024 年 12 月 23 日')]):
        x=32+457*j
        c.arrow(x+215,91,x+215,123,SUB,2)
        c.box(x,128,433,95,[t,v],[MINT,PEACH][j],[TEAL,ORANGE][j],23)
    c.save()

def chapter14():
    flow('14-1','工具调用的执行路径',[('模型','提出操作与参数\n未产生外部结果'),('应用','核对任务和权限\n检查字段与取值'),('工具','访问指定材料\n执行日期运算'),('返回记录','证据、结果与状态\n由程序保存')],h=222)
    c=Canvas('14-2','日期与日历日',232)
    c.text(480,31,'正式报名期内的 10 个日历日',23,TEAL,650)
    for i in range(10):
        x=75+90*i;c.box(x-33,63,67,55,str(15+i),MINT,TEAL,24)
        c.dot(x,147,6,ORANGE)
        if i<9:c.line(x+7,147,x+84,147,ORANGE,3)
    c.text(480,194,'从 10 月 15 日到 24 日，相差 9 天',23,ORANGE,650)
    c.save()
    c=Canvas('14-3','工具调用的状态转移',334)
    for j,(t,cl,bg)in enumerate([('读取材料',TEAL,MINT),('评估证据',BLUE,SKY),('执行计算',TEAL,MINT),('返回结果',TEAL,MINT)]):
        x=[26,286,562,789][j];c.box(x,94,150,63,t,bg,cl,24)
        if j<3:c.arrow(x+157,126,[276,552,779][j],126,SUB)
    c.text(502,96,'充分',21,TEAL)
    c.draw('M360 84 V49 H101 V69',TEAL,2.5);c.arrow(101,69,101,87)
    c.text(228,24,'可补充的缺失信息',21,TEAL)
    for x,t,aux in [(358,'报告冲突','证据矛盾'),(638,'询问条件','任务含糊')]:
        c.arrow(359,167,x,253,ORANGE,2.5);c.text(x+59 if x==358 else x-40,221,aux,21,ORANGE)
        c.box(x-91,261,182,53,t,PEACH,ORANGE,23)
    c.arrow(103,165,103,254,SUB);c.text(166,218,'超出预算',21,SUB)
    c.box(26,261,156,53,'停止调用',GRAY,SUB,23)
    c.save()
    c=Canvas('14-4','文档和授权来自不同途径',289)
    for i,(a,b)in enumerate([('外部文档','检索与建模'),('用户与应用','允许的操作范围')]):
        y=33+153*i;c.box(26,y,168,62,a,SKY if not i else GRAY,BLUE if not i else INK,23)
        c.arrow(201,y+31,252,y+31,SUB);c.box(260,y,212,62,b,MINT,TEAL,23)
        c.arrow(482,y+31,602,125+32*i,TEAL);c.text(552,y+20,['请求','授权'][i],22,TEAL)
    c.box(616,97,128,88,['独立','校验'],PEACH,ORANGE,23);c.arrow(752,141,817,141)
    c.box(825,110,110,62,'执行',MINT,TEAL,24)
    c.text(682,230,'缺少授权时停止',22,ORANGE,600)
    c.save()
    c=Canvas('14-5','首次失败与剩余样本',320)
    for i,(name,n,lost)in enumerate([('开始',100,0),('报名条文',90,10),('初试条文',81,9),('日期运算',81,0),('呈现结果',72,9)]):
        y=23+57*i;c.text(34,y+20,name,23,INK,600,'start')
        c.rect(195,y,6.25*n,40,TEAL,r=3);c.text(157+6.25*n,y+20,n,22,WHITE,650)
        if lost:c.rect(195+6.25*n,y,6.25*lost,40,'#D7E0E1',r=2);c.text(195+6.25*n+3.125*lost,y+20,lost,21,SUB)
    c.save()

def chapter15():
    c=Canvas('15-1','二维表格的扫描顺序',304)
    for x,t in [(192,'图块在原图中的位置'),(681,'按行排成序列')]:c.text(x,42,t,23,INK,650)
    for j in range(2):
        for k in range(3):
            i=j*3+k
            for x,y,w in [(36+k*109,87+j*80,104),(462+78*i,121,73)]:
                c.box(x,y,w,72,['年度','月','日','2026','10','27'][i],MINT if not j else PEACH,TEAL if not j else ORANGE,22,r=3)
            c.text(497+78*i,225,i+1,21,SUB)
    c.arrow(381,159,445,159);c.text(485,274,'序列中的相邻图块有时分属表格的两行',22,SUB)
    c.save()
    c=Canvas('15-2','图文对比的两个方向',299)
    for i,x in enumerate([124,609]):
        c.text(x+110,35,['图像找文字','文字找图像（按列）'][i],24,INK,650)
        c.matrix(x,113,[[5,3],[0,4]],123,65,lambda r,k,v:(MINT,TEAL) if r==k else (GRAY,SUB),26,['文字 1','文字 2'],['图像 1','图像 2'])
        if not i:
            for j in range(2):c.arrow(x+260,144+j*65,x+315,144+j*65,ORANGE,3)
        else:
            for j in range(2):c.arrow(x+60+j*123,249,x+60+j*123,284,ORANGE,3)
    c.text(246,266,'分别按行归一化',21,SUB)
    pass
    c.line(471,27,471,271)
    c.save()
    c=Canvas('15-3','投影与查询汇集',276)
    for j,name in enumerate(['逐位置投影','查询汇集']):
        y=58+j*127;c.text(104,y+25,name,23,INK,650)
        for k in range(8):c.rect(213+31*k,y,25,54,TEAL,r=3)
        c.arrow(475,y+27,592,y+27,SUB)
        for k in range(8 if j==0 else 3):c.rect(610+k*37,y-7,30,68,BLUE,r=3)
        if j:c.text(834,212,'3 个位置',22,BLUE,650)
    c.text(336,26,'8 个视觉位置',21,TEAL,600);c.text(749,23,'8 个位置',21,BLUE,600)
    c.text(534,173,'3 个查询',21,SUB)
    c.save()
    c=Canvas('15-4','平均值相同的两个二值数组',317)
    for k,x in enumerate([62,700]):
        for i in range(4):
            for j in range(4):
                active=(i^k)==j
                c.rect(x+48*i,70+48*j,46,46,TEAL if active else '#D8E6E4',r=2)
        c.line(x+95,67,x+95,262,INK,2.5);c.line(x,165,x+191,165,INK,2.5)
        c.text(x+95,33,['图像甲','图像乙'][k],24,INK,650)
    c.text(480,54,'局部均值',24,INK,650)
    c.matrix(392,97,[['0.5',0],[0,'0.5']],90,73,lambda j,i,v:PEACH if i==j else GRAY,25)
    c.arrow(270,167,376,167);c.arrow(681,167,589,167)
    c.text(480,285,'每四格取一次平均，组内的位置差异消失',21,SUB)
    c.save()
    c=Canvas('15-5','视频时刻和采样位置',276)
    for j,t in enumerate(['每秒 1 帧','每秒 5 帧']):
        y=92+j*105;c.text(92,y,t,22,INK,650)
        c.rect(180+372*.34,y-25,372*.2,50,PEACH,r=2)
        c.line(180,y,924,y,SUB,2)
        for i in range(3 if j==0 else 11):
            v=i/(1 if j==0 else 5);x=180+372*v
            c.dot(x,y,8,ORANGE if .34<=v<=.54 else TEAL,WHITE)
            if v in (0,1,2):c.text(x,y+35,f'{int(v)} 秒',20,SUB)
    c.text(346,33,'字幕出现 0.2 秒',23,ORANGE,600)
    c.text(696,33,'圆点为采样时刻',21,SUB)
    c.save()
    c=Canvas('15-6','两年正式报名信息对照',267)
    c.text(480,31,'全国硕士研究生招生考试    正式报名日期',24,INK,650)
    widths=[187,328,350]
    for i,row in enumerate([['招生年度','开始日','截止日'],['2025','2024 年 10 月 15 日','2024 年 10 月 28 日'],['2026','2025 年 10 月 16 日','2025 年 10 月 27 日']]):
        x=45
        for j,t in enumerate(row):
            c.box(x,67+59*i,widths[j]-3,56,t,TEAL if not i else WHITE if i==1 else MINT,WHITE if not i else INK,24,600 if not i else 500,r=2);x+=widths[j]
    c.save()

def chapter16():
    c=Canvas('16-1','按题、来源或问法划分',319)
    for j,name in enumerate(['随机留出若干题','留出一个招生年度','留出一种问法']):
        x=24+j*317;c.text(x+131,36,name,23,INK,650)
        for i in range(4):
            c.text(x+24,126+i*48,2024+i,20,SUB,500)
            for z in range(3):
                Y=99+48*i;X=x+62+z*72
                if i==0:c.text(X+33,77,['报名','预报名','初试'][z],20,SUB)
                held=[(i,z)in [(0,0),(3,1),(2,0)],i==3,z==1][j]
                c.rect(X,Y,67,44,TEAL if held else '#D6E9E7',r=4)
                if held:c.dot(X+33,Y+22,4,WHITE)
    c.save()
    c=Canvas('16-2','错误筛查的混淆矩阵',300)
    for i,t in enumerate(['送人工复核','自动放行']):c.text(397+303*i,40,t,24,INK,650)
    for j,title in enumerate(['实际有错','实际正确']):
        c.text(131,121+j*106,title,25,INK,600)
        for i in range(2):
            a=i==j;c.box(253+i*306,74+j*105,290,94,[[['8','找到的错误'],['2','漏报']],[['12','误报'],['78','正确放行']]][j][i],MINT if a else PEACH,TEAL if a else ORANGE,24)
    c.save()
    c=Canvas('16-3','不一致的配对数量',235)
    c.line(418,42,418,202,SUB)
    for i,(a,b)in enumerate([(0,10),(20,30)]):
        y=52+i*90
        if a:c.box(418-15*a,y,15*a,48,str(a),ORANGE,WHITE,23,r=2)
        else:c.text(389,y+25,0,23,ORANGE,600)
        c.box(420,y,15*b,48,str(b),TEAL,WHITE,23,r=2)
        c.text(44,y+24,['甲组','乙组'][i],22,INK,600)
    c.text(266,22,'新增错误',22,ORANGE,600);c.text(614,22,'修正错误',22,TEAL,600)
    c.save()
    c=Canvas('16-4','检索方式配对',341)
    for i,t in enumerate(['报名截止','预报名开始','初试首日','年度合计']):
        c.text(257+i*180,37,t,23,INK,600)
    for j,yr in enumerate(range(2024,2028)):
        y=71+j*52;c.text(92,y+21,yr,22,SUB,600)
        for i in range(3):
            v=int(j<3 or i==2)
            c.box(179+i*180,y,160,43,'+1' if v else '0',PEACH if v else GRAY,ORANGE if v else SUB,23,r=4)
        c.text(797,y+21,[3,3,3,1][j],24,TEAL,650)
    c.line(44,283,916,283);c.text(92,308,'模板合计',21,SUB,600)
    for i,k in enumerate([3,3,4,10]):c.text(257+i*180,308,k,24,TEAL,650)
    c.save()
    c=Canvas('16-5','单侧 95% 失败率上限',341)
    p=Plot(c,(115,54,772,210),(0,3,-3,0),[(0,1),(1,10),(2,100),(3,1000)],[(-3,'0.1%'),(-2,'1%'),(-1,'10%'),(0,'100%')],'独立尝试数','失败率上限')
    fun=lambda x:math.log10(1-.05**(1/10**x))
    p.func(fun,0,3)
    for n,t,dx,dy in [(12,'12 次，22.1%',6,-28),(100,'100 次，2.95%',74,-22),(1000,'1 000 次，0.30%',-104,25)]:
        v=math.log10(n);p.pt(v,fun(v),t,dx,dy)
    c.save()

def chapter17():
    c=Canvas('17-1','预填充和增量解码',261)
    for i,t in enumerate(['预填充','解码一步','再解码一步']):
        x=[43,453,718][i];wid=[352,214,198][i]
        c.box(x,35,wid,56,t,[MINT,SKY,SKY][i],[TEAL,BLUE,BLUE][i],24)
        if not i:
            for j in range(4):c.box(x+89*j,125,80,50,'x'+'₁₂₃₄'[j],MINT,TEAL,24)
        else:c.box(x,125,wid,50,'读入 y'+'₀₁₂'[i],SKY,BLUE,23)
        if i<2:c.arrow(x+wid+6,63,x+wid+46,63,SUB)
        c.arrow(x+wid/2,181,x+wid/2,204,SUB);c.text(x+wid/2,230,'选出 y'+'₁₂₃'[i],23,ORANGE,650)
    c.save()
    c=Canvas('17-2','旧键值与新查询',302)
    for j,t in enumerate(['重算整个前缀','已缓存前四项的键和值']):
        x=141+j*460
        c.text(x+91,32,t,23,INK,650)
        for i in range(5):
            for k in range(5):
                col=GRAY if k>i else (MINT if i<4 else ORANGE)
                if j and i<4:col=WHITE
                c.rect(x+44*k,62+i*43,39,38,col,LINE if j and i<4 else 'none',1,r=3)
        c.text(x-12,253,'新查询',21,ORANGE,600,'end')
        if j:c.text(x+104,144,'跳过旧查询',22,TEAL,650)
        else:c.text(x+242,119,'旧查询',20,TEAL,600,'start')
    c.line(474,41,474,274)
    c.save()
    c=Canvas('17-3','查询与键值头的共享关系',276)
    for j,n in enumerate([8,2,1]):
        x=24+315*j;c.text(x+137,35,['多头注意力','分组查询','多查询'][j],24,INK,650)
        for i in range(8):
            xx=x+16+35*i;kk=x+140*(2*(i*n//8)+1)/n
            c.line(xx,95,kk,177,SEA,2.2)
            c.dot(xx,92,11,TEAL)
        for k in range(n):c.rect(x+140*(2*k+1)/n-12,167,24,24,ORANGE,r=3)
        c.text(x+139,229,f'8 个查询头，{n} 个键值头',21,SUB)
        if j:c.line(x-17,27,x-17,244)
    c.save()
    c=Canvas('17-4','更新局部分子和分母',262)
    c.box(26,24,249,74,['第一块分数','1，0'],MINT,TEAL,23)
    c.box(26,152,249,74,['第二块分数','3，−2'],PEACH,ORANGE,23)
    for i,t in enumerate(['旧项乘 exp(−2)','新项减 3 后取指数']):
        y=[62,190][i];c.arrow(284,y,355,y,SUB)
        c.box(367,y-31,254,62,t,GRAY,INK,22);c.arrow(634,y,709,112+i*30)
    c.box(721,79,212,95,['合并后相除','约 1.088737'],SKY,BLUE,23)
    c.save()
    c=Canvas('17-5','投机采样概率守恒',302)
    for j,(t,values)in enumerate([('目标概率',[.6,.3,.1]),('草稿概率',[.3,.5,.2]),('直接接受',[.3,.3,.1]),('修正质量',[.3,0,0])]):
        y=24+j*61;c.text(108,y+22,t,23,INK,600);x=225
        for k,v in enumerate(values):
            if not v:continue
            wid=690*v;c.box(x,y,wid-2,45,str(v),[TEAL,BLUE,ORANGE][k],WHITE,22,r=4);x+=wid
        if j>1:c.text(x+16,y+20,['共 0.7','共 0.3'][j-2],22,SUB,600,'start')
    c.text(480,276,'同色表示同一词元，按颜色累加下两行即可得到目标分布。',21,SUB);c.save()
    c=Canvas('17-6','分块管理的示意图',287)
    for j,(t,slots)in enumerate([('请求甲',[2,5,1]),('请求乙',[4,3])]):
        y=21+j*60;c.text(111,y+21,t,22,INK,600)
        for i,v in enumerate(slots):c.box(228+i*224,y,208,44,'逻辑块 '+str(i+1)+'  →  '+str(v),[MINT,PEACH][j],[TEAL,ORANGE][j],21)
    for k in range(5):
        j=[0,0,1,1,0][k];x=36+k*180;c.text(x+78,171,'物理块 '+str(k+1),21,SUB)
        for i in range(4):c.rect(x+i*41,198,37,51,([TEAL,ORANGE][j]if i<[2,4,1,4,4][k]else [MINT,PEACH][j]),r=3)
    c.save()

def chapter18():
    c=Canvas('18-1','条件计算中的专家路由',302)
    for i,x in enumerate([270,672]):
        c.box(x-72,22,144,46,['词元甲','词元乙'][i],[MINT,SKY][i],[TEAL,BLUE][i],22)
        c.arrow(x,76,x,100,[TEAL,BLUE][i])
    c.box(140,106,665,47,'路由器为每个词元选择两个分支',GRAY,INK,23)
    for i in range(5):
        x=38+181*i;c.box(x,231,157,52,'专家 '+str(i+1),[MINT,GRAY,PEACH,SKY,GRAY][i],INK,23)
        if i in [0,2]:c.arrow(270,159,x+64,221,TEAL)
        if i in [2,3]:c.arrow(672,159,x+91,221,BLUE)
    c.save()
    c=Canvas('18-2','专家的平均负载与峰值',301)
    for i,v in enumerate([8,8,4,4,8,0,0,0]):
        x=78+i*97
        if v:c.rect(x,230-22*v,60,22*v,ORANGE if v>4 else TEAL,r=4)
        c.text(x+30,208-v*22,v,23,INK,600);c.text(x+30,261,str(i+1),22,SUB)
    c.line(56,232,831,232,SUB);c.line(56,142,840,142,BLUE,2.7,'7 6');c.text(880,142,'均值 4',21,BLUE,650)
    c.text(881,260,'专家',21,SUB)
    c.save()
    c=Canvas('18-3','注意力可见性的不同模式',314)
    for i,t in enumerate(['完整因果','最近 3 项','局部加远处位置']):
        c.text(158+i*318,36,t,23,INK,650)
        for y in range(10):
            for x in range(10):
                cl=GRAY
                if x<=y and (not i or x>y-3):cl=TEAL
                elif i==2 and x in (0,4)and y>=x+3:cl=ORANGE
                c.rect(39+318*i+24*x,69+y*22,21,19,cl,r=2)
    c.save()
    c=Canvas('18-4','显式存储和递推状态',301)
    for x,t in [(220,'保留每个位置'),(718,'合并成固定形状')]:c.text(x,34,t,24,INK,650)
    for k in range(4):
        y=69+54*k;c.text(69,y+21,str(k+1),22,SUB)
        c.box(105,y,140,42,'键',MINT,TEAL,21);c.box(260,y,145,42,'值',PEACH,ORANGE,21)
    c.arrow(424,172,539,172,SUB);c.text(481,135,'累加',21,SUB)
    for i in range(4):
        for j in range(4):
            c.rect(580+45*i,70+43*j,40,38,SKY,r=4)
        c.rect(828,70+i*43,40,38,MINT,r=4)
    c.text(668,267,'外积之和',22,BLUE,600);c.text(850,267,'键之和',22,TEAL,600)
    c.save()
    c=Canvas('18-5','不同架构按什么选择',285)
    for i,(name,b,e)in enumerate([('混合专家','当前位置向量','部分前馈网络'),('稀疏注意力','查询与索引','部分历史位置'),('条件记忆','相邻词元组合','参数表中的条目')]):
        y=32+i*82;c.box(25,y,218,59,name,[MINT,SKY,PEACH][i],[TEAL,BLUE,ORANGE][i],24)
        c.text(440,y+30,b,23,INK,600);c.arrow(566,y+30,649,y+30,SUB)
        c.box(671,y,257,59,e,WHITE,INK,23)
    c.save()

def chapter19():
    c=Canvas('19-1','Qwen4 两种权重分片的总大小',231)
    for i,v in enumerate(json.loads((ROOT/'labs/results/cards.json').read_text()).values()):
        val=v['bytes_in_files']/1e9;x=238;y=37+80*i;co=[TEAL,BLUE][i]
        c.text(42,y+26,['16 位为主','8 位为主'][i],23,INK,650,'start')
        c.rect(x,y,4.66*val,52,co,r=4)
        c.text(x+4.66*val+14,y+27,f'{val:.3f} GB',22,co,650,'start')
    c.text(480,205,'按文件清单逐一相加，每个版本均为 33 个权重分片。',21,SUB)
    c.save()
    c=Canvas('19-2','四层一组的混合结构',274)
    for i in range(40):
        x=32+i*22.4;c.rect(x,32,19,49,TEAL if i%4!=3 else ORANGE,r=3)
    for i in range(10):c.text(75+i*89.6,107,str(i+1),20,SUB)
    c.line(27,87,27,137,TEAL,1.5);c.line(120,83,416,137,TEAL,1.5)
    for i in range(4):c.box(30+i*98,141,92,66,'线性' if i<3 else '稀疏',MINT if i<3 else PEACH,TEAL if i<3 else ORANGE,22)
    c.text(219,233,'第一组的四层',22,SUB)
    c.text(674,173,'稀疏选择预算为 512 个块',23,INK,600)
    c.text(674,217,'每层另有专家分支',22,SUB)
    c.save()
    c=Canvas('19-3','模型和预算的交叉对照',273)
    for i,x in enumerate([360,714]):
        c.text(x,49,['短预算','长预算'][i],24,INK,650)
        for j in range(2):c.box(x-166,91+j*83,328,71,'已有观测' if j==i else '需要补测',MINT if j==i else PEACH,TEAL if j==i else ORANGE,24)
    for j in range(2):c.text(100,125+j*83,['版本甲','版本乙'][j],23,SUB)
    c.save()
    c=Canvas('19-4','OSWorld 2.1 离线集合上的两种口径',263)
    for j,(name,row)in enumerate([('Opus 5.6',[89.9,57.6]),('Sonnet 5.6',[89.1,56.1])]):
        y=23+j*102;c.text(110,y+42,name,24,INK,650)
        for i,x in enumerate(row):
            co=[TEAL,ORANGE][i]
            c.rect(235,y+i*46,x*6.45,35,co,r=3)
            c.text(250+x*6.45,y+i*46+17,f'{x}%',23,co,650,'start')
    c.text(325,235,'平均部分得分',22,TEAL,650)
    c.text(690,235,'严格通过率',22,ORANGE,650)
    c.save()
    c=Canvas('19-5','逐轮更新任务条件',287)
    for j,t in enumerate(['招生年度','报名区间','初试首日','星期','来源']):
        x=168+j*154;c.text(x+68,42,t,23,INK,650)
        for i in range(3):
            active=[True,not i,True,i>0,True][j]
            c.box(x,87+i*60,139,54,(['本年度','本年度','下一年'][i] if j==0 else '✓' if active else '–'),PEACH if i==2 and j!=1 else MINT if active else GRAY,ORANGE if i==2 and j!=1 else TEAL if active else SUB,24)
    for i,t in enumerate(['原始任务','撤回和新增','改换年度']):c.text(84,113+i*60,t,22,SUB)
    c.save()

def chapter20():
    c=Canvas('20-1','同题的五条对照路径',363)
    for j,t in enumerate(['不提供材料','只查正文','先限定年度','先限定年度','先限定年度']):
        y=28+j*64;c.text(49,y+23,str(j+1),23,SUB,600);c.box(89,y,207,48,t,[GRAY,SKY,MINT,MINT,MINT][j],INK,22)
        c.arrow(303,y+24,354,y+24,SUB,2)
        c.box(366,y,271,48,['模型自由生成']*1 if j<3 else ['模型比较两个日期','按起止条件选日期'][j-3],PEACH if j<3 else SKY if j==3 else MINT,INK,22)
        c.arrow(650,y+24,707,y+24,SUB,2);c.box(720,y,209,48,'判定日期和证据' if j else '仅判定日期',GRAY,SUB,22)
    c.save()
    c=Canvas('20-2','第 12 道开发题的候选分数',247)
    d=json.loads((ROOT/'labs/results/choose.json').read_text())['rows'][-1];z=d['scores'];p=[math.exp(x)/(sum(math.exp(y)for y in z))for x in z]
    for x,t in [(130,'日期'),(379,'对数概率'),(680,'候选内的概率')]:c.text(x,32,t,22,SUB)
    for i,v in enumerate(p):
        y=89+i*70;cl=[TEAL,ORANGE][i]
        c.text(130,y,d['choices'][i],24,INK,600);c.text(377,y,f'{z[i]:.3f}',24,SUB,600)
        c.rect(484,y-15,362*v,30,cl,r=3);c.text(501+362*v,y,f'{v:.3f}',23,cl,600,'start')
    c.text(480,218,'第一行是条文中的首日，第二行是模型选中的末日。',21,SUB)
    c.save()
    c=Canvas('20-3','按问题类型决定下一步',297)
    for j,(t,v,fg,bg)in enumerate([('明确年度与字段','查原文，按字段读取日期',TEAL,MINT),('口语表达，字段不清','整理请求，再核对字段',BLUE,SKY),('条款冲突或材料缺失','指出冲突或请求补充材料',ORANGE,PEACH)]):
        y=26+j*89;c.box(251,y,267,61,t,bg,fg,23)
        c.arrow(530,y+30,600,y+30,fg)
        c.box(614,y,322,61,v,bg,fg,23)
        c.arrow(159,147+j*2,236,y+30,fg)
    c.box(22,116,126,65,'原问题',GRAY,INK,24)
    c.save()

def chapter_guide():
    c=Canvas('G-1','五篇的学习次序',261)
    for j,(x,y,t,s)in enumerate([(23,29,'一　语言与概率','用什么表示上文'),(346,29,'二　模型与训练','怎样从文本学习'),(669,29,'三　生成与反馈','怎样选择答案'),(669,150,'四　证据与评测','怎样核对答案'),(346,150,'五　模型与系统','怎样控制资源')]):
        c.box(x,y,268,83,[t,s],[MINT,SKY,PEACH,GRAY,MINT][j],[TEAL,BLUE,ORANGE,INK,TEAL][j],23)
    c.arrow(298,70,337,70);c.arrow(621,70,660,70);c.arrow(803,117,803,145);c.arrow(659,190,621,190)
    c.text(158,173,'贯穿全书的检查',22,SUB);c.text(158,216,'条件、计算与证据',22,TEAL,600)
    c.save()
    c=Canvas('A-1','从八个候选中确定一个',236)
    for k in range(4):
        x=25+k*233
        for i in range(8):
            y=59+(i//4)*53;ok=i<8//(2**k)
            c.box(x+i%4*49,y,43,46,i+1,MINT if ok else GRAY,TEAL if ok else '#78848B',21)
        c.text(x+95,28,'剩 '+str(8//(2**k))+' 项',23,INK,650)
        c.text(x+95,194,'累计 '+str(k)+' 比特',21,SUB)
        if k!=3:c.arrow(x+199,111,x+224,111,SUB,2)
    c.save()
    c=Canvas('A-2','矩阵乘法中行列的对应',271)
    a=[[1,0,2],[2,1,0]];b=[[3,2,4,1],[-1,3,0,5],[4,0,-1,2]]
    prod=[[sum(u*v for u,v in zip(row,col))for col in zip(*b)]for row in a]
    for i,(m,x,t)in enumerate([(a,26,'A   2 × 3'),(b,323,'B   3 × 4'),(prod,669,'AB   2 × 4')]):
        c.text(x+len(m[0])*32,38,t,23,INK,600)
        c.matrix(x,103 if i!=1 else 76,m,65,55,lambda j,k,v: (MINT if j==1 else WHITE) if not i else (SKY if not k else WHITE) if i==1 else (PEACH if (j,k)==(1,0) else WHITE),23)
    c.text(264,156,'×',29,INK,600);c.text(627,156,'=',29,INK,600);c.save()
    c=Canvas('A-3','共享变量的两路导数',275)
    c.box(22,111,136,56,'w = 2',GRAY,INK,23);c.box(780,111,156,56,'L = 18',MINT,TEAL,23)
    for i,t in enumerate(['a = 3w = 6','b = w + 1 = 3']):
        y=45+165*i;c.box(354,y-26,214,59,t,SKY if not i else PEACH,BLUE if not i else ORANGE,23)
        c.arrow(169,136,346,y,TEAL)
        c.arrow(578,y,772,136,TEAL)
        c.text(256,131+i*83,'乘 '+str([3,1][i]),23,SUB)
        c.text(663,131+i*83,'乘 '+str([3,6][i]),23,SUB)
    c.save()

def chapter_second_edition():
    c=Canvas('06-split','分头前后的下标',308)
    for j,(t,arr) in enumerate([('两个输入位置',[[1,2,3,4],[5,6,7,8]]),('第一头',[[1,2],[5,6]]),('第二头',[[3,4],[7,8]])]):
        x=[26,522,762][j]
        c.text(x+[165,80,80][j],38,t,23,INK,600)
        c.matrix(x,76,arr,82,66,lambda i,k,v: (MINT,TEAL) if v in [1,2,5,6] else (PEACH,ORANGE),27)
    for j in range(2):c.text(187,221+j*38,['蓝绿色为第一个头','橙色为第二个头'][j],21,[TEAL,ORANGE][j],600)
    c.arrow(380,143,485,143,SUB)
    c.text(718,240,'第一头的第二行是 5、6',23,TEAL,600)
    c.save()
    rows=json.loads((ROOT/'labs/results/window.json').read_text())
    c=Canvas('18-window','可见范围与末次损失',345)
    p=Plot(c,(104,56,780,205),(.5,3.5,.1,.31),[(1,'只看自己'),(2,'再看前一项'),(3,'完整前缀')],[.10,.15,.20,.25,.30],'第 160 次更新后的窗口设置','平均损失（纳特）')
    for i,w in enumerate([1,2,32]):
        a=[r for r in rows if r['width']==w];lo=a[0]['lower']
        p.curve([(i+.64,lo),(i+1.36,lo)],SUB,2,'6 5')
        for j,r in enumerate(a):
            xx,yy=p.xy(i+1+(j-1)*.15,r['loss'])
            c.dot(xx,yy,6,[TEAL,ORANGE,BLUE][j])
        c.text(*p.xy(i+1,lo+(.023 if i else -.023)),f'下界 {lo:.4f}',21,SUB)
    c.save()
    c=Canvas('06-7','同一数据上收敛阶段的局部比较',369)
    d=json.loads((ROOT/'labs/results/tiny.json').read_text())
    p=Plot(c,(86,52,335,211),(20,160,.125,.33),[20,60,100,160],[.14,.20,.28,.32],'更新次数','平均损失（局部放大）')
    for val in [.138629,.277259]:
        p.curve([(20,val),(160,val)],INK,2,'5 4')
        c.text(*p.xy(118,val+.018),f'下界 {val:.3f}',19,SUB,600)
    for k,(key,run)in enumerate(d.items()):
        col=[ORANGE,TEAL,BLUE][k]
        pts=[(e,l)for e,l,_ in run['losses'] if e>=20 and l<=.33]
        p.curve(pts,col,3,['','8 5','2 5'][k])
        for x,y in pts:c.dot(*p.xy(x,y),3,col)
        c.text(101+129*k,347,'种子 '+key,21,col,600)
    p=Plot(c,(550,52,363,211),(0,160,0,1),[0,40,80,120,160],[0,.5,1],'更新次数','种子 7，预测编号 10 的概率')
    for j,col in enumerate([TEAL,ORANGE]):
        pts=[(e,v[j])for e,_,v in d['7']['losses']]
        p.curve(pts,col,3.4)
        for a,b in pts:c.dot(*p.xy(a,b),4,col)
        c.text(629+186*j,347,['序列甲','序列乙'][j],22,col,600)
    c.save()

if __name__=='__main__':
    for k,v in list(globals().items()):
        if k.startswith('chapter') and callable(v):v()
