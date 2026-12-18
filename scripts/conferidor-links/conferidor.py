#!/usr/bin/env python3
"""Conferidor de links dos sites do Matheus (só biblioteca padrão).

Baixa as páginas principais dos dois sites (e as páginas internas .html
ligadas a partir delas, até um limite; no site de emprego, dividido em
principal + 9 páginas temáticas em 15/12/2026, as temáticas são
semeadas explicitamente e todas são testadas), extrai links href/src/srcset/poster,
testa cada link único com HEAD (GET leve de reserva) e classifica:

  ok            -> resposta 2xx/3xx
  quebrado      -> 404/410 (e outros 4xx internos)
  inconclusivo  -> 401/403/429 em site externo (bloqueio de robô, comum),
                   ou 5xx depois de uma nova tentativa
  erro_rede     -> timeout/DNS/conexão depois de uma nova tentativa

Link interno = matheusfs92.github.io (os dois sites dele).
Link externo quebrado só entra no relatório/log: não é culpa dele e
NÃO acorda ninguém. Só sinaliza (wake=true) se houver link INTERNO
quebrado novo em relação ao último estado registrado — se o mesmo
link continuar quebrado no dia seguinte, fica em silêncio para não
ficar repetindo o aviso.

Também confere se o vídeo do YouTube linkado/embutido no site de
emprego é o vídeo MAIS RECENTE do canal "Matheus F" (@matheus4424),
pelo RSS público do canal (sem login). Link vivo mas velho também é
problema: se o site apontar para vídeo mais antigo que o último do
canal (ou não tiver vídeo nenhum), sinaliza wake=true uma vez para o
agente corrigir (trocar link/thumbnail/cache-bust, verificar ao vivo)
e avisar o Matheus. Atualizado ou inconclusivo (falha de rede/RSS):
silêncio.

Também confere a ATUALIZAÇÃO do site de emprego (17/12/2026, bug que o
Matheus pegou: imagem e vídeo das 61 com texto/dados já nas 62, e o
conferidor não avisou porque só testava se o link respondia): baixa ao
vivo as imagens 4 partes + resumo (legado 3) e compara hash/tamanho com o pacote
atual; confere a identidade do vídeo (link, capa, texto e data têm que
bater com o vídeo mais novo; nota "pendente" é erro); e barra texto
velho de total/vagas/data nas seções principais quando o dados.json já
mudou. Divergência = status "erro", wake=true e, com --so-atualizacao,
código de saída 1: NÃO dizer "atualizado" enquanto isso não passar.

Saída: uma linha JSON no stdout (para o hook) ou resumo com --humano.
Estado e log em arquivo (--state/--log; padrão: ao lado do script).
Com --dry-run não grava estado (não consome a detecção).
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

SITES = [
    {"nome": "emprego", "url": "https://matheusfs92.github.io/emprego-no-brasil/"},
    {"nome": "memorial", "url": "https://matheusfs92.github.io/memorial-neiva/"},
]
HOST_INTERNO = "matheusfs92.github.io"
# Canal do Matheus no YouTube: o vídeo do site de emprego tem que ser
# sempre o mais recente dele. channel_id tirado da página pública do
# canal (@matheus4424) em 15/12/2026; o RSS é público, sem login.
CANAL_YOUTUBE = {"nome": "Matheus F", "handle": "@matheus4424",
                 "channel_id": "UCt3vh7PRPcTl9EDextPJZVw"}
SITE_VIDEO = "https://matheusfs92.github.io/emprego-no-brasil/"
UA = "conferidor-links-matheus/1.0 (+https://matheusfs92.github.io/emprego-no-brasil/)"
MAX_PAGINAS_POR_SITE = 24
# Site de emprego dividido em páginas (15/12/2026): principal + temáticas.
# Semeadas explicitamente para o conferidor testar todas, mesmo se algum
# cartão de navegação sumir da principal.
PAGINAS_TEMATICAS_EMPREGO = [
    "estabelecimentos.html", "quem-investiu.html", "promessas.html",
    "importados.html", "comparador.html", "custo-de-vida-e-vagas.html",
    "custo-empregar-2027.html", "saidas-fiscais.html", "economia.html",
]
IGNORAR_ESQUEMAS = ("mailto:", "tel:", "javascript:", "data:", "blob:", "sms:")


class Extrator(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        # data-src/data-href: o memorial guarda os áudios em data-src.
        for attr in ("href", "src", "poster", "data-src", "data-href"):
            if d.get(attr):
                self.links.append(d[attr].strip())
        if d.get("srcset"):
            for parte in d["srcset"].split(","):
                url = parte.strip().split(" ")[0]
                if url:
                    self.links.append(url)


# Caminhos relativos entre aspas no texto/JS da página: o memorial lista
# fotos e vídeos em listas JS (arquivo: "fotos/foto01.jpg"), que não são
# href/src no HTML. Só caminhos com pasta e extensão conhecida.
RE_CAMINHO_JS = re.compile(
    r"""["']((?:[\w.-]+/)+[\w.-]+\.(?:jpe?g|png|gif|webp|svg|mp3|mp4|ogg|m4a|webm|json|css|js|html)(?:\?[^"']*)?)["']"""
)


def pedido(url, metodo, timeout):
    """Retorna (status_http_ou_None, erro_ou_None)."""
    req = urllib.request.Request(url, method=metodo, headers={"User-Agent": UA})
    if metodo == "GET":
        req.add_header("Range", "bytes=0-0")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if metodo == "GET":
                r.read(1024)
            return r.status, None
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:  # timeout, DNS, conexão, TLS...
        return None, f"{type(e).__name__}: {e}"


def testar(url, interno, timeout, pausa):
    """Classifica um link. Retorna (classe, status, detalhe)."""
    status, erro = pedido(url, "HEAD", timeout)
    # HEAD recusado/bloqueado: tenta GET leve antes de concluir qualquer coisa.
    if status in (403, 405, 501) or (status is None and not interno):
        time.sleep(pausa)
        status2, erro2 = pedido(url, "GET", timeout)
        if status2 is not None or status is None:
            status, erro = status2, erro2
    # Uma nova tentativa para erro de rede ou 5xx (pode ser passageiro).
    if status is None or (status and status >= 500):
        time.sleep(max(pausa, 1.0))
        status2, erro2 = pedido(url, "GET", timeout)
        if status2 is not None or status is None:
            status, erro = status2, erro2

    if status is None:
        return "erro_rede", None, erro
    if 200 <= status < 400:
        return "ok", status, None
    if status in (401, 403, 429) and not interno:
        return "inconclusivo", status, "site externo bloqueou/limitou o robô"
    if status >= 500:
        return "inconclusivo", status, "erro do servidor depois de nova tentativa"
    return "quebrado", status, None


def baixar_pagina(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        bruto = r.read(5_000_000)
        charset = r.headers.get_content_charset() or "utf-8"
    return bruto.decode(charset, errors="replace")


RE_VIDEO_YOUTUBE = re.compile(
    r"(?:youtu\.be/|youtube\.com/(?:watch\?[^\"'\s<>]*[?&]v=|watch\?v=|embed/|shorts/|live/))"
    r"([A-Za-z0-9_-]{11})"
)


def ultimo_video_canal(timeout):
    """Vídeo mais recente do canal pelo RSS público. Retorna dict ou levanta."""
    import xml.etree.ElementTree as ET
    url = ("https://www.youtube.com/feeds/videos.xml?channel_id="
           + CANAL_YOUTUBE["channel_id"])
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        bruto = r.read(2_000_000)
    raiz = ET.fromstring(bruto)
    ns = {"atom": "http://www.w3.org/2005/Atom",
          "yt": "http://www.youtube.com/xml/schemas/2015"}
    videos = []
    for entrada in raiz.findall("atom:entry", ns):
        vid = entrada.findtext("yt:videoId", default="", namespaces=ns).strip()
        if not vid:
            continue
        videos.append({
            "id": vid,
            "titulo": entrada.findtext("atom:title", default="",
                                       namespaces=ns).strip(),
            "publicado_em": entrada.findtext("atom:published", default="",
                                             namespaces=ns).strip(),
            "url": f"https://youtu.be/{vid}",
        })
    if not videos:
        raise ValueError("RSS do canal sem vídeos")
    # O RSS já vem do mais novo para o mais antigo; ordenar pela data
    # (ISO 8601, comparável como texto) por segurança.
    videos.sort(key=lambda v: v["publicado_em"], reverse=True)
    return videos[0]


def conferir_video_site(timeout):
    """O vídeo do site de emprego é o mais recente do canal?

    Retorna dict com status: atualizado | desatualizado | sem_video |
    inconclusivo (falha ao baixar site ou RSS — não acorda ninguém).
    """
    resultado = {"site": SITE_VIDEO, "canal": CANAL_YOUTUBE["handle"]}
    try:
        html = baixar_pagina(SITE_VIDEO, timeout)
    except Exception as e:
        resultado.update(status="inconclusivo",
                         detalhe=f"não baixou o site: {type(e).__name__}: {e}")
        return resultado
    ids_site = sorted(set(RE_VIDEO_YOUTUBE.findall(html)))
    resultado["videos_no_site"] = [f"https://youtu.be/{i}" for i in ids_site]
    try:
        ultimo = ultimo_video_canal(timeout)
    except Exception as e:
        resultado.update(status="inconclusivo",
                         detalhe=f"não leu o RSS do canal: {type(e).__name__}: {e}")
        return resultado
    resultado["ultimo_do_canal"] = ultimo
    if ultimo["id"] in ids_site:
        resultado["status"] = "atualizado"
    elif not ids_site:
        resultado["status"] = "sem_video"
        resultado["detalhe"] = "nenhum vídeo do YouTube linkado/embutido no site"
    else:
        resultado["status"] = "desatualizado"
        resultado["detalhe"] = ("site aponta para vídeo mais antigo que o "
                                "último do canal")
    if resultado["status"] in ("desatualizado", "sem_video"):
        resultado["acao_sugerida"] = (
            "trocar o vídeo do site pelo último do canal "
            f"({ultimo['url']}), atualizar thumbnail e cache-bust, "
            "verificar ao vivo e avisar o Matheus")
    return resultado

# --- Conferência da atualização (17/12/2026) ---------------------------
# AJUSTE AQUI: onde ficam os pacotes de atualização e como as imagens do
# site se chamam dentro de cada pacote.
PASTA_PACOTES = os.path.expanduser("~/workspace")
def imagens_site(partes=4):
    """Nome no site -> padrão do arquivo no pacote.

    Padrão desde 17/12/2026: 4 partes. Site/pacote antigo em 3 partes
    continua conferível (detectado pelo HTML em conferir_atualizacao).
    """
    mapa = {f"imagens/parte{i}de{partes}.png":
            f"caged-empresas-parte{i}de{partes}-{{data}}.png"
            for i in range(1, partes + 1)}
    mapa["imagens/resumo.png"] = "caged-empresas-resumo-{data}.png"
    return mapa


IMAGENS_SITE = imagens_site(4)
CAPA_VIDEO_SITE = "imagens/video-thumb.jpg"
CAPA_VIDEO_PACOTE = "thumbnail-youtube-{data}.jpg"


def _md5(b):
    return hashlib.md5(b).hexdigest()


def baixar_bytes(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(20_000_000)


def _pacote_nao_publicado(pasta):
    """Pacote preparado/aguardando autorização não é referência do site."""
    for nome in ("pacote.md", "PACOTE.md", "README.md"):
        caminho = os.path.join(pasta, nome)
        if os.path.isfile(caminho):
            try:
                texto = open(caminho, encoding="utf-8", errors="ignore").read().lower()
            except OSError:
                continue
            if any(m in texto for m in ("não publicado", "nao publicado",
                    "não aplicar", "nao aplicar", "aguardando autorização",
                    "aguardando autorizacao", "deixa pra amanhã",
                    "deixa para amanhã")):
                return True
    return False


def achar_pacote(data_iso, pacote=None, total=None):
    """Pasta do pacote PUBLICADO daquela data/total (ou a indicada).

    Regra 18/12/2026: pacote preparado e não publicado (ex.: 68 pronto
    enquanto dados.json segue em 67) é ignorado — nunca vira referência
    e não gera falso 'imagem divergente' contra o site ainda em 67.
    """
    if pacote:
        if not os.path.isdir(pacote) or _pacote_nao_publicado(pacote):
            return None
        m = re.search(r"atualizacao-(\d+)-", os.path.basename(pacote.rstrip("/")))
        if total is not None and m and int(m.group(1)) != int(total):
            return None
        return pacote
    achados = sorted(glob.glob(os.path.join(
        PASTA_PACOTES, f"atualizacao-*-{data_iso}")))
    # Primeiro o total exato do dados.json publicado.
    if total is not None:
        exato = os.path.join(PASTA_PACOTES, f"atualizacao-{int(total)}-{data_iso}")
        if os.path.isdir(exato) and not _pacote_nao_publicado(exato):
            return exato
        achados = [a for a in achados
                   if not (m := re.search(r"atualizacao-(\d+)-", os.path.basename(a)))
                   or int(m.group(1)) == int(total)]
    achados = [a for a in achados if not _pacote_nao_publicado(a)]
    return achados[-1] if achados else None


def _secoes_principais(html):
    """HTML sem Notícias/Histórico: lá total antigo é registro, não erro."""
    partes = re.split(r"(?=<h2[ >])", html)
    fora = ("notícias relevantes", "noticias relevantes",
            "histórico de atualizações", "historico de atualizacoes")
    return "".join(p for p in partes
                   if not any(f in p[:300].lower() for f in fora))


def conferir_atualizacao(html, dados, baixar, pacote=None,
                         video_esperado=None, base=SITE_VIDEO):
    """Núcleo puro (testável offline).

    html: página principal ao vivo. dados: dados.json ao vivo (dict).
    baixar(url_relativa_ou_absoluta) -> bytes (levanta em erro).
    video_esperado: dict {id, titulo} do vídeo mais novo registrado.
    Retorna {status: ok|erro|inconclusivo, erros: [...], detalhes: {...}}.
    """
    erros, detalhes = [], {}
    total = dados.get("total_empresas")
    vagas = dados.get("vagas_afetadas_aprox")
    data_iso = str(dados.get("atualizado_em") or "")[:10]
    try:
        ano, mes, dia = data_iso.split("-")
        data_br = f"{dia}/{mes}/{ano}"
    except Exception:
        return {"status": "inconclusivo", "erros": [],
                "detalhes": {"motivo": "dados.json sem atualizado_em válido"}}
    detalhes.update(total_empresas=total, vagas_afetadas_aprox=vagas,
                    atualizado_em=data_iso)
    texto = re.sub(r"<[^>]+>", " ", _secoes_principais(html))
    texto = re.sub(r"\s+", " ", texto)

    # 1) Texto velho de total/vagas/data nas seções principais.
    for m in re.finditer(r"(\d+) empresas fechando ou cortando", texto):
        if total is not None and int(m.group(1)) != int(total):
            erros.append(f"texto velho: '{m.group(0)}' mas dados.json "
                         f"diz {total} empresas")
    if vagas:
        vagas_br = f"{int(vagas):,}".replace(",", ".")
        for m in re.finditer(r"~?([\d.]+) vagas afetadas", texto):
            if m.group(1) != vagas_br:
                erros.append(f"texto velho: '{m.group(0)}' mas dados.json "
                             f"diz ~{vagas_br} vagas afetadas")
    for m in re.finditer(r"[Aa]tualiza[çc][ãa]o de (\d{2}/\d{2}/\d{4})", texto):
        if m.group(1) != data_br:
            erros.append(f"data velha: 'atualização de {m.group(1)}' mas "
                         f"dados.json é de {data_br}")
    if total is not None and f"{total} empresas" not in texto:
        erros.append(f"total atual '{total} empresas' não aparece nas "
                     "seções principais")

    # 2) Imagens 4 partes + resumo (legado 3): hash/tamanho ao vivo x pacote.
    partes_img = 4 if "parte1de4" in html else 3
    detalhes["partes_imagens"] = partes_img
    pasta = achar_pacote(data_iso, pacote, total=total)
    detalhes["pacote"] = pasta
    imagens = {}
    for rel, padrao in imagens_site(partes_img).items():
        item = {"site": rel}
        if rel not in html:
            erros.append(f"imagem {rel} não está referenciada na página")
        if not pasta:
            item["status"] = "inconclusivo (pacote não encontrado)"
            imagens[rel] = item
            continue
        local = os.path.join(pasta, padrao.format(data=data_iso))
        if not os.path.isfile(local):
            item["status"] = f"inconclusivo (sem {os.path.basename(local)} no pacote)"
            imagens[rel] = item
            continue
        with open(local, "rb") as f:
            esperado = f.read()
        try:
            vivo = baixar(urllib.parse.urljoin(base, rel))
        except Exception as e:
            item["status"] = f"inconclusivo (não baixou ao vivo: {e})"
            imagens[rel] = item
            continue
        item.update(tamanho_pacote=len(esperado), tamanho_vivo=len(vivo),
                    md5_pacote=_md5(esperado), md5_vivo=_md5(vivo))
        if vivo != esperado:
            item["status"] = "DIVERGENTE"
            erros.append(
                f"imagem velha/divergente ao vivo: {rel} "
                f"({len(vivo)} bytes, md5 {_md5(vivo)[:8]}) != pacote "
                f"{os.path.basename(local)} ({len(esperado)} bytes, "
                f"md5 {_md5(esperado)[:8]})")
        else:
            item["status"] = "ok"
        imagens[rel] = item
    detalhes["imagens"] = imagens

    # 3) Identidade do vídeo: link, capa, texto, data; "pendente" é erro.
    ids = sorted(set(RE_VIDEO_YOUTUBE.findall(html)))
    detalhes["videos_no_site"] = ids
    if video_esperado and video_esperado.get("id"):
        esp = video_esperado["id"]
        detalhes["video_esperado"] = video_esperado
        if esp not in ids:
            erros.append(f"vídeo do site não é o mais novo: esperado "
                         f"{esp}, site tem {ids or 'nenhum'}")
        velhos = [i for i in ids if i != esp]
        if velhos:
            erros.append(f"vídeo antigo ainda linkado no site: {velhos}")
    m = re.search(r"Vídeo da atualização(.*?)(?=<h2[ >]|$)", html, re.S)
    secao_video = re.sub(r"\s+", " ",
                         re.sub(r"<[^>]+>", " ", m.group(1))) if m else ""
    detalhes["secao_video"] = secao_video[:400]
    if not m:
        erros.append("seção 'Vídeo da atualização' não encontrada")
    else:
        if re.search(r"pendente|ainda não publicado|ainda nao publicado",
                     secao_video, re.I):
            erros.append("nota de vídeo pendente/não publicado na seção "
                         "do vídeo")
        if total is not None and f"{total} empresas" not in secao_video:
            erros.append(f"texto do vídeo não diz '{total} empresas'")
        if data_br not in secao_video:
            erros.append(f"texto do vídeo não diz a data atual {data_br}")
    # Capa do vídeo: hash ao vivo x thumbnail do pacote.
    if pasta:
        capa_local = os.path.join(pasta, CAPA_VIDEO_PACOTE.format(data=data_iso))
        if os.path.isfile(capa_local):
            with open(capa_local, "rb") as f:
                esperado = f.read()
            try:
                vivo = baixar(urllib.parse.urljoin(base, CAPA_VIDEO_SITE))
                detalhes["capa_video"] = {
                    "tamanho_pacote": len(esperado), "tamanho_vivo": len(vivo),
                    "md5_pacote": _md5(esperado), "md5_vivo": _md5(vivo)}
                if vivo != esperado:
                    erros.append("capa do vídeo divergente ao vivo: "
                                 f"{CAPA_VIDEO_SITE} != "
                                 f"{os.path.basename(capa_local)}")
            except Exception as e:
                detalhes["capa_video"] = f"inconclusivo ({e})"
    status = "erro" if erros else "ok"
    return {"status": status, "erros": sorted(set(erros)),
            "detalhes": detalhes}


def conferir_atualizacao_ao_vivo(timeout, pacote=None, video_esperado=None,
                                 cache_bust=None):
    """Baixa index + dados.json ao vivo e roda conferir_atualizacao."""
    sufixo = f"?v={cache_bust}" if cache_bust else ""
    try:
        html = baixar_pagina(SITE_VIDEO + sufixo, timeout)
        dados = json.loads(baixar_bytes(
            SITE_VIDEO + "dados.json" + sufixo, timeout).decode("utf-8"))
    except Exception as e:
        return {"status": "inconclusivo", "erros": [],
                "detalhes": {"motivo": f"não baixou site/dados: {e}"}}
    if video_esperado is None:
        try:
            video_esperado = ultimo_video_canal(timeout)
        except Exception:
            video_esperado = None  # sem RSS, identidade fica parcial

    def baixar(url):
        return baixar_bytes(url + sufixo, timeout)
    return conferir_atualizacao(html, dados, baixar, pacote=pacote,
                                video_esperado=video_esperado)


def teste_offline():
    """Reproduz o bug 61 vs 62 e o site corrigido. Retorna nº de falhas."""
    import tempfile
    falhas = []
    dados = {"total_empresas": 62, "vagas_afetadas_aprox": 18989,
             "atualizado_em": "2026-12-17"}
    video = {"id": "lrGKrD3XM4M",
             "titulo": "62 empresas fechando ou cortando vagas no Brasil "
                       "— atualização 17/12/2026"}
    with tempfile.TemporaryDirectory() as pasta:
        pacote = os.path.join(pasta, "atualizacao-62-2026-12-17")
        os.makedirs(pacote)
        arquivos = {}
        for rel, padrao in IMAGENS_SITE.items():
            nome = padrao.format(data="2026-12-17")
            conteudo = f"IMG62-{rel}".encode()
            arquivos[rel] = conteudo
            with open(os.path.join(pacote, nome), "wb") as f:
                f.write(conteudo)
        capa = b"CAPA62"
        arquivos[CAPA_VIDEO_SITE] = capa
        with open(os.path.join(pacote, "thumbnail-youtube-2026-12-17.jpg"),
                  "wb") as f:
            f.write(capa)

        def pagina(total, vagas, data, vid, nota=""):
            imgs = "".join(f'<img src="{r}?v=x">' for r in IMAGENS_SITE)
            return (f"<h2>Imagens da atualização</h2>{imgs}"
                    f"<h2>🎬 Vídeo da atualização</h2>"
                    f'<a href="https://youtu.be/{vid}">'
                    f'<img src="{CAPA_VIDEO_SITE}?v=x" '
                    f'alt="{total} empresas"></a>'
                    f"<p>Vídeo completo da atualização de {data}: "
                    f"{total} empresas fechando ou cortando vagas no "
                    f"Brasil, ~{vagas} vagas afetadas. {nota}</p>"
                    f"<h2>📰 Notícias relevantes</h2>"
                    f"<p>61 empresas fechando ou cortando no Brasil "
                    f"(histórico, não é erro)</p>")

        # Caso do bug: imagem parte1 velha (61) + vídeo antigo + pendente.
        vivo_bug = dict(arquivos)
        vivo_bug["imagens/parte1de4.png"] = b"IMG61-parte1"
        vivo_bug[CAPA_VIDEO_SITE] = b"CAPA61"
        r = conferir_atualizacao(
            pagina(61, "18.581", "16/12/2026", "WrSvfk4lkV0",
                   "Vídeo novo das 62 ainda não publicado — pendente."),
            dados, lambda u: vivo_bug[urllib.parse.urlparse(u).path
                                      .split("emprego-no-brasil/")[-1]],
            pacote=pacote, video_esperado=video)
        print("teste bug 61 vs 62:", r["status"])
        for e in r["erros"]:
            print("  ERRO pego:", e)
        if r["status"] != "erro" or len(r["erros"]) < 5:
            falhas.append("bug 61 vs 62 não foi barrado")
        # Site corrigido: tudo 62, hash igual, vídeo novo.
        r2 = conferir_atualizacao(
            pagina(62, "18.989", "17/12/2026", "lrGKrD3XM4M"),
            dados, lambda u: arquivos[urllib.parse.urlparse(u).path
                                       .split("emprego-no-brasil/")[-1]],
            pacote=pacote, video_esperado=video)
        print("teste site corrigido:", r2["status"], r2["erros"])
        if r2["status"] != "ok":
            falhas.append("site corrigido não passou")
        # Pacote 68 preparado/não publicado ao lado do 67 publicado:
        # conferidor ignora o 68 e segue comparando com o pacote do total.
        global PASTA_PACOTES
        anterior = PASTA_PACOTES
        try:
            PASTA_PACOTES = pasta
            nao_pub = os.path.join(pasta, "atualizacao-63-2026-12-17")
            os.makedirs(nao_pub)
            with open(os.path.join(nao_pub, "pacote.md"), "w") as f:
                f.write("Preparado, não publicado. Aguardando autorização.")
            with open(os.path.join(nao_pub, "caged-empresas-resumo-2026-12-17.png"), "wb") as f:
                f.write(b"RESUMO-NAO-PUBLICADO")
            escolhido = achar_pacote("2026-12-17", total=62)
            print("teste pacote não publicado ignorado:", escolhido)
            if escolhido != pacote:
                falhas.append("pacote não publicado não foi ignorado")
            if achar_pacote("2026-12-17", pacote=nao_pub, total=62) is not None:
                falhas.append("pacote explícito não publicado foi aceito")
        finally:
            PASTA_PACOTES = anterior
    print("teste offline:", "FALHOU " + str(falhas) if falhas else "OK")
    return len(falhas)


def eh_pagina_interna(url, prefixo):
    p = urllib.parse.urlparse(url)
    return (
        p.netloc == HOST_INTERNO
        and p.path.startswith(prefixo)
        and (p.path.endswith("/") or p.path.endswith(".html"))
    )


def coletar(site, timeout, pausa):
    """Baixa a página principal + internas ligadas; devolve {url: pagina_origem}."""
    prefixo = urllib.parse.urlparse(site["url"]).path
    fila = [site["url"]]
    if site["nome"] == "emprego":
        fila += [urllib.parse.urljoin(site["url"], p)
                 for p in PAGINAS_TEMATICAS_EMPREGO]
    visitadas = set()
    encontrados = {}
    erros_pagina = []
    while fila and len(visitadas) < MAX_PAGINAS_POR_SITE:
        pagina = fila.pop(0)
        if pagina in visitadas:
            continue
        visitadas.add(pagina)
        try:
            html = baixar_pagina(pagina, timeout)
        except Exception as e:
            erros_pagina.append({"url": pagina, "erro": f"{type(e).__name__}: {e}"})
            continue
        ext = Extrator()
        try:
            ext.feed(html)
        except Exception:
            pass
        brutos = ext.links + RE_CAMINHO_JS.findall(html)
        for bruto in brutos:
            if not bruto or bruto.startswith("#") or bruto.lower().startswith(IGNORAR_ESQUEMAS):
                continue
            url = urllib.parse.urljoin(pagina, bruto)
            url = urllib.parse.urldefrag(url)[0]
            p = urllib.parse.urlparse(url)
            if p.scheme not in ("http", "https"):
                continue
            if url not in encontrados:
                encontrados[url] = pagina
            # Memorial: o poster do vídeo é derivado no JS
            # (videos/videoNN.mp4 -> videos/posters/videoNN.jpg).
            if "/memorial-neiva/videos/" in url and url.endswith(".mp4"):
                poster = url.replace("/videos/", "/videos/posters/")[:-4] + ".jpg"
                encontrados.setdefault(poster, pagina)
            if eh_pagina_interna(url, prefixo) and url not in visitadas and url not in fila:
                fila.append(url)
        time.sleep(pausa)
    return encontrados, sorted(visitadas), erros_pagina


def main():
    ap = argparse.ArgumentParser(description="Confere os links dos sites do Matheus.")
    ap.add_argument("--dry-run", action="store_true", help="não grava estado")
    ap.add_argument("--janela-diaria", action="store_true",
                    help="só confere 1x/dia, a partir das 06:00 America/Sao_Paulo; "
                         "nas outras chamadas sai em silêncio (wake=false)")
    ap.add_argument("--humano", action="store_true", help="resumo legível em vez de JSON")
    ap.add_argument("--so-atualizacao", action="store_true",
                    help="só confere imagens/vídeo/texto da atualização; "
                         "sai 1 se divergir (barra dizer 'atualizado')")
    ap.add_argument("--pacote", help="pasta do pacote atual (padrão: "
                    "~/workspace/atualizacao-*-<data do dados.json>)")
    ap.add_argument("--video-esperado", help="ID do vídeo mais novo "
                    "(padrão: último do canal pelo RSS)")
    ap.add_argument("--cache-bust", help="sufixo ?v=... para furar cache")
    ap.add_argument("--test-offline", action="store_true",
                    help="testa o bug 61 vs 62 sem rede e sai")
    ap.add_argument("--timeout", type=float, default=8.0)
    ap.add_argument("--pausa", type=float, default=0.1,
                    help="intervalo mínimo (s) entre o início de cada pedido")
    ap.add_argument("--fios", type=int, default=4, help="pedidos em paralelo")
    aqui = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--state", default=os.path.join(aqui, "estado.json"))
    ap.add_argument("--log", default=os.path.join(aqui, "log.jsonl"))
    args = ap.parse_args()
    if args.test_offline:
        return 1 if teste_offline() else 0
    if args.so_atualizacao:
        esperado = ({"id": args.video_esperado, "titulo": ""}
                    if args.video_esperado else None)
        r = conferir_atualizacao_ao_vivo(args.timeout, pacote=args.pacote,
                                         video_esperado=esperado,
                                         cache_bust=args.cache_bust)
        if args.humano:
            print(f"Atualização do site: {r['status']}")
            for e in r["erros"]:
                print(f"  ERRO: {e}")
            if r["status"] == "ok":
                print("  imagens, vídeo e texto batem com o pacote/dados.")
        else:
            print(json.dumps(r, ensure_ascii=False))
        return 1 if r["status"] == "erro" else 0

    # Trava diária: o hook chama de hora em hora (barato, sem agente),
    # mas a conferência de verdade roda só 1x/dia, depois das 06:00.
    arquivo_ultima = os.path.join(
        os.path.dirname(os.path.abspath(args.state)), "conferidor-links-ultima.json")
    hoje_local = None
    if args.janela_diaria and not args.dry_run:
        try:
            from zoneinfo import ZoneInfo
            agora_local = datetime.now(ZoneInfo("America/Sao_Paulo"))
        except Exception:
            from datetime import timedelta
            agora_local = datetime.now(timezone(timedelta(hours=-3)))
        hoje_local = agora_local.date().isoformat()
        ultima = None
        try:
            with open(arquivo_ultima, encoding="utf-8") as f:
                ultima = json.load(f).get("data")
        except Exception:
            pass
        if agora_local.hour < 6 or ultima == hoje_local:
            print(json.dumps({"wake": False, "pulou": True,
                              "motivo": "já conferiu hoje ou ainda não são 06:00",
                              "ultima": ultima, "hoje": hoje_local},
                             ensure_ascii=False))
            return 0

    inicio = datetime.now(timezone.utc).isoformat()
    por_site = {}
    quebrados_internos, quebrados_externos, inconclusivos, erros_rede = [], [], [], []

    coletados = {}
    for site in SITES:
        coletados[site["nome"]] = coletar(site, args.timeout, args.pausa)
    urls_unicas = sorted({url for enc, _, _ in coletados.values() for url in enc})

    # Poucos fios em paralelo (a latência de cada HEAD é alta; em série a
    # rodada passava de 10 min), mas com intervalo mínimo entre o INÍCIO
    # de cada pedido para não martelar o GitHub Pages.
    import threading
    from concurrent.futures import ThreadPoolExecutor
    trava = threading.Lock()
    ultimo_inicio = [0.0]

    def testar_limitado(url):
        with trava:
            espera = ultimo_inicio[0] + args.pausa - time.monotonic()
            if espera > 0:
                time.sleep(espera)
            ultimo_inicio[0] = time.monotonic()
        interno = urllib.parse.urlparse(url).netloc == HOST_INTERNO
        return url, testar(url, interno, args.timeout, args.pausa)

    with ThreadPoolExecutor(max_workers=args.fios) as ex:
        resultados = dict(ex.map(testar_limitado, urls_unicas))
    total_testados = len(urls_unicas)

    for site in SITES:
        encontrados, paginas, erros_pagina = coletados[site["nome"]]
        contagem = {"paginas_baixadas": len(paginas), "links_encontrados": len(encontrados),
                    "ok": 0, "quebrado": 0, "inconclusivo": 0, "erro_rede": 0,
                    "erros_ao_baixar_pagina": erros_pagina}
        for url, origem in sorted(encontrados.items()):
            interno = urllib.parse.urlparse(url).netloc == HOST_INTERNO
            classe, status, detalhe = resultados[url]
            contagem[classe] += 1
            if classe == "ok":
                continue
            item = {"site": site["nome"], "url": url, "status": status,
                    "detalhe": detalhe, "encontrado_em": origem, "interno": interno}
            if classe == "quebrado" and interno:
                quebrados_internos.append(item)
            elif classe == "quebrado":
                quebrados_externos.append(item)
            elif classe == "erro_rede":
                erros_rede.append(item)
            else:
                inconclusivos.append(item)
        por_site[site["nome"]] = contagem

    # Se quase tudo deu erro de rede, o problema é a conexão daqui: inconclusivo.
    rede_fora = total_testados > 0 and len(erros_rede) > total_testados * 0.5
    erros_internos = [e for e in erros_rede if e["interno"]]

    # Só acorda se houver quebrado interno NOVO vs. último estado.
    atuais = sorted({f'{i["url"]}|{i["status"]}' for i in quebrados_internos})
    estado_anterior = {}
    try:
        with open(args.state, encoding="utf-8") as f:
            estado_anterior = json.load(f)
    except Exception:
        pass
    anteriores = estado_anterior.get("quebrados_internos", [])
    novos = [a for a in atuais if a not in anteriores]
    wake = bool(novos) and not rede_fora

    # Vídeo do site x último vídeo do canal: link vivo mas velho também
    # acorda (uma vez por combinação site/canal, sem repetir o aviso).
    video_site = conferir_video_site(args.timeout)
    assinatura_video = None
    if video_site["status"] in ("desatualizado", "sem_video"):
        assinatura_video = "|".join(
            [video_site["status"]]
            + video_site.get("videos_no_site", [])
            + [video_site["ultimo_do_canal"]["url"]])
    assinatura_anterior = estado_anterior.get("video_desatualizado")
    video_novo = (assinatura_video is not None
                  and assinatura_video != assinatura_anterior)
    if video_novo:
        wake = True
    # Inconclusivo não apaga a assinatura guardada (falha passageira de
    # rede não pode rearmar o aviso nem esconder um problema real).
    assinatura_guardar = (assinatura_anterior
                          if video_site["status"] == "inconclusivo"
                          else assinatura_video)

    # Atualização (imagens/vídeo/texto x pacote/dados): divergência
    # acorda uma vez por combinação de erros, sem repetir o aviso.
    atualizacao = conferir_atualizacao_ao_vivo(
        args.timeout, pacote=args.pacote,
        video_esperado=({"id": args.video_esperado, "titulo": ""}
                        if args.video_esperado else
                        video_site.get("ultimo_do_canal")),
        cache_bust=args.cache_bust)
    assinatura_atualizacao = ("|".join(atualizacao["erros"])
                              if atualizacao["status"] == "erro" else None)
    atualizacao_nova = (assinatura_atualizacao is not None
                        and assinatura_atualizacao
                        != estado_anterior.get("atualizacao_erro"))
    if atualizacao_nova and not rede_fora:
        wake = True
    assinatura_atualizacao_guardar = (
        estado_anterior.get("atualizacao_erro")
        if atualizacao["status"] == "inconclusivo"
        else assinatura_atualizacao)

    resultado = {
        "quando": inicio,
        "dry_run": args.dry_run,
        "wake": wake,
        "rede_inconclusiva": rede_fora,
        "total_links_testados": total_testados,
        "por_site": por_site,
        "quebrados_internos": quebrados_internos[:30],
        "total_quebrados_internos": len(quebrados_internos),
        "quebrados_internos_novos": novos[:30],
        "quebrados_externos": quebrados_externos[:30],
        "total_quebrados_externos": len(quebrados_externos),
        "erros_rede": erros_rede[:30],
        "total_erros_rede": len(erros_rede),
        "erros_rede_internos": len(erros_internos),
        "inconclusivos": inconclusivos[:30],
        "total_inconclusivos": len(inconclusivos),
        "video_site": video_site,
        "video_desatualizado_novo": video_novo,
        "atualizacao_site": atualizacao,
        "atualizacao_erro_novo": atualizacao_nova,
    }

    if not args.dry_run:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(args.state)), exist_ok=True)
            tmp = args.state + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"atualizado_em": inicio,
                           "quebrados_internos": atuais,
                           "video_desatualizado": assinatura_guardar,
                           "atualizacao_erro":
                               assinatura_atualizacao_guardar}, f,
                          ensure_ascii=False, indent=1)
            os.replace(tmp, args.state)
        except Exception as e:
            resultado["erro_ao_gravar_estado"] = str(e)
        if args.janela_diaria and hoje_local and not rede_fora:
            try:
                with open(arquivo_ultima, "w", encoding="utf-8") as f:
                    json.dump({"data": hoje_local, "quando": inicio}, f,
                              ensure_ascii=False)
            except Exception:
                pass
    try:
        os.makedirs(os.path.dirname(os.path.abspath(args.log)), exist_ok=True)
        with open(args.log, "a", encoding="utf-8") as f:
            f.write(json.dumps(resultado, ensure_ascii=False) + "\n")
    except Exception:
        pass

    if args.humano:
        print(f"Conferência de links — {inicio}")
        for nome, c in por_site.items():
            print(f"  {nome}: {c['paginas_baixadas']} página(s), "
                  f"{c['links_encontrados']} links | ok {c['ok']} | "
                  f"quebrados {c['quebrado']} | inconclusivos {c['inconclusivo']} | "
                  f"erro de rede {c['erro_rede']}")
        print(f"  total de links únicos testados: {total_testados}")
        ultimo = video_site.get("ultimo_do_canal") or {}
        print(f"  vídeo do site: {video_site['status']} "
              f"(site: {', '.join(video_site.get('videos_no_site', [])) or 'nenhum'}; "
              f"último do canal: {ultimo.get('url', '?')} "
              f"\"{ultimo.get('titulo', '')}\")")
        if video_site.get("detalhe"):
            print(f"    {video_site['detalhe']}")
        print(f"  atualização do site: {atualizacao['status']}")
        for e in atualizacao["erros"]:
            print(f"    ERRO: {e}")
        for rotulo, lista in (("QUEBRADO INTERNO", quebrados_internos),
                              ("quebrado externo (só relatório)", quebrados_externos),
                              ("erro de rede", erros_rede),
                              ("inconclusivo", inconclusivos)):
            for i in lista:
                print(f"  [{rotulo}] {i['status']} {i['url']} (em {i['encontrado_em']})")
        if not (quebrados_internos or quebrados_externos or erros_rede or inconclusivos):
            print("  Tudo OK, nenhum link quebrado. 🙂")
    else:
        print(json.dumps(resultado, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
