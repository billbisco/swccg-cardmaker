import pickle,sys,json,cv2,numpy as np
from multiprocessing import Pool
from draw import *
CFG=json.load(open('faces.json'))
G=parse(open('src/'+CFG.get(sys.argv[1],{}).get('letters','letters.txt')).read())
def one(a):
    st,c=a; cf=CFG[st]; global RR
    if st not in RR: RR[st]=pickle.load(open(cf['pkl'],'rb'))
    R=RR[st]
    if c in cf.get('alt',''):      # printed in white on black more often, or cleaner
        cf={**cf,**cf['altcfg']}; k=st+'alt'
        if k not in RR: RR[k]=pickle.load(open(cf['pkl'],'rb'))
        if c in RR[k]: R=RR[k]
        else: cf=CFG[st]
    if c in cf.get('crop',{}):
        R=dict(R); q=dict(R[c]); im=q['img'].copy(); a,b=cf['crop'][c]; n_=im.shape[1]; im[:,:int(n_/2+a*12)]=0; im[:,int(n_/2+b*12):]=0; q['img']=im; R[c]=q
    if c not in R or c in cf.get('skip',{}):
        if 'from' not in cf: return c,None
        from outl import width      # not met in print: the other weight's letter with this weight's strokes
        b,d=cf['from']; FB=RR.setdefault('fit'+b,None) or pickle.load(open(f'fit_{b}.pkl','rb')); RR['fit'+b]=FB; G0=Glyph(G[c],CFG[b]['const']); q=FB[c][0][:-1] if c in FB else G0.p0
        return c,(np.r_[start_from(G[c],cf['const'],G0,q,d,cf.get('skip',{}).get(c) or width(G0.segs(q))*cf.get('wr',1),cf.get('hint',{}).get(c)),0.],(0.,0.),0,0,cf['pkl'],0)
    own=c+'@'+st in G
    import draw; draw.U=cf.get('Ux',.756)
    if own: cf={k:v for k,v in cf.items() if k!='from'}
    try:
        f=target(R[c]['img'],0,up=cf['up'],Uy=cf['Uy'],lvl=cf.get('lvl',.5));
        if 'from' in cf:
            b,d=cf['from']; FB=RR.setdefault('fit'+b,None) or pickle.load(open(f'fit_{b}.pkl','rb')); RR['fit'+b]=FB; G0=Glyph(G[c],CFG[b]['const']); best=None
            few=R[c]['n']<6
            for dd,ti in(((d,20.),(d,6.),([v*.85 for v in d],6.),([v*1.15 for v in d],6.)) if few else ((d,1.),(d,25.),(d,8.),([v*.8 for v in d],4.),([v*1.2 for v in d],4.))):
                p0=start_from(G[c],cf['const'],G0,FB[c][0][:-1] if c in FB else G0.p0,dd,f.box[1],cf.get('hint',{}).get(c)); r=fit(G[c],cf['const'],f,p0=p0,tight=ti)
                if ti>1 and not few: r=min([r,fit(G[c],cf['const'],f,p0=r[1][:-1],tight=1.)],key=lambda r:r[2][0])
                if best is None or r[2][0]<best[2][0]: best=r
                if best[2][0]<(2.0 if st!="Bold" else 5.5) and best[2][1]<(8.5 if st!="Bold" else 22): break
            g,p,e=best
        else: g,p,e=fit(G[c+'@'+st] if own else G[c],cf['const'],f)
        return c,(p,e,f.x0,R[c]['n'],cf['pkl'],R[c]['w'])
    except Exception as x: return c,repr(x)
RR={}
if __name__=='__main__':
    st=sys.argv[1]; ch=sys.argv[2].split() if len(sys.argv)>2 else [g for g in G if '@' not in g]
    out=f'fit_{st}.pkl'
    try: F=pickle.load(open(out,'rb')) if len(sys.argv)>2 else {}
    except Exception: F={}
    with Pool(2) as P:
        for c,r in P.imap_unordered(one,[(st,c) for c in ch]):
            if r is None or isinstance(r,str): print(c,r); continue
            F[c]=r; print(c,'rms %.1f max %.1f n%d'%(r[1][0],r[1][1],r[3]),end=' | ',flush=True); pickle.dump(F,open(out,'wb'))
    pickle.dump(F,open(out,'wb'))
