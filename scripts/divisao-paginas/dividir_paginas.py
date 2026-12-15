#!/usr/bin/env python3
"""Divide o site Emprego no Brasil em página principal + páginas temáticas.

Aprovado pelo Matheus em 15/12/2026 (igual ao memorial: principal com
cartões de entrada, cada tema na sua página). O index.html ficou cheio.

Como funciona (idempotente — pode rodar de novo a cada atualização):
- Lê o index.html e as páginas temáticas que já existirem na pasta do site.
- Recolhe cada seção pelo título <h2> (sem perder conteúdo, fontes ou avisos).
- Principal (index.html, mesmo endereço): cards, termômetro, mapa + linha
  do tempo, cartões de navegação, notícias, imagens, vídeo, tabela das
  empresas, empresas por estado, indicadores, histórico e Apoie o projeto.
- Cada tema vai para seu arquivo .html, com volta para a principal e
  navegação entre temas.
- Atualiza o llms.txt com a lista de páginas.

Uso:
  python3 dividir_paginas.py [--pasta ~/workspace/site-emprego/github]
                             [--dados ~/workspace/site-emprego/dados.json]

Só biblioteca padrão. Não altera dados.json nem totais.
"""
import argparse, html, json, re, unicodedata
from pathlib import Path

# arquivo, emoji, título do cartão, descrição, prefixos dos <h2> (normalizados)
PAGINAS = [
    ("estabelecimentos.html", "🏪", "Estabelecimentos que fecharam",
     "Cafés, restaurantes e lojas de bairro que fecharam — contagem separada das empresas.",
     ["estabelecimentos que fecharam"]),
    ("quem-investiu.html", "🏭", "Quem investiu: o outro lado",
     "Empresas que abriram unidade, contrataram ou anunciaram investimento no Brasil.",
     ["quem investiu"]),
    ("promessas.html", "📜", "Arquivo de promessas",
     "Prometeu investimento ou emprego? O que aconteceu depois, com fonte.",
     ["arquivo de promessas"]),
    ("importados.html", "🌏", "Concorrência dos importados",
     "Quando o produto de fora aperta a fábrica daqui (caso Mangels/botijão chinês).",
     ["concorrencia dos importados"]),
    ("comparador.html", "🌎", "Brasil x Argentina x México",
     "Inflação, desemprego e indústria dos três países, sem torcida — e Milei x Lula.",
     ["brasil x argentina x mexico", "milei x lula",
      "inflacao brasil argentina venezuela e eua"]),
    ("custo-de-vida-e-vagas.html", "🛒", "Custo de vida e vagas na região",
     "Cesta básica, custo de vida em São Leopoldo e vagas abertas de verdade no Vale do Sinos.",
     ["custo de vida em sao leopoldo", "vagas abertas de verdade na regiao",
      "cesta basica x salario minimo"]),
    ("custo-empregar-2027.html", "💼", "Quanto custará empregar em 2027",
     "Fim da 6x1, reoneração da folha, reforma tributária e juros: a conta de quem emprega.",
     ["quanto custara empregar em 2027"]),
    ("saidas-fiscais.html", "✈️", "Saídas fiscais, nascimentos e óbitos",
     "Brasileiros declarando saída definitiva, nascimentos e óbitos ano a ano.",
     ["saidas fiscais"]),
    ("economia.html", "📊", "Economia em números",
     "IPCA ano a ano, salário mínimo, impostos e dívida, reduflação e PNAD.",
     ["inflacao do brasil ipca ano a ano", "salario minimo x inflacao",
      "cenario impostos e divida", "reduflacao",
      "desemprego e informalidade pnad ibge", "veja tambem"]),
]

# seções que ficam na principal, nesta ordem (após mapa + cartões)
PRINCIPAL = ["noticias relevantes", "imagens da atualizacao", "video da atualizacao",
             "empresas", "empresas fechando ou cortando por estado",
             "indicadores", "historico de atualizacoes", "apoie o projeto"]

CSS_EXTRA = """
.temas{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin:16px 0}
.tema{display:block;background:#1e293b;border:1px solid #334155;border-radius:16px;padding:18px;text-decoration:none;color:#e2e8f0}
.tema:hover{border-color:#facc15}
.tema .t{font-size:1.12rem;font-weight:800;color:#facc15;margin:6px 0}
.tema .e{font-size:1.7rem}
.tema .d{color:#cbd5e1;font-size:.95rem}
.tema .n{display:inline-block;background:#0f172a;border:1px solid #38bdf8;color:#38bdf8;border-radius:999px;padding:2px 10px;font-size:.82rem;font-weight:700;margin-top:10px}
.nav-temas{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}
.nav-temas a{background:#1e293b;border:1px solid #334155;border-radius:999px;padding:6px 14px;text-decoration:none;font-size:.92rem}
.nav-temas a.atual{border-color:#facc15;color:#facc15;font-weight:700}
.voltar{display:inline-block;margin:6px 0 4px;font-weight:700}
@media(max-width:640px){.temas{grid-template-columns:1fr}}
"""


def norm(titulo):
    t = unicodedata.normalize("NFKD", titulo)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return t


def titulo_h2(bloco):
    m = re.match(r"<h2[^>]*>(.*?)</h2>", bloco, re.S)
    if not m:
        return ""
    return norm(html.unescape(re.sub(r"<[^>]+>", "", m.group(1))))


def recolher(texto, secoes):
    """Guarda cada bloco <h2>...</h2>... pelo título normalizado."""
    m = re.search(r"<!-- CONTEUDO:INICIO -->(.*?)<!-- CONTEUDO:FIM -->", texto, re.S)
    if m:  # página temática: só o conteúdo, sem cabeçalho/rodapé de navegação
        texto = m.group(1)
    texto = re.sub(r"<!-- NAV-TEMAS:INICIO -->.*?<!-- NAV-TEMAS:FIM -->", "", texto, flags=re.S)
    for bloco in re.split(r"(?=<h2[\s>])", texto):
        if not bloco.startswith("<h2"):
            continue
        bloco = bloco.replace("<!-- SECOES-NOVAS:INICIO -->", "")
        bloco = bloco.replace("<!-- SECOES-NOVAS:FIM -->", "")
        bloco = re.sub(r"</main>\s*</body>\s*</html>\s*$", "", bloco.strip())
        t = titulo_h2(bloco)
        if t and t not in secoes:
            secoes[t] = bloco.strip() + "\n"


def achar(secoes, prefixo):
    for t, bloco in secoes.items():
        if t == prefixo or t.startswith(prefixo + " ") or t.startswith(prefixo):
            return t, bloco
    return None, None


def contagens(dados):
    def n(campo, chave="casos"):
        v = dados.get(campo) or {}
        if isinstance(v, dict):
            if isinstance(v.get(chave), list):
                return len(v[chave])
            return v.get("total") or v.get("total_casos")
        return len(v) if isinstance(v, list) else None
    return {
        "estabelecimentos.html": (n("estabelecimentos_fechados"), "estabelecimentos"),
        "quem-investiu.html": (n("quem_investiu"), "casos com fonte"),
        "promessas.html": (n("arquivo_promessas"), "promessas acompanhadas"),
        "importados.html": (n("concorrencia_importados"), "caso acompanhado"),
        "custo-de-vida-e-vagas.html": (n("vagas_regiao", "vagas"), "vagas na região"),
    }


def nav(atual=None):
    itens = ['<a href="index.html"%s>🏠 Principal</a>' %
             (' class="atual"' if atual is None else "")]
    for arq, emoji, titulo, _d, _p in PAGINAS:
        itens.append('<a href="%s"%s>%s %s</a>' %
                     (arq, ' class="atual"' if arq == atual else "", emoji, titulo))
    return '<nav class="nav-temas">' + "".join(itens) + "</nav>\n"


def cartoes(dados):
    cont = contagens(dados)
    out = ['<!-- NAV-TEMAS:INICIO -->\n<h2>📂 Explore por tema</h2>\n'
           '<p>O site cresceu e foi dividido, igual a uma casa com cômodos: '
           'a principal mostra o essencial e cada tema tem sua página.</p>\n'
           '<div class="temas">\n']
    for arq, emoji, titulo, desc, _p in PAGINAS:
        badge = ""
        if arq in cont and cont[arq][0]:
            badge = '<span class="n">%s %s</span>' % cont[arq]
        out.append('<a class="tema" href="%s"><div class="e">%s</div>'
                   '<div class="t">%s</div><div class="d">%s</div>%s</a>\n'
                   % (arq, emoji, titulo, desc, badge))
    out.append("</div>\n<!-- NAV-TEMAS:FIM -->\n")
    return "".join(out)


def pagina_tematica(arq, emoji, titulo, desc, blocos, css_base, atualizado):
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{emoji} {titulo} — Emprego no Brasil</title>
<meta name="description" content="{html.escape(desc)}">
<style>{css_base}{CSS_EXTRA}</style></head><body><main>
<a class="voltar" href="index.html">← Emprego no Brasil (página principal)</a>
<h1>{emoji} {titulo}</h1>
<p>{desc}</p>
<p><small>Atualizado em {atualizado} por Matheus Farias (@matheusfs1992). Dados completos e fontes: <a href="dados.json">dados.json</a> · <a href="llms.txt">llms.txt</a></small></p>
{nav(arq)}<!-- CONTEUDO:INICIO -->
{''.join(blocos)}<!-- CONTEUDO:FIM -->
{nav(arq)}<p><a class="voltar" href="index.html">← Voltar para a página principal</a></p>
</main></body></html>
"""


def atualizar_llms(pasta):
    p = pasta / "llms.txt"
    if not p.exists():
        return
    texto = p.read_text(encoding="utf-8")
    linhas = ["## Páginas do site (leitura humana)", "",
              "O site foi dividido em página principal + páginas temáticas "
              "(15/12/2026). A principal tem termômetro, mapa + linha do tempo, "
              "as empresas, CAGED e vídeo; cada tema abaixo tem sua página. "
              "Os dados continuam todos no dados.json.", "",
              "- Principal: https://matheusfs92.github.io/emprego-no-brasil/"]
    for arq, emoji, titulo, desc, _p in PAGINAS:
        linhas.append("- %s %s: https://matheusfs92.github.io/emprego-no-brasil/%s — %s"
                      % (emoji, titulo, arq, desc))
    bloco = "\n".join(linhas) + "\n"
    if "## Páginas do site" in texto:
        texto = re.sub(r"## Páginas do site.*?(?=\n## |\Z)", bloco, texto, flags=re.S)
    else:
        texto = texto.replace("## Como usar", bloco + "\n## Como usar", 1)
    p.write_text(texto, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", default=str(Path.home() / "workspace/site-emprego/github"))
    ap.add_argument("--dados", default=None)
    a = ap.parse_args()
    pasta = Path(a.pasta)
    dados_path = Path(a.dados) if a.dados else next(
        (c for c in [pasta / "dados.json", pasta.parent / "dados.json"] if c.exists()), None)
    dados = json.loads(dados_path.read_text(encoding="utf-8")) if dados_path else {}
    atualizado = dados.get("atualizado_em", "")

    index = (pasta / "index.html").read_text(encoding="utf-8")
    # topo da principal: tudo antes de "Notícias relevantes"
    # (cabeçalho, cards, termômetro, mapa + linha do tempo)
    m = re.search(r"<h2[^>]*>\s*📰 Notícias relevantes", index)
    assert m, "não achei Notícias relevantes no index.html"
    topo = index[:m.start()]
    topo = re.sub(r"<!-- NAV-TEMAS:INICIO -->.*?<!-- NAV-TEMAS:FIM -->\n?", "", topo, flags=re.S)
    # CSS base = primeiro <style> do index; injeta o CSS dos cartões se faltar
    css_base = re.search(r"<style>(.*?)</style>", index, re.S).group(1).replace(CSS_EXTRA, "")
    if ".temas{" not in topo:
        topo = topo.replace("</style>", CSS_EXTRA + "</style>", 1)

    secoes = {}
    recolher(index, secoes)
    for arq, *_ in PAGINAS:
        p = pasta / arq
        if p.exists():
            recolher(p.read_text(encoding="utf-8"), secoes)

    usadas = set()
    # páginas temáticas
    for arq, emoji, titulo, desc, prefixos in PAGINAS:
        blocos = []
        for pref in prefixos:
            t, bloco = achar(secoes, pref)
            assert bloco, "seção não encontrada: %s (%s)" % (pref, arq)
            usadas.add(t)
            blocos.append(bloco)
        (pasta / arq).write_text(
            pagina_tematica(arq, emoji, titulo, desc, blocos, css_base, atualizado),
            encoding="utf-8")
        print("página:", arq, sum(len(b) for b in blocos), "bytes de conteúdo")

    # principal
    blocos_main = []
    for pref in PRINCIPAL:
        t, bloco = achar(secoes, pref)
        assert bloco, "seção da principal não encontrada: %s" % pref
        usadas.add(t)
        blocos_main.append(bloco)
    # termômetro e mapa ficam no topo; marca como usados
    for pref in ["termometro do emprego", "43 dos"]:
        t, _b = achar(secoes, pref)
        if t:
            usadas.add(t)
    sobrando = [t for t in secoes if t not in usadas]
    assert not sobrando, "seções sem destino (não perder nada): %s" % sobrando

    novo_index = topo + cartoes(dados) + "".join(blocos_main) + "</main></body></html>\n"
    (pasta / "index.html").write_text(novo_index, encoding="utf-8")
    atualizar_llms(pasta)
    print("index.html:", len(novo_index), "bytes (antes:", len(index), ")")
    print("OK: principal +", len(PAGINAS), "páginas temáticas, nenhuma seção perdida")


if __name__ == "__main__":
    main()
