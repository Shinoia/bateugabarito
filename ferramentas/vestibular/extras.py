import json,re
AREA={'Português':'Linguagens','Literatura':'Linguagens','Espanhol':'Linguagens','Francês':'Linguagens','Inglês':'Linguagens','Educação Física':'Linguagens','Matemática':'Matemática','Física':'Ciências da Natureza','Química':'Ciências da Natureza','Biologia':'Ciências da Natureza','História':'Ciências Humanas','Geografia':'Ciências Humanas','Filosofia':'Ciências Humanas','Sociologia':'Ciências Humanas'}
SIG={'Espanhol':'esp','Francês':'fra','Inglês':'ing'}
FORA={('ufpr-2024',64),('ufpr-2024',65),('ufpr-2021',1),('ufpr-2021',2),('ufpr-2021',3),('ufpr-2021',4)}
def faz(tipo,V):
    def f(img,leitura):
        T=json.load(open(f's_{tipo}/t.json'));L=[];n0=0
        for k in sorted(T,reverse=True):
            m=re.match(r'\w+-(\d{4})(?:-(\d))?',k);ano=int(m[1])
            for q in T[k]['q']:
                n0+=1;n=q['num'];d=q['disc'];c=q.get('c')
                if k in('uece-2022-1','uece-2022-2') and 55<=n<=62:d='Biologia'
                if d not in AREA or not c or len(c)!=1 or c not in 'ABCDE' or q['fl'] or (k,n) in FORA:continue
                if c not in [a['l'] for a in q['alts']]:continue
                l=SIG.get(d);base=f'img/vestibular/{k}/'
                if l and not q['com'] and re.search(r'(?i)\\b(the text|el texto|le texte|du texte|del texto|o texto|do texto)\\b',q['txt']) and len(q['txt'])<500:continue
                pt=[f"![Texto da imagem: {leitura(t)}]({img(f's_{tipo}/'+i,base+i.split('/')[-1])})" for i,t in q['com']]
                cx=re.sub(r'!\[\]\((.*?)\)',lambda m:f"![Texto da imagem: {leitura(q['txt'])}]({img(f's_{tipo}/'+m[1],base+m[1].split('/')[-1])})",q['ctx'])
                fo=f"UECE {ano}.{m[2]}, 1ª fase, questão {n}" if tipo=='uece' else f"UFPR {ano}, 1ª fase, questão {n}" if ano not in(2021,2022) else f"UFPR {ano}, prova objetiva, questão {n}"
                L.append(dict(id=f"{k.upper()}-{n}"+(f'-{l}' if l else ''),ano=ano,num=n,area=AREA[d],disc=d,ctx='\n\n'.join(pt+[cx]),intro='',alts=q['alts'],c=c,fonte=fo+(f' ({d.lower()})' if l else ''),tipo='multipla',_v=V))
        print(tipo,n0,'→',len(L));return L
    return f
LISTA=[faz('ufpr','UFPR'),faz('uece','UECE')]
