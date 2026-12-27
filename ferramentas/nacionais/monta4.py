import glob,re,shutil,os,subprocess,json
J=json.load(open('jud.json'))
for f in sorted(glob.glob('z2/anv/*.pdf')):
    b=os.path.basename(f)
    if 'discursiva' in b: continue
    a=re.search(r'cebraspe-(\d+)',b)[1];m=re.search(r'area-(\d)',b);k='a'+m[1] if m else 'comp' if 'complem' in b else 'esp' if 'especif' in b else 'bas'
    n=f'anv-{a}-{k}';shutil.copy(f,f"pdf/{n}{'-gab' if 'gabarito' in b else ''}.pdf")
    if 'gabarito' in b:
        t=subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True).stdout.split('Aplicação')[1].split('GABARITOS')[0]
        print(n,'|',re.sub(r'\s+',' ',t))
