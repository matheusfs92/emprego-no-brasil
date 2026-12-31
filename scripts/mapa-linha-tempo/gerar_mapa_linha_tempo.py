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
 50:("Cortando vagas / demitindo","2026-12","anúncio em 11/12/2026; sindicatos falam 338 atingidos (166 MG + 146 DF + 26 gráficos em nov/2026)"),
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
 61:("Cortando vagas / demitindo","2026-12","protesto/notícia em 14/12/2026; demissões a partir de 20/08/2026"),
 62:("Fechando fábrica / unidade","2026-12","falência decretada em 03/06/2026; fábrica leiloada em nov/2026; notícia/varredura em dez/2026"),
 63:("Cortando vagas / demitindo","2026-12","demissões relatadas ao SINDPD/SC em 12/12/2026"),
 64:("Cortando vagas / demitindo","2026-12","demissões coletivas denunciadas em 11/12/2026"),
 65:("Cortando vagas / demitindo","2026-11","cortes desde 19/11/2026, nova rodada no início de dez/2026"),
 66:("Fechando lojas / varejo","2026-12","8 lojas fechadas em out/2026 + São Manuel/SP em dez/2026"),
 67:("Cortando vagas / demitindo","2026-12","demissões em reunião coletiva em 11/12/2026"),
 68:("Cortando vagas / demitindo","2026-12","redução acumulada de 12 meses até set/2026 (não é corte único)"),
 69:("Cortando vagas / demitindo","2026-12","assembleia em 07/12/2026, estado de greve por verbas rescisórias dos 140 demitidos; data/motivo das demissões não informados"),
 70:("Fechando fábrica / unidade","2026-12","operações fabris encerradas em meados de nov/2026; noticiado em 17/12/2026"),
 71:("Fechando fábrica / unidade","2026-12","encerramento anunciado em 18/12/2026, após quase 30 anos"),
 72:("Fechando lojas / varejo","2026-12","fechamento das 2 lojas anunciado pela empresa em 18/12/2026, atribuído ao fim da 6x1/início da 5x2; demais lojas abertas"),
 73:("Fechando lojas / varejo","2026-12","encerramento e autofalência pedida em 08/12/2026, ainda sem sentença"),
 74:("Cortando vagas / demitindo","2026-08","falência confirmada em 25/08/2026; cerca de 1.000 demitidos entre ago e set/2026; acordo de R$ 72 milhões restabelecido em 15/12/2026, sem data de pagamento"),
 75:("Saindo do Brasil / encerrando operação","2026-12","temporada brasileira cancelada em 04/12/2026; contratos dos tripulantes rescindidos em 16/12/2026; cerca de 600 tripulantes no total, brasileiros não informados"),
 76:("Cortando vagas / demitindo","2026-12","cerca de 35 desligamentos efetivados em dezembro/2026; cidade exata não informada (área do sindicato: São Paulo, Osasco e região); reunião em 23/12/2026 e homologações em 28 e 29/12/2026"),
 77:("Cortando vagas / demitindo","2026-12","cerca de 30 desligados na semana de 22/12/2026, sem acerto segundo o sindicato; plantas em Canoas e Sapucaia do Sul/RS, divisão por planta não informada; em recuperação judicial"),
 78:("Saindo do Brasil / encerrando operação","2026-12","recuperação judicial convertida em falência, decretação noticiada em 11/12/2026 (dia exato não localizado); 11 unidades fechadas; vagas não informadas"),
 79:("Saindo do Brasil / encerrando operação","2026-12","falência decretada em 04/12/2026; vagas não informadas"),
 80:("Fechando fábrica / unidade","2026-12","fechamento comunicado aos funcionários em 18/12/2026; vagas não informadas (manchete de ~200 não confirmada)"),
 81:("Fechando fábrica / unidade","2026-12","falência decretada em 04/12/2026; créditos de R$ 53,36 milhões; vagas não informadas"),
 82:("Saindo do Brasil / encerrando operação","2026-12","saída do Brasil relatada só por posts de funcionários no LinkedIn (dez/2026), sem imprensa localizada; CNPJ da holding ainda ativo em 18/12/2026; vagas não informadas"),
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
 "Salvador/BA":(-12.97,-38.50),"Manaus/AM":(-3.12,-60.02),
 "Monte Belo do Sul/RS":(-29.16,-51.63),
 "Florianópolis/SC":(-27.59,-48.55),"Blumenau/SC":(-26.92,-49.07),
 "Joinville/SC":(-26.30,-48.85),"Braço do Norte/SC":(-28.27,-49.16),
 "Brasília/DF":(-15.79,-47.88),"Rio de Janeiro/RJ":(-22.91,-43.17),"Santos/SP":(-23.96,-46.33),
 "Natal/RN":(-5.79,-35.21),"Santa Cruz do Sul/RS":(-29.72,-52.43),
 "Itabira/MG":(-19.62,-43.23),"Jaguariúna/SP":(-22.71,-46.99),
}
# Cabo Verde Mineração também é "MG" no dados.json; coordenada própria por n:
COORD_POR_N = {14:(-21.47,-46.35)}  # Cabo Verde/Muzambinho-MG
# Sem cidade única: nunca inventar coordenada
SEM_CIDADE_UNICA = {"Brasil","Norte/Nordeste","SP/MG/GO","Belo Horizonte/MG e Brasília/DF",
 "Paraná (várias cidades)","Interior de SP (várias cidades)","Taquara e Novo Hamburgo/RS","São Paulo/Osasco e região/SP","Canoas/Sapucaia do Sul/RS","São Bento do Sul/SC e Visconde do Rio Branco/MG"}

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
        circles.append(f'<circle cx="{x}" cy="{y}" r="7.5" fill="#f87171" stroke="#0f172a" '
            f'stroke-width="1.5" style="cursor:pointer" onclick="mostraEmpresa({i})">'
            f'<title>{html.escape(titulo)}</title></circle>')
        infos.append({"t":titulo,"c":p["categoria"],"v":str(p["vagas"]),
                      "d":p["data_nota"] or p["mes_anuncio"] or "sem data registrada"})
    lista_sem = "".join(
        f'<li><b>{p["n"]}. {html.escape(p["empresa"])}</b> ({html.escape(p["cidade_uf"])}) — '
        f'{html.escape(p["categoria"])} · vagas: {html.escape(str(p["vagas"]))} · {html.escape(p["data_nota"])}</li>'
        for p in sem_ponto)
    max_e = max(m["empresas"] for m in meses)
    barras = ""
    for m in meses:
        ano,mm = m["mes"].split("-"); rot = f'{MESES[int(mm)-1]}/{ano[2:]}'
        destaque = ' lt-destaque' if m["mes"] >= "2026-11" else ''
        barras += (f'<div class="lt-linha{destaque}"><span class="lt-mes">{rot}</span>'
          f'<span class="lt-trilha"><span class="lt-barra" style="width:{max(4,round(m["empresas"]/max_e*100))}%"></span></span>'
          f'<span class="lt-valor"><b>{m["empresas"]}</b> empresas · ~{fmt(m["vagas_aprox"])} vagas'
          f'{" ("+str(m["sem_numero"])+" sem número)" if m["sem_numero"] else ""}</span></div>')
    ultimos = [m for m in meses if m["mes"] >= "2026-11"]
    soma_ultimos = sum(m["empresas"] for m in ultimos)
    chips = "".join(
        f'<div class="dm-chip"><b>{m["empresas"]}</b><span>casos em {MESES[int(m["mes"].split("-")[1])-1]}/{m["mes"][2:4]}</span></div>'
        for m in ultimos)
    return f'''<!-- MAPA-LINHA-TEMPO:INICIO -->
<style>
.destaque-mapa{{margin:22px 0 8px;padding:22px;border:2px solid #facc15;border-radius:20px;background:linear-gradient(160deg,#16233f,#0f172a 65%);box-shadow:0 10px 34px rgba(0,0,0,.45)}}
.destaque-mapa h2{{margin:0 0 6px;font-size:1.65rem;line-height:1.25}}
.destaque-mapa .dm-sub{{margin:0 0 14px;color:#cbd5e1}}
.dm-chips{{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 16px}}
.dm-chip{{background:#1e293b;border:1px solid #475569;border-radius:14px;padding:8px 16px;text-align:center}}
.dm-chip b{{display:block;font-size:1.7rem;color:#f87171;line-height:1.1}}
.dm-chip span{{font-size:.85rem;color:#cbd5e1}}
.dm-grade{{display:grid;grid-template-columns:1.05fr .95fr;gap:20px;align-items:start}}
.dm-grade h3{{margin:0 0 8px;color:#facc15}}
.dm-mapa svg{{width:100%;height:auto;display:block}}
.dm-mapa circle{{transition:r .12s}}
.dm-mapa circle:hover{{r:10;fill:#facc15}}
#empresa-mapa{{border-color:#facc15;min-height:64px;margin-top:10px}}
.lt-linha{{display:grid;grid-template-columns:58px 1fr;gap:4px 10px;align-items:center;margin:9px 0}}
.lt-mes{{font-weight:700;color:#cbd5e1}}
.lt-trilha{{background:#1e293b;border-radius:6px;height:20px;overflow:hidden}}
.lt-barra{{display:block;height:100%;background:#64748b;border-radius:6px}}
.lt-destaque .lt-barra{{background:linear-gradient(90deg,#f87171,#dc2626)}}
.lt-destaque .lt-mes{{color:#facc15}}
.lt-valor{{grid-column:2;font-size:.92rem;color:#e2e8f0}}
.dm-sem{{margin-top:18px}}
.dm-sem ul{{columns:2;column-gap:28px;margin:8px 0;padding-left:20px}}
.dm-sem li{{break-inside:avoid;margin:0 0 8px}}
@media(max-width:760px){{.dm-grade{{grid-template-columns:1fr}}.destaque-mapa{{padding:16px 14px}}.destaque-mapa h2{{font-size:1.35rem}}.dm-sem ul{{columns:1}}}}
</style>
<section class="destaque-mapa">
<h2>🗺️ {soma_ultimos} dos {total} casos só em novembro e dezembro — está acelerando</h2>
<p class="dm-sub">Mapa e linha do tempo das <b>{total} empresas</b> fechando ou cortando vagas no Brasil (~{fmt(dados["vagas_afetadas_aprox"])} vagas afetadas). De março a outubro eram de 1 a 4 casos por mês; em novembro e dezembro a lista disparou.</p>
<div class="dm-chips">{chips}<div class="dm-chip"><b>{soma_ultimos} de {total}</b><span>casos nos dois últimos meses</span></div></div>
<div class="dm-grade">
<div class="dm-mapa">
<h3>Onde estão as empresas</h3>
<p style="margin:0 0 6px">Um ponto por empresa com cidade identificada ({len(pontos)} pontos). <b>Clique num ponto</b> para ver nome, cidade/UF, categoria, vagas e data do anúncio/notícia.</p>
<svg viewBox="0 0 640 620" role="img" aria-label="Mapa do Brasil com as empresas da lista">
<polygon points="{poly}" fill="#1e293b" stroke="#64748b" stroke-width="2"/>
{''.join(circles)}
</svg>
<div id="empresa-mapa" class="card">👆 Clique num ponto do mapa para ver os dados da empresa.</div>
</div>
<div>
<h3>📈 Linha do tempo: quando os casos apareceram</h3>
<p style="margin:0 0 6px">Mês a mês, <b>pela data do anúncio/notícia</b> registrada na varredura (não é a data em que cada demissão aconteceu; parte é anunciada para o futuro). Vagas aproximadas; empresa sem número informado não soma vagas.</p>
{barras}
<p><small>O Grupo Mateus (6.673 vagas, redução líquida do fim de 2025 ao 1º tri/2026) está no mês aproximado de mar/26 e infla as vagas daquele mês. Acumulado final: {meses[-1]["acumulado_empresas"]} empresas, ~{fmt(meses[-1]["acumulado_vagas_aprox"])} vagas.</small></p>
</div>
</div>
<div class="dm-sem">
<h3>Casos nacionais / sem cidade única ({len(sem_ponto)})</h3>
<p style="margin:0">Estes não têm um ponto só no mapa — são operações no país inteiro ou em várias cidades. Não inventamos coordenada para eles:</p>
<ul>{lista_sem}</ul>
</div>
<p style="margin:10px 0 0"><small>Mapa e linha do tempo gerados por script a partir dos dados da lista (scripts/mapa-linha-tempo no repositório). Coordenadas aproximadas do município; pontos da mesma cidade são deslocados só para não sobrepor. Total segue {total} empresas, ~{fmt(dados["vagas_afetadas_aprox"])} vagas afetadas — é a mesma lista, só vista de outro jeito.</small></p>
</section>
<script>
var EMPRESAS_MAPA={json.dumps(infos,ensure_ascii=False)};
function mostraEmpresa(i){{var e=EMPRESAS_MAPA[i];document.getElementById('empresa-mapa').innerHTML='<b>'+e.t+'</b><br>'+e.c+' · vagas: '+e.v+'<br>'+e.d;}}
</script>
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
        # remove o bloco antigo onde estiver e reinsere em destaque,
        # logo após os cards principais (antes da linha da API)
        h = re.sub(r"<!-- MAPA-LINHA-TEMPO:INICIO -->.*?<!-- MAPA-LINHA-TEMPO:FIM -->\n?",
                   "", h, flags=re.S)
        ancora = "<p>Dados para consulta automática"
        if ancora not in h:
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
