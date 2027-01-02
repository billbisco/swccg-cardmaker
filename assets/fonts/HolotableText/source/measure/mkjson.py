"""adds kerning and the word space"""
import json,sys
W=json.load(open('cm/assets/fonts/HolotableText/source/pc_widths.json'))
def kern(k=1.0):
    K=dict(W['kern_regular'])
    for a,B,v in(('T','acdegoqs',-72),('T','mnpruvwxyz',-82),('Y','aceoqsdgu',-62)):
        for b in B: K.setdefault(a+b,v)
    U='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    for a in U:
        for b in U: K.setdefault(a+b,20)
    for p in('OR','RO','II','IE','NG'): K[p]=40
    K['TI']=-8; K['ST']=0
    return {a:round(v*k) for a,v in K.items() if a!='“J'}
if __name__=='__main__':
    J=json.load(open('src/Regular.json')); J['_kern']=kern(); J['_space']=229; json.dump(J,open('src/Regular.json','w'),ensure_ascii=False)
