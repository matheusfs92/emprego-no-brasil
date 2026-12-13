import json, urllib.request
# API SIDRA IBGE: IPCA 12 meses (tabela 1737 var 2266) e PMS volume servicos var anual (tabela 8163 var 11626) - best effort
def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'emprego-no-brasil'})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())
out={}
try:
    d=get('https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/last%201')
    out['ipca_12m']={'periodo':d[1]['D3N'],'valor_pct':float(d[1]['V'])}
except Exception as e: out['ipca_erro']=str(e)
json.dump(out, open('ibge.json','w'), ensure_ascii=False, indent=2)
print(out)
