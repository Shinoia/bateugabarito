import glob,re,shutil,os,subprocess,json
M={}
for f in sorted(glob.glob('z2/mpu-2018/*.pdf')+glob.glob('z2/stj-20*/*.pdf')+glob.glob('z2/trf-2017/*.pdf')):
    b=os.path.basename(f);pre=f.split('/')[1]
    if pre=='mpu-2018': k=('a' if b.startswith('ana') else 't')+('bas' if 'basicos' in b else 'esp')
    elif 'cargo-' in b: k='c%02d'%int(re.search(r'cargo-(\d+)',b)[1])
    elif 'cb' in b: k=re.search(r'cb(\d)',b)[1]+'bas'
    else: k=('m' if 'medio' in b else 's')+'bas'
    n=f'{pre}-{k}';shutil.copy(f,f"pdf/{n}{'-gab' if 'gabarito' in b else ''}.pdf")
    if 'gabarito' in b:
        t=subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True).stdout
        t=t.split('Aplicação')[1].split('GABARITOS')[0].split('\n')[1:];t=re.sub(r'\s+',' ',' '.join(x for x in t if not re.search(r'\d_[A-Z]+|^\s*0\s*$',x))).strip();M[n]=t;print(n,'|',t)
json.dump(M,open('jud.json','w'),ensure_ascii=False)
