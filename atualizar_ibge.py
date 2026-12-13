import json, urllib.request
def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'emprego-no-brasil'})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())
out={}
try:
    d=get('https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/63,2266/p/last%2013')
    rows=d[1:]
    mensal=[r for r in rows if r['D2C']=='63'][-1]
    idx=[r for r in rows if r['D2C']=='2266']
    acum=(float(idx[-1]['V'])/float(idx[0]['V'])-1)*100
    out['ipca']={'periodo':mensal['D3N'],'mensal_pct':float(mensal['V']),'acumulado_12m_pct':round(acum,2)}
except Exception as e: out['erro']=str(e)
json.dump(out, open('ibge.json','w'), ensure_ascii=False, indent=2)
print(out)
