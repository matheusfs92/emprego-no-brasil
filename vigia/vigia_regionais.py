#!/usr/bin/env python3
"""Vigia de portais regionais (RSS direto, sem IA, sem login).

Complementa o vigia.py (Google News): lê o RSS público de portais regionais
do RS/Vale do Sinos e de capitais que o Google News nem sempre indexa, e
aplica os MESMOS filtros/dedupe do vigia principal (importa classify e
known_names de vigia.py). Também sinaliza anúncio de investimento/emprego
novo na região (padrão Michigan/Novo Hamburgo, que escapou em 16/12/2026).

Só sinaliza item NOVO relevante (fechamento/demissão, monitoramento,
estabelecimento ou investimento regional) publicado nas últimas 72h e ainda
não visto. Silêncio sem novidade. Primeira execução só semeia o estado.

Uso:
  vigia_regionais.py --test    # mostra o que pegou hoje, sem gravar estado
  vigia_regionais.py           # modo hook: grava estado, imprime JSON
  vigia_regionais.py --dry-run # modo hook sem gravar estado

Limites honestos (testado em 16/12/2026): DuduNews (timeout), Berlinda News
(HTTP 403) e ABC Mais/Jornal NH (bloqueio de rede) não responderam daqui;
ficam na lista com erro tolerado e podem responder de outra rede (ex.:
GitHub Actions). Portal que só publica em rede social segue fora do alcance
sem login — a varredura diária logada continua em paralelo.
"""
import argparse
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vigia import classify, known_estab_names, known_names, norm, item_id, EXCLUDE  # noqa: E402

HOME = os.path.expanduser("~")
STATE = os.environ.get("VIGIA_REGIONAIS_STATE") or os.path.join(HOME, "hooks/state/vigia-regionais-state.json")
LOG = os.environ.get("VIGIA_REGIONAIS_LOG") or os.path.join(HOME, "workspace/vigia-empresas/vigia-regionais.log")

# (nome, url do RSS) — testados ao vivo em 16/12/2026; os três últimos
# falharam daqui (timeout/403) e ficam com erro tolerado, sem acordar ninguém.
FEEDS = [
    ("Sul21 (RS)", "https://sul21.com.br/feed/"),
    ("O Sul (RS)", "https://osul.com.br/feed/"),
    ("Rádio Guaíba (RS)", "https://radioguaiba.com.br/feed/"),
    ("Rede Pampa (RS)", "https://redepampa.com.br/feed/"),
    ("RDC TV (RS)", "https://rdctv.com.br/feed/"),
    ("Folha do Mate (RS)", "https://folhadomate.com.br/feed/"),
    ("Bem Paraná (PR)", "https://bemparana.com.br/feed/"),
    ("Diário do Sudoeste (PR)", "https://diariodosudoeste.com.br/feed/"),
    ("Diário de Goiás (GO)", "https://diariodegoias.com.br/feed/"),
    ("O Imparcial (MA)", "https://oimparcial.com.br/feed/"),
    ("Metrópoles (DF)", "https://metropoles.com/feed/"),
    ("Folha de Alphaville (SP)", "https://folhadealphaville.com.br/feed/"),
    ("DuduNews (Vale do Sinos)", "https://dudunews.com.br/feed/"),
    ("Berlinda News (São Leopoldo)", "https://berlinda.com.br/feed/"),
    ("ABC Mais/Jornal NH (Vale do Sinos)", "https://abcmais.com/feed/"),
]

# Investimento/emprego novo na região: sinal separado, para quem-investiu/
# promessas. Não entra em contagem nenhuma sem confirmação de fonte.
INVEST_STRONG = ["anuncia investimento", "vai investir", "investimento de r$",
                 "investe r$", "investira r$", "anuncia fabrica",
                 "nova industria", "nova empresa", "instala unidade",
                 "instalar unidade",
                 "nova fabrica", "nova planta", "nova unidade industrial",
                 "empregos diretos", "gerar empregos", "geracao de empregos",
                 "centro de distribuicao", "expansao da fabrica",
                 "amplia a fabrica", "instala fabrica", "instalar fabrica",
                 "fabrica em", "industria em"]
INVEST_CONTEXT = ["empregos", "vagas", "trabalhadores", "fabrica", "industria",
                  "investimento", "milhoes", "bilhoes", "unidade", "planta"]
INVEST_EXCLUDE = ["futebol", "clube", "jogador", "tecnico", "show", "festival",
                  "policia", "batalhao", "corpo de bombeiros", "guarda municipal",
                  "investimento em saude", "investimento em educacao",
                  "obras de pavimentacao", "asfalto"]


def fetch_feed(name, url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 vigia-regionais"})
    with urllib.request.urlopen(req, timeout=10) as resp:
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
        if title and link:
            items.append({"title": title, "link": link, "source": name,
                          "published": when.isoformat() if when else None,
                          "query": url, "kind": "empresa"})
    return items


def classify_invest(item):
    t = norm(item["title"])
    if any(x in t for x in INVEST_EXCLUDE) or any(x in t for x in EXCLUDE):
        return None
    if any(x in t for x in INVEST_STRONG) and \
            any(x in t for x in INVEST_CONTEXT):
        return "investimento", "anúncio de investimento/emprego em portal regional"
    return None


def collect():
    seen, items, errors = set(), [], []
    for name, url in FEEDS:
        try:
            for it in fetch_feed(name, url):
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    items.append(it)
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    return items, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    known = known_names()
    known_estab = known_estab_names()
    items, errors = collect()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=72)

    classified = []
    for it in items:
        cls, why = classify(it, known, known_estab)
        if cls == "ruido":
            inv = classify_invest(it)
            if inv:
                cls, why = inv
        recent = True
        if it["published"]:
            recent = datetime.fromisoformat(it["published"]) >= cutoff
        if cls in ("novo", "monitoramento", "estabelecimento",
                   "investimento") and not recent:
            cls, why = "antigo", "publicado há mais de 72h"
        classified.append({**it, "class": cls, "why": why})

    counts = {}
    for c in classified:
        counts[c["class"]] = counts.get(c["class"], 0) + 1

    if args.test:
        for cls in ("novo", "monitoramento", "estabelecimento",
                    "investimento", "conhecido"):
            print(f"\n== {cls.upper()} ({counts.get(cls, 0)}) ==")
            for c in classified:
                if c["class"] == cls:
                    print(f"- [{c['published']}] ({c['source']}) {c['title']}"
                          f"  ({c['why']})")
        print(f"\nTotal coletado: {len(classified)} | por classe: {counts}")
        print(f"Feeds que responderam: {len(FEEDS) - len(errors)}/{len(FEEDS)}")
        if errors:
            print("Erros de coleta:", errors)
        return

    state = None
    try:
        with open(STATE, encoding="utf-8") as f:
            state = json.load(f)
    except Exception:
        pass
    first_run = state is None
    seen_ids = set(state.get("seen", [])) if state else set()

    fresh = [c for c in classified
             if c["class"] in ("novo", "monitoramento", "estabelecimento",
                               "investimento")
             and c["id"] not in seen_ids]
    wake = bool(fresh) and not first_run

    if not args.dry_run:
        new_seen = seen_ids | {c["id"] for c in classified}
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"seen": sorted(new_seen)[-3000:],
                       "updated_at": now.isoformat()}, f,
                      ensure_ascii=False, indent=1)
        os.replace(tmp, STATE)
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat()} counts={counts} "
                        f"fresh={len(fresh)} first_run={first_run} "
                        f"errors={errors}\n")
                for c in fresh:
                    f.write(f"  SINAL [{c['class']}] ({c['source']}) "
                            f"{c['title']} {c['link']}\n")
        except Exception:
            pass

    payload = {
        "wake": wake,
        "first_run_baseline": first_run,
        "counts": counts,
        "feeds_ok": len(FEEDS) - len(errors),
        "feeds_total": len(FEEDS),
        "errors": errors,
        "items": [{k: c[k] for k in ("title", "link", "source", "published",
                                     "class", "why")} for c in fresh[:10]],
    }
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
