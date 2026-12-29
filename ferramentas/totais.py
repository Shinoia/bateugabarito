"""Conta as questões pelos índices de dados/ e atualiza os números do site.
Uso: python3 ferramentas/totais.py   (roda sozinho a cada commit: git config core.hooksPath ferramentas/hooks)
Posição vaga (id vazio ou órgão '—') não conta."""
import glob, json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
br = lambda n: f'{n:,}'.replace(',', '.')

def conta(arq):
    d = json.load(open(arq, encoding='utf-8')); o = d.get('orgaos')
    return sum(1 for i, x in enumerate(d['ids']) if x and not (o and o[i] == '—')), d

def troca(arq, regras):
    p = os.path.join(R, arq); s = n = open(p, encoding='utf-8').read()
    for padrao, novo in regras:
        n, k = re.subn(padrao, lambda m: m[1] + novo + m[2], n)
        if not k: raise SystemExit(f'totais.py: não achei {padrao} em {arq}')
    if n != s: open(p, 'w', encoding='utf-8').write(n); print('atualizado:', arq)

PASTA = {'vestibulares': 'vestibular'}
t, anos = {}, {}
for prova in ('enem', 'encceja', 'fuvest', 'unicamp', 'vestibulares', 'enade', 'pnd', 'medicina'):
    t[prova], d = conta(f'{R}/dados/{PASTA.get(prova, prova)}/indice.json')
    a = [int(x) for x in d['anos'] if x]; anos[prova] = (str(min(a)), str(max(a)))
ufs = sorted(glob.glob(f'{R}/dados/concursos/*/indice.json'))
t['concursos'] = sum(conta(f)[0] for f in ufs)
total = sum(t.values())

N = r'[\d.]+'
regras = [(rf'(<li>){N}( questões reais, com fonte)', br(total))]
for prova in t: regras.append((rf'(href="{prova}/">(?:(?!</a>)[\s\S])*?folha-info">){N}( questões)', br(t[prova])))
for prova in ('enem', 'fuvest', 'unicamp', 'vestibulares', 'enade', 'pnd', 'medicina'):
    regras.append((rf'(href="{prova}/">(?:(?!</a>)[\s\S])*?folha-info">[^<]*de )\d{{4}}(?: a \d{{4}})?(</span>)', ' a '.join(sorted(set(anos[prova])))))
troca('index.html', regras)
troca('encceja/index.html', [(rf'(content="){N}( questões reais do Encceja)', br(t['encceja']))])
troca('enade/index.html', [(rf'(content="){N}( questões reais do Enade)', br(t['enade']))])
troca('pnd/index.html', [(rf'(content="){N}( questões reais da Prova Nacional Docente)', br(t['pnd']))])
troca('medicina/index.html', [(rf'(content="){N}( questões reais do Revalida)', br(t['medicina']))])
troca('vestibulares/index.html', [(rf'(content="){N}( questões reais de vestibulares)', br(t['vestibulares']))])
troca('README.md', [(rf'(\*\*{p.upper()}:\*\* ){N}( questões)', br(t[p])) for p in ('enem', 'encceja', 'fuvest', 'unicamp', 'vestibulares', 'enade', 'pnd', 'medicina')])
print('total', br(total), t)
