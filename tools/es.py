import json
def es(f,prefix='DE',fix=None):
    d=json.load(open(f)); ids=d['id']; size=d['size']
    idx={k:d['dimension'][k]['category']['index'] for k in ids}
    year=list(idx['time'])[0]
    res={}
    import itertools
    rev={k:{i:v for v,i in idx[k].items()} for k in ids}
    for flat,val in d['value'].items():
        flat=int(flat); coords={}
        for k,s in zip(reversed(ids),reversed(size)):
            coords[k]=rev[k][flat%s]; flat//=s
        if not coords['geo'].startswith(prefix): continue
        key=coords['geo'] if not fix else (coords['geo'],coords[fix])
        res[key]=val
    return year,res
