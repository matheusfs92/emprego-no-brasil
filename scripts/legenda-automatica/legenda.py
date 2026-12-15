#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Legenda automática do projeto Emprego no Brasil (Matheus Farias).

Lê o dados.json do projeto, detecta as empresas mais recentes da lista
e monta duas legendas prontas para copiar e colar:

  1. Facebook: texto completo, no estilo do Matheus.
  2. X: no máximo 280 caracteres (a conta não tem Plus), encurtando
     com segurança até caber.

Estilo: fechamentos e cortes são "notícias ruins" / "más notícias",
nunca "novidades". Termina com pergunta para o público e com
"Dados completos e fontes: matheusfs92.github.io/emprego-no-brasil".

Este script NÃO posta nada em rede social. Só imprime e salva em .txt.
Somente biblioteca padrão do Python.

Uso:
  python3 legenda.py
  python3 legenda.py --novas 3
  python3 legenda.py --empresa "Empresa X|Cidade/UF|~100" --empresa "Empresa Y|Outra/UF"
  python3 legenda.py --dados caminho/dados.json --saida legenda.txt
"""

import argparse
import json
import os
import sys
import unicodedata

LIMITE_X = 280
LINK = "matheusfs92.github.io/emprego-no-brasil"
RODAPE = "Dados completos e fontes: " + LINK
PERGUNTA = "Na sua cidade alguma empresa fechou ou demitiu? Conta aqui nos comentários 👇"

# Campos de data que uma empresa pode ter no dados.json (se existirem,
# eles mandam na detecção das mais recentes; senão vale a ordem da lista).
CAMPOS_DATA = ("data_entrada", "data_anuncio", "data", "entrou_em", "atualizado_em")

# Sufixos que podem sair do nome só na legenda curta do X, para caber.
SUFIXOS_X = (" Industrial", " Indústria", " Capital", " Holding", " Brasil")


def fmt_numero(valor):
    """18352 -> '18.352' (padrão pt-BR)."""
    try:
        return f"{int(valor):,}".replace(",", ".")
    except (TypeError, ValueError):
        return str(valor)


def fmt_data(iso):
    """'2026-12-14' -> '14/12/2026'. Se não reconhecer, devolve como veio."""
    partes = str(iso).split("-")
    if len(partes) == 3 and len(partes[0]) == 4:
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return str(iso)


MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho",
         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def fmt_mes(iso):
    """'2026-10' -> 'outubro/2026'."""
    partes = str(iso).split("-")
    if len(partes) >= 2 and partes[1].isdigit() and 1 <= int(partes[1]) <= 12:
        return f"{MESES[int(partes[1]) - 1]}/{partes[0]}"
    return str(iso)


def peso_x(texto):
    """Contagem conservadora do X: emoji e caracteres fora do BMP valem 2.

    O X conta URL como 23 caracteres, mas aqui contamos o texto cru,
    que é mais rígido: se passar nesta conta, passa no X.
    """
    total = 0
    for ch in texto:
        if ord(ch) > 0xFFFF or unicodedata.category(ch) == "So":
            total += 2
        else:
            total += 1
    return total


def cabe_no_x(texto):
    return len(texto) <= LIMITE_X and peso_x(texto) <= LIMITE_X


def detectar_recentes(empresas, quantidade):
    """Empresas mais recentes: por data (se houver) ou pelo fim da lista."""
    if not empresas or quantidade <= 0:
        return []

    def chave_data(emp):
        for campo in CAMPOS_DATA:
            if emp.get(campo):
                return str(emp[campo])
        return ""

    com_data = [e for e in empresas if chave_data(e)]
    if len(com_data) >= quantidade:
        ordenadas = sorted(com_data, key=chave_data)
        return ordenadas[-quantidade:]

    # Sem datas: a lista é numerada em ordem de entrada (campo "n"),
    # então as mais recentes são as últimas.
    ordenadas = sorted(empresas, key=lambda e: e.get("n", 0))
    return ordenadas[-quantidade:]


def vagas_texto(emp):
    vagas = str(emp.get("vagas", "")).strip()
    if not vagas or vagas.lower().startswith("não informado"):
        return "vagas não informadas"
    if vagas[0].isdigit() or vagas[0] in "~+":
        return f"{vagas} vagas afetadas"
    return f"{vagas} vagas afetadas"


def linha_empresa(emp):
    nome = emp.get("empresa", "?")
    cidade = emp.get("cidade_uf", "")
    local = f" ({cidade})" if cidade else ""
    return f"🏭 {nome}{local} — {vagas_texto(emp)}"


def nome_curto(nome):
    for sufixo in SUFIXOS_X:
        if nome.endswith(sufixo) and len(nome) > len(sufixo) + 2:
            return nome[: -len(sufixo)]
    return nome


def montar_facebook(dados, recentes, via_parametro):
    total = dados.get("total_empresas") or len(dados.get("empresas", []))
    vagas = dados.get("vagas_afetadas_aprox")
    atualizado = dados.get("atualizado_em")

    linhas = [f"🚨 {total} EMPRESAS FECHANDO OU CORTANDO VAGAS NO BRASIL 🚨", ""]
    abertura = f"Más notícias: já são {total} empresas fechando ou cortando vagas no Brasil"
    if vagas:
        abertura += f", com ~{fmt_numero(vagas)} vagas afetadas"
    abertura += "."
    if atualizado:
        abertura += f" (atualizado em {fmt_data(atualizado)})"
    linhas.append(abertura)

    if recentes:
        linhas.append("")
        if via_parametro:
            titulo = "Entraram nesta atualização:" if len(recentes) > 1 else "Entrou nesta atualização:"
        else:
            titulo = "As mais recentes da lista:" if len(recentes) > 1 else "A mais recente da lista:"
        linhas.append(titulo)
        linhas.extend(linha_empresa(e) for e in recentes)

    caged = dados.get("caged") or {}
    if caged.get("saldo") is not None and caged.get("mes"):
        saldo = caged["saldo"]
        sinal = "+" if saldo >= 0 else ""
        linhas.append("")
        linhas.append(
            f"Enquanto isso, o CAGED de {fmt_mes(caged['mes'])} registrou saldo de "
            f"{sinal}{fmt_numero(saldo)} vagas no país inteiro "
            f"({fmt_numero(caged.get('admissoes', 0))} admissões e "
            f"{fmt_numero(caged.get('desligamentos', 0))} desligamentos)."
        )

    linhas.append("")
    linhas.append(PERGUNTA)
    linhas.append("")
    linhas.append(RODAPE)
    return "\n".join(linhas)


def _lista_curta(recentes, com_cidade=True, curto=False):
    partes = []
    for emp in recentes:
        nome = emp.get("empresa", "?")
        if curto:
            nome = nome_curto(nome)
        cidade = emp.get("cidade_uf", "")
        partes.append(f"{nome} ({cidade})" if com_cidade and cidade else nome)
    if len(partes) <= 1:
        return "".join(partes)
    return ", ".join(partes[:-1]) + " e " + partes[-1]


def montar_x(dados, recentes):
    """Monta a legenda do X tentando da mais completa para a mais curta.

    Garante <= 280 caracteres (contagem crua e ponderada). Se nem a
    versão mínima couber (nomes gigantes), corta em fronteira de
    palavra preservando o rodapé com o link.
    """
    total = dados.get("total_empresas") or len(dados.get("empresas", []))
    vagas = dados.get("vagas_afetadas_aprox")
    vagas_txt = f", ~{fmt_numero(vagas)} vagas afetadas" if vagas else ""

    cabecalhos = [
        f"🚨 Notícias ruins: já são {total} empresas fechando ou cortando vagas no Brasil{vagas_txt}.",
        f"🚨 Más notícias: {total} empresas fechando ou cortando vagas no Brasil{vagas_txt}.",
        f"🚨 {total} empresas fechando/cortando no Brasil{vagas_txt}. Notícias ruins.",
        f"🚨 {total} empresas fechando/cortando no Brasil{vagas_txt}.",
    ]
    perguntas = [
        "Na sua cidade alguma fechou? Conta aqui 👇",
        "Na sua cidade alguma fechou? 👇",
        "E na sua cidade? 👇",
        "",
    ]

    variantes_novas = []
    if recentes:
        verbo = "Entraram" if len(recentes) > 1 else "Entrou"
        variantes_novas = [
            f"{verbo} {_lista_curta(recentes)}.",
            f"{verbo} {_lista_curta(recentes, curto=True)}.",
            f"{verbo} {_lista_curta(recentes, com_cidade=False, curto=True)}.",
        ]
        # Nomes gigantes: trunca a lista em fronteira de palavra (com …)
        # em vez de sumir com as empresas novas da legenda.
        lista = _lista_curta(recentes, com_cidade=False, curto=True)
        orcamento = LIMITE_X - peso_x(cabecalhos[-1]) - len(LINK) - len(verbo) - 5
        if orcamento > 20 and peso_x(lista) > orcamento:
            corte = lista[:orcamento].rsplit(" ", 1)[0].rstrip(",")
            variantes_novas.append(f"{verbo} {corte}…")
        variantes_novas.append("")
    else:
        variantes_novas = [""]

    rodapes = [RODAPE, LINK]

    # Da mais completa para a mais curta. Prioridade: manter as empresas
    # novas (mesmo encurtadas) vale mais que cabeçalho/pergunta longos,
    # então as variantes das novas são o laço de fora.
    for novas in variantes_novas:
        for cabecalho in cabecalhos:
            for pergunta in perguntas:
                for rodape in rodapes:
                    texto = " ".join(p for p in (cabecalho, novas, pergunta, rodape) if p)
                    if cabe_no_x(texto):
                        return texto

    # Último recurso: corta o miolo em fronteira de palavra, mantendo o link.
    base = f"🚨 {total} empresas fechando/cortando no Brasil{vagas_txt}. "
    espaco = LIMITE_X - len(base) - len(LINK) - 2  # reticências + espaço
    miolo = _lista_curta(recentes, com_cidade=False, curto=True)
    if espaco > 10 and miolo:
        corte = miolo[:espaco].rsplit(" ", 1)[0].rstrip(",")
        return f"{base}{corte}… {LINK}"
    return f"{base}{LINK}"[:LIMITE_X]


def parse_empresa_param(texto):
    """'Nome|Cidade/UF|~100' -> dict no mesmo formato do dados.json."""
    partes = [p.strip() for p in texto.split("|")]
    emp = {"empresa": partes[0]}
    if len(partes) > 1 and partes[1]:
        emp["cidade_uf"] = partes[1]
    if len(partes) > 2 and partes[2]:
        emp["vagas"] = partes[2]
    return emp


def caminho_dados_padrao():
    candidatos = [
        os.path.expanduser("~/workspace/site-emprego/dados.json"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados.json"),
        os.path.join(os.getcwd(), "dados.json"),
    ]
    for caminho in candidatos:
        if os.path.isfile(caminho):
            return caminho
    return candidatos[0]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Gera legenda do Facebook e do X (<=280) do Emprego no Brasil. Não posta nada."
    )
    parser.add_argument("--dados", default=None,
                        help="caminho do dados.json (padrão: ~/workspace/site-emprego/dados.json)")
    parser.add_argument("--novas", type=int, default=2,
                        help="quantas empresas mais recentes destacar (padrão: 2)")
    parser.add_argument("--empresa", action="append", default=[],
                        metavar="'Nome|Cidade/UF|vagas'",
                        help="empresa nova da atualização (repetível); substitui a detecção automática")
    parser.add_argument("--total", type=int, default=None,
                        help="total de empresas, se já mudou e o dados.json ainda não")
    parser.add_argument("--vagas", type=int, default=None,
                        help="vagas afetadas aproximadas, idem")
    parser.add_argument("--saida", default=None,
                        help="arquivo .txt de saída (padrão: legenda-<data>.txt ao lado do script)")
    args = parser.parse_args(argv)

    caminho = args.dados or caminho_dados_padrao()
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, json.JSONDecodeError) as erro:
        print(f"Erro ao ler {caminho}: {erro}", file=sys.stderr)
        return 1

    if args.total is not None:
        dados["total_empresas"] = args.total
    if args.vagas is not None:
        dados["vagas_afetadas_aprox"] = args.vagas

    if args.empresa:
        recentes = [parse_empresa_param(e) for e in args.empresa]
        via_parametro = True
    else:
        recentes = detectar_recentes(dados.get("empresas", []), args.novas)
        via_parametro = False

    facebook = montar_facebook(dados, recentes, via_parametro)
    x = montar_x(dados, recentes)
    assert cabe_no_x(x), "legenda do X passou de 280 caracteres"

    saida = args.saida
    if not saida:
        data = dados.get("atualizado_em") or "sem-data"
        pasta = os.path.dirname(os.path.abspath(__file__))
        saida = os.path.join(pasta, f"legenda-{data}.txt")

    conteudo = (
        "=== FACEBOOK ===\n"
        f"{facebook}\n\n"
        f"=== X ({len(x)}/280 caracteres) ===\n"
        f"{x}\n"
    )
    with open(saida, "w", encoding="utf-8") as f:
        f.write(conteudo)

    print(conteudo, end="")
    print(f"\nSalvo em: {saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
