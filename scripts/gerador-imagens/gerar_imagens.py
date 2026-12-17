#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador automático de imagens do projeto Emprego no Brasil.

Lê o dados.json e gera, com um comando só:
  - caged-empresas-parte1de4-AAAA-MM-DD.png  (CAGED + resumo + início da lista)
  - caged-empresas-parte2de4-AAAA-MM-DD.png  (lista continua + rotatividade)
  - caged-empresas-parte3de4-AAAA-MM-DD.png  (lista continua + situação de rua)
  - caged-empresas-parte4de4-AAAA-MM-DD.png  (fim da lista + volume de
                                              serviços + conclusão)
  - caged-empresas-resumo-AAAA-MM-DD.png     (resumo menor, para Story)

Regra do Matheus (17/12/2026): junção em 4 PARTES por padrão (em 3 a
imagem estava ficando muito longa), letra maior (lista sempre 30px).
--partes 3 mantém o formato antigo só para reproduzir pacote velho.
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
import re
import sys
from datetime import date
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
    from PIL.PngImagePlugin import PngInfo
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
PARTES_PADRAO = 4                    # Matheus, 17/12/2026: 4 partes (era 3)

AZUL_ESCURO = (10, 30, 70)
FUNDO = (240, 243, 248)
BRANCO = (255, 255, 255)
PRETO = (30, 30, 30)
CINZA = (90, 90, 90)
VERMELHO = (200, 0, 0)
VERDE = (0, 120, 60)
AZUL_BARRA = (10, 90, 180)
LARANJA = (220, 120, 20)

# ============================================================
# TESTE VISUAL AUTOMATICO (16/12/2026, autorizado pelo Matheus)
# Padrao aprovado gravado como literais independentes: se alguem
# mexer nas constantes acima (ex.: TAM_LISTA=24), a validacao
# compara com ESTES valores e BARRA antes de salvar qualquer PNG.
# Nao ha flag para pular a validacao de proposito.
# ============================================================
PADRAO_VISUAL = {
    "largura_px": 1200,
    "margem_px": 20,
    "pad_px": 25,
    "tam_lista_px": 30,          # regra do Matheus: lista sempre 30px
    "alt_linha_lista_px": 46,
    "recuo_quebra_lista_px": 45,
    "tam_titulo_lista_px": 32,
    "altura_cabecalho_px": 150,
    "tam_minimo_texto_px": 23,   # legibilidade minima de qualquer texto
    "altura_minima_px": 600,
}
FUNDO_RESUMO = (235, 238, 245)
CABECALHO_RESUMO = (10, 25, 60)


class ErroVisual(ValueError):
    """Imagem fora do padrao aprovado. Barra a geracao/pacote."""


# Registro do que foi REALMENTE desenhado (texto, posicao, tamanho da
# fonte usada, largura medida e limite direito da caixa). E assim que
# o tamanho da fonte da lista e conferido de forma confiavel: no ato
# do desenho, nao tentando adivinhar o tamanho olhando o PNG pronto
# (OCR/medicao de glifo no PNG final nao e confiavel para isso).
_REGISTRO_VISUAL = {"textos": [], "listas": [], "imagens": {},
                    "imagem_atual": None}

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


def _reset_registro_visual():
    _REGISTRO_VISUAL["textos"] = []
    _REGISTRO_VISUAL["listas"] = []
    _REGISTRO_VISUAL["imagens"] = {}
    _REGISTRO_VISUAL["imagem_atual"] = None


def _registrar_texto(origem, texto, x, y, fnt, limite_direita):
    _REGISTRO_VISUAL["textos"].append({
        "imagem": _REGISTRO_VISUAL["imagem_atual"], "origem": origem,
        "texto": str(texto), "x": x, "y": y,
        "tam_fonte": getattr(fnt, "size", None),
        "largura": largura_texto(str(texto), fnt),
        "limite_direita": limite_direita})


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
                _registrar_texto("caixa", linha, x + PAD, yy, fnt,
                                 x + larg - PAD)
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
        _registrar_texto("titulo-lista", titulo, MARGEM + PAD, yy,
                         fonte(TAM_TITULO_LISTA, True),
                         MARGEM + LARG_CAIXA - PAD)
        d.text((MARGEM + PAD, yy), titulo,
               font=fonte(TAM_TITULO_LISTA, True), fill=AZUL_ESCURO)
        yy += 44 + 14
        _REGISTRO_VISUAL["listas"].append({
            "imagem": _REGISTRO_VISUAL["imagem_atual"], "titulo": titulo,
            "itens": list(itens), "linhas": [list(l) for l in preparados],
            "tam_fonte": getattr(fnt, "size", None),
            "alt_linha": ALT_LINHA_LISTA, "recuo": RECUO_QUEBRA_LISTA,
            "larguras": [[largura_texto(linha, fnt) for linha in linhas]
                         for linhas in preparados]})
        for linhas in preparados:
            for i, linha in enumerate(linhas):
                recuo = RECUO_QUEBRA_LISTA if i else 0
                _registrar_texto("lista", linha, MARGEM + PAD + recuo, yy,
                                 fnt, MARGEM + LARG_CAIXA - PAD)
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
            _registrar_texto("titulo-grafico", linha, MARGEM + PAD, yy,
                             fonte(30, True), MARGEM + LARG_CAIXA - PAD)
            d.text((MARGEM + PAD, yy), linha, font=fonte(30, True),
                   fill=cor_titulo)
            yy += 42
        yy += 10
        for rotulo, fracao, valor, cor in linhas_grafico:
            bw = max(4, int(680 * min(max(fracao, 0.0), 1.0)))
            _registrar_texto("grafico-rotulo", rotulo, MARGEM + PAD,
                             yy + 8, fonte(28, True), 170)
            d.text((MARGEM + PAD, yy + 8), rotulo, font=fonte(28, True),
                   fill=AZUL_ESCURO)
            d.rounded_rectangle([170, yy + 6, 170 + bw, yy + 44], radius=8,
                                fill=cor)
            _registrar_texto("grafico-valor", valor, 182 + bw, yy + 8,
                             fonte(28, True), MARGEM + LARG_CAIXA - PAD)
            d.text((182 + bw, yy + 8), valor, font=fonte(28, True),
                   fill=VERMELHO if cor == VERMELHO else AZUL_ESCURO)
            yy += 60
        yy += 6
        for linhas, fnt, cor, lh in notas_prep:
            yy += 8
            for linha in linhas:
                _registrar_texto("grafico-nota", linha, MARGEM + PAD, yy,
                                 fnt, MARGEM + LARG_CAIXA - PAD)
                d.text((MARGEM + PAD, yy), linha, font=fnt, fill=cor)
                yy += lh
        return y + altura

    return altura, desenhar


def montar(titulo, subtitulo, blocos):
    altura = 150 + 20 + sum(a for a, _ in blocos) + 20 * (len(blocos) - 1) + 30
    m = re.search(r"PARTE (\d+) DE (\d+)", titulo)
    tipo = f"parte{m.group(1)}de{m.group(2)}" if m else titulo
    _REGISTRO_VISUAL["imagens"][tipo] = altura
    _REGISTRO_VISUAL["imagem_atual"] = tipo
    try:
        img = Image.new("RGB", (W, altura), FUNDO)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 150], fill=AZUL_ESCURO)
        # cabeçalho fixo: título 42px negrito, subtítulo 28px (nunca encolhe)
        _registrar_texto("cabecalho-titulo", titulo, 30, 24,
                         fonte(42, True), W - 30)
        d.text((30, 24), titulo, font=fonte(42, True), fill=BRANCO)
        _registrar_texto("cabecalho-subtitulo", subtitulo, 30, 90,
                         fonte(28), W - 30)
        d.text((30, 90), subtitulo, font=fonte(28), fill=(180, 200, 230))
        y = 170
        for _, desenhar in blocos:
            y = desenhar(d, y) + 20
    finally:
        _REGISTRO_VISUAL["imagem_atual"] = None
    return img



# ---------------------------------------------------------------- validacao visual
def validar_parametros_padrao():
    """Constantes atuais x padrao aprovado (literais). Lista de erros."""
    atuais = {"largura_px": W, "margem_px": MARGEM, "pad_px": PAD,
              "tam_lista_px": TAM_LISTA, "alt_linha_lista_px": ALT_LINHA_LISTA,
              "recuo_quebra_lista_px": RECUO_QUEBRA_LISTA,
              "tam_titulo_lista_px": TAM_TITULO_LISTA}
    # margem: a global muda p/ 40 so durante o resumo e e restaurada
    # depois; esta funcao so e chamada fora desse trecho.
    return [f"parametro {k}={v}, padrao aprovado e {PADRAO_VISUAL[k]}"
            for k, v in atuais.items() if v != PADRAO_VISUAL[k]]


def _erros_pixels(nome, img, tipo):
    """Dimensoes, cabecalho, bordas limpas e presenca de conteudo."""
    erros = []
    fundo = FUNDO_RESUMO if tipo == "resumo" else FUNDO
    cabecalho = CABECALHO_RESUMO if tipo == "resumo" else AZUL_ESCURO
    w, h = img.size
    if w != PADRAO_VISUAL["largura_px"]:
        erros.append(f"{nome}: largura {w}px, padrao e "
                     f"{PADRAO_VISUAL['largura_px']}px")
    if h < PADRAO_VISUAL["altura_minima_px"]:
        erros.append(f"{nome}: altura {h}px abaixo do minimo "
                     f"{PADRAO_VISUAL['altura_minima_px']}px (conteudo faltando?)")
    if img.mode not in ("RGB", "RGBA"):
        erros.append(f"{nome}: modo {img.mode}, esperado RGB")
        return erros
    rgb = img.convert("RGB")
    if rgb.getpixel((5, 5)) != cabecalho:
        erros.append(f"{nome}: cabecalho nao e a faixa azul do padrao "
                     f"(pixel 5,5 = {rgb.getpixel((5, 5))})")
    # bordas laterais abaixo do cabecalho e rodape: so fundo.
    # Texto cortado/overflow encostando na borda aparece aqui.
    for rotulo, caixa in (("borda esquerda", (0, 151, 10, h)),
                          ("borda direita", (w - 10, 151, w, h)),
                          ("rodape", (0, h - 15, w, h))):
        cores = rgb.crop(caixa).getcolors(maxcolors=100000)
        if cores is None or len(cores) != 1 or cores[0][1] != fundo:
            erros.append(f"{nome}: {rotulo} nao esta limpa "
                         f"(possivel texto cortado/overflow)")
    # presenca de conteudo: pixels escuros de texto abaixo do cabecalho
    hist = rgb.crop((0, 150, w, h)).convert("L").histogram()
    escuros = sum(hist[:120])
    if escuros < 3000:
        erros.append(f"{nome}: quase sem texto abaixo do cabecalho "
                     f"({escuros} pixels escuros; imagem vazia?)")
    return erros


def validar_conjunto_visual(imagens, total_empresas, itens_por_parte,
                            partes=PARTES_PADRAO):
    """Barra o conjunto ANTES de salvar. imagens: {tipo: (nome, img)}.

    Confere: parametros do padrao; partes+resumo; dimensoes/bordas/conteudo
    (pixels); registro do desenho — fonte da lista 30px em TODOS os
    itens, linha de 46px, itens por parte e total batendo, nenhum texto
    passando do limite direito da caixa (overflow) nem abaixo do
    tamanho minimo legivel.
    """
    erros = validar_parametros_padrao()
    esperado_tipos = sorted([f"parte{i}de{partes}" for i in range(1, partes + 1)]
                            + ["resumo"])
    if sorted(imagens) != esperado_tipos:
        erros.append(f"conjunto incompleto: {sorted(imagens)}")
    for tipo, (nome, img) in imagens.items():
        erros += _erros_pixels(nome, img, tipo)
        esperada = _REGISTRO_VISUAL["imagens"].get(tipo)
        if esperada is not None and img.size[1] != esperada:
            erros.append(f"{nome}: altura {img.size[1]}px difere da "
                         f"calculada pelos blocos ({esperada}px)")
    listas = _REGISTRO_VISUAL["listas"]
    if len(listas) != partes:
        erros.append(f"esperadas {partes} listas (uma por parte), "
                     f"registradas {len(listas)}")
    total_itens = 0
    for lista, esperado in zip(listas, itens_por_parte):
        total_itens += len(lista["itens"])
        if len(lista["itens"]) != esperado:
            erros.append(f"{lista['imagem']}: lista com "
                         f"{len(lista['itens'])} itens, esperado {esperado}")
        if lista["tam_fonte"] != PADRAO_VISUAL["tam_lista_px"]:
            erros.append(f"{lista['imagem']}: fonte da lista "
                         f"{lista['tam_fonte']}px, padrao e "
                         f"{PADRAO_VISUAL['tam_lista_px']}px")
        if lista["alt_linha"] != PADRAO_VISUAL["alt_linha_lista_px"]:
            erros.append(f"{lista['imagem']}: altura de linha da lista "
                         f"{lista['alt_linha']}px, padrao e "
                         f"{PADRAO_VISUAL['alt_linha_lista_px']}px")
        for item, linhas, larguras in zip(lista["itens"], lista["linhas"],
                                          lista["larguras"]):
            for i, (linha, larg) in enumerate(zip(linhas, larguras)):
                recuo = lista["recuo"] if i else 0
                if recuo + larg > LARG_TEXTO + 0.5:
                    erros.append(f"{lista['imagem']}: item nao cabe na caixa "
                                 f"({recuo + larg:.0f}px > {LARG_TEXTO}px): "
                                 f"{linha[:60]!r}")
    if total_itens != total_empresas:
        erros.append(f"lista soma {total_itens} itens, total de empresas "
                     f"e {total_empresas} (empresa de fora ou duplicada)")
    for t in _REGISTRO_VISUAL["textos"]:
        if t["tam_fonte"] is None or \
                t["tam_fonte"] < PADRAO_VISUAL["tam_minimo_texto_px"]:
            erros.append(f"{t['imagem']}/{t['origem']}: fonte "
                         f"{t['tam_fonte']}px abaixo do minimo legivel "
                         f"{PADRAO_VISUAL['tam_minimo_texto_px']}px: "
                         f"{t['texto'][:60]!r}")
        if t["x"] < 0 or t["x"] + t["largura"] > t["limite_direita"] + 0.5:
            erros.append(f"{t['imagem']}/{t['origem']}: texto passa da "
                         f"caixa ({t['x'] + t['largura']:.0f}px > "
                         f"{t['limite_direita']}px, overflow/corte): "
                         f"{t['texto'][:60]!r}")
    if erros:
        raise ErroVisual("IMAGEM FORA DO PADRAO — geracao barrada, nada "
                         "salvo:\n- " + "\n- ".join(erros))
    return {"ok": True, "imagens": {t: list(img.size)
                                    for t, (_, img) in imagens.items()},
            "itens_lista": total_itens,
            "tam_lista_px": PADRAO_VISUAL["tam_lista_px"],
            "textos_conferidos": len(_REGISTRO_VISUAL["textos"])}


def _tipo_do_nome(nome):
    m = re.search(r"parte\d+de\d+", nome)
    if m:
        return m.group()
    return "resumo" if "resumo" in nome else None


def validar_arquivo_png(caminho, exigir_metadados=True):
    """Valida um PNG ja gerado (dimensoes, bordas, conteudo, metadados).

    Limite honesto: o tamanho da fonte da lista NAO e medido no PNG
    pronto (nao e confiavel); ele e conferido no desenho
    (validar_conjunto_visual) e gravado nos metadados do PNG, que sao
    conferidos aqui. PNG sem metadados (gerado antes de 16/12/2026 ou
    por outro programa) e barrado quando exigir_metadados=True.
    """
    caminho = Path(caminho)
    tipo = _tipo_do_nome(caminho.name)
    erros = []
    if tipo is None:
        erros.append(f"{caminho.name}: nome fora do padrao "
                     f"(parteNde4/resumo; legado parteNde3)")
    try:
        with Image.open(caminho) as img:
            img.load()
            if img.format != "PNG":
                erros.append(f"{caminho.name}: formato {img.format}, "
                             f"esperado PNG")
            erros += _erros_pixels(caminho.name, img, tipo or "parte1de4")
            meta = dict(img.info)
            tamanho = img.size
    except Exception as e:  # arquivo ilegivel tambem barra
        raise ErroVisual(f"{caminho}: nao abre como imagem ({e})")
    if exigir_metadados:
        esperado = {"tam_lista_px": str(PADRAO_VISUAL["tam_lista_px"]),
                    "largura_px": str(PADRAO_VISUAL["largura_px"]),
                    "tipo": tipo, "validacao_visual": "aprovada-v1"}
        for chave, valor in esperado.items():
            if str(meta.get(chave)) != valor:
                erros.append(f"{caminho.name}: metadado {chave}="
                             f"{meta.get(chave)!r}, esperado {valor!r} "
                             f"(imagem nao passou pelo teste visual)")
        total = meta.get("total_empresas")
        if not str(total).isdigit() or int(total) <= 0:
            erros.append(f"{caminho.name}: metadado total_empresas="
                         f"{total!r} invalido")
    if erros:
        raise ErroVisual("IMAGEM FORA DO PADRAO:\n- " + "\n- ".join(erros))
    return {"arquivo": str(caminho), "tipo": tipo, "tamanho": list(tamanho),
            "metadados": {k: str(v) for k, v in meta.items()}}


def validar_pasta_visual(pasta):
    """Valida partes+resumo de uma pasta; barra se faltar alguma.

    Padrão atual: 4 partes. Pasta antiga em 3 partes (pacote já
    publicado) continua validável como legado.
    """
    pasta = Path(pasta)
    achados = {}
    for caminho in sorted(pasta.glob("caged-empresas-*.png")):
        tipo = _tipo_do_nome(caminho.name)
        if tipo:
            achados[tipo] = caminho
    partes = 4 if any(t.endswith("de4") for t in achados) else 3
    ordem = [f"parte{i}de{partes}" for i in range(1, partes + 1)] + ["resumo"]
    faltam = [t for t in ordem if t not in achados]
    if faltam:
        raise ErroVisual(f"pasta {pasta}: faltam imagens {faltam} "
                         f"(achadas: {sorted(achados)})")
    relatorios = [validar_arquivo_png(achados[t]) for t in ordem]
    totais = {r["metadados"].get("total_empresas") for r in relatorios}
    if len(totais) != 1:
        raise ErroVisual(f"totais divergem entre as imagens: {totais}")
    return relatorios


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


def dividir_lista(empresas, partes=PARTES_PADRAO):
    """Divide a lista equilibrando a altura final de cada imagem.

    4 partes (padrão desde 17/12/2026): a parte 1 carrega CAGED+resumo
    e a última carrega serviços+conclusão, então recebem menos itens;
    as do meio, com um gráfico só, recebem mais. 67 -> 12/21/21/13.
    3 partes (legado, como nas imagens até 17/12): 57 -> 18/18/21.
    """
    n = len(empresas)
    if partes == 3:
        corte = max(1, math.ceil(n / 3) - 1)
        return [empresas[:corte], empresas[corte:2 * corte],
                empresas[2 * corte:]]
    if partes != 4:
        raise ValueError(f"partes deve ser 3 ou 4, veio {partes}")
    pesos = (0.18, 0.31, 0.31, 0.20)
    cortes, acumulado = [], 0
    for peso in pesos[:-1]:
        acumulado += max(1, round(n * peso))
        cortes.append(min(acumulado, n))
    fatias, inicio = [], 0
    for corte in cortes + [n]:
        fatias.append(empresas[inicio:corte])
        inicio = corte
    return fatias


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
def gerar(dados, pasta_saida, data_iso, partes=PARTES_PADRAO):
    _reset_registro_visual()
    erros_param = validar_parametros_padrao()
    if erros_param:
        raise ErroVisual("PARAMETRO FORA DO PADRAO — geracao barrada, "
                         "nada salvo:\n- " + "\n- ".join(erros_param))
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

    fatias = dividir_lista(empresas, partes)
    parte_a, parte_b = fatias[0], fatias[1]

    def faixa(parte):
        return f"({parte[0].get('n')} a {parte[-1].get('n')})" if parte else ""

    conclusao1 = (
        f"O CAGED de {mes_caged.split('/')[0]} fechou com saldo de "
        f"{num_sinal(saldo) if saldo is not None else '—'} vagas, enquanto a "
        f"lista de notícias ruins já soma {total} empresas e "
        f"~{num(vagas) if vagas is not None else '—'} vagas afetadas. "
        f"A lista completa continua nas partes 2 a {partes} — nenhuma empresa de fora.")
    img1 = montar(
        f"EMPREGO NO BRASIL — PARTE 1 DE {partes}",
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
    img2 = montar(f"EMPREGO NO BRASIL — PARTE 2 DE {partes}",
                  f"Empresas {faixa(parte_b)}  •  Rotatividade  •  {data_txt}",
                  blocos2)

    # ---------- partes finais: rua / serviços / conclusão ----------
    # Em 4 partes: parte 3 = lista + situação de rua;
    #              parte 4 = fim da lista + serviços + conclusão.
    # Em 3 partes (legado): parte 3 junta rua + serviços + conclusão.
    def bloco_rua():
        rua = serie(dados, "moradores_de_rua")
        if not rua:
            return None, rua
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
        return bloco_grafico(
            "PESSOAS EM SITUAÇÃO DE RUA (CadÚnico — OBPopRua/UFMG)", linhas,
            notas, (235, 240, 250), (120, 150, 200), AZUL_ESCURO), rua

    def bloco_servicos():
        servicos = serie(dados, "volume_servicos_pct")
        if not servicos:
            return None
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
        return bloco_grafico(
            "VOLUME DE SERVIÇOS (PMS/IBGE) — VARIAÇÃO ANUAL", linhas, notas,
            (255, 243, 230), (220, 140, 60), (120, 60, 0))

    graf_rua, rua = bloco_rua()
    graf_servicos = bloco_servicos()
    conclusao_final = dados.get("texto_o_que_mostra")
    if not conclusao_final:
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
        conclusao_final = " ".join(frases)
    bloco_conclusao = bloco_caixa(
        [("O QUE ISSO MOSTRA", 32, True, AZUL_ESCURO, 0),
         (str(conclusao_final), 29, False, PRETO, 8),
         (f"~{num(vagas) if vagas is not None else '—'} são os casos "
          f"encontrados, não o total do Brasil. CAGED é o dado oficial "
          f"nacional.", 25, True, AZUL_ESCURO, 10)],
        preenchimento=(220, 235, 250))

    imagens_partes = [img1, img2]
    if partes == 4:
        blocos3 = [bloco_lista(f"TODAS AS EMPRESAS — PARTE 3 {faixa(fatias[2])}",
                               [linha_empresa(e) for e in fatias[2]])]
        if graf_rua:
            blocos3.append(graf_rua)
        imagens_partes.append(montar(
            "EMPREGO NO BRASIL — PARTE 3 DE 4",
            f"Empresas {faixa(fatias[2])}  •  Situação de rua  •  {data_txt}",
            blocos3))
        blocos4 = [bloco_lista(f"TODAS AS EMPRESAS — PARTE 4 {faixa(fatias[3])}",
                               [linha_empresa(e) for e in fatias[3]])]
        if graf_servicos:
            blocos4.append(graf_servicos)
        blocos4.append(bloco_conclusao)
        imagens_partes.append(montar(
            "EMPREGO NO BRASIL — PARTE 4 DE 4",
            f"Empresas {faixa(fatias[3])}  •  Serviços  •  {data_txt}",
            blocos4))
    else:
        blocos3 = [bloco_lista(f"TODAS AS EMPRESAS — PARTE 3 {faixa(fatias[2])}",
                               [linha_empresa(e) for e in fatias[2]])]
        if graf_rua:
            blocos3.append(graf_rua)
        if graf_servicos:
            blocos3.append(graf_servicos)
        blocos3.append(bloco_conclusao)
        imagens_partes.append(montar(
            "EMPREGO NO BRASIL — PARTE 3 DE 3",
            f"Empresas {faixa(fatias[2])}  •  Situação de rua  •  "
            f"Serviços  •  {data_txt}", blocos3))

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
        _REGISTRO_VISUAL["imagens"]["resumo"] = altura
        _REGISTRO_VISUAL["imagem_atual"] = "resumo"
        resumo = Image.new("RGB", (W, altura), FUNDO_RESUMO)
        d = ImageDraw.Draw(resumo)
        d.rectangle([0, 0, W, 150], fill=CABECALHO_RESUMO)
        _registrar_texto("cabecalho-titulo", "EMPREGO NO BRASIL", 40, 25,
                         fonte(58, True), W - 40)
        d.text((40, 25), "EMPREGO NO BRASIL", font=fonte(58, True), fill=BRANCO)
        subtitulo_resumo = f"Novo CAGED + empresas fechando  •  {data_txt}"
        _registrar_texto("cabecalho-subtitulo", subtitulo_resumo, 40, 95,
                         fonte(30), W - 40)
        d.text((40, 95), subtitulo_resumo,
               font=fonte(30), fill=(170, 190, 220))
        y = 180
        for _, desenhar in blocos_resumo:
            y = desenhar(d, y) + 20
        _REGISTRO_VISUAL["imagem_atual"] = None
    finally:
        MARGEM, LARG_CAIXA, LARG_TEXTO = margem_antiga

    arquivos = {
        f"parte{i}de{partes}": (f"caged-empresas-parte{i}de{partes}-{data_iso}.png",
                                imagens_partes[i - 1])
        for i in range(1, partes + 1)}
    arquivos["resumo"] = (f"caged-empresas-resumo-{data_iso}.png", resumo)
    # TESTE VISUAL: barra ANTES de salvar se algo sair do padrao.
    relatorio = validar_conjunto_visual(
        arquivos, len(empresas), [len(f) for f in fatias], partes)
    print(f"validacao visual aprovada: lista "
          f"{relatorio['tam_lista_px']}px, {relatorio['itens_lista']} "
          f"itens, {relatorio['textos_conferidos']} textos sem overflow, "
          f"dimensoes {relatorio['imagens']}")
    pasta_saida = Path(pasta_saida)
    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminhos = []
    for tipo, (nome, imagem) in arquivos.items():
        meta = PngInfo()
        for chave, valor in (
                ("projeto", "Emprego no Brasil"), ("tipo", tipo),
                ("partes", str(partes)),
                ("data", str(data_iso)),
                ("total_empresas", str(len(empresas))),
                ("tam_lista_px", str(PADRAO_VISUAL["tam_lista_px"])),
                ("largura_px", str(PADRAO_VISUAL["largura_px"])),
                ("validacao_visual", "aprovada-v1")):
            meta.add_text(chave, valor)
        caminho = pasta_saida / nome
        imagem.save(caminho, pnginfo=meta)
        validar_arquivo_png(caminho)  # relê do disco e confere de novo
        caminhos.append(caminho)
        print(f"gerada: {caminho}  ({imagem.size[0]}x{imagem.size[1]})")
    print(f"OK: {total} empresas, ~{num(vagas) if vagas is not None else '?'} "
          f"vagas, lista em {partes} partes "
          f"{' / '.join(faixa(f) for f in fatias)} — nenhuma empresa de fora.")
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
        description="Gera as 4 partes + resumo do Emprego no Brasil "
                    "a partir do dados.json.")
    parser.add_argument("--dados", default=None,
                        help="caminho do dados.json (padrão: procura ao "
                             "lado do script e nas pastas do projeto)")
    parser.add_argument("--saida", default=None,
                        help="pasta de saída (padrão: ./saida)")
    parser.add_argument("--validar", default=None, metavar="PASTA_OU_PNG",
                        help="so valida imagem(ns) ja gerada(s) contra o "
                             "padrao visual e sai (0=ok, 1=fora do padrao); "
                             "nao gera nada")
    parser.add_argument("--partes", type=int, choices=(3, 4),
                        default=PARTES_PADRAO,
                        help="número de partes da junção (padrão: 4, "
                             "regra de 17/12/2026; 3 = formato antigo)")
    parser.add_argument("--data", default=None,
                        help="data AAAA-MM-DD para o nome dos arquivos e o "
                             "cabeçalho (padrão: atualizado_em do dados.json)")
    args = parser.parse_args()

    if args.validar:
        alvo = Path(args.validar)
        try:
            if alvo.is_dir():
                relatorios = validar_pasta_visual(alvo)
            else:
                relatorios = [validar_arquivo_png(alvo)]
        except ErroVisual as e:
            print(str(e), file=sys.stderr)
            sys.exit(1)
        for r in relatorios:
            print(f"OK visual: {r['arquivo']} {r['tamanho'][0]}x"
                  f"{r['tamanho'][1]} lista={r['metadados'].get('tam_lista_px')}px "
                  f"total={r['metadados'].get('total_empresas')}")
        return

    caminho_dados = Path(args.dados) if args.dados else dados_padrao()
    if not caminho_dados.exists():
        sys.exit(f"Não achei o dados.json em: {caminho_dados}\n"
                 f"Use --dados CAMINHO para indicar onde ele está.")
    dados = carregar(caminho_dados)
    data_iso = args.data or str(dados.get("atualizado_em")
                                or date.today().isoformat())[:10]
    pasta_saida = args.saida or str(Path.cwd() / "saida")
    print(f"dados: {caminho_dados}  (atualizado_em={dados.get('atualizado_em')})")
    try:
        gerar(dados, pasta_saida, data_iso, args.partes)
    except ErroVisual as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
