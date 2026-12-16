#!/usr/bin/env python3
"""Gera, a partir de dados/logs REAIS (sem inventar nada):

1. painel-scripts.html  — última rodada de cada vigia, sinais, contador de
   acertos e estimativa de tokens evitados (rotulada estimativa).
   Sinal pendente ganha botão "acordar a Muse" com texto pronto copiável
   (não existe link direto garantido para a conversa; o botão copia o texto).
2. correcoes.html       — histórico erro -> regra nova, de
   esteira-automatica/correcoes.md.
3. promessas.html       — regenera a tabela com coluna de prazo e alerta
   visual de vencimento em 30/60/90 dias (prazos vêm de
   dados.json: arquivo_promessas.casos[].prazo; sem prazo = "sem prazo
   confiável registrado").
4. dados-csv/*.csv      — empresas, quem-investiu, promessas e
   estabelecimentos, a partir de dados.json.

Uso:  python3 gerar_paginas.py [--site ~/workspace/site-emprego/github]
Saída nas páginas do site (pasta github/). Depois é preciso publicar no
GitHub (put-file) e verificar ao vivo — este script só gera os arquivos.
Log ausente vira "sem registro", nunca número inventado.
"""
import argparse
import csv
import html
import io
import json
import os
import re
import sys
from datetime import date, datetime

HOME = os.path.expanduser("~")
sys.path.insert(0, os.path.join(HOME, "workspace/contador-scripts"))
import resumo_dia  # noqa: E402  (reusa leitura de logs + estimativa)

# Vigias mostrados no painel: nome, log, frequência conhecida.
VIGIAS = [
    ("Vigia empresas", "workspace/vigia-empresas/vigia.log", "de hora em hora"),
    ("Vigia regionais", "workspace/vigia-empresas/vigia-regionais.log", "de hora em hora"),
    ("Radar trabalhista", "workspace/radar-trabalhista/radar-trabalhista.log", "a cada 6h"),
    ("Vigia leis (CBS/tributário)", "workspace/vigia-leis/vigia-leis.log", "a cada 12h"),
    ("Vigia ações", "workspace/vigia-acoes/vigia-acoes.log", "1x/dia"),
    ("Vigia indicadores", "workspace/vigia-indicadores/vigia-indicadores.log", "a cada 6h"),
    ("Vigia importados", "workspace/vigia-importados/vigia-importados.log", "2x/dia"),
    ("Vigia recontratação", "workspace/vigia-recontratacao/vigia-recontratacao.log", "a cada 12h"),
    ("Conferidor de links", "workspace/conferidor-links/log.jsonl", "1x/dia"),
    ("Espelho X→Facebook", "workspace/espelho-x-facebook/espelho.log.jsonl", "de hora em hora + leitura logada 2x/dia"),
]

NAV = ('<nav class="nav-temas"><a href="index.html">🏠 Principal</a>'
       '<a href="painel-scripts.html"{p}>🤖 Painel dos scripts</a>'
       '<a href="correcoes.html"{c}>🧯 Correções dos scripts</a>'
       '<a href="promessas.html"{pr}>📜 Arquivo de promessas</a>'
       '<a href="quem-investiu.html">🏭 Quem investiu</a>'
       '<a href="fontes-busca.html">🔎 Fontes pesquisável</a></nav>')

CSS = """body{font-family:system-ui,Arial,sans-serif;margin:0;background:#0f172a;color:#e2e8f0;line-height:1.5}
main{max-width:960px;margin:auto;padding:20px 16px 48px} h1{font-size:2rem;margin:.2em 0} h2{margin-top:1.6em;color:#facc15}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:16px 0}
.card{background:#1e293b;border:1px solid #334155;border-radius:14px;padding:16px} .big{font-size:1.8rem;font-weight:800;color:#facc15}
table{border-collapse:collapse;width:100%;background:#1e293b;border-radius:12px;overflow:hidden} td,th{border-bottom:1px solid #334155;padding:8px;text-align:left;vertical-align:top} th{background:#334155}
a{color:#38bdf8} .scroll{overflow-x:auto} .voltar{display:inline-block;margin:6px 0 4px;font-weight:700}
.nav-temas{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}
.nav-temas a{background:#1e293b;border:1px solid #334155;border-radius:999px;padding:6px 14px;text-decoration:none;font-size:.92rem}
.nav-temas a.atual{border-color:#facc15;color:#facc15;font-weight:700}
.alerta30{background:#7f1d1d;color:#fecaca;font-weight:700;border-radius:8px;padding:2px 8px}
.alerta60{background:#713f12;color:#fde68a;font-weight:700;border-radius:8px;padding:2px 8px}
.alerta90{background:#365314;color:#d9f99d;font-weight:700;border-radius:8px;padding:2px 8px}
.vencido{background:#334155;color:#cbd5e1;border-radius:8px;padding:2px 8px}
button.acordar{background:#facc15;color:#111827;border:0;border-radius:999px;padding:8px 16px;font-weight:800;cursor:pointer}
@media(max-width:640px){body{font-size:15px}main{padding:14px 12px 40px}h1{font-size:1.5rem}td,th{padding:6px;font-size:14px}}"""


def pagina(titulo, desc, nav_atual, corpo, hoje):
    nav = NAV.format(
        p=' class="atual"' if nav_atual == "painel" else "",
        c=' class="atual"' if nav_atual == "correcoes" else "",
        pr=' class="atual"' if nav_atual == "promessas" else "")
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titulo)} — Emprego no Brasil</title>
<meta name="description" content="{html.escape(desc)}">
<style>{CSS}</style></head><body><main>
<a class="voltar" href="index.html">← Emprego no Brasil (página principal)</a>
<h1>{html.escape(titulo)}</h1>
<p>{html.escape(desc)}</p>
<p><small>Atualizado em {hoje} por Matheus Farias (@matheusfs1992), gerado por script a partir dos logs e dados reais. Dados completos e fontes: <a href="dados.json">dados.json</a> · <a href="llms.txt">llms.txt</a></small></p>
{nav}
<!-- CONTEUDO:INICIO -->
{corpo}
<!-- CONTEUDO:FIM -->
{nav}
<p><a class="voltar" href="index.html">← Voltar para a página principal</a></p>
</main></body></html>
"""


def ultima_linha_log(path):
    """(timestamp_str, linha) da última rodada registrada, ou None."""
    try:
        linhas = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except Exception:
        return None
    for linha in reversed(linhas):
        m = resumo_dia.TS.search(linha[:80])
        if m:
            return m.group(1), linha
    return None


def contador():
    """Lê acertos.md e devolve (scripts, total, ia, matheus)."""
    path = os.path.join(HOME, "workspace/contador-scripts/acertos.md")
    scripts = ia = matheus = total = 0
    try:
        for linha in open(path, encoding="utf-8"):
            if linha.startswith("| 20"):
                total += 1
                quem = linha.split("|")[3].strip()
                if quem.startswith("script"):
                    scripts += 1
                elif quem == "ia":
                    ia += 1
                elif quem == "matheus":
                    matheus += 1
    except Exception:
        pass
    return scripts, total, ia, matheus


def sinais_pendentes(hoje):
    """Sinais de hoje nos logs (linhas SINAL) — para o botão acordar."""
    pendentes = []
    for nome, rel, _freq in VIGIAS:
        r = resumo_dia.linhas_do_dia(os.path.join(HOME, rel), hoje)
        if not r:
            continue
        _linhas, sinais, _itens = r
        for s in sinais[-3:]:
            pendentes.append((nome, s.strip()[:300]))
    return pendentes


def gerar_painel(site, hoje):
    linhas_tab = []
    total_itens = 0
    for nome, rel, freq in VIGIAS:
        path = os.path.join(HOME, rel)
        ult = ultima_linha_log(path)
        r = resumo_dia.linhas_do_dia(path, hoje)
        itens_hoje = r[2] if r else 0
        rodadas_hoje = len(r[0]) if r else 0
        total_itens += itens_hoje
        if ult:
            ts, _linha = ult
            quando = ts.replace("T", " ") + (" (UTC)" if "-03" not in _linha[:80] else "")
        else:
            quando = "sem registro"
        linhas_tab.append(
            f"<tr><td><b>{html.escape(nome)}</b><br><small>{html.escape(freq)}</small></td>"
            f"<td>{html.escape(quando)}</td><td>{rodadas_hoje}</td><td>{itens_hoje:,}</td></tr>"
            .replace(",", "."))
    scripts, total, ia, matheus = contador()
    tokens = total_itens * resumo_dia.TOKENS_POR_ITEM
    pendentes = sinais_pendentes(hoje)
    if pendentes:
        blocos = []
        for nome, sinal in pendentes:
            texto = (f"Muse, confere este sinal do {nome}: {sinal} "
                     f"— confirma a fonte e me apresenta antes de qualquer publicação.")
            blocos.append(
                f"<div class='card'><p><b>{html.escape(nome)}</b></p>"
                f"<p>{html.escape(sinal)}</p>"
                f"<button class='acordar' onclick=\"navigator.clipboard.writeText("
                f"{json.dumps(texto)}).then(()=>this.textContent='Copiado! Cola na conversa com a Muse')\">"
                f"🔔 Acordar a Muse (copiar texto)</button></div>")
        secao_pendentes = ("<h2>🔔 Sinais registrados hoje nos logs</h2>"
                           "<p>Alguns já foram confirmados e tratados no mesmo dia (o painel mostra o registro do log, não uma fila). O botão copia o texto pronto; cole na conversa com a Muse. "
                           "Não existe link direto garantido do site para a conversa — por isso é copiar e colar, um toque e cola.</p>"
                           + "".join(blocos))
    else:
        secao_pendentes = ("<h2>🔔 Sinais registrados hoje nos logs</h2>"
                           "<p>Nenhum sinal registrado nos logs de hoje até a geração desta página. "
                           "Quando houver, ele aparece aqui com botão para copiar o texto e acordar a Muse.</p>")
    corpo = f"""
<div class="cards">
<div class="card"><div class="big">{scripts}/{total}</div>casos pegos pelos scripts<br><small>IA {ia} · Matheus {matheus} — contador honesto, caso a caso</small></div>
<div class="card"><div class="big">≈{tokens:,}</div>tokens de leitura evitados hoje<br><small><b>Estimativa</b>: {total_itens:,} itens varridos × ~{resumo_dia.TOKENS_POR_ITEM} tokens/item. Não é medidor exato e não desconta o custo de construir/testar os scripts.</small></div>
</div>
<h2>🤖 Última rodada de cada vigia</h2>
<p>Script vigia e avisa; quem confirma a fonte é gente; quem autoriza postar é o Matheus. Log ausente aparece como "sem registro" — nada aqui é inventado.</p>
<div class="scroll"><table><tr><th>Vigia</th><th>Última rodada registrada</th><th>Rodadas hoje</th><th>Itens varridos hoje</th></tr>
{''.join(linhas_tab)}</table></div>
{secao_pendentes}
<h2>📥 Baixar os dados (planilha CSV)</h2>
<p>Gerados por script a partir do <a href="dados.json">dados.json</a>:</p>
<ul>
<li><a href="dados-csv/empresas.csv">empresas.csv</a> — as empresas da lista</li>
<li><a href="dados-csv/quem-investiu.csv">quem-investiu.csv</a> — quem investiu/contratou</li>
<li><a href="dados-csv/promessas.csv">promessas.csv</a> — arquivo de promessas com prazos</li>
<li><a href="dados-csv/estabelecimentos.csv">estabelecimentos.csv</a> — estabelecimentos que fecharam (contagem separada)</li>
</ul>
""".replace(",", ".", 2) if False else f"""
<div class="cards">
<div class="card"><div class="big">{scripts}/{total}</div>casos pegos pelos scripts<br><small>IA {ia} · Matheus {matheus} — contador honesto, caso a caso</small></div>
<div class="card"><div class="big">≈{tokens:,}</div>tokens de leitura evitados hoje<br><small><b>Estimativa</b>: {total_itens:,} itens varridos × ~{resumo_dia.TOKENS_POR_ITEM} tokens/item. Não é medidor exato e não desconta o custo de construir/testar os scripts.</small></div>
</div>
<h2>🤖 Última rodada de cada vigia</h2>
<p>Script vigia e avisa; quem confirma a fonte é gente; quem autoriza postar é o Matheus. Log ausente aparece como "sem registro" — nada aqui é inventado.</p>
<div class="scroll"><table><tr><th>Vigia</th><th>Última rodada registrada</th><th>Rodadas hoje</th><th>Itens varridos hoje</th></tr>
{''.join(linhas_tab)}</table></div>
{secao_pendentes}
<h2>📥 Baixar os dados (planilha CSV)</h2>
<p>Gerados por script a partir do <a href="dados.json">dados.json</a>:</p>
<ul>
<li><a href="dados-csv/empresas.csv">empresas.csv</a> — as empresas da lista</li>
<li><a href="dados-csv/quem-investiu.csv">quem-investiu.csv</a> — quem investiu/contratou</li>
<li><a href="dados-csv/promessas.csv">promessas.csv</a> — arquivo de promessas com prazos</li>
<li><a href="dados-csv/estabelecimentos.csv">estabelecimentos.csv</a> — estabelecimentos que fecharam (contagem separada)</li>
</ul>
"""
    corpo = corpo.replace(f"{tokens:,}", f"{tokens:,}".replace(",", "."))
    corpo = corpo.replace(f"{total_itens:,}", f"{total_itens:,}".replace(",", "."))
    out = os.path.join(site, "painel-scripts.html")
    open(out, "w", encoding="utf-8").write(pagina(
        "🤖 Painel dos scripts",
        "Os scripts estão funcionando? Última rodada de cada vigia, contador de acertos e estimativa de tokens evitados — direto dos logs reais.",
        "painel", corpo, hoje))
    return out, {"scripts": scripts, "total": total, "itens_hoje": total_itens,
                 "tokens_estimados": tokens, "pendentes": len(pendentes)}


def gerar_correcoes(site, hoje):
    path = os.path.join(HOME, "workspace/esteira-automatica/correcoes.md")
    registros = []
    for linha in open(path, encoding="utf-8"):
        linha = linha.strip()
        if linha.startswith("- 20"):
            partes = [p.strip() for p in linha[2:].split(" | ")]
            if len(partes) >= 4:
                registros.append(partes)
    linhas = "".join(
        f"<tr><td>{html.escape(r[0])}</td><td><b>{html.escape(r[1])}</b></td>"
        f"<td>{html.escape(r[2])}</td><td>{html.escape(r[3])}</td>"
        f"<td>{html.escape(r[4]) if len(r) > 4 else ''}</td></tr>"
        for r in registros)
    corpo = f"""
<p>Todo erro de script — falso positivo, notícia reciclada, categoria errada — vira <b>regra nova testada no mesmo dia</b>. Este é o histórico público, gerado do registro interno de correções: <b>{len(registros)} correções</b> até aqui.</p>
<div class="scroll"><table><tr><th>Data</th><th>Caso</th><th>Erro</th><th>Correção aplicada</th><th>Teste</th></tr>
{linhas}</table></div>
"""
    out = os.path.join(site, "correcoes.html")
    open(out, "w", encoding="utf-8").write(pagina(
        "🧯 Correções dos scripts",
        "Errou, corrigiu, testou: o histórico de cada erro dos scripts e a regra que nasceu dele.",
        "correcoes", corpo, hoje))
    return out, len(registros)


def selo_prazo(caso, hoje_d):
    prazo = caso.get("prazo") or {}
    data_s, texto = prazo.get("data"), prazo.get("texto")
    if not texto:
        return "sem prazo confiável registrado"
    if not data_s:
        return html.escape(texto)
    dias = (date.fromisoformat(data_s) - hoje_d).days
    if dias < 0:
        selo = f'<span class="vencido">prazo vencido há {-dias} dias</span>'
    elif dias <= 30:
        selo = f'<span class="alerta30">⏰ vence em {dias} dias</span>'
    elif dias <= 60:
        selo = f'<span class="alerta60">vence em {dias} dias</span>'
    elif dias <= 90:
        selo = f'<span class="alerta90">vence em {dias} dias</span>'
    else:
        selo = f"faltam {dias} dias"
    return f"{html.escape(texto)}<br>{selo}"


def gerar_promessas(site, dados, hoje):
    hoje_d = date.fromisoformat(hoje)
    casos = dados["arquivo_promessas"]["casos"]
    linhas = "".join(
        f"<tr><td><b>{html.escape(c['tema'])}</b><br><small>{html.escape(c['quem_prometeu'])} · {html.escape(c.get('data_promessa',''))}</small></td>"
        f"<td>{html.escape(c['promessa'])}</td><td>{html.escape(c['o_que_aconteceu'])}</td>"
        f"<td>{selo_prazo(c, hoje_d)}</td><td><b>{html.escape(c['status'])}</b></td>"
        f"<td><a href=\"{html.escape(c['fonte_url'])}\" target=\"_blank\" rel=\"noopener\">{html.escape(c['fonte_nome'])}</a></td></tr>"
        for c in casos)
    corpo = f"""
<h2>📜 Arquivo de promessas: prometeu, cumpriu?</h2>
<p>Governo e empresa anunciam investimento e emprego com festa. Aqui fica registrado <b>o que foi prometido, o prazo e o que aconteceu depois</b>, com fonte arquivada — para ninguém reescrever a história. Prazo só aparece quando a própria promessa/fonte documenta; sem prazo confiável, está escrito isso. Alerta visual: <span class="alerta30">⏰ até 30 dias</span> <span class="alerta60">até 60</span> <span class="alerta90">até 90</span>.</p>
<div class="scroll"><table><tr><th>Tema</th><th>Promessa</th><th>O que aconteceu</th><th>Prazo</th><th>Status</th><th>Fonte</th></tr>
{linhas}</table></div>
"""
    out = os.path.join(site, "promessas.html")
    open(out, "w", encoding="utf-8").write(pagina(
        "📜 Arquivo de promessas",
        "Prometeu investimento ou emprego? Prazo, o que aconteceu depois e status — com fonte.",
        "promessas", corpo, hoje))
    vencendo = []
    for c in casos:
        p = (c.get("prazo") or {}).get("data")
        if p:
            dias = (date.fromisoformat(p) - hoje_d).days
            if 0 <= dias <= 90:
                vencendo.append((c["tema"], dias))
    return out, vencendo


def escrever_csv(path, campos, linhas):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    open(path, "w", encoding="utf-8-sig", newline="").write(buf.getvalue())
    return len(linhas)


def gerar_csvs(site, dados):
    pasta = os.path.join(site, "dados-csv")
    os.makedirs(pasta, exist_ok=True)
    resultado = {}
    resultado["empresas.csv"] = escrever_csv(
        os.path.join(pasta, "empresas.csv"),
        ["n", "empresa", "cidade_uf", "vagas"], dados["empresas"])
    resultado["quem-investiu.csv"] = escrever_csv(
        os.path.join(pasta, "quem-investiu.csv"),
        ["empresa", "local", "data", "o_que", "valor", "vagas", "status",
         "fonte_nome", "fonte_url"], dados["quem_investiu"]["casos"])
    prom = []
    for c in dados["arquivo_promessas"]["casos"]:
        linha = dict(c)
        prazo = c.get("prazo") or {}
        linha["prazo_data"] = prazo.get("data", "")
        linha["prazo_texto"] = prazo.get("texto", "sem prazo confiável registrado")
        prom.append(linha)
    resultado["promessas.csv"] = escrever_csv(
        os.path.join(pasta, "promessas.csv"),
        ["tema", "quem_prometeu", "data_promessa", "promessa", "prazo_data",
         "prazo_texto", "o_que_aconteceu", "status", "fonte_nome", "fonte_url"], prom)
    resultado["estabelecimentos.csv"] = escrever_csv(
        os.path.join(pasta, "estabelecimentos.csv"),
        ["nome", "cidade_uf", "tipo", "status", "data_anuncio", "detalhe", "fonte"],
        dados["estabelecimentos_fechados"]["casos"])
    return resultado


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=os.path.join(HOME, "workspace/site-emprego/github"))
    ap.add_argument("--dados", default=os.path.join(HOME, "workspace/site-emprego/dados.json"))
    ap.add_argument("--data", default=date.today().isoformat())
    args = ap.parse_args()
    dados = json.load(open(args.dados, encoding="utf-8"))
    painel, info = gerar_painel(args.site, args.data)
    correcoes, n_corr = gerar_correcoes(args.site, args.data)
    promessas, vencendo = gerar_promessas(args.site, dados, args.data)
    csvs = gerar_csvs(args.site, dados)
    print(json.dumps({"painel": painel, "info": info, "correcoes": n_corr,
                      "promessas_vencendo_90d": vencendo, "csvs": csvs,
                      "total_empresas": dados["total_empresas"],
                      "vagas": dados["vagas_afetadas_aprox"]},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
