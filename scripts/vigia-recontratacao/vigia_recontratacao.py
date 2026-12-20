#!/usr/bin/env python3
"""Alerta de recontratação/reabertura das empresas já acompanhadas.

Busca no RSS público do Google News (sem login) os nomes das empresas da
lista (dados.json) + monitoradas, com termos de volta por cima:
reabertura, recontratação, volta a contratar, investimento, expansão,
retoma produção. Só acorda (wake=true) com sinal NOVO (dedupe por estado
próprio) para confirmação humana — nunca atualiza lista/site sozinho,
nunca apaga caso: recontratar não desfaz o fechamento registrado.

Uso:
  vigia_recontratacao.py --test    # mostra classificação, sem gravar estado
  vigia_recontratacao.py           # modo hook: grava estado; 1ª vez só semeia
  vigia_recontratacao.py --dry-run # modo hook sem gravar estado

Cuidado com falso positivo: nome genérico/curto (Inter, Record, Globo,
Âncora, Vetorial, Mosaic, Nomad, +Energia...) só vira sinal com contexto
de empresa/emprego na manchete; manchete com demissão/fechamento é ruído
(salvo recontratação explícita). Mesmo assim, confirmação humana é
obrigatória: investimento anunciado pode ser promessa, não vaga real.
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
STATE = os.environ.get("VIGIA_RECONTRATACAO_STATE") or os.path.join(
    HOME, "hooks/state/vigia-recontratacao-state.json")
LOG = os.environ.get("VIGIA_RECONTRATACAO_LOG") or os.path.join(
    HOME, "workspace/vigia-recontratacao/vigia-recontratacao.log")

# Monitoradas (fora da lista principal; pedido 16/12/2026)
MONITORADAS = ["Vulcabras", "Marcopolo", "Engenharia do Corpo", "Bograntex",
               "AgroGalaxy", "Grupo Dolly",
               # 17/12/2026: Grupo GT (Caeté/MG), monitoramento aprovado
               # pelo Matheus; fora da lista oficial
               "Grupo GT",
               # 17/12/2026: Qintess (São Paulo/SP), monitoramento aprovado
               # pelo Matheus; fora da lista oficial
               "Qintess",
               # 17/12/2026: JP Serviços Integrados (RJ), monitoramento
               # aprovado pelo Matheus; fora da lista oficial
               "JP Serviços Integrados",
               # 19/12/2026: Metalúrgica Olivo (Siderópolis/SC),
               # monitoramento aprovado pelo Matheus; fora da lista
               "Metalúrgica Olivo",
               # 20/12/2026: Matheus decidiu não aplicar ainda; só
               # monitoramento/reabertura, fora das 71/14.
               "São Jorge Atacado da Construção", "Cia. da Terra",
               "Rainha das Noivas", "Rancho Atacadista",
               "Líder Atacadista", "Capco Brasil", "VRS/DECO Mangels"]

TERMOS_BUSCA = ('(reabertura OR recontratação OR "volta a contratar" OR '
                'investimento OR expansão OR "retoma produção" OR '
                '"novas vagas" OR contratação OR reativação)')

# Termos positivos na manchete (normalizado, sem acento)
POSITIVE = ["reabertura", "reabre", "reabriu", "recontratacao", "recontrata",
            "recontratar", "volta a contratar", "voltara a contratar",
            "retoma producao", "retomada da producao", "retoma operacoes",
            "retoma atividades", "investimento", "investe", "vai investir",
            "investira", "expansao", "amplia fabrica", "amplia unidade",
            "nova fabrica", "novas vagas", "abre vagas", "esta contratando",
            "contratacao de", "gera empregos", "novos empregos",
            "reativacao", "reativa", "volta a produzir",
            # 20/12/2026: estabelecimento monitorado com novo ocupante
            "novo ocupante", "assume o predio", "assume predio"]
# Manchete de corte não é recontratação (salvo "recontrat*" explícito)
NEGATIVE = ["demissao", "demissoes", "demite", "fechamento", "fecha fabrica",
            "falencia", "recuperacao judicial", "layoff", "corte de vagas",
            "desligamentos"]
# Ruído conhecido (esporte etc.): manchete com estes termos não acorda.
EXCLUDE = ["futebol", "tecnico", "treinador", "jogador", "clube", "selecao",
           "concurso", "e fake", "e falso", "checamos", "fact-check",
           "boato", "novela", "reality", "bolsa", "acoes sobem",
           "acoes caem",
           # 20/12/2026: página de cotação de fundo (Yahoo Finance,
           # BRFT11) casou "investimento" do nome do fundo — não é
           # investimento da empresa nem vaga.
           "fundo de investimento", "fiagro", "fundo imobiliario"]
# Nome genérico/curto: exige contexto de empresa/emprego junto
GENERIC = {"inter", "record", "globo", "ancora", "vetorial", "mosaic",
           "nomad", "energia", "abb", "sbt", "adama", "cisam", "lunelli", "vrs",
           "karsten", "haribo", "isover", "yaskawa", "mangels"}
# contexto INDEPENDENTE do termo positivo (investimento/contrata não contam:
# senão "SBT" de fundo de Singapura passava, teste 16/12/2026)
CONTEXT = ["empresa", "fabrica", "unidade", "vagas", "empregos",
           "trabalhadores", "funcionarios", "industria", "planta",
           "lojas", "banco", "emissora", "supermercado", "mineracao"]
# Reabertura fora do Brasil não é caso do projeto.
FOREIGN = ["singapura", "vietna", "na argentina", "nos estados unidos",
           "na china", "no paraguai", "na alemanha", "em portugal",
           "na espanha", "no mexico", "america do norte"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def company_names():
    """[(nome_original, [variantes normalizadas])] da lista + monitoradas."""
    raw = []
    try:
        with open(DADOS, encoding="utf-8") as f:
            data = json.load(f)
        raw = [e.get("empresa", "") for e in data.get("empresas", [])]
    except Exception as exc:
        print(f"aviso: não li {DADOS}: {exc}", file=sys.stderr)
    raw += MONITORADAS
    out = []
    for name in raw:
        variants = []
        for part in re.split(r"[/()]", name):
            p = norm(part).strip(" +")
            if len(p) >= 3:
                variants.append(p)
        # "+Energia" vira "energia" (genérico, cai na regra de contexto)
        if variants:
            out.append((name, sorted(set(variants))))
    return out


def build_queries(companies):
    """Consultas agrupadas (6 nomes por vez) p/ não estourar o Google News."""
    names = [c[0] for c in companies]
    queries = []
    for i in range(0, len(names), 6):
        batch = names[i:i + 6]
        quoted = " OR ".join(f'"{n.split("/")[0].strip()}"' for n in batch)
        queries.append(f"({quoted}) {TERMOS_BUSCA} Brasil")
    return queries


def fetch(query):
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 vigia-recontratacao"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        if not title or not link:
            continue
        src = it.find("source")
        source = (src.text or "").strip() if src is not None else "Google News"
        try:
            when = parsedate_to_datetime(it.findtext("pubDate") or "")
        except Exception:
            when = None
        items.append({"title": title, "link": link, "source": source,
                      "published": when.isoformat() if when else None,
                      "query": query})
    return items


def item_id(item):
    head = norm(item["title"]).rsplit(" - ", 1)[0]
    return hashlib.sha256(head.encode()).hexdigest()[:16]


def classify(item, companies):
    """(classe, motivo, empresa): sinal | ruido"""
    t = norm(item["title"])
    head = t.rsplit(" - ", 1)[0] if " - " in t else t
    if any(x in head for x in EXCLUDE):
        return "ruido", "termo excluído", None
    if any(x in head for x in FOREIGN) and "brasil" not in head:
        return "ruido", "fora do Brasil", None
    matched, variant = None, None
    for name, variants in companies:
        for v in variants:
            if re.search(r"\b" + re.escape(v) + r"\b", head):
                # prefere a variante mais longa (menos genérica)
                if variant is None or len(v) > len(variant):
                    matched, variant = name, v
    if not matched:
        return "ruido", "nenhuma empresa acompanhada na manchete", None
    positive = [x for x in POSITIVE if x in head]
    if not positive:
        return "ruido", f"{matched} sem termo de recontratação/investimento", matched
    if any(x in head for x in NEGATIVE) and "recontrat" not in head:
        return "ruido", f"{matched}: manchete de corte, não de volta", matched
    if variant in GENERIC and not any(x in head for x in CONTEXT):
        return "ruido", f"nome genérico ({variant}) sem contexto de empresa", matched
    return "sinal", f"{matched}: {positive[0]}", matched


def collect(queries):
    seen, items, errors, fontes = set(), [], [], {}
    for i, q in enumerate(queries):
        if i:
            time.sleep(2)  # Google News limita rajada (HTTP 429)
        try:
            try:
                fetched = fetch(q)
            except Exception:
                time.sleep(6)
                fetched = fetch(q)
            fontes[q] = len(fetched)
            for it in fetched:
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    items.append(it)
        except Exception as exc:
            fontes[q] = f"erro: {exc}"
            errors.append(f"{q}: {exc}")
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

    companies = company_names()
    queries = build_queries(companies)
    items, errors, fontes = collect(queries)
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=7)

    classified = []
    for it in items:
        cls, why, empresa = classify(it, companies)
        if cls == "sinal" and it["published"]:
            if datetime.fromisoformat(it["published"]) < cutoff:
                cls, why = "antigo", "publicado há mais de 7 dias"
        classified.append({**it, "class": cls, "why": why, "empresa": empresa})

    counts = {}
    for c in classified:
        counts[c["class"]] = counts.get(c["class"], 0) + 1

    if args.test:
        print(f"Empresas acompanhadas: {len(companies)} "
              f"({len(companies) - len(MONITORADAS)} da lista + "
              f"{len(MONITORADAS)} monitoradas) em {len(queries)} consultas")
        for cls in ("sinal", "antigo"):
            print(f"\n== {cls.upper()} ({counts.get(cls, 0)}) ==")
            for c in [x for x in classified if x["class"] == cls][:15]:
                    print(f"- [{c['published']}] {c['title']}  ({c['why']})")
                    print(f"  {c['link']}")
        print(f"\nConsultas ok: "
              f"{sum(1 for v in fontes.values() if isinstance(v, int))}"
              f"/{len(fontes)} | itens por consulta: "
              f"{[v for v in fontes.values()]}")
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
                    "companies": len(companies)})
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat()} counts={counts} "
                        f"fresh={len(fresh)} first_run={first_run} "
                        f"errors={errors}\n")
                for c in fresh:
                    f.write(f"  SINAL [{c['empresa']}] {c['title']} "
                            f"{c['link']}\n")
        except Exception:
            pass

    payload = {
        "wake": wake,
        "first_run_baseline": first_run,
        "counts": counts,
        "companies": len(companies),
        "queries_ok": sum(1 for v in fontes.values() if isinstance(v, int)),
        "queries_total": len(fontes),
        "errors": errors,
        "items": [{k: c[k] for k in
                   ("title", "link", "source", "published", "empresa", "why")}
                  for c in fresh[:10]],
    }
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
