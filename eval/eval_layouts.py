"""
eval_layouts.py - 20 common page layouts, drawn and photographed in software, through the whole pipeline.

    python eval/eval_layouts.py            # every layout: blocks read whole, pairs in the wrong order
    python eval/eval_layouts.py 9 10       # only these, with the text that would be spoken

The pages are synthetic (turned 4 degrees, blur, noise): good for before/after comparisons, not a
result to report as accuracy on the device.
"""
import sys,re,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'code')]
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
import config,pipeline,orient
from layout import order_words
import copy
F='/usr/share/fonts/truetype/dejavu/DejaVuSerif%s.ttf'
def fo(s,b=''):return ImageFont.truetype(F%b,s)
S=[s.strip() for s in re.split(r'(?<=[.!?])\s+',' '.join(l for l in open(ROOT/'dataset/source_en.txt',encoding='utf-8') if not l.startswith('#'))) if 50<len(s)<140 and s.isascii()]
class P:
  def __init__(s,w=1654,h=2339):
    s.im=Image.new('L',(w,h),242);s.d=ImageDraw.Draw(s.im);s.blocks=[];s.n=0
  def t(s,x,y,w,txt,size=32,b='',track=True,ls=1.4):
    f=fo(size,b);line='';lines=[]
    for wd in txt.split():
      if s.d.textlength((line+' '+wd).strip(),font=f)>w:lines.append(line);line=wd
      else:line=(line+' '+wd).strip()
    lines.append(line)
    for l in lines:s.d.text((x,y),l,font=f,fill=25);y+=int(size*ls)
    if track:s.blocks.append(txt)
    return y
  def para(s,x,y,w,k=3,size=32):
    txt=' '.join(S[(s.n+i)%len(S)] for i in range(k));s.n+=k
    return s.t(x,y,w,txt,size)+int(size*.7)
pages={};ROWS=set()
def pg(name,w=1654,h=2339):
  def deco(fn):
    p=P(w,h);fn(p);pages[name]=p
  return deco
@pg('1 sach 1 cot + dau trang + so trang + chu thich')
def _(p):
  p.t(150,90,1300,'CHAPTER THREE     A Short History of Reading',24,track=False)
  y=200
  for i in range(6):y=p.para(150,y,1350,4)
  p.d.line([150,2010,550,2010],fill=25,width=2);p.t(150,2030,1350,'1 See the notes at the end of the book for more details.',24)
  p.t(800,2210,200,'57',28,track=False)
@pg('2 bai bao 2 cot')
def _(p):
  y=p.t(250,130,1200,'Reading Machines for Everyday Life',52,'-Bold');y=p.t(550,y+20,800,'Anna Brown and Peter White',30)
  y=p.t(250,y+30,1150,'Abstract. '+' '.join(S[40:43]),28)+50
  for x in(130,860):
    yy=y
    for i in range(5):yy=p.para(x,yy,660,3,28)
@pg('3 bao 3 cot')
def _(p):
  y=p.t(120,110,1450,'City Library Opens New Reading Room',62,'-Bold')+40
  for x in(110,610,1110):
    yy=y
    for i in range(6):yy=p.para(x,yy,440,2,26)
@pg('4 xen ke 1 cot / 2 cot / 1 cot')
def _(p):
  y=130
  y=p.para(130,y,1390,4);y=p.para(130,y,1390,3)+30;m=y
  for x in(130,860):
    yy=y
    for i in range(3):yy=p.para(x,yy,660,3,28)
    m=max(m,yy)
  y=p.para(130,m+40,1390,4);p.para(130,y,1390,3)
@pg('5 sach giao khoa: cot chinh + khung ben canh')
def _(p):
  y=p.t(130,120,1390,'Unit 5. How Plants Grow',50,'-Bold')+40;y0=y
  for i in range(6):y=p.para(130,y,900,3)
  p.d.rectangle([1090,y0,1540,y0+780],outline=25,width=3,fill=215)
  yy=p.t(1115,y0+25,400,'Did you know?',32,'-Bold')+15;p.para(1115,yy,400,3,27)
@pg('6 hinh + chu thich hinh, 2 cot')
def _(p):
  y=p.para(130,130,660,4,28);p.d.rectangle([130,y,790,y+450],outline=25,width=3)
  p.d.ellipse([200,y+80,450,y+330],outline=25,width=5);p.d.line([450,y+200,700,y+100],fill=25,width=5);p.t(560,y+40,200,'Sun',30,track=False);p.t(250,y+190,200,'Leaf',30,track=False)
  y=p.t(130,y+470,660,'Figure 1. A leaf turns light into food.',26)+40
  for i in range(3):y=p.para(130,y,660,3,28)
  y=130
  for i in range(7):y=p.para(860,y,660,3,28)
@pg('7 gach dau dong / danh sach nhieu cap')
def _(p):
  y=p.t(130,130,1300,'How to use the reader',48,'-Bold')+30
  L=[(0,'1. Put the page under the camera'),(1,'• Keep the page flat'),(1,'• Use a dark table'),(0,'2. Press the capture button'),(1,'• Wait for one beep'),(1,'• Do not move the page'),(0,'3. Listen to the text'),(1,'• Press pause to stop'),(1,'• Press again to go on')]
  for a,t in L:y=p.t(150+a*90,y,1200,t,34)+22
@pg('8 bang khong ke dong')
def _(p):
  y=p.t(130,130,1300,'Library opening hours',48,'-Bold')+40;y=p.para(130,y,1390,2)+20
  for r in [('Room','Monday','Friday','Sunday'),('Reading room','08:00','09:00','closed'),('Printing','10:00','11:00','closed'),('Computer lab','07:30','08:30','13:00'),('Meeting room','09:15','10:45','14:00')]:
    p.blocks.append(' '.join(r));ROWS.add(p.blocks[-1])
    for c,t in enumerate(r):p.t(130+c*(380 if c else 0)+(60 if c else 0),y,360,t,32,'-Bold' if r[0]=='Room' else '',False)
    y+=75
  p.para(130,y+40,1390,3)
@pg('9 muc luc / thuc don (cham chay + so)')
def _(p):
  y=p.t(130,130,1300,'Contents',52,'-Bold')+40
  for t,n in [('Introduction',1),('The history of printing',7),('Paper and ink',19),('Reading machines',34),('Voices and speech',52),('Conclusion',71)]:
    f=fo(34);dots='.'*int((1300-p.d.textlength(t+str(n),font=f)-60)/p.d.textlength('.',font=f));p.t(130,y,1500,f'{t} {dots} {n}',34,track=False);p.blocks.append(f'{t} {n}');y+=85
@pg('10 de trac nghiem, A B C D')
def _(p):
  y=p.t(130,130,1390,'Choose the best answer to each question.',36,'-Bold')+30
  Q=[('Question 1. Where do most fish live?',['in water','in trees','in sand','in clouds'],1),('Question 2. What does a clock show?',['the time','the price','the road','the wind'],1),('Question 3. Who works in a library?',['a librarian who helps readers','a farmer who grows rice','a driver who moves goods','a sailor who loves the sea'],2),('Question 4. What do we read?',['books','stones','spoons','shoes'],1)]
  for q,a,m in Q:
    y=p.t(130,y,1390,q,32)+12
    if m==1:
      for i,t in enumerate(a):p.t(170+i*350,y,340,'ABCD'[i]+'. '+t,32)
      y+=80
    else:
      for i,t in enumerate(a):p.t(170+(i%2)*700,y+(i//2)*60,690,'ABCD'[i]+'. '+t,32)
      y+=150
@pg('11 thu / cong van / bieu mau')
def _(p):
  p.t(120,130,600,'CITY LIBRARY',32,'-Bold');p.t(120,180,600,'Number: 25/CL',28);p.t(900,130,640,'12 Garden Street',30);p.t(900,180,640,'Hanoi, 28 December 2026',28)
  y=p.t(520,320,900,'NOTICE OF MEETING',44,'-Bold')+30
  for l,v in[('Name:','Peter White'),('Date of birth:','4 May 1990'),('Phone:','0912 345 678')]:
    p.t(130,y,1300,l,32,track=False);p.t(560,y,900,v,32,track=False);p.blocks.append(l+' '+v);y+=70
  y=p.para(130,y+20,1390,4);y=p.para(130,y,1390,3)
  p.t(200,y+60,500,'Received by',30);p.t(1000,y+60,500,'Director',30);p.t(170,y+260,500,'Mary Green',30);p.t(980,y+260,500,'John Black',30)
@pg('12 sach mo 2 trang (ngang)',2339,1654)
def _(p):
  for x in(110,1250):
    y=120
    for i in range(6):y=p.para(x,y,960,3,28)
  p.t(560,1560,100,'14',26,track=False);p.t(1700,1560,100,'15',26,track=False)
@pg('13 to roi / poster: nhieu khoi, chu trang nen den')
def _(p):
  p.d.rectangle([0,0,1654,330],fill=35);f=fo(80,'-Bold');p.d.text((250,110),'Summer Book Fair',font=f,fill=245);p.blocks.append('Summer Book Fair')
  for i,(h,x,y) in enumerate([('When',130,430),('Where',870,430),('Tickets',130,1130),('Guests',870,1130)]):
    yy=p.t(x,y,600,h,44,'-Bold')+15;p.para(x,yy,620,3,30)
  p.t(300,2000,1100,'Call 0912 345 678 for more information',38,'-Bold')
@pg('14 hoa don ban le (giay hep)',640,1500)
def _(p):
  p.t(170,50,400,'GREEN CAFE',44,'-Bold');p.t(120,115,500,'12 Garden Street, Hanoi',28);y=190
  for r in [('Item','Qty','Price'),('Black coffee','2','50.000'),('Milk tea','1','35.000'),('Bread','3','45.000'),('Orange juice','1','40.000')]:
    p.blocks.append(' '.join(r));ROWS.add(p.blocks[-1])
    for x,t in zip((40,370,470),r):p.t(x,y,300,t,28,track=False)
    y+=62
  for a,b in[('Total','170.000'),('Cash','200.000'),('Change','30.000')]:
    p.t(40,y+20,300,a,30,'-Bold',False);p.t(470,y+20,300,b,30,'-Bold',False);p.blocks.append(a+' '+b);ROWS.add(p.blocks[-1]);y+=62
  p.t(90,y+70,500,'Thank you and see you again',28)
@pg('15 danh thiep',900,550)
def _(p):
  p.t(60,60,700,'Peter White',52,'-Bold');p.t(60,140,700,'Sales Manager',32);p.t(60,290,800,'Phone: 0912 345 678',30);p.t(60,340,800,'Email: peter@green.com',30);p.t(60,390,800,'Address: 12 Garden Street, Hanoi',30)
@pg('16 to huong dan thuoc (kho dai, 2 cot)',1000,2200)
def _(p):
  p.t(60,50,880,'Vitamin C 500 mg tablets',44,'-Bold')
  for x,hs in((60,('What it is','How to take it','Warnings')),(530,('Side effects','How to store it','More information'))):
    y=150
    for h in hs:y=p.t(x,y,420,h,30,'-Bold')+8;y=p.para(x,y,420,3,24)
@pg('17 kho A5',1165,1654)
def _(p):
  y=p.t(100,90,950,'Notice to all residents',44,'-Bold')+20
  for i in range(4):y=p.para(100,y,960,3,30)
@pg('18 giay vuong / thiep moi',1200,1200)
def _(p):
  p.t(330,150,800,'You are invited',60,'-Bold');p.t(200,330,900,'to the opening of the new reading room',36);p.t(300,480,800,'Saturday, 9 January 2027',40);p.t(430,560,600,'at 9:00 in the morning',30);p.t(350,800,800,'City Library, 12 Garden Street',32)
@pg('19 thuc don: mon - gia, khong cham')
def _(p):
  y=p.t(600,130,900,'MENU',60,'-Bold')+30
  for h,L in[('Drinks',[('Black coffee','25.000'),('Milk tea','35.000'),('Orange juice','40.000')]),('Food',[('Beef noodle soup','60.000'),('Fried rice with egg','55.000'),('Bread with meat','30.000')])]:
    y=p.t(150,y,900,h,44,'-Bold')+15
    for a,b in L:p.t(150,y,900,a,36,track=False);p.t(1250,y,300,b,36,track=False);p.blocks.append(a+' '+b);y+=75
    y+=30
@pg('20 thoi khoa bieu khong ke, 5 cot')
def _(p):
  y=p.t(130,130,1300,'Class timetable',48,'-Bold')+50
  for r in [('Time','Monday','Tuesday','Wednesday','Thursday'),('07:00','Math','History','Math','Music'),('08:30','English','Physics','English','Art'),('10:00','Biology','Sport','Chemistry','Math')]:
    p.blocks.append(' '.join(r));ROWS.add(p.blocks[-1])
    for c,t in enumerate(r):p.t(130+c*290,y,280,t,32,'-Bold' if r[0]=='Time' else '',False)
    y+=90
norm=lambda s:re.sub(r'[^a-z0-9 ]','',re.sub(r'\s+',' ',s.lower())).split()
def sub_in(w,T):
  it=iter(T);return all(x in it for x in w)
def score(blocks,text):
  import difflib
  T=norm(text);pos=[];miss=[];hit=tot=0;order_text=[]
  for b in blocks:
    w=norm(b.replace('|',' '));m=difflib.SequenceMatcher(None,T,w,autojunk=False)
    k=m.find_longest_match(0,len(T),0,len(w))
    if b in ROWS:                                  # table row: every cell, in order (column names may stand between)
      i=next((j for j in range(len(T)) if T[j]==w[0] and sub_in(w,T[j:j+4*len(w)+8])),-1)
      pos.append((i,float(i>=0)));continue
    pos.append((k.a-k.b,k.size/len(w)))
  inv=sum(a[0]>b[0] for a,b in itertools.combinations(pos,2))
  whole=sum(r>=.75 for _,r in pos)
  return whole,len(blocks),inv
if __name__=='__main__':
  cfg=config.load();cfg['language']='en'
  show=len(sys.argv)>1
  only=sys.argv[1:]
  rng=np.random.default_rng(0)
  for n,p in pages.items():
    if show and not any(n.startswith(k+" ") for k in sys.argv[1:]):continue
    a=np.array(p.im);h,w=a.shape;S0=int(np.hypot(h,w))+200
    M=cv2.getRotationMatrix2D((w/2,h/2),-4,.95);M[:,2]+=[(S0-w)/2,(S0-h)/2]
    im=cv2.warpAffine(a,M,(S0,S0),flags=3,borderValue=60);im=np.clip(cv2.GaussianBlur(im,(3,3),0)+rng.normal(0,4,im.shape),0,255).astype('uint8')
    r=[]
    for meth in('tesseract','xycut'):
      c=copy.deepcopy(cfg);c['layout']['method']=meth
      P0,_=pipeline.find_page(im,c)
      if P0 is None:r.append('KHONG THAY TRANG');continue
      cl,_=pipeline.clean_page(P0,c);t,i,_,_=pipeline.read_upright(P0,cl,c,orient.start(P0,c))
      s=pipeline.to_sentences(t,c);wh,tot,inv=score(p.blocks,' '.join(s))
      r.append(f'{meth}: khoi nguyen ven {wh}/{tot}, cap sai thu tu {inv}, xoay {i["turn_deg"]}')
      if show and meth=='tesseract' and any(n.startswith(k+' ') for k in sys.argv[1:]):print('\n'.join(s)[:1500])
    print(n,'\n   ','\n    '.join(r),flush=True)
