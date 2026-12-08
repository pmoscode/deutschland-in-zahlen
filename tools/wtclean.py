import re,html
def strip_templates(s):
    out=[];depth=0;i=0
    while i<len(s):
        if s.startswith('{{',i): depth+=1;i+=2;continue
        if s.startswith('}}',i) and depth: depth-=1;i+=2;continue
        if not depth: out.append(s[i])
        i+=1
    return ''.join(out)
def clean(s, keep_templates=False):
    s=re.sub(r'<ref[^>]*/>','',s); s=re.sub(r'<ref.*?</ref>','',s,flags=re.S); s=re.sub(r'<!--.*?-->','',s,flags=re.S)
    s=re.sub(r'\{\{(?:nowrap|Nowrap|nobr)\|([^{}]*)\}\}',r'\1',s)
    s=re.sub(r'\{\{(?:FN|Fn|Anker|Siehe|Hauptartikel)[^{}]*\}\}','',s)
    if not keep_templates: s=strip_templates(s)
    s=re.sub(r'\[\[(?:Datei|File|Bild|Kategorie):[^\[\]]*(?:\[\[[^\]]*\]\][^\[\]]*)*\]\]','',s)
    s=re.sub(r'\[\[[^\]|]*\|([^\]]*)\]\]',r'\1',s); s=re.sub(r'\[\[([^\]]*)\]\]',r'\1',s)
    s=re.sub(r'\[https?://\S+\s([^\]]*)\]',r'\1',s); s=re.sub(r'\[https?://\S+\]','',s)
    s=re.sub(r"'{2,}",'',s); s=re.sub(r'<br\s*/?>',' ',s); s=re.sub(r'<[^>]+>','',s)
    s=html.unescape(s).replace('\xa0',' ')
    return re.sub(r'[ \t]+',' ',s).strip()
def infobox(wt,name):
    i=wt.find('{{'+name)
    if i<0: return {}
    depth=0;j=i
    while j<len(wt):
        if wt.startswith('{{',j): depth+=1;j+=2;continue
        if wt.startswith('}}',j):
            depth-=1;j+=2
            if depth==0: break
            continue
        j+=1
    body=wt[i+2:j-2]
    # split on top-level |
    parts=[];depth=0;cur='';k=0
    while k<len(body):
        two=body[k:k+2]
        if two in('{{','[['): depth+=1;cur+=two;k+=2;continue
        if two in('}}',']]'): depth-=1;cur+=two;k+=2;continue
        if body[k]=='|' and depth==0: parts.append(cur);cur='';k+=1;continue
        cur+=body[k];k+=1
    parts.append(cur)
    d={}
    for p in parts[1:]:
        if '=' in p:
            a,b=p.split('=',1); d[a.strip()]=b.strip()
    return d
def section(wt,title,maxpar=2,maxlen=900):
    m=re.search(r'\n==\s*'+title+r'\s*==\s*\n(.*?)(?=\n==[^=])',wt,flags=re.S)
    if not m: return ''
    body=m.group(1)
    body=re.sub(r'(?m)^=+[^=\n]+=+\s*$','\n',body)
    paras=[]
    for p in re.split(r'\n\s*\n',body):
        p=p.strip()
        if not p or p.startswith(('{|','|','!','[[Datei','[[Bild','<gallery','*','#',':','=')): 
            if p.startswith('==='): continue
            continue
        c=clean(p)
        if len(c)>60: paras.append(c)
        if len(paras)>=maxpar: break
    t=' '.join(paras)
    if len(t)>maxlen: t=t[:maxlen].rsplit('. ',1)[0]+'.'
    return t
