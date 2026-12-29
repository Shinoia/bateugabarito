import json,re
AREA={'Artes':'Linguagens','Português':'Linguagens','Literatura':'Linguagens','Espanhol':'Linguagens','Francês':'Linguagens','Inglês':'Linguagens','Educação Física':'Linguagens','Matemática':'Matemática','Física':'Ciências da Natureza','Química':'Ciências da Natureza','Biologia':'Ciências da Natureza','História':'Ciências Humanas','Geografia':'Ciências Humanas','Filosofia':'Ciências Humanas','Sociologia':'Ciências Humanas'}
SIG={'Espanhol':'esp','Francês':'fra','Inglês':'ing'}
FORA={('ufpr-2024',64),('ufpr-2024',65),('ufpr-2021',1),('ufpr-2021',2),('ufpr-2021',3),('ufpr-2021',4)}|{('epcar-2021',n) for n in range(1,17)}|{('epcar-2024',n) for n in range(35,40)}|{('epcar-2025',n) for n in [9,13,14,15,16,33,34,35,36,37]+list(range(40,49))}|{('epcar-2026',n) for n in [13,14,15,16,45,46,47,48]}|{('uel-2026',n) for n in (4,12,27,28,29)}|{('uel-2024',20)}
FORA|=set([('udesc-2016-historia', 34), ('udesc-2018-geografia', 48), ('udesc-2023-geografia', 50), ('udesc-2026-historia', 37), ('unicentro-2022-ingles', 1), ('unicentro-2022-ingles', 2), ('unicentro-2022-ingles', 3), ('unicentro-2022-ingles', 4), ('unicentro-2022-ingles', 5), ('unicentro-2022-portugues', 6), ('unicentro-2023-historia', 9), ('unicentro-2023-portugues', 9), ('unicentro-2023-sociologia', 9), ('unicentro-2024-portugues', 7), ('unicentro-2024-quimica', 3), ('unicentro-2026-historia', 3), ('unicentro-2026-portugues', 10)])
FORA|=set([('unioeste-2021',9),('unioeste-2021',12),('unioeste-2024',16),('unioeste-2025',16),('unioeste-2026',12)])
ING={('uel-2025',n) for n in(18,29,58)}|{('uel-2026',n) for n in(25,32,33,46,48)}
NOVAS={'uece-2025-2','uece-2017-1'}
def faz(tipo,V,so=None):
    def f(img,leitura):
        T=json.load(open(f's_{tipo}/t.json'));L=[];n0=0
        for k in sorted(T,reverse=True):
            if tipo=='uece' and (k in NOVAS)!=bool(so):continue
            m=re.match(r'\w+-(\d{4})(?:-(\d))?',k);ano=int(m[1])
            for q in T[k]['q']:
                n0+=1;n=q['num'];d=q['disc'];c=q.get('c')
                if k in('uece-2022-1','uece-2022-2') and 55<=n<=62:d='Biologia'
                if (k,n) in ING:d='Inglês'
                if k=='uel-2022' and n==23:d='Sociologia'
                if tipo=='epcar' and d=='Matemática':q['com']=[]
                q['com']=[x for x in q['com'] if 'gabarito oficial provis' not in x[1]]
                if d not in AREA or not c or len(c)!=1 or c not in 'ABCDE' or q['fl'] or (k,n) in FORA:continue
                if c not in [a['l'] for a in q['alts']]:continue
                l=SIG.get(d);base=f'img/vestibular/{k}/'
                if l and not q['com'] and re.search(r'(?i)\\b(the text|el texto|le texte|du texte|del texto|o texto|do texto)\\b',q['txt']) and len(q['txt'])<500:continue
                pt=[f"![Texto da imagem: {leitura(t)}]({img(f's_{tipo}/'+i,base+i.split('/')[-1])})" for i,t in q['com']]
                cx=re.sub(r'!\[\]\((.*?)\)',lambda m:f"![Texto da imagem: {leitura(q['txt'])}]({img(f's_{tipo}/'+m[1],base+m[1].split('/')[-1])})",q['ctx'])
                fo=f"UECE {ano}.{m[2]}, 1ª fase, questão {n}" if tipo=='uece' else f"UEL {ano}, 1ª fase, questão {n}" if tipo=='uel' else f"EPCAR (CPCAR) {ano}, versão A, questão {n}" if tipo=='epcar' else f"UFPR {ano}, 1ª fase, questão {n}" if ano not in(2021,2022) else f"UFPR {ano}, prova objetiva, questão {n}"
                if tipo=='udesc':fo=f"UDESC {ano}.{2 if ano==2023 else 1}, {d}, questão {n}"
                if tipo=='unic':fo=f"UNICENTRO {ano}, {'Língua Portuguesa e Literatura' if d=='Português' else 'Arte' if d=='Artes' else d}, questão {n}"
                if tipo=='unioe':fo=f"UNIOESTE {ano}, 2ª etapa, questão {n}"
                L.append(dict(id=f"{k.upper()}-{n}"+(f'-{l}' if l else ''),ano=ano,num=n,area=AREA[d],disc=d,ctx='\n\n'.join(pt+[cx]),intro='',alts=q['alts'],c=c,fonte=fo+(f' ({d.lower()})' if l and tipo!='unic' else ''),tipo='multipla',_v=V))
        print(tipo,n0,'→',len(L));return L
    return f
LISTA=[faz('ufpr','UFPR'),faz('uece','UECE'),faz('uece','UECE',1),faz('uel','UEL'),faz('epcar','EPCAR'),faz('udesc','UDESC'),faz('unic','UNICENTRO'),faz('unioe','UNIOESTE')]
