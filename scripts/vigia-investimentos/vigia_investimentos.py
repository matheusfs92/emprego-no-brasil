#!/usr/bin/env python3
"""Vigia de investimentos/promessas — Google News RSS público, só biblioteca padrão.

Uso:
  python3 vigia_investimentos.py            # normal: silêncio se nada novo; JSON se houver sinal
  python3 vigia_investimentos.py --dry-run  # busca e mostra JSON, sem gravar estado
  python3 vigia_investimentos.py --test     # offline, dados de exemplo, sem rede e sem gravar estado
  python3 vigia_investimentos.py --state /caminho/estado.json

Saída (quando há sinal, ou em --dry-run/--test):
  {"wake": true/false, "sinais": [{titulo, link, fonte, data, consulta, tipo}, ...]}
Sem sinal em modo normal: nenhuma saída (silêncio), exit 0.
Erros de rede em uma consulta não derrubam as demais; vão para stderr.
"""
import argparse, hashlib, json, os, re, sys, unicodedata
import urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

# Consultas ao Google News (investimento/inauguração/contratação no Brasil,
# com consultas dirigidas ao RS/Vale do Sinos). Adicione consulta aqui para
# cobrir região/setor que escapou; teste com --test antes de deixar rodando.
CONSULTAS = [
    ("investimento nova fábrica Brasil empregos", "investimento"),
    ("empresa inaugura fábrica Brasil investimento vagas", "investimento"),
    ("montadora investimento Brasil contratações fábrica", "investimento"),
    ("nova unidade industrial Brasil geração de empregos investimento", "investimento"),
    ("promessa investimento empregos governo empresa atraso suspensão fábrica", "promessa"),
    ("empresa suspende adia investimento fábrica Brasil empregos", "promessa"),
    ("Gás do Povo Novo PAC balanço execução famílias investimento", "promessa"),
    # 16/12/2026: Michigan (Novo Hamburgo/RS) escapou — caso regional anunciado
    # por prefeitura/Instagram, sem release nacional. Consultas regionais RS:
    ("investimento nova fábrica Rio Grande do Sul empregos prefeitura", "investimento"),
    ("Nova fábrica Novo Hamburgo São Leopoldo Vale do Sinos empregos investimento", "investimento"),
    ("prefeitura anuncia investimento empresa empregos Rio Grande do Sul fábrica", "investimento"),
]
# Sinal só conta se o título/resumo tiver termo forte (evita ruído genérico).
TERMOS = ["fábrica", "fabrica", "investimento", "investir", "inaugura", "contrata",
          "empregos", "vagas", "nova unidade", "expansão", "suspende", "adia",
          "reagenda", "promessa", "gás do povo", "novo pac"]
# UA de navegador: com UA próprio o Google/proxy fecha a conexão sem responder (testado 15/12/2026).
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()

def chave(item):
    base = norm(item.get("titulo", "")) + "|" + (item.get("link", "").split("?")[0])
    return hashlib.sha256(base.encode()).hexdigest()[:24]

def relevante(item):
    texto = norm(item.get("titulo", "") + " " + item.get("resumo", ""))
    return any(norm(t) in texto for t in TERMOS)

def buscar(consulta, timeout=20):
    q = urllib.parse.quote(consulta + " when:7d")  # recorte de 7 dias: sem ele vêm centenas de antigas
    url = f"https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
    req = urllib.request.Request(url, headers=UA)
    # Proxy explícito só de http(s)_proxy: ALL_PROXY/socks confunde o urllib.
    proxies = {k: os.environ[v] for k, v in (("http", "http_proxy"), ("https", "https_proxy"))
               if os.environ.get(v)}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler(proxies)) if proxies \
        else urllib.request.build_opener()
    with opener.open(req, timeout=timeout) as r:
        raiz = ET.fromstring(r.read())
    itens = []
    for it in raiz.iter("item"):
        def txt(tag):
            e = it.find(tag)
            return (e.text or "").strip() if e is not None and e.text else ""
        fonte_el = it.find("source")
        itens.append({"titulo": txt("title"), "link": txt("link"),
                      "data": txt("pubDate"), "resumo": re.sub(r"<[^>]+>", " ", txt("description")),
                      "fonte": (fonte_el.text or "").strip() if fonte_el is not None and fonte_el.text else ""})
    return itens

def carregar_estado(p):
    try:
        return set(json.loads(Path(p).read_text(encoding="utf-8")).get("vistos", []))
    except Exception:
        return set()

def salvar_estado(p, vistos):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps({"vistos": sorted(vistos)[-5000:]}, ensure_ascii=False, indent=1), encoding="utf-8")

EXEMPLO = [
    {"titulo": "Empresa inaugura nova fábrica no Brasil com investimento e vagas",
     "link": "https://exemplo.invalid/noticia-1", "data": "Tue, 15 Dec 2026 10:00:00 GMT",
     "resumo": "inauguração gera empregos", "fonte": "Exemplo"},
    {"titulo": "Time vence jogo no fim de semana",
     "link": "https://exemplo.invalid/noticia-2", "data": "Tue, 15 Dec 2026 10:00:00 GMT",
     "resumo": "esporte", "fonte": "Exemplo"},
]

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--test", action="store_true", help="offline, com exemplo embutido")
    ap.add_argument("--dry-run", action="store_true", help="busca de verdade, sem gravar estado")
    ap.add_argument("--state", default=str(Path(__file__).with_name("estado.json")))
    args = ap.parse_args()

    vistos = set() if args.test else carregar_estado(args.state)
    sinais, novos_vistos = [], set(vistos)
    rodadas = [("exemplo offline", "investimento", EXEMPLO)] if args.test else None
    if rodadas is None:
        rodadas = []
        for consulta, tipo in CONSULTAS:
            try:
                rodadas.append((consulta, tipo, buscar(consulta)))
            except Exception as e:  # rede/RSS fora do ar: avisa no stderr, segue
                print(f"aviso: consulta falhou ({consulta}): {e}", file=sys.stderr)
    for consulta, tipo, itens in rodadas:
        for item in itens:
            if not item["titulo"] or not relevante(item):
                continue
            k = chave(item)
            if k in vistos or any(s["_chave"] == k for s in sinais):
                continue
            novos_vistos.add(k)
            sinais.append({"titulo": item["titulo"], "link": item["link"], "fonte": item["fonte"],
                           "data": item["data"], "consulta": consulta, "tipo": tipo, "_chave": k})
    for s in sinais:
        s.pop("_chave", None)
    if not args.test and not args.dry_run and sinais:
        salvar_estado(args.state, novos_vistos)
    if sinais or args.test or args.dry_run:
        print(json.dumps({"wake": bool(sinais), "sinais": sinais}, ensure_ascii=False, indent=1))
    # modo normal sem sinal: silêncio
    return 0

if __name__ == "__main__":
    sys.exit(main())
