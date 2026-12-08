import json,sys,os,time,urllib.request,urllib.parse,urllib.error
imgs=json.load(open(sys.argv[1])); out=sys.argv[2]
UA={'User-Agent':'DeutschlandInteraktivBuilder/1.0 (educational map project; python-urllib)'}
fail=[]
for k,f in imgs.items():
    dst=os.path.join(out,k+'.png')
    if os.path.exists(dst) and os.path.getsize(dst)>200: continue
    w=160 if k.startswith('F') or k=='DEF' else 120
    url='https://de.wikipedia.org/wiki/Spezial:Dateipfad/'+urllib.parse.quote(f.replace(' ','_'))+'?width=%d'%w
    for a in range(6):
        try:
            data=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60).read()
            if data[:4]!=b'\x89PNG' and data[:3]!=b'\xff\xd8\xff': raise ValueError('not image')
            open(dst,'wb').write(data); break
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(int(e.headers.get('Retry-After') or 10)); continue
            fail.append((k,f,e.code)); break
        except Exception as e:
            fail.append((k,f,str(e))); break
    time.sleep(0.25)
print('fail',fail)
