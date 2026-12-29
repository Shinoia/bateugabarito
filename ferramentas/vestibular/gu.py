import pymupdf,re,glob,sys,json
from gabuece import linhas,le
VAL=re.compile(r'(?i)[A-D]|X|\*|nula|anulada')
def gab(f):
    d=pymupdf.open(f);lg=None;gb=None;G={};nums=None
    for i,p in enumerate(d):
        if len(d)>100 and i>5:break
        for l in linhas(p):
            l=l.split(' *A ')[0].split(' alterada ')[0]
            m=re.search(r'(?i)(espanhol|frances|francês|ingles|inglês)',l)
            m=m or re.search(r'(?i)(francesa|inglesa|espanhola)',l)
            g=re.search(r'(?i)gabarito\D{0,14}(\d)\b',l)
            if m and re.search(r'(?i)l[íi]ngua',l) and len(l)<90:
                n={'e':'esp','f':'fra','i':'ing'}[m[1][0].lower()]
                if n!=lg:lg=n
            if g and len(l)<90:gb=int(g[1])
            t=[x.strip('*') if x!='*' else x for x in l.split()]
            if len(t)>=5 and all(x.isdigit() for x in t):nums=[int(x) for x in t];continue
            if nums and len(t)==len(nums) and all(VAL.fullmatch(x) for x in t):
                if gb==1:
                    for a,b in zip(nums,t):G[(lg,a)]=b.upper() if len(b)==1 and b.upper() in 'ABCD' else 'X'
            nums=None
    return G
if __name__=='__main__':
    for f in sorted(glob.glob('zz/uece-*-gabarito.pdf')):
        G=gab(f);print(f[8:14],{l:(len([k for k in G if k[0]==l]),sum(v=='X' for k,v in G.items() if k[0]==l)) for l in {k[0] for k in G}})
    for y in ['2022-1','2022-2','2025-1','2023-1','2017-1']:
        d=pymupdf.open(f'zz/uece-{y}-gabarito.pdf');print('==',y);print('\n'.join(linhas(d[1])[:14]))
