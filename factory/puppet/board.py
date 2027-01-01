# board.png: R copper height, G silkscreen, B bare metal pads. 40 cm square board, 100 px a cm.
import numpy as np, random
from PIL import Image, ImageDraw, ImageFont
N=4096; cm=N/40; R=random.Random(4)
cu,si,pa=[Image.new('L',(N,N),0) for _ in range(3)]; C,S,P=map(ImageDraw.Draw,(cu,si,pa))
import os
F=os.path.dirname(os.path.abspath(__file__))+'/../../assets/fonts/film/'
font=lambda s:ImageFont.truetype(F+[f for f in os.listdir(F) if 'Mono' in f or 'mono' in f][0],s)
def bundle(x,y,dx,dy,n,w=4,gap=11):
    # a bus of parallel traces that turns at 45 degrees, like a real autorouter
    path=[(x,y)]; d=(dx,dy)
    for _ in range(R.randint(2,5)):
        l=R.uniform(1.2,7)*cm; x+=d[0]*l; y+=d[1]*l; path.append((x,y))
        a=np.arctan2(d[1],d[0])+R.choice((-1,1))*np.pi/4; d=(np.cos(a),np.sin(a))
    for k in range(n):
        o=(k-(n-1)/2)*gap; q=[]
        for i,(px,py) in enumerate(path):
            a0=np.arctan2(path[i][1]-path[i-1][1],path[i][0]-path[i-1][0]) if i else None
            a1=np.arctan2(path[i+1][1]-py,path[i+1][0]-px) if i<len(path)-1 else None
            a0=a1 if a0 is None else a0; a1=a0 if a1 is None else a1
            m=(a0+a1)/2; s=o/max(.5,np.cos((a1-a0)/2)); q.append((px-np.sin(m)*s,py+np.cos(m)*s))
        C.line(q,fill=255,width=w,joint='curve')
        for e in (q[0],q[-1]):
            C.ellipse([e[0]-7,e[1]-7,e[0]+7,e[1]+7],fill=255); P.ellipse([e[0]-5,e[1]-5,e[0]+5,e[1]+5],fill=255); P.ellipse([e[0]-2.4,e[1]-2.4,e[0]+2.4,e[1]+2.4],fill=0)
for _ in range(330):
    a=R.choice([0,1,2,3])*np.pi/2; bundle(R.uniform(0,N),R.uniform(0,N),np.cos(a),np.sin(a),R.choice((1,2,4,6,8,12)),R.choice((3,4,4,6)))
for _ in range(900):
    x,y=R.uniform(0,N),R.uniform(0,N); C.ellipse([x-8,y-8,x+8,y+8],fill=255); P.ellipse([x-5,y-5,x+5,y+5],fill=255); P.ellipse([x-2,y-2,x+2,y+2],fill=0)
for _ in range(260):
    x,y=R.uniform(0,N),R.uniform(0,N); S.text((x,y),R.choice('CRUQL')+str(R.randint(1,240)),font=font(R.choice((22,26,30))),fill=255)
for _ in range(60):
    x,y,w,h=R.uniform(0,N),R.uniform(0,N),R.uniform(.6,3)*cm,R.uniform(.5,1.6)*cm; S.rectangle([x,y,x+w,y+h],outline=255,width=3)
Image.merge('RGB',(cu,si,pa)).save('board.png')
