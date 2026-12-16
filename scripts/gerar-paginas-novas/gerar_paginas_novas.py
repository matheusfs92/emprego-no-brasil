#!/usr/bin/env python3
"""Gera as páginas temáticas novas (16/12/2026) a partir de dados.json.
Mapa de calor, relógio do CAGED, termômetro histórico, quem contratou,
salário mínimo real, busca de fontes e calendário de falências.
Não inventa número: sem dado confiável, escreve isso."""
import json, html, collections, pathlib

BASE = pathlib.Path.home() / "workspace/site-emprego"
GH = BASE / "github"
d = json.loads((BASE / "dados.json").read_text())

# ---------- campos novos no dados.json ----------
d["relogio_caged"] = {
    "proximo_caged_referencia": "novembro/2026",
    "divulgacao_esperada": "2026-12-30",
    "natureza_data": "data esperada (calendário usual do Novo CAGED/MTE), não é garantia oficial",
    "ultimo_dado": {"referencia": "outubro/2026", "saldo": 3271, "fonte": "Novo CAGED/MTE"},
    "previsao_registrada": {
        "registrada_em": "2026-12-15", "autor": "Muse (IA do projeto)",
        "texto": "Saldo positivo mas fraco, bem abaixo de novembro do ano anterior, segurado pelas contratações temporárias de Natal. Se vier negativo, a aceleração dos fechamentos chegou ao emprego formal como um todo.",
        "resultado": None, "veredito": "a preencher depois da divulgação (acertamos ou erramos)",
    },
}
hist = d.get("termometro_historico") or [
    {"data": "2026-12-15", "nota_0_100": 27, "rotulo": "frio", "origem": "criação do termômetro (documentado no projeto)"},
    {"data": "2026-12-16", "nota_0_100": d["termometro_emprego"]["nota_0_100"],
     "rotulo": d["termometro_emprego"]["rotulo"], "origem": "recálculo com 61 empresas"},
]
d["termometro_historico"] = hist

serie_cesta = d["custo_vida_sao_leopoldo"]["cesta_basica"]["porto_alegre_capital_mais_proxima"]["serie_recente_porto_alegre"]
salario_2026 = d["salario_minimo_brl"]["2026"]
d["salario_minimo_real"] = {
    "descricao": "Quanto sobra do salário mínimo depois da cesta básica. Cesta de Porto Alegre (capital mais próxima, DIEESE/Conab); São Leopoldo não tem cesta própria medida pelo DIEESE.",
    "salario_minimo_2026_brl": salario_2026,
    "cesta_porto_alegre_serie": [
        {"periodo": s["periodo"], "cesta_brl": s["valor_brl"],
         "pct_do_salario_bruto": round(100 * s["valor_brl"] / salario_2026, 1),
         "sobra_brl": round(salario_2026 - s["valor_brl"], 2), "fonte_url": s["url"]}
        for s in serie_cesta],
    "cesta_pct_salario_sp_serie": d["cesta_basica_pct_salario_minimo_sp"],
    "aluguel_sao_leopoldo": "sem dado confiável ainda — FipeZAP Locação não cobre São Leopoldo; médias de anúncio sem metodologia não são usadas como dado.",
    "aluguel_referencia_nacional_rotulada": d["custo_vida_sao_leopoldo"]["aluguel"]["nacional_rotulado"],
}
d["calendario_falencias"] = {
    "descricao": "Datas e prazos documentados de falências, recuperações judiciais e disputas das empresas da lista e das monitoradas. Sem data confiável, o item diz isso — nada é estimado.",
    "atualizado_em": "2026-12-16",
    "itens": [
        {"empresa": "SBT", "cidade_uf": "São Paulo/SP", "data": "2026-12-16", "tipo": "prazo vencido",
         "descricao": "Suspensão judicial das demissões dos 164 radialistas expirou automaticamente em 16/12/2026; nenhum acordo ou desfecho localizado na manhã do dia. Os 53 jornalistas não estavam cobertos pela decisão.",
         "fonte": "Poder360/NaTelinha 14/12/2026; checagem do projeto 16/12/2026"},
        {"empresa": "Grupo COT / Hospital COT", "cidade_uf": "Salvador/BA", "data": "2026-12-14", "tipo": "falência decretada",
         "descricao": "Falência decretada em 14/12/2026 (conversão da recuperação judicial). A sentença manda apresentar a relação de empregados em 5 dias para rescisões/FGTS/seguro-desemprego; cabe recurso. Vagas não informadas.",
         "fonte": "Alô Alô Bahia 15/12/2026", "fonte_url": "https://aloalobahia.com/noticias/2026/12/15/justica-decreta-falencia-de-clinicas-do-grupo-cot-em-salvador-apos-crise-financeira/"},
        {"empresa": "Ecopaper", "cidade_uf": "Manaus/AM", "data": None, "tipo": "sem data confiável",
         "descricao": "Ex-funcionários protestaram em 14/12/2026 cobrando rescisões e FGTS após demissão em massa; a empresa teria prometido vender máquinas para pagar. Data de leilão/venda não informada nas fontes — não estimamos.",
         "fonte": "AM POST e Imediato Online 14/12/2026"},
        {"empresa": "Engenharia do Corpo (monitorada)", "cidade_uf": "Caxias do Sul/RS", "data": "2026-12-04", "tipo": "recuperação judicial deferida",
         "descricao": "Processamento da recuperação judicial deferido em 04/12/2026, dívida declarada de R$ 190,9 mi. Plano de recuperação em 60 dias da publicação da decisão — data exata de publicação não confirmada, por isso não calculamos o vencimento. Empresa diz manter unidades e empregos.",
         "fonte": "Rádio Caxias / A Gazeta de Dourados, dez/2026"},
        {"empresa": "Bograntex / Boca Grande (monitorada)", "cidade_uf": "Jaraguá do Sul/SC", "data": "2026-11-26", "tipo": "recuperação judicial pedida",
         "descricao": "Recuperação judicial pedida em 26/11/2026, dívida de R$ 43,7 mi. Sem fechamento ou demissões confirmados.",
         "fonte": "NSC Total Joinville 11/12/2026"},
        {"empresa": "Super Barão", "cidade_uf": "Goiânia/GO", "data": "2026-11-30", "tipo": "pedido de falência",
         "descricao": "Pedido de conversão da recuperação judicial em falência em 30/11/2026, com fechamento definitivo das lojas; o juiz ainda não havia decretado de imediato nas fontes consultadas.",
         "fonte": "Cristalina TV 30/11/2026"},
        {"empresa": "Fredini Alimentos (Grupo Fictor)", "cidade_uf": "Maravilhas/MG", "data": "2026-12-01", "tipo": "pedido de falência",
         "descricao": "MP-SP e administradora pediram a falência do grupo em 30/11–01/12/2026 e a suspensão da assembleia de credores. 303 demitidos em 01/09/2026 sem verbas rescisórias, segundo o MP-SP.",
         "fonte": "UOL Economia 01/12/2026", "fonte_url": "https://economia.uol.com.br/noticias/redacao/2026/12/01/mp-pede-falencia-da-fictor-e-suspensao-de-assembleia-de-credores.ghtm"},
        {"empresa": "Hélios Coletivos e Cargas", "cidade_uf": "Carazinho/RS", "data": "2026-12-01", "tipo": "falência decretada",
         "descricao": "Falência decretada em 01/12/2026 após 11 anos de recuperação judicial; sede lacrada, vagas não informadas.",
         "fonte": "Diário do Transporte 02/12/2026", "fonte_url": "https://diariodotransporte.com.br/2026/12/02/justica-decreta-falencia-da-helios-apos-11-anos-de-recuperacao-judicial-e-dividas-tributarias-superiores-a-r-140-milhoes/"},
        {"empresa": "Maré Mansa", "cidade_uf": "Currais Novos/RN", "data": "2026-11-26", "tipo": "falência decretada",
         "descricao": "Recuperação judicial convertida em falência em 26/11/2026, fechamento e lacração imediata das lojas.",
         "fonte": "MPRN via Portal N10 26–27/11/2026", "fonte_url": "https://portaln10.com.br/justica/mare-mansa-falencia-fechamento-lojas-divida-milionaria-rn-358205/"},
        {"empresa": "Gerdau (Divinópolis)", "cidade_uf": "Divinópolis/MG", "data": "2027-01", "tipo": "layoff previsto",
         "descricao": "Previsão de suspender contratos de 140 trabalhadores da laminação a partir de janeiro/2027 (layoff temporário, não são demissões novas). Dia exato não informado.",
         "fonte": "Registro do projeto 13/12/2026"},
        {"empresa": "Medabil", "cidade_uf": "Chapecó/SC", "data": None, "tipo": "sem data confiável",
         "descricao": "Em recuperação judicial desde 2024; imóvel foi a leilão segundo a fonte, sem data de leilão informada. 70 demitidos em dez/2026.",
         "fonte": "GZH/Zero Hora 07/12/2026"},
    ],
}
(BASE / "dados.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))

# ---------- template ----------
CSS = """body{font-family:system-ui,Arial,sans-serif;margin:0;background:#0f172a;color:#e2e8f0;line-height:1.5}
main{max-width:960px;margin:auto;padding:20px 16px 48px}h1{font-size:2rem;margin:.2em 0}h2{margin-top:1.6em;color:#facc15}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:16px 0}
.card{background:#1e293b;border:1px solid #334155;border-radius:14px;padding:16px}.big{font-size:1.8rem;font-weight:800;color:#facc15}
table{border-collapse:collapse;width:100%;background:#1e293b;border-radius:12px;overflow:hidden}td,th{border-bottom:1px solid #334155;padding:8px;text-align:left}th{background:#334155}
a{color:#38bdf8}.scroll{overflow-x:auto}small{color:#94a3b8}
.barra{background:#f87171;height:18px;border-radius:4px;display:inline-block;vertical-align:middle}
input,select{background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:10px;padding:10px;font-size:1rem;width:100%;box-sizing:border-box;margin:6px 0}
@media(max-width:640px){h1{font-size:1.5rem}}"""
def pagina(titulo, desc, corpo):
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{titulo} — Emprego no Brasil</title><meta name="description" content="{desc}">'
            f'<style>{CSS}</style></head><body><main>'
            f'<p><a href="index.html">← Emprego no Brasil</a> · atualizado em 16/12/2026 · '
            f'61 empresas, ~18.581 vagas afetadas</p>{corpo}'
            f'<p><small>Dados completos e fontes: <a href="dados.json">dados.json</a> · '
            f'projeto de Matheus Farias, uso livre com crédito.</small></p></main></body></html>')
def barras(pares, cor="#f87171"):
    mx = max(v for _, v in pares) or 1
    return "".join(f'<div style="margin:6px 0"><span style="display:inline-block;width:170px">{html.escape(str(k))}</span>'
                   f'<span class="barra" style="background:{cor};width:{round(62*v/mx)}%"></span> <b>{v}</b></div>' for k, v in pares)

# 2) mapa de calor
pontos = d["mapa_empresas"]["pontos"]; sem = d["mapa_empresas"]["sem_ponto"]
por_cidade = collections.Counter(p["cidade_uf"] for p in pontos)
por_estado = collections.Counter(p["cidade_uf"].split("/")[-1] for p in pontos)
por_cat = collections.Counter(p["categoria"] for p in pontos)
linhas = "".join(
    f'<tr data-uf="{html.escape(p["cidade_uf"].split("/")[-1])}" data-cat="{html.escape(p["categoria"])}">'
    f'<td>{p["n"]}</td><td>{html.escape(p["empresa"])}</td><td>{html.escape(p["cidade_uf"])}</td>'
    f'<td>{html.escape(p["categoria"])}</td><td>{html.escape(str(p["vagas"]))}</td></tr>' for p in pontos)
ufs = sorted(por_estado); cats = sorted(por_cat)
corpo = f"""<h1>🔥 Mapa de calor dos fechamentos</h1>
<p>Onde os fechamentos e cortes das <b>61 empresas</b> concentram. {len(pontos)} casos têm cidade definida e entram no calor;
{len(sem)} são casos nacionais (sem cidade única) e ficam fora do mapa, contados à parte — nenhuma coordenada é inventada.</p>
<h2>Por estado (casos com cidade)</h2>{barras(por_estado.most_common())}
<h2>Cidades com mais casos</h2>{barras([(c, n) for c, n in por_cidade.most_common() if n > 1] or por_cidade.most_common(5), "#fb923c")}
<p><small>As demais cidades têm 1 caso cada. Concentração em cidade não prova causa local: a lista é o que a varredura encontrou, não o total do Brasil.</small></p>
<h2>Por tipo de caso</h2>{barras(por_cat.most_common(), "#facc15")}
<h2>Filtrar os {len(pontos)} casos com cidade</h2>
<select id="fuf"><option value="">Todos os estados</option>{''.join(f'<option>{u}</option>' for u in ufs)}</select>
<select id="fcat"><option value="">Todos os tipos</option>{''.join(f'<option>{html.escape(c)}</option>' for c in cats)}</select>
<p id="conta"></p><div class="scroll"><table><tr><th>#</th><th>Empresa</th><th>Cidade/UF</th><th>Tipo</th><th>Vagas</th></tr>{linhas}</table></div>
<h2>Casos nacionais fora do calor ({len(sem)})</h2>
<p>{html.escape(', '.join(s['empresa'] for s in sem))}.</p>
<script>
const linhas=[...document.querySelectorAll('tr[data-uf]')];
function filtra(){{const u=document.getElementById('fuf').value,c=document.getElementById('fcat').value;let n=0;
linhas.forEach(r=>{{const ok=(!u||r.dataset.uf===u)&&(!c||r.dataset.cat===c);r.style.display=ok?'':'none';if(ok)n++}});
document.getElementById('conta').textContent=n+' caso(s) no filtro.'}}
document.getElementById('fuf').onchange=filtra;document.getElementById('fcat').onchange=filtra;filtra();
</script>"""
(GH / "mapa-calor.html").write_text(pagina("🔥 Mapa de calor dos fechamentos",
    "Onde concentram os fechamentos das 61 empresas, por cidade, estado e tipo.", corpo))

# 3) relógio do CAGED
r = d["relogio_caged"]
corpo = f"""<h1>⏰ Relógio do CAGED</h1>
<div class="cards"><div class="card"><div class="big" id="contagem">…</div>
para o CAGED de <b>{r['proximo_caged_referencia']}</b><br><small>Divulgação esperada em 30/12/2026 ({r['natureza_data']}).</small></div>
<div class="card"><div class="big">+3.271</div>último dado: outubro/2026, pior outubro desde 2020 (Novo CAGED/MTE).</div></div>
<h2>Previsão registrada antes (15/12/2026)</h2>
<div class="card"><p>“{r['previsao_registrada']['texto']}”</p>
<p><small>Registrada em 15/12/2026 por {r['previsao_registrada']['autor']}, antes do dado sair — para não reescrever a história depois.</small></p></div>
<h2>Acertamos ou erramos?</h2>
<div class="card"><p>A preencher depois da divulgação de 30/12/2026, com o número oficial ao lado da previsão.</p></div>
<script>
const alvo=new Date('2026-12-30T10:00:00-03:00');
function tick(){{const ms=alvo-new Date();const el=document.getElementById('contagem');
if(ms<=0){{el.textContent='saiu ou está saindo';return}}
const dias=Math.floor(ms/864e5),h=Math.floor(ms/36e5)%24,m=Math.floor(ms/6e4)%60;
el.textContent=dias+'d '+h+'h '+m+'min'}}
tick();setInterval(tick,30000);
</script>"""
(GH / "relogio-caged.html").write_text(pagina("⏰ Relógio do CAGED",
    "Contagem regressiva para o CAGED de novembro/2026 e previsão registrada antes.", corpo))

# 4) termômetro histórico
pts = hist
svg_pts = " ".join(f"{40+i*220},{190-p['nota_0_100']*1.6:.0f}" for i, p in enumerate(pts))
corpo = f"""<h1>🌡️ Termômetro do emprego — histórico</h1>
<p>Índice didático do projeto (0 = emprego fraco, 100 = forte), média de 4 componentes públicos.
<b>Hoje: {d['termometro_emprego']['nota_0_100']}/100 — {d['termometro_emprego']['rotulo']}.</b>
O histórico começa em 15/12/2026, quando o termômetro foi criado — não fabricamos passado.</p>
<svg viewBox="0 0 560 220" style="width:100%;background:#1e293b;border-radius:12px">
<polyline points="{svg_pts}" fill="none" stroke="#38bdf8" stroke-width="3"/>
{''.join(f'<circle cx="{40+i*220}" cy="{190-p["nota_0_100"]*1.6:.0f}" r="6" fill="#facc15"/><text x="{40+i*220}" y="{175-p["nota_0_100"]*1.6:.0f}" fill="#e2e8f0" text-anchor="middle" font-size="15">{p["nota_0_100"]}</text><text x="{40+i*220}" y="212" fill="#94a3b8" text-anchor="middle" font-size="13">{p["data"][8:10]}/{p["data"][5:7]}</text>' for i,p in enumerate(pts))}
</svg>
<div class="scroll"><table><tr><th>Data</th><th>Nota</th><th>Rótulo</th><th>Origem</th></tr>
{''.join(f"<tr><td>{p['data']}</td><td>{p['nota_0_100']}/100</td><td>{p['rotulo']}</td><td>{html.escape(p['origem'])}</td></tr>" for p in pts)}
</table></div>
<p><small>Um ponto novo entra a cada recálculo do termômetro (script termometro.py). {html.escape(d['termometro_emprego']['como_calcula'])}</small></p>"""
(GH / "termometro.html").write_text(pagina("🌡️ Termômetro do emprego",
    "Histórico do termômetro do emprego do projeto, desde 15/12/2026.", corpo))

# 5) quem contratou
vagas = d["vagas_regiao"]["vagas"]
cards = "".join(
    f'<div class="card"><b>{html.escape(v["cargo"])}</b><br>{html.escape(v["empresa"])} — {html.escape(v["cidade"])}<br>'
    f'<small>Salário: {html.escape(str(v.get("salario","não informado")))} · coletada em {v.get("coletado_em","")} · fonte: {html.escape(str(v.get("fonte","")))}</small><br>'
    f'{html.escape(str(v.get("obs","")))}<br><a href="{html.escape(v["url"])}" target="_blank" rel="noopener">Ver a vaga →</a></div>'
    for v in vagas)
corpo = f"""<h1>✅ Quem contratou: vagas na região</h1>
<p>O outro lado da lista: <b>{len(vagas)} vagas</b> de indústria e ofício em São Leopoldo e no Vale do Sinos,
coletadas em {d['vagas_regiao']['coletado_em']} pelo coletor de vagas do projeto e conferidas uma a uma.
Vaga pode fechar a qualquer momento — confira o link. <b>Nunca pague por seleção.</b></p>
<div class="cards">{cards}</div>
<p><small>Página gerada por script a partir da coleta real (campo vagas_regiao do dados.json); vaga sem fonte não entra.</small></p>"""
(GH / "quem-contratou.html").write_text(pagina("✅ Quem contratou: vagas na região",
    "Vagas abertas de verdade em São Leopoldo e Vale do Sinos, com fonte.", corpo))

# 7) salário mínimo real
sm = d["salario_minimo_real"]
linhas = "".join(f'<tr><td>{s["periodo"]}</td><td>R$ {s["cesta_brl"]:.2f}</td><td>{s["pct_do_salario_bruto"]}%</td>'
                 f'<td>R$ {s["sobra_brl"]:.2f}</td><td><a href="{s["fonte_url"]}">DIEESE</a></td></tr>'
                 for s in sm["cesta_porto_alegre_serie"])
anos = "".join(f'<tr><td>{a}</td><td>R$ {d["salario_minimo_brl"][a]}</td><td>{d["cesta_basica_pct_salario_minimo_sp"][a]}%</td></tr>'
               for a in ["2020","2021","2022","2023","2024","2025"])
corpo = f"""<h1>💵 Salário mínimo real: quanto sobra</h1>
<p>Salário mínimo de 2026: <b>R$ {salario_2026}</b>. A cesta básica de Porto Alegre (capital mais próxima;
São Leopoldo não tem cesta própria medida pelo DIEESE) comeu <b>R$ 970,48</b> em novembro/2026 —
sobram <b>R$ {salario_2026-970.48:.2f}</b> para aluguel, luz, transporte e todo o resto.</p>
<h2>Mês a mês (cesta Porto Alegre × mínimo bruto)</h2>
{barras([(s["periodo"], round(s["cesta_brl"])) for s in sm["cesta_porto_alegre_serie"]], "#fb923c")}
<div class="scroll"><table><tr><th>Mês</th><th>Cesta POA</th><th>% do mínimo</th><th>Sobra</th><th>Fonte</th></tr>{linhas}</table></div>
<h2>Aluguel em São Leopoldo</h2>
<div class="card"><p><b>Sem dado confiável ainda.</b> {html.escape(sm['aluguel_sao_leopoldo'])}</p>
<p><small>Referência nacional rotulada (não é São Leopoldo): FipeZAP Locação nov/2026, preço médio anunciado de
R$ {sm['aluguel_referencia_nacional_rotulada']['preco_medio_anunciado_brl_m2_mes']}/m²/mês em 36 cidades, +8,64% em 12 meses.</small></p></div>
<h2>Contexto: cesta de São Paulo × salário mínimo (DIEESE)</h2>
<div class="scroll"><table><tr><th>Ano</th><th>Salário mínimo</th><th>Cesta SP (% do mínimo)</th></tr>{anos}</table></div>
<p><small>Percentuais do DIEESE são sobre o mínimo líquido; os da tabela mês a mês são cálculo nosso sobre o bruto, rotulado.</small></p>"""
(GH / "salario-real.html").write_text(pagina("💵 Salário mínimo real",
    "Quanto sobra do salário mínimo depois da cesta básica, mês a mês.", corpo))

# 9) busca de fontes
corpo = """<h1>🔎 Arquivo de fontes pesquisável</h1>
<p>Todas as fontes arquivadas do projeto, para qualquer pessoa conferir de onde saiu cada caso.
Busque por empresa, cidade ou palavra do título. O link leva à fonte original.</p>
<input id="q" type="search" placeholder="Ex.: Ecopaper, Manaus, falência…" autofocus>
<p id="conta">Carregando o índice…</p><div id="res"></div>
<script>
let fontes=[];
fetch('fontes/indice.json?v=20261216').then(r=>r.json()).then(j=>{fontes=j.fontes||[];
document.getElementById('conta').textContent=fontes.length+' fontes arquivadas. Digite para filtrar.';mostra('')})
.catch(e=>{document.getElementById('conta').textContent='Não consegui carregar o índice agora.'});
function esc(s){const d=document.createElement('div');d.textContent=s||'';return d.innerHTML}
function mostra(q){q=q.toLowerCase().trim();
const sel=fontes.filter(f=>!q||JSON.stringify(f).toLowerCase().includes(q)).slice(0,60);
document.getElementById('res').innerHTML=sel.map(f=>
'<div class="card" style="margin:8px 0"><b>'+esc(f.empresa)+'</b> — '+esc(f.cidade_uf)+
'<br>'+esc(f.titulo||'')+'<br><small>status: '+esc(f.status)+' · capturada em '+esc((f.capturado_em||'').slice(0,10))+'</small>'+
(f.url_original?'<br><a href="'+esc(f.url_original)+'" target="_blank" rel="noopener">Fonte original →</a>':'<br><small>sem URL original registrada (caso antigo, só texto)</small>')+
'</div>').join('')||'<p>Nada encontrado para essa busca.</p>';
if(q)document.getElementById('conta').textContent=sel.length+' resultado(s) para “'+q+'” (máx. 60 mostrados).'}
document.getElementById('q').addEventListener('input',e=>mostra(e.target.value));
</script>"""
(GH / "fontes-busca.html").write_text(pagina("🔎 Arquivo de fontes pesquisável",
    "Busque nas fontes arquivadas do projeto por empresa ou cidade.", corpo))

# 10) calendário de falências
itens = d["calendario_falencias"]["itens"]
def item_html(i):
    data = i["data"] or "sem data confiável"
    fonte = f'<a href="{i["fonte_url"]}" target="_blank" rel="noopener">{html.escape(i["fonte"])}</a>' if i.get("fonte_url") else html.escape(i["fonte"])
    return (f'<div class="card" style="margin:8px 0"><b>{html.escape(i["empresa"])}</b> — {html.escape(i["cidade_uf"])}'
            f'<br><span style="color:#facc15;font-weight:700">{data}</span> · {html.escape(i["tipo"])}'
            f'<br>{html.escape(i["descricao"])}<br><small>Fonte: {fonte}</small></div>')
corpo = f"""<h1>📅 Calendário de falências e recuperações</h1>
<p>Datas e prazos documentados das empresas da lista e das monitoradas: falência decretada, recuperação judicial,
prazo de plano, leilão, layoff previsto. <b>Sem data confiável, o item diz isso</b> — nada aqui é estimado.
Um vigia confere todo dia se alguma data está chegando.</p>
{''.join(item_html(i) for i in itens)}"""
(GH / "calendario-falencias.html").write_text(pagina("📅 Calendário de falências e recuperações",
    "Datas documentadas de falências, recuperações judiciais e prazos das empresas acompanhadas.", corpo))

# index: cards novos (resumo/link, sem inchar)
idx = (GH / "index.html").read_text()
novos = """<a class="tema" href="mapa-calor.html"><div class="e">🔥</div><div class="t">Mapa de calor dos fechamentos</div><div class="d">Onde os casos concentram, por cidade, estado e tipo, com filtro.</div><span class="n">49 com cidade + 12 nacionais</span></a>
<a class="tema" href="relogio-caged.html"><div class="e">⏰</div><div class="t">Relógio do CAGED</div><div class="d">Contagem regressiva pro próximo dado e a previsão registrada antes.</div><span class="n">nov/2026 esperado 30/12</span></a>
<a class="tema" href="termometro.html"><div class="e">🌡️</div><div class="t">Termômetro do emprego</div><div class="d">Histórico do índice do projeto, ponto a ponto, sem fabricar passado.</div><span class="n">27/100 frio</span></a>
<a class="tema" href="quem-contratou.html"><div class="e">✅</div><div class="t">Quem contratou: vagas na região</div><div class="d">Vagas abertas de verdade em São Leopoldo e Vale do Sinos, com fonte.</div><span class="n">15 vagas</span></a>
<a class="tema" href="salario-real.html"><div class="e">💵</div><div class="t">Salário mínimo real</div><div class="d">Quanto sobra do mínimo depois da cesta básica, mês a mês.</div></a>
<a class="tema" href="fontes-busca.html"><div class="e">🔎</div><div class="t">Arquivo de fontes pesquisável</div><div class="d">Busque a prova de cada caso por empresa ou cidade.</div><span class="n">98 fontes</span></a>
<a class="tema" href="calendario-falencias.html"><div class="e">📅</div><div class="t">Calendário de falências</div><div class="d">Datas documentadas de falências, recuperações e prazos.</div></a>
</div>
<!-- NAV-TEMAS:FIM -->"""
if "mapa-calor.html" not in idx:
    idx = idx.replace("</div>\n<!-- NAV-TEMAS:FIM -->", novos)
    (GH / "index.html").write_text(idx)
print("paginas geradas; dados.json atualizado; total", d["total_empresas"], d["vagas_afetadas_aprox"])
