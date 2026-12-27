import json,re,collections
Q=json.load(open('saida/q.json'));seen=set()
for q in Q:
    p=q['ctx'].split('\n\n---\n\n');g=p[0] if len(p)>1 else '';k=(q['nome'],q.get('g'));t=re.sub(r'!\[.*?\]\(.*?\)','',p[-1])
    if t.strip() and not re.search(r'[.:?!”"\)…]\W*$',t.strip()) and len(q['alts'])==2: print('SEM PONTO',q['nome'],q['num'],repr(t[-70:]))
    if len(q['alts'])>2 or k in seen: continue
    seen.add(k)
    if not re.search(r'(?i)jul?gue|julgad|situação hipotética,',g) and not re.search(r'\]\(',g) or 'julgue o item CERTO' in g or re.search(r'imagem: \W*\]',g): print('GRUPO',k,repr(g[-120:]))
print(len(seen),collections.Counter(q['disc'] for q in Q).most_common(60))
