"""stem widths at half darkness, in 1/1000 of the cap height: card black on light, card white on black, PC pictures, old font, new font (fonts drawn at the scan's size and softened like it)"""
import pickle,numpy as np,cv2,sys
from PIL import Image,ImageDraw,ImageFont
ROW={'l':(.2,.8),'i':(.1,.55),'t':(.25,.5),'f':(.1,.5),'n':(.1,.35),'h':(.1,.35),'d':(.8,.95),'b':(.8,.95),'1':(.1,.6),'I':(.2,.8),'H':(.1,.4),'T':(.1,.7),'E':(.15,.38),'P':(.05,.3),'4':(.02,.15)}
def w(row,lvl=.5):
    k=(row>lvl).astype(int); d=np.diff(np.r_[0,k,0]); o=[]
    for a,b in zip(np.where(d==1)[0],np.where(d==-1)[0]):
        if a<4 or b>len(row)-5: continue
        o.append((b-1+(row[b-1]-lvl)/(row[b-1]-row[b]))-(a-(row[a]-lvl)/(row[a]-row[a-1])))
    return o
def pk(p,cap,base):
    R=pickle.load(open(p,'rb')); o={}
    for c,(a,b) in ROW.items():
        if c in R and R[c]['n']>8:
            m=R[c]['img'].astype(float); y=lambda f:int((base-f*cap)*12); x=w(m[y(b):y(a)].mean(0)); o[c]=x[-1] /12/cap*1000 if x and c in'd1' else x[0]/12/cap*1000 if x else None
            if c=='4' and x: o[c]=x[-1]/12/cap*1000
    return o
def font(p,cap=44.04):
    F=ImageFont.truetype(p,1); S=12; px=cap*S/.706; F=ImageFont.truetype(p,px); o={}
    for c,(a,b) in ROW.items():
        im=Image.new('L',(900,900)); ImageDraw.Draw(im).text((200,700),c,font=F,fill=255,anchor='ls'); m=cv2.GaussianBlur(np.array(im)/255.,(0,0),9); y=lambda f:int(700-f*cap*S); x=w(m[y(b):y(a)].mean(0)); o[c]=(x[-1] if c in 'd14' else x[0])/S/cap*1000
    return o
def table(rows):
    print('%-22s'%'',' '.join('%5s'%c for c in ROW),' mean')
    for n,o in rows: v=[o[c] for c in ROW if o.get(c)]; print('%-22s'%n,' '.join('%5.0f'%o[c] if o.get(c) else '    -' for c in ROW),' %.1f'%np.mean(v))
if __name__=='__main__':
    table([('card, black on light',pk('reg.pkl',44.04,62.24)),('card, white on black',pk('reg_inv.pkl',43.83,62.29)),('PC pictures',pk('pc_reg.pkl',43.37,62.33)),('old font',font('base/HolotableText-Regular.ttf')),('new font',font('out/HolotableText-Regular.ttf'))])
