#!/usr/bin/env python3
"""Alerta de ação de empresa em monitoramento (sem IA, sem login).

Olha 1x/dia o preço das empresas em monitoramento com ticker confirmado na
B3 e notícias de demissão/fechamento delas (Google News RSS). Só acorda se:
  - queda >= 10% no último pregão, ou
  - queda >= 25% em ~30 dias (21 pregões), ou
  - notícia nova de demissão/fechamento/recuperação judicial/falência.
Alerta repetido do mesmo tipo tem carência de 7 dias, salvo se piorar mais
5 pontos percentuais. Silêncio sem sinal. Primeira execução só semeia.

Tickers confirmados em 16/12/2026 (busca financeira): Vulcabras VULC3,
Marcopolo POMO4, AgroGalaxy AGXY3. As demais em monitoramento (Bograntex,
Engenharia do Corpo, Grupo Dolly, TV Cultura) não têm ticker conhecido —
não inventar. Preço: Yahoo Finance (chart público, pode atrasar/falhar;
falha vira erro no payload e silêncio, nunca número inventado).

Uso:
  vigia_acoes.py --test    # mostra preços/variações de hoje, sem gravar
  vigia_acoes.py           # modo hook: grava estado, imprime JSON
  vigia_acoes.py --dry-run # modo hook sem gravar estado
"""
import argparse
import hashlib
import json
import os
import re
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

HOME = os.path.expanduser("~")
STATE = os.environ.get("VIGIA_ACOES_STATE") or os.path.join(HOME, "hooks/state/vigia-acoes-state.json")
LOG = os.environ.get("VIGIA_ACOES_LOG") or os.path.join(HOME, "workspace/vigia-acoes/vigia-acoes.log")

# Empresas em monitoramento COM ticker confirmado na B3 (nome, ticker).
# Só adicione com ticker conferido; sem ticker, fica só no monitoramento
# dos outros vigias. Queda de ação sozinha NÃO entra na lista de empresas.
EMPRESAS = [
    {"nome": "Vulcabras", "ticker": "VULC3"},
    {"nome": "Marcopolo", "ticker": "POMO4"},
    {"nome": "AgroGalaxy", "ticker": "AGXY3"},
]

LIMIAR_DIA = -10.0     # % no último pregão
LIMIAR_30D = -25.0     # % em ~21 pregões
# Depois de acordar por uma empresa, espera estes dias antes de acordar
# de novo pela mesma (salvo piora de PIORA_PP pontos percentuais).
CARENCIA_DIAS = 7
# Piora mínima (pontos percentuais) para reacordar dentro da carência.
PIORA_PP = 5.0

NOTICIA_TERMOS = ["demiss", "fechamento", "fecha ", "fechar", "encerra",
                  "falencia", "recuperacao judicial", "layoff", "pdv",
                  "paralisacao", "suspende a producao", "corte de vagas"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def fetch_price(ticker):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}.SA"
           "?range=3mo&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 vigia-acoes"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.load(resp)
    result = data["chart"]["result"][0]
    closes = [c for c in result["indicators"]["quote"][0]["close"]
              if c is not None]
    meta = result.get("meta", {})
    if len(closes) < 2:
        raise ValueError("série de preços curta demais")
    last = meta.get("regularMarketPrice") or closes[-1]
    prev = closes[-2] if abs(closes[-1] - last) < 0.005 else closes[-1]
    var_dia = (last / prev - 1) * 100 if prev else None
    base30 = closes[-22] if len(closes) >= 22 else closes[0]
    var_30d = (last / base30 - 1) * 100 if base30 else None
    return {"preco": round(last, 2),
            "var_dia_pct": round(var_dia, 2) if var_dia is not None else None,
            "var_30d_pct": round(var_30d, 2) if var_30d is not None else None,
            "pregoes": len(closes)}


def fetch_news(nome):
    q = f'"{nome}" demissões OR fechamento OR falência OR "recuperação judicial"'
    url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
           + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 vigia-acoes"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = it.findtext("pubDate") or ""
        try:
            when = parsedate_to_datetime(pub)
        except Exception:
            when = None
        head = norm(title).rsplit(" - ", 1)[0]
        if norm(nome) in head and any(t in head for t in NOTICIA_TERMOS):
            items.append({"title": title, "link": link,
                          "published": when.isoformat() if when else None,
                          "id": hashlib.sha256(head.encode()).hexdigest()[:16]})
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=72)
    errors = []
    precos = {}
    noticias = {}
    for e in EMPRESAS:
        try:
            precos[e["ticker"]] = {"nome": e["nome"], **fetch_price(e["ticker"])}
        except Exception as exc:
            errors.append(f"preço {e['ticker']}: {exc}")
        try:
            noticias[e["nome"]] = [n for n in fetch_news(e["nome"])
                                   if not n["published"] or
                                   datetime.fromisoformat(n["published"]) >= cutoff]
        except Exception as exc:
            errors.append(f"notícias {e['nome']}: {exc}")
            noticias[e["nome"]] = []

    if args.test:
        for t, p in precos.items():
            print(f"{p['nome']} ({t}): R$ {p['preco']} | dia {p['var_dia_pct']}%"
                  f" | ~30d {p['var_30d_pct']}% | pregões na série {p['pregoes']}")
        for nome, ns in noticias.items():
            print(f"Notícias 72h {nome}: {len(ns)}")
            for n in ns[:5]:
                print(f"  - [{n['published']}] {n['title']}")
        if errors:
            print("Erros:", errors)
        return

    state = None
    try:
        with open(STATE, encoding="utf-8") as f:
            state = json.load(f)
    except Exception:
        pass
    first_run = state is None
    alertas_anteriores = (state or {}).get("alertas", {})
    noticias_vistas = set((state or {}).get("noticias_vistas", []))

    sinais = []
    novos_alertas = dict(alertas_anteriores)
    for t, p in precos.items():
        for tipo, valor, limiar in (("dia", p["var_dia_pct"], LIMIAR_DIA),
                                    ("30d", p["var_30d_pct"], LIMIAR_30D)):
            if valor is None or valor > limiar:
                continue
            chave = f"{t}:{tipo}"
            anterior = alertas_anteriores.get(chave)
            if anterior and not first_run:
                quando = datetime.fromisoformat(anterior["quando"])
                if now - quando < timedelta(days=CARENCIA_DIAS) and \
                        valor > anterior["valor"] - PIORA_PP:
                    continue  # já alertado, sem piora relevante
            sinais.append({"tipo": f"queda_{tipo}", "empresa": p["nome"],
                           "ticker": t, "preco": p["preco"],
                           "var_dia_pct": p["var_dia_pct"],
                           "var_30d_pct": p["var_30d_pct"],
                           "limiar_pct": limiar})
            novos_alertas[chave] = {"quando": now.isoformat(), "valor": valor}

    novas_noticias = []
    for nome, ns in noticias.items():
        for n in ns:
            if n["id"] not in noticias_vistas:
                novas_noticias.append({"empresa": nome, **n})
    if novas_noticias and not first_run:
        sinais.append({"tipo": "noticia", "items": novas_noticias[:10]})

    wake = bool(sinais) and not first_run

    if not args.dry_run:
        todas = noticias_vistas | {n["id"] for ns in noticias.values()
                                   for n in ns}
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"alertas": novos_alertas,
                       "noticias_vistas": sorted(todas)[-1000:],
                       "precos": precos, "updated_at": now.isoformat()},
                      f, ensure_ascii=False, indent=1)
        os.replace(tmp, STATE)
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat()} precos={precos} "
                        f"sinais={len(sinais)} first_run={first_run} "
                        f"errors={errors}\n")
                for s in sinais:
                    f.write(f"  SINAL {json.dumps(s, ensure_ascii=False)}\n")
        except Exception:
            pass

    print(json.dumps({"wake": wake, "first_run_baseline": first_run,
                      "precos": precos, "sinais": sinais, "errors": errors},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
