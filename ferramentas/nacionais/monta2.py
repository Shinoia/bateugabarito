import glob,re,shutil,os,json,pymupdf
M={}
for f in sorted(glob.glob('z2/bndes-cesgranrio-*/*prova.pdf')):
    b=os.path.basename(f)
    if 'discursiva' in b: continue
    a=re.search(r'cesgranrio-(\d+)',b)[1];t=pymupdf.open(f)[0].get_text()
    w=[int(x) for x in re.findall(r'(?m)^\s*(\d{1,2})\s*$',t)];big=[(s['size'],s['text'].strip()) for bl in pymupdf.open(f)[0].get_text('dict')['blocks'] for l in bl.get('lines',[]) for s in l['spans'] if re.fullmatch(r'\s*\d{1,2}\s*',s['text'])]
    p=int(max(big)[1]);n=f'bn-{a}-{p:02d}';shutil.copy(f,f'pdf/{n}.pdf');M[n]=b;print(n,b)
json.dump(M,open('bn.json','w'))
