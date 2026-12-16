#!/usr/bin/env python3
"""Radar trabalhista: Diário Oficial / Justiça do Trabalho / sindicatos.

Complementa o vigia-empresas (fechamento/demissão em manchete geral):
procura sinais que costumam aparecer ANTES ou FORA da manchete comum —
demissão/dispensa coletiva, ação coletiva trabalhista, atuação de
sindicato e do Ministério Público do Trabalho, recuperação judicial e
falência (inclusive menções ao Diário Oficial) — em fontes públicas sem
login: RSS de busca do Google News com consultas específicas + RSS
público de centrais/sindicato que respondeu no teste de 16/12/2026
(Força Sindical, CSB, SindMetal SP).

Só acorda (wake=true) com sinal relevante NOVO: termo coletivo forte E
(número de trabalhadores na manchete OU frase coletiva clara), fora da
lista conhecida (dados.json) e ainda não visto (estado próprio).
Silêncio sem sinal. Nunca atualiza lista/site sozinho: quem confirma a
fonte e decide é a Muse com autorização do Matheus.

Uso:
  radar_trabalhista.py --test    # mostra classificação, sem gravar estado
  radar_trabalhista.py           # modo hook: grava estado; 1ª vez só semeia
  radar_trabalhista.py --dry-run # modo hook sem gravar estado

Limites honestos (testado em 16/12/2026): o Diário Oficial direto
(in.gov.br) respondeu 403 e o TST respondeu 202 sem conteúdo daqui —
não dá para ler DOU/TRT direto sem burlar bloqueio, então essas fontes
entram só via indexação do Google News (consulta com "Diário Oficial",
TRT, TST). "Empresa identificável" é heurística de manchete (termo
coletivo + número/frase clara); a confirmação humana continua obrigatória.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

HOME = os.path.expanduser("~")
DADOS_CANDIDATOS = [
    os.path.join(HOME, "workspace/site-emprego/dados.json"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados.json"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dados.json"),
    "dados.json",
]
DADOS = next((c for c in DADOS_CANDIDATOS if os.path.exists(c)),
             DADOS_CANDIDATOS[0])
STATE = os.environ.get("RADAR_TRABALHISTA_STATE") or os.path.join(
    HOME, "hooks/state/radar-trabalhista-state.json")
LOG = os.environ.get("RADAR_TRABALHISTA_LOG") or os.path.join(
    HOME, "workspace/radar-trabalhista/radar-trabalhista.log")

# Consultas Google News RSS (público, sem login)
QUERIES = [
    '"demissão em massa" trabalhadores Brasil',
    '"demissão coletiva" OR "dispensa coletiva" trabalhadores Brasil',
    '"ação coletiva" trabalhista demissão trabalhadores Brasil',
    '"ação civil pública" demissão trabalhadores empresa Brasil',
    'sindicato "demissão" trabalhadores fábrica Brasil',
    '"Ministério Público do Trabalho" demissão coletiva empresa',
    '"Justiça do Trabalho" "demissão coletiva" OR reintegração trabalhadores',
    'TRT OR TST "demissão em massa" OR "dispensa coletiva" trabalhadores',
    '"recuperação judicial" deferida funcionários empresa Brasil',
    '"falência decretada" trabalhadores funcionários empresa Brasil',
    '"Diário Oficial" "recuperação judicial" OR falência empresa trabalhadores',
    '"desligamento coletivo" OR "demissões coletivas" empresa Brasil',
]

# RSS público direto de centrais/sindicato (responderam em 16/12/2026;
# CUT, DIEESE e UGT deram 404 nos /feed testados e ficaram de fora).
FEEDS = [
    ("Força Sindical", "https://fsindical.org.br/feed/"),
    ("CSB", "https://csb.org.br/feed/"),
    ("SindMetal SP", "https://sindmetal.org.br/feed/"),
]

# Termo coletivo forte (normalizado, sem acento)
STRONG = ["demissao em massa", "demissoes em massa", "demissao coletiva",
          "demissoes coletivas", "dispensa coletiva", "dispensas coletivas",
          "desligamento coletivo", "desligamentos coletivos",
          "acao coletiva", "acao civil publica", "recuperacao judicial",
          "falencia decretada", "decreta falencia", "decretada a falencia",
          "demissao de trabalhadores", "demissoes de trabalhadores"]
# Frase coletiva clara dispensa número; senão exige número de trabalhadores
CLEAR = ["demissao em massa", "demissoes em massa", "demissao coletiva",
         "dispensa coletiva", "desligamento coletivo"]
WORKERS_RE = re.compile(
    r"(\d[\d.]*)\s*(trabalhadores|funcionarios|empregados|demitidos|"
    r"colaboradores|pessoas|vagas|postos de trabalho)")
# Ruído conhecido (esporte etc.): manchete com estes termos não acorda.
EXCLUDE = ["futebol", "tecnico", "treinador", "jogador", "clube", "selecao",
           "pede demissao", "pediu demissao", "entrega o cargo", "ministro",
           "secretario", "concurso", "e fake", "e falso", "checamos",
           "fact-check", "boato", "novela", "reality"]
# Caso fora do Brasil não entra no projeto.
FOREIGN = ["na alemanha", "nos estados unidos", "na argentina", "no paraguai",
           "na china", "no mexico", "no canada", "na europa", "em portugal",
           "na espanha", "no japao", "na coreia", "america do norte",
           "em franca", "na franca", "no reino unido"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def known_names():
    """Nomes (normalizados) já na lista de 61 empresas, de dados.json."""
    names = []
    try:
        with open(DADOS, encoding="utf-8") as f:
            data = json.load(f)
        for e in data.get("empresas", []):
            for part in re.split(r"[/()]", e.get("empresa", "")):
                p = norm(part)
                if len(p) >= 4 and p not in ("inter", "record", "globo"):
                    names.append(p)
        names += ["sbt", "tv globo", "jornal extra", "abb"]
    except Exception as exc:
        print(f"aviso: não li {DADOS}: {exc}", file=sys.stderr)
    return sorted(set(names))


def parse_rss(raw, source_hint, query):
    root = ET.fromstring(raw)
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        if not title or not link:
            continue
        src = it.find("source")
        source = (src.text or "").strip() if src is not None else source_hint
        try:
            when = parsedate_to_datetime(it.findtext("pubDate") or "")
        except Exception:
            when = None
        items.append({"title": title, "link": link, "source": source,
                      "published": when.isoformat() if when else None,
                      "query": query})
    return items


def fetch_google(query):
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 radar-trabalhista"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return parse_rss(resp.read(), "Google News", query)


def fetch_feed(name, url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 radar-trabalhista"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        return parse_rss(resp.read(), name, url)


def item_id(item):
    head = norm(item["title"]).rsplit(" - ", 1)[0]
    return hashlib.sha256(head.encode()).hexdigest()[:16]


def classify(item, known):
    """(classe, motivo): sinal | conhecido | ruido | estrangeiro"""
    t = norm(item["title"])
    head = t.rsplit(" - ", 1)[0] if " - " in t else t
    if any(x in head for x in EXCLUDE):
        return "ruido", "termo excluído"
    strong = [x for x in STRONG if x in head]
    if not strong:
        return "ruido", "sem termo coletivo forte"
    if any(x in head for x in FOREIGN) and "brasil" not in head:
        return "estrangeiro", "fora do Brasil"
    for name in known:
        if re.search(r"\b" + re.escape(name) + r"\b", head):
            return "conhecido", f"já está na lista: {name}"
    m = WORKERS_RE.search(head)
    if m:
        return "sinal", f"{strong[0]} + {m.group(0)} na manchete"
    if any(x in head for x in CLEAR):
        return "sinal", f"frase coletiva clara: {strong[0]}"
    return "ruido", f"{strong[0]} sem número de trabalhadores nem frase clara"


def collect():
    seen, items, errors, fontes = set(), [], [], {}
    jobs = [("Google News: " + q, (lambda q=q: fetch_google(q)))
            for q in QUERIES]
    jobs += [(name, (lambda n=name, u=url: fetch_feed(n, u)))
             for name, url in FEEDS]
    for i, (label, fn) in enumerate(jobs):
        if i:
            time.sleep(2)  # Google News limita rajada (HTTP 429)
        try:
            try:
                fetched = fn()
            except Exception:
                time.sleep(6)
                fetched = fn()  # uma retentativa
            fontes[label] = len(fetched)
            for it in fetched:
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    items.append(it)
        except Exception as exc:
            fontes[label] = f"erro: {exc}"
            errors.append(f"{label}: {exc}")
    return items, errors, fontes


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save_state(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    known = known_names()
    items, errors, fontes = collect()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=7)  # notícia judicial/sindical anda devagar

    classified = []
    for it in items:
        cls, why = classify(it, known)
        if cls == "sinal" and it["published"]:
            if datetime.fromisoformat(it["published"]) < cutoff:
                cls, why = "antigo", "publicado há mais de 7 dias"
        classified.append({**it, "class": cls, "why": why})

    counts = {}
    for c in classified:
        counts[c["class"]] = counts.get(c["class"], 0) + 1

    if args.test:
        for cls in ("sinal", "conhecido"):
            print(f"\n== {cls.upper()} ({counts.get(cls, 0)}) ==")
            for c in classified:
                if c["class"] == cls:
                    print(f"- [{c['published']}] {c['title']}  ({c['why']})")
                    print(f"  {c['link']}")
        print(f"\nFontes: {json.dumps(fontes, ensure_ascii=False)}")
        print(f"Total coletado (dedupe): {len(classified)} | "
              f"por classe: {counts}")
        if errors:
            print("Erros de coleta:", errors)
        return

    state = load_state()
    first_run = state is None
    seen_ids = set(state.get("seen", [])) if state else set()
    fresh = [c for c in classified
             if c["class"] == "sinal" and c["id"] not in seen_ids]
    wake = bool(fresh) and not first_run

    if not args.dry_run:
        new_seen = seen_ids | {c["id"] for c in classified}
        save_state({"seen": sorted(new_seen)[-3000:],
                    "updated_at": now.isoformat(),
                    "known_companies": len(known)})
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat()} counts={counts} "
                        f"fresh={len(fresh)} first_run={first_run} "
                        f"errors={errors}\n")
                for c in fresh:
                    f.write(f"  SINAL {c['title']} {c['link']}\n")
        except Exception:
            pass

    payload = {
        "wake": wake,
        "first_run_baseline": first_run,
        "counts": counts,
        "fontes_ok": sum(1 for v in fontes.values() if isinstance(v, int)),
        "fontes_total": len(fontes),
        "errors": errors,
        "items": [{k: c[k] for k in
                   ("title", "link", "source", "published", "class", "why")}
                  for c in fresh[:10]],
    }
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
