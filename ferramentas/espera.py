"""Provas com gabarito preliminar ficam escondidas até sair o definitivo.
Uso: python3 ferramentas/espera.py esconde <prova> <prefixo do id>   (ex.: enade ENADE-2026-)
     python3 ferramentas/espera.py volta   <prova> <prefixo do id>
Antes de voltar: trocar as respostas no zip do Drive pelo gabarito definitivo e tirar as anuladas.
A posição de cada questão não muda, então o progresso dos alunos fica guardado."""
import json, os, random, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
acao, prova, pre = sys.argv[1:4]
pi = f'{R}/dados/{prova}/indice.json'; pe = f'{R}/dados/espera.json'
d = json.load(open(pi, encoding='utf-8'))
e = json.load(open(pe, encoding='utf-8')) if os.path.exists(pe) else {}
g = e.setdefault(prova, {}); n = 0
if acao == 'esconde':
    for i, x in enumerate(d['ids']):
        if x.startswith(pre):
            g[str(i)] = [x, d['areas'][i], d['discs'][i], d['anoQ'][i]]
            d['ids'][i] = ''; d['areas'][i] = d['discs'][i] = '—'; d['anoQ'][i] = 0; n += 1
elif acao == 'volta':
    for k in [k for k, v in g.items() if v[0].startswith(pre)]:
        i = int(k); d['ids'][i], d['areas'][i], d['discs'][i], d['anoQ'][i] = g.pop(k); n += 1
d['anos'] = sorted({a for a in d['anoQ'] if a}, key=int)
d['amostra'] = [i for i in d['amostra'] if d['ids'][i]]
d['questoes'] = sum(1 for x in d['ids'] if x)
json.dump(d, open(pi, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(e, open(pe, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(acao, prova, pre, n, '| no ar:', d['questoes'], '| amostra:', d['amostra'], '| anos:', d['anos'])
