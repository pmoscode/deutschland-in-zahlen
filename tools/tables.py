import sys,re,html
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(s): super().__init__(); s.tables=[]; s.stack=[]; s.cell=None; s.skip=0
    def handle_starttag(s,t,a):
        a=dict(a)
        if t=='table': s.stack.append([]) 
        elif t=='tr' and s.stack: s.stack[-1].append([])
        elif t in('td','th') and s.stack and s.stack[-1]: s.cell={'t':'','href':None}; s.stack[-1][-1].append(s.cell)
        elif t=='a' and s.cell is not None and s.cell['href'] is None and a.get('href','').startswith('/wiki/') and 'Datei:' not in a.get('href',''): s.cell['href']=a['href']
        elif t in('sup','style') : s.skip+=1
        elif t=='br' and s.cell is not None: s.cell['t']+=' '
    def handle_endtag(s,t):
        if t=='table' and s.stack: s.tables.append(s.stack.pop())
        elif t in('td','th'): s.cell=None
        elif t in('sup','style'): s.skip=max(0,s.skip-1)
    def handle_data(s,d):
        if s.cell is not None and not s.skip: s.cell['t']+=d
def tables(f):
    p=P(); p.feed(open(f).read()); return p.tables
if __name__=='__main__':
    for i,t in enumerate(tables(sys.argv[1])):
        print('#',i,len(t))
        for r in t[:int(sys.argv[2])]: print([ (re.sub(r'\s+',' ',c['t']).strip(),c['href']) for c in r])
