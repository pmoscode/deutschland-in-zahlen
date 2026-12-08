import urllib.error,json,urllib.request,urllib.parse,time,sys
UA={'User-Agent':'DeutschlandInteraktivBuilder/1.0 (educational map project; python-urllib)'}
def api(params):
    params.update(format='json',formatversion='2')
    for a in range(8):
        try:
            req=urllib.request.Request('https://de.wikipedia.org/w/api.php',data=urllib.parse.urlencode(params).encode(),headers=UA)
            return json.load(urllib.request.urlopen(req,timeout=60))
        except urllib.error.HTTPError as e:
            w=int(e.headers.get('Retry-After') or 0) or 5*(a+1); print('retry',e.code,w,flush=True); time.sleep(w)
    raise SystemExit('failed')
m=json.load(open(sys.argv[1]))
titles=[v['title'] for v in m.values()]+sys.argv[3].split('|')
out={}
for i in range(0,len(titles),20):
    ch=titles[i:i+20]
    d=api({'action':'query','prop':'revisions','rvprop':'content','rvslots':'main','titles':'|'.join(ch),'redirects':1})
    red={r['from']:r['to'] for r in d['query'].get('redirects',[])}
    pages={p['title']:p for p in d['query']['pages']}
    for t in ch:
        p=pages.get(red.get(t,t),{})
        out.setdefault(t,{})['wt']=p.get('revisions',[{}])[0].get('slots',{}).get('main',{}).get('content','')
        out[t]['final']=red.get(t,t)
    time.sleep(2)
for i in range(0,len(titles),20):
    ch=titles[i:i+20]
    d=api({'action':'query','prop':'extracts','exintro':1,'explaintext':1,'titles':'|'.join(ch),'redirects':1})
    red={r['from']:r['to'] for r in d['query'].get('redirects',[])}
    pages={p['title']:p for p in d['query']['pages']}
    for t in ch: out[t]['intro']=pages.get(red.get(t,t),{}).get('extract','')
    time.sleep(2)
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False)
print(len(out), sum(1 for v in out.values() if not v['wt']), sum(1 for v in out.values() if not v['intro']))
