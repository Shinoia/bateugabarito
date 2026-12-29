# folha de conferência: prova, de..ate
import json,sys,html,re
from playwright.sync_api import sync_playwright
def folha(pasta,nome,a,b,sai):
    T=json.load(open(pasta+'/t.json'))[nome];g=T['g'];h='<meta charset=utf-8><style>body{font:11px Arial;margin:0;width:1500px;columns:4;column-gap:6px}div{break-inside:avoid;border:1px solid #888;margin:0 0 6px;padding:3px}img{max-width:100%;max-height:420px;display:block}b{color:#c00}i{color:#06c}</style>'
    for q in T['q'][a:b]:
        k=str(q['num']);r=q.get('c') or g.get(k) or g.get(k+'-'+['esp','fra','ing'][q['vez']] if q['vez']<3 else '')
        h+=f"<div><b>{k}/{q['vez']} p{q['pg']} {q.get('disc') or q['area']} gab {r} {q.get('fl')}</b>"+''.join(f"<i>comum:</i><img src='{i}' style='max-height:170px;border:1px dashed #06c'>" for i,_ in q['com'])
        h+=re.sub(r'!\[\]\(([^)]+)\)',r"<img src='\1'>",html.escape(q['ctx']).replace('\n','<br>'))+''.join('<br>%s) %s'%(x['l'],html.escape(x['t'])) for x in q['alts'] if not q.get('toda'))+'</div>'
    open(pasta+'/f.html','w').write(h)
    with sync_playwright() as p:
        br=p.chromium.launch();pg=br.new_page(viewport=dict(width=1520,height=900));pg.goto('file:///home/claude/vest/'+pasta+'/f.html');pg.screenshot(path=sai,full_page=True);br.close()
if __name__=='__main__':folha(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5])
