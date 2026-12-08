import json,sys,urllib.request,urllib.parse
def q(table, typ=3, jahr=None, where_extra=''):
    sql=f"SELECT * FROM verwaltungsgrenzen_gesamt LEFT OUTER JOIN {table} ON ags = ags2 and jahr = jahr2 WHERE typ = {typ}" + (f" AND jahr = {jahr} AND jahr2 = {jahr}" if jahr else '') + where_extra
    layer={"source":{"type":"dataLayer","dataSource":{"type":"queryTable","workspaceId":"gdb","query":sql,"oidFields":"id","geometryType":"esriGeometryPolygon","spatialReference":{"wkid":25832}}}}
    p={'layer':json.dumps(layer),'where':'1=1','outFields':'*','returnGeometry':'false','f':'json'}
    req=urllib.request.Request('https://www.gis-idmz.nrw.de/arcgis/rest/services/stba/regionalatlas/MapServer/dynamicLayer/query',data=urllib.parse.urlencode(p).encode(),headers={'User-Agent':'DeutschlandInteraktivBuilder/1.0'})
    return json.load(urllib.request.urlopen(req,timeout=120))
if __name__=='__main__':
    d=q(sys.argv[1], int(sys.argv[2]) if len(sys.argv)>2 else 3, sys.argv[3] if len(sys.argv)>3 else None)
    if 'error' in d: print(d['error']); sys.exit()
    fs=d['features']; print(len(fs)); 
    yrs=sorted({f['attributes'].get('jahr') for f in fs}); print('years',yrs[:3],yrs[-3:])
    print(fs[-1]['attributes'])
