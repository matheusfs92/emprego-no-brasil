#!/usr/bin/env python3
"""Conferidor de links dos sites do Matheus (só biblioteca padrão).

Baixa as páginas principais dos dois sites (e as páginas internas .html
ligadas a partir delas, até um limite), extrai links href/src/srcset/poster,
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

Saída: uma linha JSON no stdout (para o hook) ou resumo com --humano.
Estado e log em arquivo (--state/--log; padrão: ao lado do script).
Com --dry-run não grava estado (não consome a detecção).
"""
import argparse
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
UA = "conferidor-links-matheus/1.0 (+https://matheusfs92.github.io/emprego-no-brasil/)"
MAX_PAGINAS_POR_SITE = 12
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
    ap.add_argument("--timeout", type=float, default=8.0)
    ap.add_argument("--pausa", type=float, default=0.1,
                    help="intervalo mínimo (s) entre o início de cada pedido")
    ap.add_argument("--fios", type=int, default=4, help="pedidos em paralelo")
    aqui = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--state", default=os.path.join(aqui, "estado.json"))
    ap.add_argument("--log", default=os.path.join(aqui, "log.jsonl"))
    args = ap.parse_args()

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
    anteriores = []
    try:
        with open(args.state, encoding="utf-8") as f:
            anteriores = json.load(f).get("quebrados_internos", [])
    except Exception:
        pass
    novos = [a for a in atuais if a not in anteriores]
    wake = bool(novos) and not rede_fora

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
    }

    if not args.dry_run:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(args.state)), exist_ok=True)
            tmp = args.state + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"atualizado_em": inicio, "quebrados_internos": atuais}, f,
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
