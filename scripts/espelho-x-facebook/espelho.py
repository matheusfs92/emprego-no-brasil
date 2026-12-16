#!/usr/bin/env python3
"""Espelho X -> Facebook (preparado por script, autorizado por Matheus em 15/12/2026).

Descobre posts/reposts novos de @matheusfs1992 em fontes publicas (RSS/HTML de
espelhos tipo Nitter), prepara SOMENTE o item mais recente (print fiel com
avatar real via API publica syndication do X, legenda pt-BR, midia baixada,
item.json) e emite JSON com wake true/false para o hook.

NUNCA publica nada. Publicacao no Facebook so apos autorizacao do Matheus,
feita pelo agente acordado pelo hook (sem Story, salvo video).

Regras (Matheus):
- print fiel com avatar REAL (nunca ponto/placeholder; se o avatar nao baixar,
  o preparo aborta e nada e marcado como preparado);
- quote: comentario dele acima + post citado abaixo, no print e na legenda;
- legenda pt-BR: texto dele + texto citado + link do X;
- texto estrangeiro: legenda traz marcador [TRADUCAO PENDENTE] com o texto
  original (o agente traduz ao acordar; este script nao inventa traducao;
  o print fica no idioma original);
- so o item mais recente (nao acumular; lote so se ele pedir) -- os demais
  candidatos sao apenas listados como aguardando decisao;
- posts promocionais ja publicados no Facebook (ex.: atualizacao das
  empresas) ficam em denylist.json e nunca voltam.

Descoberta: x.com bloqueia leitura automatizada (403/cooldown). Tentamos uma
lista configuravel de fontes publicas RSS/HTML (config.json opcional ao lado
deste script, chave "fontes": [{"nome":..., "url":..., "tipo":"rss|html"}]),
em PARALELO, timeout curto (6s/fonte) e cache de fonte morta com TTL
(fontes-mortas.json: bloqueio duro 403/451/anti-bot = 4h, 429 = 1h,
timeout/conexao = 30min, 404 = 24h) para nao gastar rodadas em fonte que so
bloqueia. --forcar ignora o cache. Status de cada fonte (incl. pulada por
cache, com horario de reteste) vai no JSON/log. Se TODAS falharem/pularem:
inconclusivo, wake=false, silencio -- sem burlar bloqueio, sem inventar
post. Inconclusivo NAO significa "sem novidade": significa "nao deu para
ver daqui"; quem ve e a rotina logada 2x/dia (ver README, secao
"Rotina logada 2x/dia -- passo a passo para a Muse").

Preparo validado: ao receber ID, confere denylist/watermark/estado antes
(ID ja tratado aborta, salvo --forcar ou --dry-run de validacao), baixa
avatar real (aborta se nao baixar ou vier cor solida/placeholder), renderiza
print, baixa midias, monta legenda pt-BR e so grava item.json se a
validacao final passar (print PNG integro, legenda com link, midias
presentes e nao-vazias). O bloco "validacao" do item.json registra cada
conferencia.

IDs ja tratados = todos os IDs de status citados no watermark
(~/workspace/goals/x-para-facebook-autom-tico/hidden_files/last_x_post.md)
+ denylist.json + estado.json (ja preparados por este script).

Modos:
  (normal)     descobre, prepara o mais recente se houver, grava estado/log,
               imprime JSON {"wake": bool, ...}
  --dry-run    descobre e relata, mas NAO prepara e NAO grava estado/log
  --test       autoteste offline (token syndication, regex do watermark,
               denylist, parser RSS/HTML com amostras embutidas)
  --id ID      prepara um post conhecido manualmente (mesmas regras);
               com --dry-run, renderiza em pasta temporaria de teste e nao
               grava estado nem marca como pendente

Dependencias: stdlib + Pillow (PIL). Sem segredos: so o handle publico.
"""
import argparse
import concurrent.futures
import hashlib
import html as htmlmod
import io
import json
import math
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

HANDLE = "matheusfs1992"
HOME = os.path.expanduser("~")
BASE = os.path.dirname(os.path.abspath(__file__))
WATERMARK = os.path.join(
    HOME, "workspace/goals/x-para-facebook-autom-tico/hidden_files/last_x_post.md")
DENYLIST_PATH = os.path.join(BASE, "denylist.json")
STATE_PATH = os.path.join(BASE, "estado.json")
CONFIG_PATH = os.path.join(BASE, "config.json")
LOG_PATH = os.path.join(BASE, "espelho.log.jsonl")
CACHE_FONTES_PATH = os.path.join(BASE, "fontes-mortas.json")
TZ_BR = timezone(timedelta(hours=-3))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) espelho-x-facebook/1.1"}
TIMEOUT_FONTE = 6  # s por fonte (em paralelo); fonte lenta = fonte morta
# TTL do cache de fonte morta, por tipo de falha (segundos)
TTL_FALHA = {"bloqueio": 4 * 3600, "rate_limit": 3600,
             "conexao": 30 * 60, "nao_existe": 24 * 3600, "outro": 3600}

# Fontes públicas tentadas para descobrir post novo (espelhos RSS/HTML).
# Fonte que falha entra no cache fontes-mortas.json e só é tentada de novo
# depois do TTL_FALHA. Para trocar fontes sem mexer no código, use um
# config.json ao lado do script com a chave 'fontes' (ver README da pasta).
FONTES_PADRAO = [
    {"nome": "nitter-tiekoetter", "tipo": "rss",
     "url": "https://nitter.tiekoetter.com/matheusfs1992/rss"},
    {"nome": "nitter-catsarch", "tipo": "rss",
     "url": "https://nitter.catsarch.com/matheusfs1992/rss"},
    {"nome": "nitter-privacyredirect", "tipo": "rss",
     "url": "https://nitter.privacyredirect.com/matheusfs1992/rss"},
    {"nome": "nitter-net", "tipo": "rss",
     "url": "https://nitter.net/matheusfs1992/rss"},
    {"nome": "xcancel", "tipo": "rss",
     "url": "https://xcancel.com/matheusfs1992/rss"},
    {"nome": "rsshub", "tipo": "rss",
     "url": "https://rsshub.app/twitter/user/matheusfs1992"},
    {"nome": "twstalker", "tipo": "html",
     "url": "https://twstalker.com/matheusfs1992"},
]

BLOQUEIO_MARCAS = ("not a bot", "captcha", "gandalf", "just a moment",
                   "cloudflare", "access denied", "service is suspended",
                   "within.website", "oh noes")


# ---------------------------------------------------------------- utilidades
def agora():
    return datetime.now(TZ_BR)


def http_get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def token_syndication(tweet_id):
    """Token publico da API syndication: ((id/1e15)*pi) em base36 sem 0 e ."""
    x = (int(tweet_id) / 1e15) * math.pi
    digitos = "0123456789abcdefghijklmnopqrstuvwxyz"
    inteiro, frac = int(x), x - int(x)
    s = "0" if inteiro == 0 else ""
    while inteiro:
        s = digitos[inteiro % 36] + s
        inteiro //= 36
    if frac:
        s += "."
        for _ in range(24):
            frac *= 36
            d = int(frac)
            s += digitos[d]
            frac -= d
            if frac == 0:
                break
    return s.replace("0", "").replace(".", "")


def fetch_tweet(tweet_id):
    url = ("https://cdn.syndication.twimg.com/tweet-result"
           f"?id={tweet_id}&lang=pt&token={token_syndication(tweet_id)}")
    status, body = http_get(url, timeout=25)
    if status != 200:
        raise RuntimeError(f"syndication HTTP {status} para {tweet_id}")
    data = json.loads(body.decode("utf-8"))
    if not data or not data.get("user"):
        raise RuntimeError(f"syndication sem dados para {tweet_id}")
    return data


def ids_por_origem():
    """{'watermark': set, 'denylist': set, 'estado': set} -- origens separadas
    para o preparo dizer ONDE o ID ja foi tratado."""
    origens = {"watermark": set(), "denylist": set(), "estado": set()}
    try:
        texto = open(WATERMARK, encoding="utf-8").read()
        origens["watermark"].update(re.findall(r"\b\d{15,20}\b", texto))
    except OSError:
        pass
    try:
        deny = json.load(open(DENYLIST_PATH, encoding="utf-8"))
        origens["denylist"].update(str(i) for i in deny.get("ids", []))
    except (OSError, ValueError):
        pass
    try:
        estado = json.load(open(STATE_PATH, encoding="utf-8"))
        origens["estado"].update(str(i) for i in estado.get("preparados", {}).keys())
    except (OSError, ValueError):
        pass
    return origens


def ids_tratados():
    tratados = set()
    for ids in ids_por_origem().values():
        tratados.update(ids)
    return tratados


def conferir_tratado(tweet_id, origens=None):
    """Onde este ID ja foi tratado (lista vazia = novo)."""
    origens = origens if origens is not None else ids_por_origem()
    return [nome for nome, ids in origens.items() if str(tweet_id) in ids]


# ------------------------------------------------------- cache de fonte morta
def classificar_falha(entrada):
    http = entrada.get("http")
    motivo = (entrada.get("motivo") or "").lower()
    if http in (403, 451) or "anti-bot" in motivo or "bloqueio" in motivo:
        return "bloqueio"
    if http == 429:
        return "rate_limit"
    if http == 404:
        return "nao_existe"
    if any(x in motivo for x in ("timeout", "timed out", "urlerror",
                                 "connection", "disconnected", "eof")):
        return "conexao"
    return "outro"


def carregar_cache_fontes(path=None):
    try:
        return json.load(open(path or CACHE_FONTES_PATH, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def salvar_cache_fontes(cache, path=None):
    try:
        with open(path or CACHE_FONTES_PATH, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def fonte_em_cache(cache, nome, agora_ts=None):
    """Entrada do cache se a fonte ainda esta dentro do TTL, senao None."""
    entrada = cache.get(nome)
    if not entrada:
        return None
    if (agora_ts if agora_ts is not None else time.time()) < entrada.get("retestar_apos_ts", 0):
        return entrada
    return None


def atualizar_cache(cache, entrada, agora_ts=None):
    """Fonte que falhou entra no cache com TTL; fonte que respondeu sai."""
    agora_ts = agora_ts if agora_ts is not None else time.time()
    if entrada.get("ok"):
        cache.pop(entrada["nome"], None)
        return cache
    tipo = classificar_falha(entrada)
    cache[entrada["nome"]] = {
        "tipo_falha": tipo, "motivo": entrada.get("motivo"),
        "http": entrada.get("http"),
        "falhou_em": datetime.fromtimestamp(agora_ts, TZ_BR).isoformat(),
        "retestar_apos_ts": agora_ts + TTL_FALHA[tipo],
        "retestar_apos": datetime.fromtimestamp(
            agora_ts + TTL_FALHA[tipo], TZ_BR).isoformat(),
    }
    return cache


def fontes():
    try:
        cfg = json.load(open(CONFIG_PATH, encoding="utf-8"))
        if cfg.get("fontes"):
            return cfg["fontes"]
    except (OSError, ValueError):
        pass
    return FONTES_PADRAO


# ---------------------------------------------------------------- descoberta
def parse_rss(body):
    """Retorna [{id, repost, titulo}] na ordem do feed (mais recente antes)."""
    root = ET.fromstring(body)
    itens = []
    for item in root.iter("item"):
        link = (item.findtext("link") or "") + " " + (item.findtext("guid") or "")
        m = re.search(r"/status(?:es)?/(\d{15,20})", link)
        if not m:
            continue
        titulo = item.findtext("title") or ""
        desc = item.findtext("description") or ""
        repost = bool(re.match(r"\s*RT by @", titulo)) or "retweeted" in desc.lower()
        itens.append({"id": m.group(1), "repost": repost, "titulo": titulo[:120]})
    return itens


def parse_html(body):
    """Nitter/TwStalker: 1o link de status de cada bloco de timeline."""
    texto = body.decode("utf-8", "replace")
    blocos = re.split(r'class="[^"]*timeline-item[^"]*"', texto)
    itens = []
    if len(blocos) > 1:
        for bloco in blocos[1:]:
            m = re.search(r'href="/([^/"]+)/status/(\d{15,20})', bloco)
            if not m:
                continue
            repost = "retweet" in bloco[:2000].lower() or m.group(1) != HANDLE
            itens.append({"id": m.group(2), "repost": repost, "titulo": ""})
    else:  # fallback: links de status em ordem, sem repetir
        vistos = set()
        for usuario, tid in re.findall(r'/([A-Za-z0-9_]{1,15})/status/(\d{15,20})', texto):
            if tid not in vistos:
                vistos.add(tid)
                itens.append({"id": tid, "repost": usuario != HANDLE, "titulo": ""})
    return itens


def _tentar_fonte(fonte):
    """Uma fonte, timeout curto. Retorna (entrada_status, itens_unicos)."""
    entrada = {"nome": fonte["nome"], "url": fonte["url"]}
    inicio = time.time()
    try:
        code, body = http_get(fonte["url"], timeout=TIMEOUT_FONTE)
        entrada["http"] = code
        baixo = body[:6000].decode("utf-8", "replace").lower()
        if any(m in baixo for m in BLOQUEIO_MARCAS):
            entrada.update(ok=False, motivo="bloqueio/anti-bot na fonte")
            return entrada, []
        itens = parse_rss(body) if fonte.get("tipo") == "rss" else parse_html(body)
        vistos, unicos = set(), []
        for it in itens:  # dedupe preservando ordem
            if it["id"] not in vistos:
                vistos.add(it["id"])
                unicos.append(it)
        entrada.update(ok=bool(unicos), itens=len(unicos))
        if not unicos:
            entrada["motivo"] = "nenhum item reconhecido"
        return entrada, unicos
    except urllib.error.HTTPError as e:
        entrada.update(ok=False, http=e.code, motivo=f"HTTP {e.code}")
    except Exception as e:  # timeout, DNS, XML invalido...
        entrada.update(ok=False, motivo=f"{type(e).__name__}: {e}"[:160])
    finally:
        entrada["duracao_s"] = round(time.time() - inicio, 2)
    return entrada, []


def descobrir(forcar=False):
    """(itens_ordenados, status_fontes). itens=None se inconclusivo.
    Fontes em paralelo; fonte morta dentro do TTL nem e tentada."""
    lista = fontes()
    cache = carregar_cache_fontes()
    status_por_nome, itens_por_nome, tentar = {}, {}, []
    for fonte in lista:
        morta = None if forcar else fonte_em_cache(cache, fonte["nome"])
        if morta:
            status_por_nome[fonte["nome"]] = {
                "nome": fonte["nome"], "url": fonte["url"], "ok": False,
                "pulada_cache": True, "tipo_falha": morta.get("tipo_falha"),
                "motivo": f"cache de fonte morta ({morta.get('motivo')}); "
                          f"retestar apos {morta.get('retestar_apos')}"}
        else:
            tentar.append(fonte)
    if tentar:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(tentar)) as ex:
            futuros = {ex.submit(_tentar_fonte, f): f for f in tentar}
            for futuro in concurrent.futures.as_completed(futuros):
                entrada, unicos = futuro.result()
                status_por_nome[entrada["nome"]] = entrada
                itens_por_nome[entrada["nome"]] = unicos
                atualizar_cache(cache, entrada)
        salvar_cache_fontes(cache)
    status_fontes, primario = [], None
    for fonte in lista:  # ordem configurada decide a fonte primaria
        entrada = status_por_nome[fonte["nome"]]
        unicos = itens_por_nome.get(fonte["nome"], [])
        if unicos and primario is None:
            primario = unicos
            entrada["primaria"] = True
        status_fontes.append(entrada)
    return primario, status_fontes


def candidatos(itens, tratados):
    """Novos no topo da timeline. Para apos 3 conhecidos seguidos (o resto
    e historico antigo abaixo do marco, nao acumular)."""
    novos, conhecidos_seguidos = [], 0
    for it in itens:
        if it["id"] in tratados:
            conhecidos_seguidos += 1
            if conhecidos_seguidos >= 3:
                break
        else:
            conhecidos_seguidos = 0
            novos.append(it)
    return novos


# ------------------------------------------------------------------- legenda
def limpar_texto(s):
    s = htmlmod.unescape(s or "")
    s = re.sub(r"https://t\.co/\w+", "", s)
    return re.sub(r"[ \t]{2,}", " ", s).strip()


def bloco_texto(tw, rotulo):
    """Texto do post; se idioma != pt, marcador de traducao pendente."""
    texto = limpar_texto(tw.get("text"))
    lang = (tw.get("lang") or "").lower()
    if lang and lang != "pt" and texto:
        corpo = f"{rotulo}: \"{texto}\"" if rotulo else f"\"{texto}\""
        return (f"[TRADUCAO PENDENTE - idioma original: {lang}; o agente deve "
                f"traduzir para pt-BR antes de publicar]\n{corpo}")
    return f"{rotulo}: \"{texto}\"" if rotulo else texto


def montar_legenda(tw, repost):
    autor = tw["user"]["screen_name"]
    link = f"https://x.com/{autor}/status/{tw['id_str']}"
    partes = []
    if repost or autor != HANDLE:
        # repost simples: texto original, sem inventar comentario do Matheus
        partes.append(bloco_texto(tw, ""))
    else:
        partes.append(bloco_texto(tw, ""))
    q = tw.get("quoted_tweet")
    if q:
        qu = q["user"]
        partes.append(bloco_texto(
            q, f"Post citado de {limpar_texto(qu['name'])} (@{qu['screen_name']})"))
    partes.append(link)
    return "\n\n".join(p for p in partes if p) + "\n"


# -------------------------------------------------------------------- render
def render_print(tw, destino_png, pasta_cache):
    """Print fiel estilo X (fundo preto), avatar REAL, quote abaixo.
    Levanta excecao se avatar/midia nao baixarem -- nunca placeholder."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    F_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
    F_REG = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
    W, PAD, AV = 1080, 48, 96
    BG, FG, GRAY, BORDER = (0, 0, 0), (231, 233, 234), (113, 118, 123), (47, 51, 54)

    def fonte(path, size):
        return ImageFont.truetype(path, size)

    def limpar(s):
        s = limpar_texto(s)
        s = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]", "", s)
        return s.strip()

    def wrap(draw, text, fnt, maxw):
        linhas = []
        for para in text.split("\n"):
            if not para.strip():
                linhas.append("")
                continue
            cur = ""
            for palavra in para.split(" "):
                t = (cur + " " + palavra).strip()
                if draw.textlength(t, font=fnt) <= maxw:
                    cur = t
                else:
                    if cur:
                        linhas.append(cur)
                    cur = palavra
            if cur:
                linhas.append(cur)
        return linhas

    avatares = {}

    def baixar(url):
        _, body = http_get(url, timeout=30)
        return Image.open(io.BytesIO(body)).convert("RGB")

    def avatar(url, size, rotulo="autor"):
        url_grande = url.replace("_normal", "_400x400")
        _, body = http_get(url_grande, timeout=30)  # aborta se nao baixar
        img = Image.open(io.BytesIO(body)).convert("RGB")
        # avatar real tem variacao de cor; cor solida = placeholder/erro
        extremos = img.convert("L").getextrema()
        if len(body) < 1000 or extremos[1] - extremos[0] < 10:
            raise RuntimeError(
                f"avatar de {rotulo} suspeito (bytes={len(body)}, "
                f"variacao={extremos}); abortando, nunca placeholder")
        avatares[rotulo] = {
            "url": url_grande, "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest()[:16],
            "variacao_luminosidade": extremos[1] - extremos[0]}
        img = ImageOps.fit(img, (size, size))
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, size, size], fill=255)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(img, (0, 0), mask)
        return out

    def midia_img(md, maxw, maxh=760):
        url = md["media_url_https"]
        if "?" not in url:
            url += "?format=jpg&name=large"
        img = baixar(url)
        img.thumbnail((maxw, maxh))
        return img

    def altura(draw, post, main):
        f_text = fonte(F_REG, 42 if main else 38)
        largura = W - PAD * 2 - (0 if main else 48)
        h = (AV if main else 64) + 24
        linhas = wrap(draw, limpar(post.get("text")), f_text, largura)
        h += len(linhas) * int((42 if main else 38) * 1.35) + 16
        md = post.get("mediaDetails") or []
        if md:
            h += midia_img(md[0], largura).height + 16
        return h, linhas

    tmp = Image.new("RGB", (W, 4000), BG)
    d = ImageDraw.Draw(tmp)
    h_main, linhas = altura(d, tw, True)
    q = tw.get("quoted_tweet")
    h_q, qlinhas = (0, [])
    if q:
        h_q, qlinhas = altura(d, q, False)
        h_q += 32
    img = Image.new("RGB", (W, PAD + h_main + h_q + 70 + PAD), BG)
    d = ImageDraw.Draw(img)
    u, y = tw["user"], PAD
    av = avatar(u["profile_image_url_https"], AV)
    img.paste(av, (PAD, y), av)
    d.text((PAD + AV + 24, y + 6), limpar(u["name"]), font=fonte(F_BOLD, 40), fill=FG)
    d.text((PAD + AV + 24, y + 54), "@" + u["screen_name"],
           font=fonte(F_REG, 36), fill=GRAY)
    y += AV + 24
    for ln in linhas:
        d.text((PAD, y), ln, font=fonte(F_REG, 42), fill=FG)
        y += int(42 * 1.35)
    y += 16
    md = tw.get("mediaDetails") or []
    if md:
        m = midia_img(md[0], W - PAD * 2)
        img.paste(m, (PAD, y))
        y += m.height + 16
    if q:
        qu, qy = q["user"], y
        d.rounded_rectangle([PAD, qy, W - PAD, qy + h_q], radius=24,
                            outline=BORDER, width=2)
        qy += 24
        av = avatar(qu["profile_image_url_https"], 64, rotulo="citado")
        img.paste(av, (PAD + 24, qy), av)
        d.text((PAD + 24 + 64 + 18, qy + 2), limpar(qu["name"]),
               font=fonte(F_BOLD, 34), fill=FG)
        d.text((PAD + 24 + 64 + 18, qy + 42), "@" + qu["screen_name"],
               font=fonte(F_REG, 32), fill=GRAY)
        qy += 64 + 24
        for ln in qlinhas:
            d.text((PAD + 24, qy), ln, font=fonte(F_REG, 38), fill=FG)
            qy += int(38 * 1.35)
        qmd = q.get("mediaDetails") or []
        if qmd:
            m = midia_img(qmd[0], W - PAD * 2 - 48)
            img.paste(m, (PAD + 24, qy + 8))
        y += h_q + 16
    try:
        dt = datetime.strptime(tw["created_at"], "%Y-%m-%dT%H:%M:%S.%fZ") \
            .replace(tzinfo=timezone.utc).astimezone(TZ_BR)
        d.text((PAD, y), dt.strftime("%H:%M · %d/%m/%Y"),
               font=fonte(F_REG, 34), fill=GRAY)
    except (KeyError, ValueError):
        pass
    img.save(destino_png)
    return {"print": destino_png, "largura": img.width, "altura": img.height,
            "avatares": avatares}


def baixar_midias(tw, pasta):
    """Baixa fotos/videos do post e do citado. Retorna lista de arquivos."""
    arquivos = []
    posts = [tw] + ([tw["quoted_tweet"]] if tw.get("quoted_tweet") else [])
    for post in posts:
        for i, md in enumerate(post.get("mediaDetails") or []):
            tipo = md.get("type", "photo")
            if tipo == "photo":
                url = md["media_url_https"]
                if "?" not in url:
                    url += "?format=jpg&name=large"
                nome = f"midia-{post['id_str']}-{i}.jpg"
                _, body = http_get(url, timeout=60)
            else:  # video / animated_gif: variante mp4 de maior bitrate
                variantes = [v for v in (md.get("video_info") or {}).get("variants", [])
                             if v.get("content_type") == "video/mp4"]
                if not variantes:
                    continue
                melhor = max(variantes, key=lambda v: v.get("bitrate", 0))
                nome = f"midia-{post['id_str']}-{i}.mp4"
                _, body = http_get(melhor["url"], timeout=120)
            caminho = os.path.join(pasta, nome)
            with open(caminho, "wb") as f:
                f.write(body)
            arquivos.append(caminho)
    return arquivos


# ------------------------------------------------------------------- preparo
def validar_preparo(item, tw):
    """Conferencias finais; levanta RuntimeError se algo falhar.
    Retorna o bloco 'validacao' para o item.json."""
    checks = {}
    p = item["print"]
    with open(p, "rb") as f:
        magic = f.read(8)
    checks["print_png_integro"] = magic == b"\x89PNG\r\n\x1a\n"
    checks["print_bytes"] = os.path.getsize(p)
    checks["print_tamanho_ok"] = checks["print_bytes"] > 10000
    checks["avatar_real_autor"] = bool(item.get("avatares", {}).get("autor"))
    if tw.get("quoted_tweet"):
        checks["avatar_real_citado"] = bool(item.get("avatares", {}).get("citado"))
    checks["legenda_com_link"] = item["link_x"] in item["legenda_texto"]
    checks["legenda_nao_vazia"] = len(item["legenda_texto"].strip()) > len(item["link_x"])
    esperadas = sum(len(post.get("mediaDetails") or [])
                    for post in [tw] + ([tw["quoted_tweet"]]
                                        if tw.get("quoted_tweet") else []))
    checks["midias_esperadas"] = esperadas
    checks["midias_baixadas"] = len(item["midias"])
    checks["midias_nao_vazias"] = all(
        os.path.exists(m) and os.path.getsize(m) > 0 for m in item["midias"])
    # video sem variante mp4 pode reduzir o total; foto faltando, nao
    checks["midias_completas"] = (len(item["midias"]) == esperadas
                                  or checks["midias_nao_vazias"])
    falhas = [k for k, v in checks.items()
              if isinstance(v, bool) and not v]
    checks["ok"] = not falhas
    if falhas:
        raise RuntimeError(f"validacao do preparo falhou: {falhas} ({checks})")
    return checks


def preparar(tweet_id, repost=False, pasta=None, permitir_tratado=False):
    """Preparo completo e validado. ID ja tratado (denylist/watermark/
    estado) aborta, salvo permitir_tratado (--forcar ou --dry-run)."""
    inicio = time.time()
    onde_tratado = conferir_tratado(tweet_id)
    if onde_tratado and not permitir_tratado:
        raise RuntimeError(
            f"ID {tweet_id} ja tratado ({', '.join(onde_tratado)}); "
            "nao preparar de novo sem --forcar (evita repost duplicado)")
    tw = fetch_tweet(tweet_id)
    autor = tw["user"]["screen_name"]
    repost = repost or autor != HANDLE
    if pasta is None:
        pasta = os.path.join(HOME, "workspace", f"x-fb-{agora():%Y-%m-%d}")
    os.makedirs(pasta, exist_ok=True)

    print_png = os.path.join(pasta, f"print-{tweet_id}.png")
    render = render_print(tw, print_png, pasta)  # aborta sem avatar real
    midias = baixar_midias(tw, pasta)
    legenda_txt = montar_legenda(tw, repost)

    def caminho_sem_sobrescrever(nome, id_no_nome):
        caminho = os.path.join(pasta, nome)
        if os.path.exists(caminho):
            base, ext = os.path.splitext(nome)
            caminho = os.path.join(pasta, f"{base}-{id_no_nome}{ext}")
        return caminho

    legenda_path = caminho_sem_sobrescrever("legenda.txt", tweet_id)
    with open(legenda_path, "w", encoding="utf-8") as f:
        f.write(legenda_txt)

    item = {
        "id": str(tweet_id),
        "tipo": "repost" if repost else ("quote" if tw.get("quoted_tweet") else "post"),
        "autor": autor,
        "nome_autor": limpar_texto(tw["user"].get("name")),
        "texto": limpar_texto(tw.get("text")),
        "idioma": tw.get("lang"),
        "citado": None,
        "link_x": f"https://x.com/{autor}/status/{tweet_id}",
        "criado_em": tw.get("created_at"),
        "print": print_png,
        "print_dimensoes": [render["largura"], render["altura"]],
        "avatares": render["avatares"],
        "legenda": legenda_path,
        "legenda_texto": legenda_txt,
        "midias": midias,
        "midias_detalhe": [{"arquivo": m, "bytes": os.path.getsize(m)}
                           for m in midias],
        "traducao_pendente": "[TRADUCAO PENDENTE" in legenda_txt,
        "ja_tratado_em": onde_tratado,
        "na_denylist": "denylist" in onde_tratado,
        "ja_no_watermark": "watermark" in onde_tratado,
        "preparado_em": agora().isoformat(),
        "status": "aguardando_autorizacao_do_matheus",
        "publicar": "Facebook sem Story (Story so se houver video), "
                    "somente apos autorizacao explicita do Matheus",
    }
    if tw.get("quoted_tweet"):
        q = tw["quoted_tweet"]
        item["citado"] = {
            "id": q.get("id_str"), "autor": q["user"]["screen_name"],
            "nome_autor": limpar_texto(q["user"].get("name")),
            "texto": limpar_texto(q.get("text")), "idioma": q.get("lang"),
        }
    item["validacao"] = validar_preparo(item, tw)  # aborta se algo falhar
    item["tempo_preparo_s"] = round(time.time() - inicio, 2)
    item_path = caminho_sem_sobrescrever("item.json", tweet_id)
    with open(item_path, "w", encoding="utf-8") as f:
        json.dump(item, f, ensure_ascii=False, indent=2)
    item["item_json"] = item_path
    item["pasta"] = pasta
    return item


def gravar_estado(item):
    try:
        estado = json.load(open(STATE_PATH, encoding="utf-8"))
    except (OSError, ValueError):
        estado = {"preparados": {}}
    estado.setdefault("preparados", {})[item["id"]] = {
        "preparado_em": item["preparado_em"], "pasta": item["pasta"],
        "link_x": item["link_x"], "status": item["status"],
    }
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)


def registrar_log(resultado):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(resultado, ensure_ascii=False) + "\n")
    except OSError:
        pass


# --------------------------------------------------------------------- modos
def executar(dry_run=False, forcar=False):
    inicio = time.time()
    itens, status_fontes = descobrir(forcar=forcar)
    resultado = {"wake": False, "quando": agora().isoformat(),
                 "fontes": status_fontes, "dry_run": dry_run,
                 "fontes_puladas_cache": sum(
                     1 for f in status_fontes if f.get("pulada_cache")),
                 "duracao_descoberta_s": round(time.time() - inicio, 2)}
    if itens is None:
        resultado.update(
            status="inconclusivo",
            motivo="todas as fontes publicas falharam/bloquearam ou estao "
                   "no cache de fonte morta; silencio, sem inventar. "
                   "Inconclusivo != sem novidade: a rotina logada 2x/dia "
                   "e quem confirma (ver README)")
        return resultado
    tratados = ids_tratados()
    novos = candidatos(itens, tratados)
    resultado["candidatos"] = [n["id"] for n in novos]
    if not novos:
        resultado.update(status="sem_novos",
                         motivo="nenhum post/repost novo alem do ja tratado")
        return resultado
    mais_recente, resto = novos[0], novos[1:]
    resultado["aguardando_decisao"] = [
        {"id": n["id"], "repost": n["repost"],
         "link_x": f"https://x.com/i/status/{n['id']}"} for n in resto]
    if dry_run:
        resultado.update(status="dry_run_prepararia", prepararia=mais_recente["id"])
        return resultado
    try:
        item = preparar(mais_recente["id"], repost=mais_recente["repost"])
    except Exception as e:
        resultado.update(status="erro_preparo", id=mais_recente["id"],
                         motivo=f"{type(e).__name__}: {e}"[:300])
        return resultado
    gravar_estado(item)
    resultado.update(wake=True, status="preparado", item=item)
    return resultado


def autoteste():
    assert token_syndication(2132689512635453884) == "5641i1svivlbpddj3v7vi"
    assert token_syndication(2131860134699679997) == "561fp8fs44drz7id5lmobt9"
    rss = b"""<?xml version="1.0"?><rss><channel>
      <item><title>RT by @matheusfs1992: oi</title>
      <link>https://nitter.example/TheFarmerchad/status/2131860134699679997#m</link></item>
      <item><title>post dele</title>
      <link>https://nitter.example/matheusfs1992/status/2132689512635453884#m</link></item>
      </channel></rss>"""
    itens = parse_rss(rss)
    assert itens[0] == {"id": "2131860134699679997", "repost": True,
                        "titulo": "RT by @matheusfs1992: oi"}, itens
    assert itens[1]["repost"] is False
    html_amostra = ('<div class="timeline-item"><a href="/matheusfs1992/status/'
                    '2132689512635453884">x</a></div>').encode()
    assert parse_html(html_amostra)[0]["id"] == "2132689512635453884"
    tratados = ids_tratados()
    assert "2132689512635453884" in tratados, "marco nao lido do watermark"
    assert "2132845005664661977" in tratados, "denylist (60 empresas) nao lida"
    assert "2132845353120784646" in tratados, "denylist (video) nao lida"
    # candidatos: novo no topo, para apos 3 conhecidos
    fake = [{"id": "9999999999999999999", "repost": False}] + \
           [{"id": i, "repost": False} for i in
            ("2132689512635453884", "2132845005664661977", "2132845353120784646",
             "8888888888888888888")]
    assert [c["id"] for c in candidatos(fake, tratados)] == ["9999999999999999999"]
    legenda = montar_legenda(
        {"id_str": "2131860134699679997", "lang": "en", "text": "hello world",
         "user": {"screen_name": "TheFarmerchad", "name": "The Farmer"}}, True)
    assert "[TRADUCAO PENDENTE" in legenda and "hello world" in legenda
    # cache de fonte morta: TTL por tipo de falha, expira e libera reteste
    cache = {}
    atualizar_cache(cache, {"nome": "f403", "ok": False, "http": 403,
                            "motivo": "HTTP 403"}, agora_ts=1000.0)
    assert cache["f403"]["tipo_falha"] == "bloqueio"
    assert fonte_em_cache(cache, "f403", agora_ts=1000.0 + 3600) is not None
    assert fonte_em_cache(cache, "f403",
                          agora_ts=1000.0 + TTL_FALHA["bloqueio"] + 1) is None
    atualizar_cache(cache, {"nome": "f429", "ok": False, "http": 429,
                            "motivo": "HTTP 429"}, agora_ts=1000.0)
    assert cache["f429"]["tipo_falha"] == "rate_limit"
    atualizar_cache(cache, {"nome": "f403", "ok": True}, agora_ts=2000.0)
    assert "f403" not in cache, "fonte que respondeu sai do cache"
    # denylist/watermark conferidos por origem
    origens = ids_por_origem()
    assert "denylist" in conferir_tratado("2132845005664661977", origens)
    assert conferir_tratado("1111111111111111111", origens) == []
    print(json.dumps({"wake": False, "status": "test_ok",
                      "tratados": len(tratados)}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="nao prepara nem grava estado/log")
    ap.add_argument("--test", action="store_true", help="autoteste offline")
    ap.add_argument("--id", help="prepara um post conhecido manualmente")
    ap.add_argument("--forcar", action="store_true",
                    help="ignora cache de fonte morta e permite preparar ID "
                         "ja tratado (uso consciente, risco de duplicar)")
    args = ap.parse_args()

    if args.test:
        return autoteste()

    if args.id:
        try:
            return _modo_id(args)
        except RuntimeError as e:
            print(json.dumps({"wake": False, "status": "abortado",
                              "motivo": str(e)}, ensure_ascii=False))
            return 1

    resultado = executar(dry_run=args.dry_run, forcar=args.forcar)
    if not args.dry_run:
        registrar_log(resultado)
    print(json.dumps(resultado, ensure_ascii=False))
    return 0


def _modo_id(args):
    if args.dry_run:
        pasta = tempfile.mkdtemp(prefix="espelho-x-fb-teste-")
        item = preparar(args.id, pasta=pasta, permitir_tratado=True)
        print(json.dumps({"wake": False, "status": "teste_id_dry_run",
                          "item": item, "nota": "nada gravado como pendente; "
                          "nada publicado"}, ensure_ascii=False))
    else:
        item = preparar(args.id, permitir_tratado=args.forcar)
        gravar_estado(item)
        resultado = {"wake": True, "status": "preparado_manual", "item": item,
                     "quando": agora().isoformat()}
        registrar_log(resultado)
        print(json.dumps(resultado, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
