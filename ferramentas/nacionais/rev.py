import json,re,sys,html,random,pymupdf,os
from playwright.sync_api import sync_playwright
Q=json.load(open('saida/q.json'));out,filtro,ini,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
P=[q for q in Q if filtro in q['nome']][ini:ini+n]
if len(sys.argv)>5: P=[q for q in Q if filtro in q['nome'] and (q['mot'] or q['gmot'])][ini:ini+n]
os.makedirs('rev',exist_ok=True);h='<style>body{font:14px sans-serif;margin:0;width:2400px}.g{columns:4;column-gap:8px}.q{break-inside:avoid;border:2px solid red;margin:0 0 8px;padding:5px;display:grid;grid-template-columns:1fr 1fr;gap:6px}img{max-width:100%}p{margin:4px 0}</style><div class=g>'
def md(t): return ''.join('<p>'+re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',re.sub(r'!\[.*?\]\((.*?)\)',r'<img src="../saida/\1">',html.escape(x)).replace('\n','<br>'))+'</p>' for x in t.split('\n\n'))
ant=None
for q in P:
    d=pymupdf.open(f"pdf/{q['nome']}.pdf");o=''
    for k,(pn,b) in enumerate(q['cx']):
        f=f"rev/{q['nome']}-{q['num']}-{k}.png";d[pn].get_pixmap(clip=pymupdf.Rect(b),dpi=95).save(f);o+=f'<img src="{f[4:]}">'
    c=q['ctx']
    if q['disc'].startswith('Língua') and q['disc']==ant: c='(texto…)'+c.split('---')[-1]
    ant=q['disc']
    h+=f"<div class=q><div><b>{q['nome']} {q['num']} = {q['c']} {q['flags']}</b>{o}</div><div>{md(c)}"+(''.join(f"<p>{a['l']}) {md(a['t'])[3:-4]}</p>" for a in q['alts']) if len(q['alts'])>2 else '')+'</div></div>'
open('rev/r.html','w').write(h)
with sync_playwright() as p:
    b=p.chromium.launch();g=b.new_page(viewport={'width':2400,'height':900});g.goto('file:///home/claude/nac/rev/r.html');g.screenshot(path=out,full_page=True);b.close()
from PIL import Image
i=Image.open(out);print(i.size)
