import pymupdf,re,json,os,sys,shutil,html
from PIL import Image,ImageChops
import importlib.util
s=importlib.util.spec_from_file_location('conv','conv.py');C=importlib.util.module_from_spec(s);s.loader.exec_module(C)
R=pymupdf.Rect
def crop(pg,b):
    r0=C.ext(pg,R(b),'unicamp')
    if r0 is None:return None
    r0=R(b[0],max(47.5,r0.y0) if b[1]<45 else r0.y0,b[2],r0.y1)
    pm=pg.get_pixmap(clip=r0,dpi=190);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
    bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda v:255 if v>40 else 0).getbbox()
    if not bb or bb[3]-bb[1]<14:return None
    return im.crop((max(0,bb[0]-8),max(0,bb[1]-4),min(im.width,bb[2]+8),min(im.height,bb[3]+8)))
def pilha(I):
    I=[i for i in I if i]
    c=Image.new('RGB',(max(i.width for i in I),sum(i.height for i in I)+6*len(I)),'white');y=0
    for i in I:c.paste(i,(0,y));y+=i.height+6
    return c
if __name__=='__main__':
    shutil.rmtree('t',ignore_errors=True);T=[]
    for ano in (2025,2026,2027):
        # guarda os pedaços por questão e por texto comum
        d=pymupdf.open(f'pdf/unicamp-{ano}-prova.pdf');nome=f'unicamp-{ano}'
        src=open('conv.py').read().replace("res=[]\n    for k,q in qs.items():","global TUDO;TUDO=qs\n    res=[]\n    for k,q in qs.items():")
        ns={'__name__':'x'};exec(compile(src,'c','exec'),ns);ns['conv'](nome,'/tmp/lixo');qs=ns['TUDO'];g=C.gabarito(f'pdf/{nome}-gabarito.pdf')
        os.makedirs(f't/{nome}')
        com=[k for k in qs if k.startswith('T:')];print(ano,com)
        for i,k in enumerate(com): pilha([crop(d[p],b) for p,b in qs[k]['boxes']]).save(f't/{nome}/c{i}.png')
        for k,q in qs.items():
            if k.startswith('T:'):continue
            pilha([crop(d[p],b) for p,b in q['boxes']]).save(f't/{nome}/{k}.png')
            txt=' '.join(d[p].get_textbox(R(b)) for p,b in q['boxes'])
            cs=[i for i,c in enumerate(com) if any(1 for _ in [0] if int(k) in (lambda n:range(n[0],n[-1]+1))([int(x) for x in re.findall(r'\d+',c)]))]
            T.append(dict(ano=ano,num=int(k),c=g[k],com=cs,txt=txt,pags=[p+1 for p,_ in q['boxes']]))
    json.dump(T,open('t/t.json','w'),ensure_ascii=False)
