#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador automático de imagens do projeto Emprego no Brasil.

Lê o dados.json e gera, com um comando só:
  - caged-empresas-parte1de3-AAAA-MM-DD.png  (CAGED + resumo + início da lista)
  - caged-empresas-parte2de3-AAAA-MM-DD.png  (lista continua + rotatividade)
  - caged-empresas-parte3de3-AAAA-MM-DD.png  (fim da lista + situação de rua
                                              + volume de serviços + conclusão)
  - caged-empresas-resumo-AAAA-MM-DD.png     (resumo menor, para Story)

Regra do Matheus: junção SEMPRE em 3 partes, letra maior (lista ~30px).
Nada aqui altera o dados.json nem os totais: tudo é lido dele.

Uso:
  python3 gerar_imagens.py
  python3 gerar_imagens.py --dados caminho/dados.json --saida pasta/
  py gerar_imagens.py --dados dados.json --saida imagens   (Windows)

Dependência: Pillow (pip install Pillow). O resto é biblioteca padrão.
"""
import argparse
import json
import math
import os
import sys
from datetime import date
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Falta o Pillow. Instale com:  pip install Pillow"
             "   (no Windows:  py -m pip install Pillow)")

# ============================================================
# PARÂMETROS DE FORMATO (padrão aprovado em 16/12/2026)
# Para mudar o visual na mão, mexa SÓ aqui e nos tamanhos
# citados no README.md desta pasta. Regra do Matheus: a lista
# de empresas tem SEMPRE o mesmo tamanho de letra (30px);
# item longo quebra de linha, NUNCA encolhe a fonte.
# ============================================================
W = 1200                             # largura de todas as imagens
MARGEM = 20                          # margem lateral das caixas
LARG_CAIXA = W - 2 * MARGEM          # 1160
PAD = 25                             # respiro interno das caixas
LARG_TEXTO = LARG_CAIXA - 2 * PAD    # 1110 (largura útil do texto)
TAM_LISTA = 30                       # fonte da lista: igual p/ todos
ALT_LINHA_LISTA = 46                 # altura de cada linha da lista
RECUO_QUEBRA_LISTA = 45              # recuo da 2ª linha de item longo
TAM_TITULO_LISTA = 32                # título da caixa da lista (negrito)

AZUL_ESCURO = (10, 30, 70)
FUNDO = (240, 243, 248)
BRANCO = (255, 255, 255)
PRETO = (30, 30, 30)
CINZA = (90, 90, 90)
VERMELHO = (200, 0, 0)
VERDE = (0, 120, 60)
AZUL_BARRA = (10, 90, 180)
LARANJA = (220, 120, 20)

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
MESES_CURTOS = ["jan", "fev", "mar", "abr", "mai", "jun",
                "jul", "ago", "set", "out", "nov", "dez"]

# ---------------------------------------------------------------- fontes
_FONTES = {
    False: ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial.ttf"],
    True: ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
           "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
           r"C:\Windows\Fonts\arialbd.ttf",
           r"C:\Windows\Fonts\segoeuib.ttf",
           "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
           "/Library/Fonts/Arial Bold.ttf"],
}
_cache_fontes = {}


def fonte(tamanho, negrito=False):
    chave = (tamanho, negrito)
    if chave not in _cache_fontes:
        f = None
        for caminho in _FONTES[negrito]:
            if os.path.exists(caminho):
                f = ImageFont.truetype(caminho, tamanho)
                break
        if f is None:  # último recurso: fonte embutida do Pillow
            try:
                f = ImageFont.load_default(size=tamanho)
            except TypeError:
                f = ImageFont.load_default()
        _cache_fontes[chave] = f
    return _cache_fontes[chave]


_MEDIDOR = ImageDraw.Draw(Image.new("RGB", (10, 10)))


def largura_texto(texto, fnt):
    return _MEDIDOR.textlength(texto, font=fnt)


def quebrar(texto, fnt, max_larg):
    """Quebra o texto em linhas que cabem em max_larg pixels."""
    linhas = []
    for paragrafo in str(texto).split("\n"):
        atual = ""
        for palavra in paragrafo.split():
            tentativa = (atual + " " + palavra).strip()
            if largura_texto(tentativa, fnt) <= max_larg or not atual:
                atual = tentativa
            else:
                linhas.append(atual)
                atual = palavra
        if atual:
            linhas.append(atual)
    return linhas or [""]


# ---------------------------------------------------------------- formatação
def num(valor):
    """1234567 -> '1.234.567'"""
    return f"{int(round(float(valor))):,}".replace(",", ".")


def num_sinal(valor):
    v = int(round(float(valor)))
    return ("+" if v > 0 else "") + num(v)


def pct(valor, casas=1):
    return f"{float(valor):.{casas}f}".replace(".", ",") + "%"


def pct_sinal(valor, casas=1):
    v = float(valor)
    return ("+" if v > 0 else "") + pct(v, casas)


def data_br(iso):
    """'2026-12-14' -> '14/12/2026' (se não der, devolve como veio)."""
    try:
        a, m, d = str(iso)[:10].split("-")
        return f"{int(d):02d}/{int(m):02d}/{a}"
    except (ValueError, AttributeError):
        return str(iso)


def mes_br(iso, curto=False):
    """'2026-10' -> 'outubro/2026' (ou 'out/2026')."""
    try:
        a, m = str(iso)[:7].split("-")
        nome = (MESES_CURTOS if curto else MESES)[int(m) - 1]
        return f"{nome}/{a}"
    except (ValueError, AttributeError, IndexError):
        return str(iso)


def vagas_txt(valor):
    """Formata o campo vagas: 'não informado' vira 'n/inf.' e número de
    milhar ganha ponto ('~1500' -> '~1.500', '6673' -> '6.673')."""
    import re
    v = str(valor).strip()
    if v.lower() in ("não informado", "nao informado", "n/inf.", "n/inf", ""):
        return "n/inf."
    # Não põe ponto de milhar em ano de data (ex.: 14/12/2026 fica 2026).
    return re.sub(
        r"\d{4,}",
        lambda m: m.group() if m.start() and m.string[m.start() - 1] == "/"
        else num(int(m.group())),
        v,
    )


# ---------------------------------------------------------------- blocos
# Cada bloco é (altura, função que desenha a partir de y). Assim a altura da
# imagem é calculada antes de desenhar e nada fica cortado nem sobrando.
def bloco_caixa(paragrafos, preenchimento=BRANCO, contorno=None,
                x=MARGEM, larg=LARG_CAIXA):
    """paragrafos: lista de (texto, tamanho, negrito, cor, espaço_antes)."""
    larg_texto = larg - 2 * PAD
    preparados = []
    altura = PAD
    for texto, tam, negrito, cor, espaco in paragrafos:
        fnt = fonte(tam, negrito)
        linhas = quebrar(texto, fnt, larg_texto)
        lh = tam + 12
        preparados.append((linhas, fnt, cor, lh, espaco))
        altura += espaco + len(linhas) * lh
    altura += PAD - 8

    def desenhar(d, y):
        d.rounded_rectangle([x, y, x + larg, y + altura], radius=16,
                            fill=preenchimento, outline=contorno,
                            width=3 if contorno else 1)
        yy = y + PAD
        for linhas, fnt, cor, lh, espaco in preparados:
            yy += espaco
            for linha in linhas:
                d.text((x + PAD, yy), linha, font=fnt, fill=cor)
                yy += lh
        return y + altura

    return altura, desenhar


def bloco_duas_colunas(esquerda, direita):
    """Duas caixas lado a lado (parte 1: CAGED | empresas), mesma altura."""
    larg = (LARG_CAIXA - 20) // 2
    alt_e, des_e = bloco_caixa(esquerda, x=MARGEM, larg=larg)
    alt_d, des_d = bloco_caixa(direita, x=MARGEM + larg + 20, larg=larg)
    altura = max(alt_e, alt_d)

    def desenhar(d, y):
        # redesenha as caixas com a altura comum para alinhar as bordas
        for x in (MARGEM, MARGEM + larg + 20):
            d.rounded_rectangle([x, y, x + larg, y + altura], radius=16,
                                fill=BRANCO)
        des_e(d, y)
        des_d(d, y)
        return y + altura

    return altura, desenhar


def bloco_lista(titulo, itens):
    """Lista numerada de empresas.

    REGRA (Matheus, 16/12/2026): TODOS os itens na mesma fonte
    (TAM_LISTA = 30px). Item longo NÃO encolhe: quebra de linha
    mantendo os 30px, com recuo de RECUO_QUEBRA_LISTA na linha
    seguinte, e a caixa cresce em altura (ALT_LINHA_LISTA por
    linha). Era o encolhimento (30 -> 28 -> 24px) que deixava
    os itens 59/60/61 menores que o resto da lista.
    """
    fnt = fonte(TAM_LISTA)           # uma fonte só para a lista inteira
    preparados = []
    for item in itens:
        # 1ª linha usa a largura toda; as seguintes descontam o recuo,
        # para o texto nunca encostar na borda da caixa.
        linhas = []
        atual = ""
        for palavra in str(item).split():
            limite = LARG_TEXTO if not linhas else \
                LARG_TEXTO - RECUO_QUEBRA_LISTA
            tentativa = (atual + " " + palavra).strip()
            if largura_texto(tentativa, fnt) <= limite or not atual:
                atual = tentativa
            else:
                linhas.append(atual)
                atual = palavra
        if atual:
            linhas.append(atual)
        preparados.append(linhas or [""])
    altura = PAD + 44 + 14 + \
        sum(len(l) * ALT_LINHA_LISTA for l in preparados) + PAD - 10

    def desenhar(d, y):
        d.rounded_rectangle([MARGEM, y, MARGEM + LARG_CAIXA, y + altura],
                            radius=16, fill=BRANCO)
        yy = y + PAD
        d.text((MARGEM + PAD, yy), titulo,
               font=fonte(TAM_TITULO_LISTA, True), fill=AZUL_ESCURO)
        yy += 44 + 14
        for linhas in preparados:
            for i, linha in enumerate(linhas):
                recuo = RECUO_QUEBRA_LISTA if i else 0
                d.text((MARGEM + PAD + recuo, yy), linha, font=fnt,
                       fill=PRETO)
                yy += ALT_LINHA_LISTA
        return y + altura

    return altura, desenhar


def bloco_grafico(titulo, linhas_grafico, notas, preenchimento, contorno,
                  cor_titulo):
    """linhas_grafico: (rótulo, fração 0..1 da barra, texto do valor, cor).
       notas: lista de (texto, tamanho, negrito, cor)."""
    # título sempre 30px negrito; se for longo, quebra de linha
    # (nunca encolhe a fonte — mesma regra da lista)
    titulo_linhas = quebrar(titulo, fonte(30, True), LARG_TEXTO)
    altura = PAD + len(titulo_linhas) * 42 + 10 + \
        len(linhas_grafico) * 60 + 6
    notas_prep = []
    for texto, tam, negrito, cor in notas:
        fnt = fonte(tam, negrito)
        linhas = quebrar(texto, fnt, LARG_TEXTO)
        notas_prep.append((linhas, fnt, cor, tam + 12))
        altura += 8 + len(linhas) * (tam + 12)
    altura += PAD - 8

    def desenhar(d, y):
        d.rounded_rectangle([MARGEM, y, MARGEM + LARG_CAIXA, y + altura],
                            radius=16, fill=preenchimento, outline=contorno,
                            width=3)
        yy = y + PAD
        for linha in titulo_linhas:
            d.text((MARGEM + PAD, yy), linha, font=fonte(30, True),
                   fill=cor_titulo)
            yy += 42
        yy += 10
        for rotulo, fracao, valor, cor in linhas_grafico:
            bw = max(4, int(680 * min(max(fracao, 0.0), 1.0)))
            d.text((MARGEM + PAD, yy + 8), rotulo, font=fonte(28, True),
                   fill=AZUL_ESCURO)
            d.rounded_rectangle([170, yy + 6, 170 + bw, yy + 44], radius=8,
                                fill=cor)
            d.text((182 + bw, yy + 8), valor, font=fonte(28, True),
                   fill=VERMELHO if cor == VERMELHO else AZUL_ESCURO)
            yy += 60
        yy += 6
        for linhas, fnt, cor, lh in notas_prep:
            yy += 8
            for linha in linhas:
                d.text((MARGEM + PAD, yy), linha, font=fnt, fill=cor)
                yy += lh
        return y + altura

    return altura, desenhar


def montar(titulo, subtitulo, blocos):
    altura = 150 + 20 + sum(a for a, _ in blocos) + 20 * (len(blocos) - 1) + 30
    img = Image.new("RGB", (W, altura), FUNDO)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 150], fill=AZUL_ESCURO)
    # cabeçalho fixo: título 42px negrito, subtítulo 28px (nunca encolhe)
    d.text((30, 24), titulo, font=fonte(42, True), fill=BRANCO)
    d.text((30, 90), subtitulo, font=fonte(28), fill=(180, 200, 230))
    y = 170
    for _, desenhar in blocos:
        y = desenhar(d, y) + 20
    return img


# ---------------------------------------------------------------- dados
def carregar(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def validar(dados):
    empresas = dados.get("empresas") or []
    if not empresas:
        sys.exit("dados.json sem a lista 'empresas'. Nada gerado.")
    total = dados.get("total_empresas")
    if total is not None and int(total) != len(empresas):
        print(f"AVISO: total_empresas={total} mas a lista tem "
              f"{len(empresas)} empresas. Confira o dados.json "
              f"(o gerador não altera totais).", file=sys.stderr)
    numeros = [e.get("n") for e in empresas]
    if numeros != list(range(1, len(empresas) + 1)):
        print("AVISO: numeração da lista não é 1..N contínua. "
              "Confira o dados.json.", file=sys.stderr)
    por_estado = dados.get("empresas_por_estado") or {}
    if por_estado and sum(por_estado.values()) != len(empresas):
        print(f"AVISO: empresas_por_estado soma {sum(por_estado.values())}, "
              f"diferente das {len(empresas)} empresas da lista.",
              file=sys.stderr)
    return empresas


def linha_empresa(e):
    partes = [f"{e.get('n')}  {e.get('empresa', '?')}",
              str(e.get("cidade_uf", "")).strip()]
    # campos opcionais: se um dia entrarem no dados.json, aparecem sozinhos
    if e.get("data"):
        partes.append(str(e["data"]))
    if e.get("detalhe"):
        partes.append(str(e["detalhe"]))
    partes.append(vagas_txt(e.get("vagas", "")))
    linha = " — ".join(p for p in partes if p)
    if e.get("nova"):
        linha += " *NOVA*"
    return linha


def dividir_lista(empresas):
    """3 partes como nas imagens publicadas: 57 -> 18 / 18 / 21."""
    n = len(empresas)
    corte = max(1, math.ceil(n / 3) - 1)
    return empresas[:corte], empresas[corte:2 * corte], empresas[2 * corte:]


def ultimas_entradas(dados, empresas):
    """Empresas marcadas como novas (campo opcional) ou as últimas da lista."""
    novas = [e for e in empresas if e.get("nova")]
    if novas:
        return novas, True
    declaradas = dados.get("novas_empresas") or []
    if declaradas:
        itens = []
        for item in declaradas:
            if isinstance(item, dict):
                itens.append(item)
            else:
                itens.append({"empresa": str(item), "cidade_uf": "", "vagas": ""})
        return itens, True
    return empresas[-3:], False


def serie(dados, chave):
    """Devolve [(rótulo, valor)] da série, na ordem do JSON."""
    bruto = dados.get(chave) or {}
    return [(str(k), float(v)) for k, v in bruto.items()
            if isinstance(v, (int, float))]


# ---------------------------------------------------------------- imagens
def gerar(dados, pasta_saida, data_iso):
    empresas = validar(dados)
    total = dados.get("total_empresas", len(empresas))
    vagas = dados.get("vagas_afetadas_aprox")
    caged = dados.get("caged") or {}
    mes_caged = mes_br(caged.get("mes", ""))
    mes_caged_curto = mes_br(caged.get("mes", ""), curto=True)
    data_txt = data_br(data_iso)
    estab = (dados.get("estabelecimentos_fechados") or {}).get("total")
    focus = dados.get("focus") or {}
    ultimas, sao_novas = ultimas_entradas(dados, empresas)
    rotulo_ultimas = ("NOVAS NESTA ATUALIZAÇÃO" if sao_novas
                      else "ÚLTIMAS ENTRADAS DA LISTA")

    saldo = caged.get("saldo")
    cor_saldo = VERDE if (saldo or 0) >= 0 else VERMELHO
    texto_saldo = (f"Saldo:  {num_sinal(saldo)} vagas" if saldo is not None
                   else "Saldo: —")

    # ---------- parte 1: CAGED + resumo das empresas ----------
    col_caged = [(f"NOVO CAGED — {mes_caged_curto.upper()}", 30, True,
                  AZUL_ESCURO, 0),
                 (texto_saldo, 38, True, cor_saldo, 8)]
    if caged.get("variacao_anual_pct") is not None:
        texto = f"Variação vs mesmo mês do ano anterior: {pct_sinal(caged['variacao_anual_pct'])}"
        if caged.get("saldo_ano_anterior") is not None:
            texto += f" (saldo de {num_sinal(caged['saldo_ano_anterior'])})"
        col_caged.append((texto, 27, True, VERMELHO, 6))
    if caged.get("admissoes") is not None:
        col_caged.append((f"Admissões {num(caged['admissoes'])}", 27, False,
                          PRETO, 4))
    if caged.get("desligamentos") is not None:
        col_caged.append((f"Desligamentos {num(caged['desligamentos'])}", 27,
                          False, PRETO, 4))
    if caged.get("acumulado_ano") is not None:
        ano = str(caged.get("mes", ""))[:4]
        col_caged.append((f"Acumulado {ano}: {num_sinal(caged['acumulado_ano'])}",
                          27, False, PRETO, 4))
    if caged.get("estoque_emprego_formal") is not None:
        col_caged.append((f"Estoque: {num(caged['estoque_emprego_formal'])}",
                          27, False, PRETO, 4))
    salario = caged.get("salario_medio_brl", caged.get("salario_medio"))
    if salario is not None:
        col_caged.append((f"Salário médio: R$ {float(salario):,.2f}"
                          .replace(",", "X").replace(".", ",").replace("X", "."),
                          27, False, PRETO, 4))
    setores = caged.get("setores") or {}
    for nome, valor in setores.items():
        col_caged.append((f"{nome} {num_sinal(valor)}", 27, False, PRETO, 4))
    if caged.get("admissoes") is not None and \
            caged.get("desligamentos") is not None:
        movimentacao = float(caged["admissoes"]) + float(caged["desligamentos"])
        col_caged.append((f"Movimentação total no mês: {num(movimentacao)}",
                          27, False, PRETO, 4))
        try:
            import calendar
            ano, mes = (int(p) for p in str(caged.get("mes"))[:7].split("-"))
            dias = calendar.monthrange(ano, mes)[1]
            por_dia = float(caged["desligamentos"]) / dias
            col_caged.append((f"Desligamentos por dia: ~{num(por_dia)}",
                              27, False, PRETO, 4))
        except (ValueError, AttributeError):
            pass
    if saldo is not None and caged.get("admissoes"):
        fracao = abs(saldo) / float(caged["admissoes"]) * 100
        col_caged.append((f"O saldo equivale a só {pct(fracao, 2)} das "
                          f"admissões do mês.", 27, True, AZUL_ESCURO, 8))
    if focus.get("ipca_2026_pct") is not None and \
            focus.get("pib_2027_pct") is not None:
        col_caged.append((f"Focus {data_br(focus.get('data', data_iso))[:5]}: "
                          f"IPCA 2026 a {pct(focus['ipca_2026_pct'], 2)}; "
                          f"PIB 2027 a {pct(focus['pib_2027_pct'], 2)}.",
                          25, False, CINZA, 8))
    proximo = caged.get("proximo_caged") or caged.get("proxima_divulgacao")
    if proximo:
        col_caged.append((f"Próximo CAGED: {data_br(proximo)}", 27, True,
                          AZUL_ESCURO, 8))

    col_empresas = [("EMPRESAS FECHANDO", 30, True, AZUL_ESCURO, 0),
                    (f"{total} empresas", 36, True, VERMELHO, 8)]
    if vagas is not None:
        col_empresas.append((f"~{num(vagas)} vagas afetadas", 32, True,
                             VERMELHO, 2))
    categorias = dados.get("categorias_empresas") or {}
    if categorias:
        for nome, qtd in categorias.items():
            col_empresas.append((f"{qtd} {nome}", 27, False, PRETO, 4))
    else:
        por_estado = dados.get("empresas_por_estado") or {}
        if por_estado:
            onde = " • ".join(f"{uf} {qtd}" for uf, qtd in por_estado.items())
            col_empresas.append((f"Onde estão: {onde}", 27, False, PRETO, 6))
    nomes_ultimas = "; ".join(
        f"{e.get('empresa')} ({e.get('cidade_uf')}, "
        f"{vagas_txt(e.get('vagas', ''))})" if e.get("cidade_uf")
        else str(e.get("empresa")) for e in ultimas)
    col_empresas.append((f"{rotulo_ultimas.capitalize()}: {nomes_ultimas}",
                         27, True, VERMELHO, 8))
    if estab:
        col_empresas.append((f"+ {estab} estabelecimentos pequenos que "
                             f"fecharam (contagem separada, fora das "
                             f"{total} e das vagas).", 25, False, PRETO, 6))
    col_empresas.append((f"Fonte: MTE/Caged e jornais, até {data_txt}. "
                         f"Fechamentos e cortes são notícias ruins.",
                         23, False, CINZA, 6))

    parte_a, parte_b, parte_c = dividir_lista(empresas)

    def faixa(parte):
        return f"({parte[0].get('n')} a {parte[-1].get('n')})" if parte else ""

    conclusao1 = (
        f"O CAGED de {mes_caged.split('/')[0]} fechou com saldo de "
        f"{num_sinal(saldo) if saldo is not None else '—'} vagas, enquanto a "
        f"lista de notícias ruins já soma {total} empresas e "
        f"~{num(vagas) if vagas is not None else '—'} vagas afetadas. "
        f"A lista completa continua nas partes 2 e 3 — nenhuma empresa de fora.")
    img1 = montar(
        "EMPREGO NO BRASIL — PARTE 1 DE 3",
        f"Novo CAGED {mes_caged}  •  Empresas fechando  •  {data_txt}",
        [bloco_duas_colunas(col_caged, col_empresas),
         bloco_lista(f"TODAS AS EMPRESAS — PARTE 1 {faixa(parte_a)}",
                     [linha_empresa(e) for e in parte_a]),
         bloco_caixa([("O QUE ISSO MOSTRA (continua na parte 2)", 32, True,
                       AZUL_ESCURO, 0),
                      (conclusao1, 29, False, PRETO, 8)],
                     preenchimento=(220, 235, 250))])

    # ---------- parte 2: lista + rotatividade ----------
    rot = serie(dados, "rotatividade_pct")
    blocos2 = [bloco_lista(f"TODAS AS EMPRESAS — PARTE 2 {faixa(parte_b)}",
                           [linha_empresa(e) for e in parte_b])]
    if rot:
        linhas = []
        for rotulo, valor in rot:
            parcial = "_" in rotulo or "-" in rotulo
            nome = rotulo.split("_")[0] + ("*" if parcial else "")
            linhas.append((nome, valor / 60.0, pct(valor),
                           LARANJA if parcial else AZUL_BARRA))
        anos_cheios = [(r, v) for r, v in rot if r.isdigit()]
        notas = []
        if anos_cheios:
            primeiro, ultimo = anos_cheios[0], anos_cheios[-1]
            notas.append((f"Em {ultimo[0]}, {pct(ultimo[1])} do estoque formal "
                          f"passou por desligamento (era {pct(primeiro[1])} "
                          f"em {primeiro[0]}).", 28, True, (120, 80, 0)))
        if any("_" in r or "-" in r for r, _ in rot):
            notas.append(("*Ano parcial (jan-out, 10 meses) — não é taxa "
                          "anual. Não existe taxa oficial por empresa, só o "
                          "agregado nacional (método DIEESE, Novo CAGED).",
                          24, False, (90, 80, 50)))
        blocos2.append(bloco_grafico(
            "TAXA DE ROTATIVIDADE (método DIEESE — Novo CAGED)", linhas,
            notas, (255, 243, 205), (230, 190, 80), (120, 80, 0)))
    img2 = montar("EMPREGO NO BRASIL — PARTE 2 DE 3",
                  f"Empresas {faixa(parte_b)}  •  Rotatividade  •  {data_txt}",
                  blocos2)

    # ---------- parte 3: lista + rua + serviços + conclusão ----------
    blocos3 = [bloco_lista(f"TODAS AS EMPRESAS — PARTE 3 {faixa(parte_c)}",
                           [linha_empresa(e) for e in parte_c])]
    rua = serie(dados, "moradores_de_rua")
    if rua:
        teto = max(v for _, v in rua) * 1.1
        linhas = [(r, v / teto, num(v), AZUL_BARRA) for r, v in rua]
        (ano0, v0), (ano1, v1) = rua[0], rua[-1]
        crescimento = (v1 / v0 - 1) * 100 if v0 else 0
        notas = [(f"De {num(v0)} em {ano0} para {num(v1)} em {ano1}: "
                  f"{pct_sinal(crescimento, 0)} no período.",
                  28, True, AZUL_ESCURO),
                 ("CadÚnico é um registro, não um censo. Parte do aumento é "
                  "o fortalecimento do cadastro e da busca ativa "
                  "(OBPopRua/UFMG).", 24, False, CINZA)]
        blocos3.append(bloco_grafico(
            "PESSOAS EM SITUAÇÃO DE RUA (CadÚnico — OBPopRua/UFMG)", linhas,
            notas, (235, 240, 250), (120, 150, 200), AZUL_ESCURO))

    servicos = serie(dados, "volume_servicos_pct")
    if servicos:
        teto = max(abs(v) for _, v in servicos) * 1.1 or 1
        linhas = []
        for rotulo, valor in servicos:
            nome = mes_br(rotulo, curto=True)[:3] + "/" + rotulo[2:4] \
                if "-" in rotulo else rotulo
            linhas.append((nome, abs(valor) / teto, pct_sinal(valor),
                           VERMELHO if valor < 0 else AZUL_BARRA))
        ultimo_rotulo, ultimo_valor = servicos[-1]
        leitura = ("encolhe" if ultimo_valor < 0 else "cresce")
        notas = [(f"Último dado ({mes_br(ultimo_rotulo) if '-' in ultimo_rotulo else ultimo_rotulo}): "
                  f"{pct_sinal(ultimo_valor)} na comparação anual.",
                  28, True, (120, 60, 0)),
                 (f"Serviços é o maior setor da economia e o que segura o "
                  f"CAGED — e agora {leitura}. Fonte: IBGE/PMS.",
                  24, False, (90, 80, 50))]
        blocos3.append(bloco_grafico(
            "VOLUME DE SERVIÇOS (PMS/IBGE) — VARIAÇÃO ANUAL", linhas, notas,
            (255, 243, 230), (220, 140, 60), (120, 60, 0)))

    conclusao3 = dados.get("texto_o_que_mostra")
    if not conclusao3:
        frases = [f"São {total} empresas fechando ou cortando vagas "
                  f"(~{num(vagas) if vagas is not None else '—'} vagas "
                  f"afetadas) — notícias ruins, não novidades."]
        if rua:
            frases.append(f"Ao mesmo tempo, as pessoas em situação de rua "
                          f"foram de {num(rua[0][1])} ({rua[0][0]}) para "
                          f"{num(rua[-1][1])} ({rua[-1][0]}).")
        if focus.get("ipca_2026_pct") is not None and \
                focus.get("pib_2027_pct") is not None:
            frases.append(f"Focus {data_br(focus.get('data', data_iso))[:5]}: "
                          f"IPCA 2026 a {pct(focus['ipca_2026_pct'], 2)}; "
                          f"PIB 2027 a {pct(focus['pib_2027_pct'], 2)}.")
        conclusao3 = " ".join(frases)
    blocos3.append(bloco_caixa(
        [("O QUE ISSO MOSTRA", 32, True, AZUL_ESCURO, 0),
         (str(conclusao3), 29, False, PRETO, 8),
         (f"~{num(vagas) if vagas is not None else '—'} são os casos "
          f"encontrados, não o total do Brasil. CAGED é o dado oficial "
          f"nacional.", 25, True, AZUL_ESCURO, 10)],
        preenchimento=(220, 235, 250)))
    img3 = montar("EMPREGO NO BRASIL — PARTE 3 DE 3",
                  f"Empresas {faixa(parte_c)}  •  Situação de rua  •  "
                  f"Serviços  •  {data_txt}", blocos3)

    # ---------- resumo (Story) ----------
    caixa_caged = [(f"NOVO CAGED — {mes_caged.upper()}", 34, True,
                    AZUL_ESCURO, 0),
                   (texto_saldo, 44, True, cor_saldo, 6)]
    if caged.get("variacao_anual_pct") is not None:
        caixa_caged.append((f"{pct_sinal(caged['variacao_anual_pct'])} vs "
                            f"mesmo mês do ano anterior", 34, True,
                            VERMELHO, 6))
    if caged.get("admissoes") is not None and \
            caged.get("desligamentos") is not None:
        caixa_caged.append((f"Admissões {num(caged['admissoes'])}  •  "
                            f"Desligamentos {num(caged['desligamentos'])}",
                            28, False, AZUL_ESCURO, 8))
    if salario is not None:
        caixa_caged.append((f"Salário médio: R$ {float(salario):,.2f}"
                            .replace(",", "X").replace(".", ",")
                            .replace("X", "."), 28, False, AZUL_ESCURO, 4))

    caixa_empresas = [("EMPRESAS FECHANDO / CORTANDO", 34, True,
                       AZUL_ESCURO, 0),
                      (f"{total} empresas", 48, True, VERMELHO, 6)]
    if vagas is not None:
        caixa_empresas.append((f"~{num(vagas)} vagas afetadas", 44, True,
                               VERMELHO, 4))
    if categorias:
        caixa_empresas.append(("  •  ".join(f"{qtd} {nome}" for nome, qtd
                                            in categorias.items()),
                               28, False, AZUL_ESCURO, 8))
    elif dados.get("empresas_por_estado"):
        onde = " • ".join(f"{uf} {qtd}" for uf, qtd
                          in dados["empresas_por_estado"].items())
        caixa_empresas.append((f"Onde estão: {onde}", 28, False,
                               AZUL_ESCURO, 8))
    if estab:
        caixa_empresas.append((f"+ {estab} estabelecimentos pequenos "
                               f"(contagem separada)", 28, False,
                               AZUL_ESCURO, 6))
    if proximo:
        caixa_empresas.append((f"Próximo CAGED: {data_br(proximo)}", 28, True,
                               (10, 60, 160), 8))

    caixa_ultimas = [(rotulo_ultimas, 34, True, VERMELHO, 0)]
    for e in ultimas:
        texto = f"•  {e.get('empresa')}"
        if e.get("cidade_uf"):
            texto += f" — {e['cidade_uf']}"
        if str(e.get("vagas", "")).strip():
            texto += f" — {vagas_txt(e['vagas'])}"
        caixa_ultimas.append((texto, 30, True, AZUL_ESCURO, 6))
    if focus.get("ipca_2026_pct") is not None and \
            focus.get("pib_2027_pct") is not None:
        caixa_ultimas.append(
            (f"Focus {data_br(focus.get('data', data_iso))[:5]}: IPCA 2026 "
             f"a {pct(focus['ipca_2026_pct'], 2)}; PIB 2027 a "
             f"{pct(focus['pib_2027_pct'], 2)}.", 28, False, AZUL_ESCURO, 10))
    caixa_ultimas.append((f"Fonte: MTE / Novo Caged e jornais, até "
                          f"{data_txt}.", 26, False, (80, 90, 110), 12))
    caixa_ultimas.append(("Os números são os casos encontrados, não o total "
                          "do Brasil.", 26, False, (80, 90, 110), 2))

    # resumo usa margens de 40px, como o modelo original
    global MARGEM, LARG_CAIXA, LARG_TEXTO
    margem_antiga = (MARGEM, LARG_CAIXA, LARG_TEXTO)
    MARGEM, LARG_CAIXA = 40, W - 80
    LARG_TEXTO = LARG_CAIXA - 2 * PAD
    try:
        blocos_resumo = [
            bloco_caixa(caixa_caged, x=40, larg=W - 80),
            bloco_caixa(caixa_empresas, x=40, larg=W - 80),
            bloco_caixa(caixa_ultimas, preenchimento=(255, 235, 235),
                        x=40, larg=W - 80)]
        altura = 150 + 30 + sum(a for a, _ in blocos_resumo) + 20 * 2 + 40
        resumo = Image.new("RGB", (W, altura), (235, 238, 245))
        d = ImageDraw.Draw(resumo)
        d.rectangle([0, 0, W, 150], fill=(10, 25, 60))
        d.text((40, 25), "EMPREGO NO BRASIL", font=fonte(58, True), fill=BRANCO)
        d.text((40, 95), f"Novo CAGED + empresas fechando  •  {data_txt}",
               font=fonte(30), fill=(170, 190, 220))
        y = 180
        for _, desenhar in blocos_resumo:
            y = desenhar(d, y) + 20
    finally:
        MARGEM, LARG_CAIXA, LARG_TEXTO = margem_antiga

    pasta_saida = Path(pasta_saida)
    pasta_saida.mkdir(parents=True, exist_ok=True)
    arquivos = {
        f"caged-empresas-parte1de3-{data_iso}.png": img1,
        f"caged-empresas-parte2de3-{data_iso}.png": img2,
        f"caged-empresas-parte3de3-{data_iso}.png": img3,
        f"caged-empresas-resumo-{data_iso}.png": resumo,
    }
    caminhos = []
    for nome, imagem in arquivos.items():
        caminho = pasta_saida / nome
        imagem.save(caminho)
        caminhos.append(caminho)
        print(f"gerada: {caminho}  ({imagem.size[0]}x{imagem.size[1]})")
    print(f"OK: {total} empresas, ~{num(vagas) if vagas is not None else '?'} "
          f"vagas, lista {faixa(parte_a)} / {faixa(parte_b)} / "
          f"{faixa(parte_c)} — nenhuma empresa de fora.")
    return caminhos


# ---------------------------------------------------------------- comando
def dados_padrao():
    aqui = Path(__file__).resolve().parent
    candidatos = [Path.cwd() / "dados.json",
                  aqui / "dados.json",
                  aqui.parent / "site-emprego" / "dados.json",
                  aqui.parent.parent / "dados.json",   # repo: scripts/gerador-imagens/
                  aqui.parent / "dados.json"]
    for candidato in candidatos:
        if candidato.exists():
            return candidato
    return candidatos[0]


def main():
    parser = argparse.ArgumentParser(
        description="Gera as 3 partes + resumo do Emprego no Brasil "
                    "a partir do dados.json.")
    parser.add_argument("--dados", default=None,
                        help="caminho do dados.json (padrão: procura ao "
                             "lado do script e nas pastas do projeto)")
    parser.add_argument("--saida", default=None,
                        help="pasta de saída (padrão: ./saida)")
    parser.add_argument("--data", default=None,
                        help="data AAAA-MM-DD para o nome dos arquivos e o "
                             "cabeçalho (padrão: atualizado_em do dados.json)")
    args = parser.parse_args()

    caminho_dados = Path(args.dados) if args.dados else dados_padrao()
    if not caminho_dados.exists():
        sys.exit(f"Não achei o dados.json em: {caminho_dados}\n"
                 f"Use --dados CAMINHO para indicar onde ele está.")
    dados = carregar(caminho_dados)
    data_iso = args.data or str(dados.get("atualizado_em")
                                or date.today().isoformat())[:10]
    pasta_saida = args.saida or str(Path.cwd() / "saida")
    print(f"dados: {caminho_dados}  (atualizado_em={dados.get('atualizado_em')})")
    gerar(dados, pasta_saida, data_iso)


if __name__ == "__main__":
    main()
