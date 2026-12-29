"""Igual ao espera.py, para concursos dos estados.
Uso: python3 ferramentas/espera_conc.py esconde|volta <uf> <id da prova> [<id da prova> ...]   (ex.: al C-AL-91fd26d5; aceita também uma questão só: C-AL-91fd26d5-12)"""
import json, os, sys
sys.dont_write_bytecode = True
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + '/ferramentas/concursos')
acao, uf, provas = sys.argv[1], sys.argv[2].lower(), set(sys.argv[3:])
K = ('areas', 'discs', 'orgaos', 'cats', 'anoQ')
pi, pe, ps = f'{R}/dados/concursos/{uf}/indice.json', f'{R}/dados/espera.json', f'{R}/dados/concursos/estados.json'
bruto = open(pi, encoding='utf-8').read(); d = json.loads(bruto); e = json.load(open(pe, encoding='utf-8')); bs = open(ps, encoding='utf-8').read(); E = json.loads(bs)
g = e.setdefault('conc-' + uf, {}); n = 0
if acao == 'esconde':
    for i, x in enumerate(d['ids']):
        if x and (x in provas or x.rsplit('-', 1)[0] in provas) and d['orgaos'][i] != '—':
            g[str(i)] = [x] + [d[k][i] for k in K]; n += 1
            for k in K: d[k][i] = 0 if k == 'anoQ' else '—'
elif acao == 'volta':
    for p in [p for p, v in g.items() if v[0] in provas or v[0].rsplit('-', 1)[0] in provas]:
        v = g.pop(p); n += 1
        for k, y in zip(K, v[1:]): d[k][int(p)] = y
v = [i for i, x in enumerate(d['ids']) if x and d['orgaos'][i] != '—']
d['anos'] = sorted({d['anoQ'][i] for i in v}); d['amostra'] = [i for i in d['amostra'] if i in set(v)]
s = E[uf.upper()]; s['total'] = len(v); s['concursos'] = len({d['ids'][i].rsplit('-', 1)[0] for i in v})
sep = {} if '": ' in bruto[:200] else {'separators': (',', ':')}
json.dump(d, open(pi, 'w', encoding='utf-8'), ensure_ascii=False, **sep)
from converte import poe_atalhos
br = E['BR'].get('atalhos'); poe_atalhos(E, R)
if br is None: E['BR'].pop('atalhos', None)
else: E['BR']['atalhos'] = br
json.dump(E, open(ps, 'w', encoding='utf-8'), ensure_ascii=False, **({'indent': 0} if bs[1] == '\n' else {}))
json.dump(e, open(pe, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(acao, uf, n, '| no ar no estado:', len(v), '| amostra:', len(d['amostra']))
