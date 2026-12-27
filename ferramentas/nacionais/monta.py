import glob,re,shutil,os
C={}
for f in sorted(glob.glob('z2/petrobras-cebraspe-*/*.pdf')):
    b=os.path.basename(f);a=re.search(r'cebraspe-(\d+)',b)[1];e=re.search(r'enfase-(\d+)|basicos',b);n=f"pet-{a}-"+('e%02d'%int(e[1]) if e[1] else 'bas')
    shutil.copy(f,f"pdf/{n}{'-gab' if 'gabarito' in b else ''}.pdf")
for f in sorted(glob.glob('z2/bndes-cesgranrio-*/*.pdf')): 
    b=os.path.basename(f)
    if 'discursiva' in b: continue
    print(b)
