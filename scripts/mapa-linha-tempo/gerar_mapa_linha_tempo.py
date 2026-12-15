#!/usr/bin/env python3
"""Gera mapa das empresas + linha do tempo a partir do dados.json.

Uso:
  python3 gerar_mapa_linha_tempo.py [--dados CAMINHO] [--index CAMINHO]
      [--snippet CAMINHO] [--sem-index]

- Lê a lista `empresas` do dados.json (nome, cidade_uf, vagas).
- Categoria e mês do anúncio/notícia vêm da tabela METADADOS abaixo,
  montada a partir do registro da varredura (empresas.md). Empresa nova
  sem metadado entra como "sem data registrada" e, se a cidade não estiver
  na tabela de coordenadas, fica na lista "sem ponto no mapa" — nunca
  inventa coordenada nem data.
- Atualiza no dados.json os campos `mapa_empresas` e `linha_do_tempo`.
- Insere/atualiza as seções no index.html entre os marcadores
  <!-- MAPA-LINHA-TEMPO:INICIO --> e <!-- MAPA-LINHA-TEMPO:FIM -->.
  Se os marcadores não existirem, insere antes de "<h2>Salário mínimo".
- Sem API externa: coordenadas aproximadas das cidades embutidas e
  contorno simplificado do Brasil desenhado em SVG.
Só biblioteca padrão.
"""
import argparse, html, json, re, sys
from pathlib import Path

# n -> (categoria, "AAAA-MM" do anúncio/notícia ou None, nota de data)
METADADOS = {
 1:("Fechando fábrica / unidade","2026-12","fechou em 02/12/2026"),
 2:("Fechando fábrica / unidade","2026-11","anúncio em 12/11/2026, fechamento até o fim do 2º tri/2027"),
 3:("Fechando fábrica / unidade","2026-06","fechou em 30/06/2026"),
 4:("Fechando fábrica / unidade","2026-08","anúncio em 31/08/2026"),
 5:("Fechando fábrica / unidade","2026-07","fechou em 04/07/2026"),
 6:("Fechando fábrica / unidade","2026-11","anúncio em 09/11/2026"),
 7:("Fechando fábrica / unidade","2026-12","anúncio em 07–08/12/2026"),
 8:("Fechando fábrica / unidade","2026-07","anúncio em 17/07/2026"),
 9:("Fechando fábrica / unidade","2026-09","25/09/2026"),
 10:("Fechando fábrica / unidade","2026-10","comunicado em 29/10/2026"),
 11:("Fechando fábrica / unidade","2026-11","encerramento confirmado em 03/11/2026"),
 12:("Reduzindo produção / paralisando","2026-11","anúncio em 05/11/2026"),
 13:("Reduzindo produção / paralisando","2026-10","suspensão em 07/10/2026"),
 14:("Reduzindo produção / paralisando","2026-09","paralisação em setembro/2026"),
 15:("Reduzindo produção / paralisando","2026-11","anúncio em 04/11/2026"),
 16:("Saindo do Brasil / encerrando operação","2026-12","dezembro/2026"),
 17:("Saindo do Brasil / encerrando operação","2026-12","anúncio em 07/12/2026"),
 18:("Reduzindo produção / paralisando","2026-12","paralisação a partir de 14/12/2026"),
 19:("Cortando vagas / demitindo","2026-12","01/12/2026"),
 20:("Fechando lojas / varejo","2026-03","redução líquida do fim de 2025 ao 1º tri/2026 (mês aproximado)"),
 21:("Fechando lojas / varejo","2026-08","13–14/08/2026"),
 22:("Cortando vagas / demitindo","2026-11","novembro/2026"),
 23:("Cortando vagas / demitindo","2026-11","24/11/2026"),
 24:("Cortando vagas / demitindo","2026-11","novembro/2026"),
 25:("Saindo do Brasil / encerrando operação","2026-12","anúncio em 07/12/2026"),
 26:("Cortando vagas / demitindo","2026-12","comunicado em 09/12/2026"),
 27:("Cortando vagas / demitindo","2026-12","04/12/2026"),
 28:("Fechando fábrica / unidade","2026-12","anúncio em 09/12/2026"),
 29:("Fechando fábrica / unidade","2026-12","anúncio em 07/12/2026"),
 30:("Fechando lojas / varejo","2026-11","pedido de falência em 30/11/2026"),
 31:("Fechando fábrica / unidade","2026-12","encerramento em 01/12/2026"),
 32:("Fechando fábrica / unidade","2026-10","anúncio em 29/10/2026"),
 33:("Fechando fábrica / unidade","2026-04","anúncio em 29/04/2026"),
 34:("Saindo do Brasil / encerrando operação","2026-08","anúncio em 25/08/2026"),
 35:("Cortando vagas / demitindo","2026-12","anúncio em 10/12/2026"),
 36:("Fechando lojas / varejo","2026-07","plano anunciado em 07–09/07/2026"),
 37:("Cortando vagas / demitindo","2026-11","fim de novembro/2026"),
 38:("Fechando fábrica / unidade","2026-11","comunicado em 30/11/2026"),
 39:("Fechando lojas / varejo","2026-11","anúncio em 29/11/2026"),
 40:("Reduzindo produção / paralisando","2026-11","anúncio em 03–04/11/2026"),
 41:("Fechando fábrica / unidade","2026-03","produção encerrada em março/2026"),
 42:("Fechando fábrica / unidade","2026-08","falência decretada em 10/08/2026"),
 43:("Fechando fábrica / unidade","2026-09","demissões em 01/09/2026"),
 44:("Cortando vagas / demitindo","2026-11","12/11/2026"),
 45:("Cortando vagas / demitindo","2026-12","início de dezembro/2026"),
 46:("Cortando vagas / demitindo","2026-12","09/12/2026"),
 47:("Cortando vagas / demitindo","2026-11","cortes desde novembro/2026"),
 48:("Cortando vagas / demitindo","2026-11","03/11/2026"),
 49:("Cortando vagas / demitindo","2026-11","novembro/2026"),
 50:("Cortando vagas / demitindo","2026-12","anúncio em 11/12/2026"),
 51:("Fechando fábrica / unidade","2026-12","encerramento em 11/12/2026"),
 52:("Cortando vagas / demitindo","2026-11","novembro/2026"),
 53:("Fechando fábrica / unidade","2026-11","anúncio em 23/11/2026"),
 54:("Saindo do Brasil / encerrando operação","2026-12","falência decretada em 01/12/2026"),
 55:("Fechando lojas / varejo","2026-11","falência decretada em 26/11/2026"),
 56:("Reduzindo produção / paralisando","2026-11","divulgado em 20/11/2026"),
 57:("Fechando fábrica / unidade","2026-11","divulgado em 20/11/2026"),
 58:("Cortando vagas / demitindo","2026-12","anúncio em 10/12/2026"),
 59:("Cortando vagas / demitindo","2026-11","19/11/2026"),
 60:("Saindo do Brasil / encerrando operação","2026-12","falência decretada em 14/12/2026"),
}

# cidade_uf (como está no dados.json) -> (lat, lon) aproximados do município
COORDENADAS = {
 "Guarapuava/PR":(-25.39,-51.46),"Contagem/MG":(-19.93,-44.05),
 "Indaiatuba/SP":(-23.09,-47.21),"Andradas/MG":(-22.07,-46.57),
 "São Paulo/SP":(-23.55,-46.63),"Taquari/RS":(-29.80,-51.86),
 "Chapecó/SC":(-27.10,-52.62),"Jacareí/SP":(-23.30,-45.97),
 "Marília/SP":(-22.21,-49.95),"Schroeder/SC":(-26.41,-49.07),
 "Divinópolis/MG":(-20.14,-44.88),"Pará de Minas/MG":(-19.86,-44.61),
 "MG":(-20.53,-44.32),  # JMN: Desterro de Entre Rios/Piracema-MG
 "Ribas do Rio Pardo/MS":(-20.44,-53.76),"Diadema/SP":(-23.69,-46.62),
 "Três Corações/MG":(-21.69,-45.26),"Belo Horizonte/MG":(-19.92,-43.94),
 "SP":(-23.55,-46.63),  # Fernanda Yamamoto: São Paulo/SP
 "Luiz Alves/SC":(-26.72,-48.93),
 "SC/MS":(-26.74,-49.27),  # Grupo Cativa: unidade de Rio dos Cedros/SC
 "Goiânia/GO":(-16.68,-49.25),"Ponta Grossa/PR":(-25.09,-50.16),
 "Ibirama/SC":(-27.06,-49.52),"Bauru/SP":(-22.31,-49.06),
 "Franca/SP":(-20.54,-47.40),"Lages/SC":(-27.82,-50.33),
 "Anápolis/GO":(-16.33,-48.95),"Cordeirópolis/SP":(-22.48,-47.45),
 "Igrejinha/RS":(-29.57,-50.79),"Campo Alegre/SC":(-26.19,-49.27),
 "Maravilhas/MG":(-19.51,-44.67),
 "Jaguariaíva e Telêmaco Borba/PR":(-24.25,-49.71),  # ponto em Jaguariaíva
 "Uberlândia/MG":(-18.91,-48.28),"Brasília/DF":(-15.79,-47.88),
 "Três Coroas/RS":(-29.51,-50.78),"Carazinho/RS":(-28.29,-52.79),
 "Currais Novos/RN":(-6.26,-36.51),"Pirapora/MG":(-17.35,-44.94),
 "Várzea da Palma/MG":(-17.60,-44.73),"Nazaré/BA":(-13.04,-39.01),
 "Salvador/BA":(-12.97,-38.50),
}
# Cabo Verde Mineração também é "MG" no dados.json; coordenada própria por n:
COORD_POR_N = {14:(-21.47,-46.35)}  # Cabo Verde/Muzambinho-MG
# Sem cidade única: nunca inventar coordenada
SEM_CIDADE_UNICA = {"Brasil","Norte/Nordeste","SP/MG/GO"}

# Contorno simplificado do Brasil (lon, lat), só para referência visual
BRASIL = [(-51.5,4.4),(-50.0,0.5),(-44.0,-2.5),(-41.0,-2.9),(-38.5,-4.6),
 (-35.0,-5.8),(-34.8,-8.0),(-37.0,-11.0),(-39.0,-13.0),(-39.3,-17.5),
 (-40.5,-21.3),(-42.0,-22.9),(-45.4,-23.8),(-48.6,-26.0),(-48.7,-28.5),
 (-52.2,-32.2),(-53.4,-33.7),(-57.6,-30.2),(-57.0,-27.3),(-55.7,-25.5),
 (-54.6,-24.0),(-57.9,-22.6),(-58.2,-20.2),(-60.0,-17.5),(-63.0,-17.9),
 (-65.3,-17.5),(-69.6,-11.0),(-70.0,-9.0),(-73.8,-7.3),(-70.0,-4.2),
 (-66.9,0.2),(-60.0,1.2),(-56.0,2.0),(-53.9,4.2),(-51.5,4.4)]

MESES = ["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"]

def vagas_num(v):
    m = re.search(r"(\d[\d.]*)", str(v).replace("~",""))
    if not m or "não informado" in str(v): return None
    return int(m.group(1).replace(".",""))

def fmt(n): return f"{n:,}".replace(",",".")

def proj(lon, lat, w=640, h=620):
    x = (lon + 74.5) / 41.0 * w
    y = (5.5 - lat) / 40.0 * h
    return round(x,1), round(y,1)

def montar(dados):
    pontos, sem_ponto = [], []
    for e in dados["empresas"]:
        n = e["n"]; cat, mes, nota = METADADOS.get(n, ("sem categoria registrada", None, ""))
        item = {"n":n,"empresa":e["empresa"],"cidade_uf":e["cidade_uf"],
                "categoria":cat,"vagas":e["vagas"],"mes_anuncio":mes,"data_nota":nota}
        coord = COORD_POR_N.get(n) or COORDENADAS.get(e["cidade_uf"])
        if e["cidade_uf"] in SEM_CIDADE_UNICA or coord is None:
            item["motivo_sem_ponto"] = ("caso nacional / várias cidades, sem cidade única"
                if e["cidade_uf"] in SEM_CIDADE_UNICA else "cidade sem coordenada na tabela do script")
            sem_ponto.append(item)
        else:
            item["lat"], item["lon"] = coord
            pontos.append(item)
    # linha do tempo por mês do anúncio/notícia
    por_mes = {}
    for e in dados["empresas"]:
        cat, mes, nota = METADADOS.get(e["n"], (None, None, ""))
        if not mes: continue
        m = por_mes.setdefault(mes, {"mes":mes,"empresas":0,"vagas_aprox":0,"sem_numero":0,"nomes":[]})
        m["empresas"] += 1; m["nomes"].append(e["empresa"])
        v = vagas_num(e["vagas"])
        if v is None: m["sem_numero"] += 1
        else: m["vagas_aprox"] += v
    meses = [por_mes[k] for k in sorted(por_mes)]
    acum_e = acum_v = 0
    for m in meses:
        acum_e += m["empresas"]; acum_v += m["vagas_aprox"]
        m["acumulado_empresas"] = acum_e; m["acumulado_vagas_aprox"] = acum_v
    return pontos, sem_ponto, meses

def html_secoes(dados, pontos, sem_ponto, meses):
    total = dados["total_empresas"]
    poly = " ".join(f"{x},{y}" for x,y in (proj(lon,lat) for lon,lat in BRASIL))
    # desloca levemente pontos na mesma cidade para não sobrepor
    vistos = {}
    circles, infos = [], []
    for i,p in enumerate(pontos):
        chave = (p["lat"],p["lon"]); k = vistos.get(chave,0); vistos[chave]=k+1
        x,y = proj(p["lon"],p["lat"]); x += (k%3-1)*7; y += (k//3)*7 - (7 if k else 0)
        titulo = f'{p["n"]}. {p["empresa"]} — {p["cidade_uf"]}'
        circles.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#f87171" stroke="#0f172a" '
            f'stroke-width="1.5" style="cursor:pointer" onclick="mostraEmpresa({i})">'
            f'<title>{html.escape(titulo)}</title></circle>')
        infos.append({"t":titulo,"c":p["categoria"],"v":str(p["vagas"]),
                      "d":p["data_nota"] or p["mes_anuncio"] or "sem data registrada"})
    lista_sem = "".join(
        f'<li><b>{p["n"]}. {html.escape(p["empresa"])}</b> ({html.escape(p["cidade_uf"])}) — '
        f'{html.escape(p["categoria"])} · vagas: {html.escape(str(p["vagas"]))} · {html.escape(p["data_nota"])}</li>'
        for p in sem_ponto)
    max_e = max(m["empresas"] for m in meses); max_v = max(m["vagas_aprox"] for m in meses)
    barras = ""
    for m in meses:
        ano,mm = m["mes"].split("-"); rot = f'{MESES[int(mm)-1]}/{ano[2:]}'
        barras += (f'<div style="margin:6px 0"><span style="display:inline-block;width:64px">{rot}</span>'
          f'<span style="display:inline-block;background:#f87171;height:18px;width:{round(m["empresas"]/max_e*55)}%;max-width:55%;border-radius:4px;vertical-align:middle"></span> '
          f'<b>{m["empresas"]} empresas</b> · ~{fmt(m["vagas_aprox"])} vagas'
          f'{" ("+str(m["sem_numero"])+" sem número informado)" if m["sem_numero"] else ""}'
          f' · acumulado: {m["acumulado_empresas"]} empresas, ~{fmt(m["acumulado_vagas_aprox"])} vagas</div>')
    return f'''<!-- MAPA-LINHA-TEMPO:INICIO -->
<h2>🗺️ Mapa: onde estão as {total} empresas</h2>
<p>Um ponto por empresa com cidade identificada ({len(pontos)} pontos). <b>Clique num ponto</b> para ver nome, cidade/UF, categoria, vagas e data do anúncio/notícia. Coordenadas aproximadas do município; pontos da mesma cidade são deslocados só para não sobrepor.</p>
<svg viewBox="0 0 640 620" style="width:100%;max-width:560px;height:auto;display:block;margin:auto" role="img" aria-label="Mapa do Brasil com as empresas da lista">
<polygon points="{poly}" fill="#1e293b" stroke="#475569" stroke-width="2"/>
{''.join(circles)}
</svg>
<div id="empresa-mapa" class="card" style="min-height:64px">Clique num ponto do mapa para ver os dados da empresa.</div>
<script>
var EMPRESAS_MAPA={json.dumps(infos,ensure_ascii=False)};
function mostraEmpresa(i){{var e=EMPRESAS_MAPA[i];document.getElementById('empresa-mapa').innerHTML='<b>'+e.t+'</b><br>'+e.c+' · vagas: '+e.v+'<br>'+e.d;}}
</script>
<h3>Casos nacionais / sem cidade única ({len(sem_ponto)})</h3>
<p>Estes não têm um ponto só no mapa — são operações no país inteiro ou em várias cidades. Não inventamos coordenada para eles:</p>
<ul>{lista_sem}</ul>
<h2>📈 Linha do tempo: quando os casos apareceram</h2>
<p>Mês a mês, quantas empresas entraram na lista e quantas vagas somam — <b>pela data do anúncio/notícia</b> registrada na varredura (não é a data em que cada demissão aconteceu; parte é anunciada para o futuro). Vagas são aproximadas e empresas sem número informado não somam vagas. O Grupo Mateus (6.673, redução líquida do fim de 2025 ao 1º tri/2026) está no mês aproximado de mar/26 e infla aquele mês.</p>
{barras}
<p><small>Mapa e linha do tempo gerados por script a partir dos dados da lista (scripts/mapa-linha-tempo no repositório). Total segue {total} empresas, ~{fmt(dados["vagas_afetadas_aprox"])} vagas afetadas — é a mesma lista, só vista de outro jeito.</small></p>
<!-- MAPA-LINHA-TEMPO:FIM -->'''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dados", default=str(Path.home()/"workspace/site-emprego/dados.json"))
    ap.add_argument("--index", default=str(Path.home()/"workspace/site-emprego/github/index.html"))
    ap.add_argument("--snippet", default=str(Path(__file__).with_name("secoes-mapa-linha-tempo.html")))
    ap.add_argument("--sem-index", action="store_true")
    a = ap.parse_args()
    dados = json.loads(Path(a.dados).read_text(encoding="utf-8"))
    pontos, sem_ponto, meses = montar(dados)
    assert len(pontos)+len(sem_ponto) == dados["total_empresas"] == len(dados["empresas"])
    dados["mapa_empresas"] = {
      "descricao":"Pontos do mapa das empresas da lista: coordenadas aproximadas do município (tabela própria do script, sem API externa). Casos nacionais/sem cidade única ficam em sem_ponto, sem coordenada inventada.",
      "total_empresas":dados["total_empresas"],"com_ponto":len(pontos),"sem_ponto_total":len(sem_ponto),
      "pontos":pontos,"sem_ponto":sem_ponto}
    dados["linha_do_tempo"] = {
      "descricao":"Empresas e vagas por mês do anúncio/notícia registrado na varredura (não é a data de cada demissão; parte é anunciada para o futuro). Vagas aproximadas; sem número informado não soma. Grupo Mateus (6.673, fim de 2025 ao 1º tri/2026) está em 2026-03 como mês aproximado.",
      "por_mes":meses,
      "total_empresas":sum(m["empresas"] for m in meses),
      "total_vagas_aprox":sum(m["vagas_aprox"] for m in meses)}
    Path(a.dados).write_text(json.dumps(dados,ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
    snippet = html_secoes(dados,pontos,sem_ponto,meses)
    Path(a.snippet).write_text(snippet+"\n",encoding="utf-8")
    if not a.sem_index:
        idx = Path(a.index); h = idx.read_text(encoding="utf-8")
        if "<!-- MAPA-LINHA-TEMPO:INICIO -->" in h:
            h = re.sub(r"<!-- MAPA-LINHA-TEMPO:INICIO -->.*?<!-- MAPA-LINHA-TEMPO:FIM -->",
                       lambda _: snippet, h, flags=re.S)
        else:
            ancora = "<h2>Salário mínimo"
            assert ancora in h, "âncora não encontrada no index.html"
            h = h.replace(ancora, snippet+"\n"+ancora, 1)
        idx.write_text(h,encoding="utf-8")
    print(f"OK: {len(pontos)} pontos, {len(sem_ponto)} sem ponto, "
          f"{len(meses)} meses, total {dados['total_empresas']} empresas")
    for m in meses:
        print(m["mes"], m["empresas"], "empresas, ~", fmt(m["vagas_aprox"]), "vagas, acumulado",
              m["acumulado_empresas"])

if __name__ == "__main__":
    main()
