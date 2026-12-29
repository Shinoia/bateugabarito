import pymupdf,re,glob,collections,json,os
def linhas(p):
    W=sorted(p.get_text('words'),key=lambda w:((w[1]+w[3])/2,w[0]));R=[]
    for w in W:
        y=(w[1]+w[3])/2
        if R and abs(R[-1][0]-y)<4:R[-1][1].append(w)
        else:R.append([y,[w]])
    return [' '.join(w[4] for w in sorted(r[1],key=lambda w:w[0])) for r in R]
def le(f):
    d=pymupdf.open(f);out=[]
    for i,p in enumerate(d):
        if i>40 and len(d)>60 and i<len(d)-3:continue
        L=linhas(p);n=0;s=[]
        for l in L:
            for m in re.finditer(r'(?<!\d)(\d{1,2})\s+((?:[^\W\d]|[ .()-])*?)\s*((?:(?:[A-D*]|Anulad\w+|ANUL\w*|Nula|NULA|N|–|-)\s+){3}(?:[A-D*]|Anulad\w+|ANUL\w*|Nula|NULA|N|–|-))(?=\s|$)',l):
                s.append((int(m[1]),m[2].strip(),m[3].split()));n+=1
        if n>15:out.append((i,s,' '.join(L)[:600]))
    return out,len(d)
if __name__=='__main__':
    for f in sorted(glob.glob('zz/uece-*-gabarito.pdf')):
        o,n=le(f);pr=pymupdf.open(f.replace('gabarito','prova'));cad=set(re.findall(r'(?i)gabarito deste caderno[^\d]{0,20}(\d)',' '.join(p.get_text() for p in pr)))
        t=' '.join(p.get_text() for p in list(pymupdf.open(f))[:12])
        print(os.path.basename(f),n,'cad',cad,'pags prova',len(pr),[(i,len(s),collections.Counter(x[1] for x in s).most_common(12)) for i,s,_ in o],'DEF' if re.search(r'(?i)definitiv',t) else '')
