"""side bearings: ink edge of each glyph image relative to its solved origin"""
import pickle,json,numpy as np,sys
from adv import pairs,solve
from draw import target
def sb(pk,al,field,inv,EM,cf,AS=1.0):
    R=pickle.load(open(pk,'rb')); D=pairs(pk,al,field,inv,EM); s,sp,E=solve(D); o={}; N={}
    for (a,g,b),(v,m) in D.items(): N.setdefault(a,[0,0])[1]+=m; N.setdefault(b,[0,0])[0]+=m
    for c,(r,l) in s.items():
        try: f=target(R[c]['img'],0,up=cf['up'],Uy=cf['Uy'],lvl=cf['lvl'])
        except IndexError: continue
        w=R[c]['w']*12
        x0=(f.x0-w/2)/12/EM*1000; x1=x0+f.box[1]*.756/12/63*1000*63/63 if 0 else x0+ (f.box[1]*.756)/12/EM*1000
        o[c]=(l/EM*1000+x0, r/EM*1000-x1, x1-x0, N[c])
    return o,sp/EM*1000
if __name__=='__main__':
    F=json.load(open('faces.json'))['Regular']; W=json.load(open('cm/assets/fonts/HolotableText/source/pc_widths.json'))['regular']
    A=sb('pc_reg.pkl','pc/align.json','game_text',False,60.8,dict(up=62.2,Uy=.747,lvl=.5)); B=sb('reg.pkl','align.json','game_text',False,63.0,F); C=sb('reg_inv.pkl','align.json','game_text',True,63.0,{**F,**F['altcfg']})
    print(A[1],B[1],C[1])
    for c in sorted(set(A[0])|set(B[0])|set(C[0])):
        print(c,W.get(c),' | '.join('%.0f %.0f (%.0f) %d/%d'%(x[0][c][0],x[0][c][1],x[0][c][0]+x[0][c][1]+x[0][c][2],*x[0][c][3]) if c in x[0] else '-' for x in(A,B,C)))
