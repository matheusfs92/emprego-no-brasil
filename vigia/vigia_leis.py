#!/usr/bin/env python3
"""Vigia de leis/normas que afetam o projeto Emprego no Brasil.

Nasceu em 16/12/2026 (pedido do Matheus) porque a alíquota de referência
da CBS 2027 (10,5%, Resolução do Senado 61/2026) foi pega pela varredura
da IA, não por script: número que muda por lei/resolução não estava em
nenhum vigia.

Vigia: CBS/IBS (alíquota de referência/padrão, resoluções do Senado,
regulamentação da LC 214/2025), reoneração da folha (Lei 14.973/2024),
fim da 6x1/jornada (EC 141/2026, STF, regulamentação), salário mínimo
(decreto/MP), CIDE-Digital (PL 6.155/2026) e reforma tributária em geral.

Fontes: RSS público do Google News (consultas dirigidas, sem login) +
RSS oficiais que responderem (Agência Brasil, Senado, Câmara), filtrados
pelos mesmos temas. Sem burlar bloqueio: DOU direto deu 403 daqui em
16/12/2026, entra só via indexação/notícia.

Baseline do já conhecido (NÃO acorda): CBS referência 10,5% 2027
(padrão 10,4% + IBS 0,1%), EC 141/2026 42h com STF mantendo cronograma,
reoneração 15% em 2027/20% em 2028, CIDE aprovada no Senado voltando à
Câmara, salário mínimo R$ 1.621. Manchete repetindo isso é "conhecido".
Percentual novo de CBS/IBS, norma nova, votação nova = sinal.

Só acorda (wake=true) com sinal NOVO (dedupe por estado próprio, janela
de 7 dias) para confirmação humana — nunca altera número do site sozinho.

Uso:
  vigia_leis.py --test    # mostra classificação, sem gravar estado
  vigia_leis.py           # modo hook: grava estado; 1ª vez só semeia
  vigia_leis.py --dry-run # modo hook sem gravar estado
"""
import argparse
import hashlib
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

HOME = os.path.expanduser("~")
STATE = os.environ.get("VIGIA_LEIS_STATE") or os.path.join(
    HOME, "hooks/state/vigia-leis-state.json")
LOG = os.environ.get("VIGIA_LEIS_LOG") or os.path.join(
    HOME, "workspace/vigia-leis/vigia-leis.log")

# (tema, consulta Google News)
QUERIES = [
    ("cbs-ibs", 'CBS alíquota referência OR padrão Senado resolução reforma tributária'),
    ("cbs-ibs", 'IBS CBS regulamentação LC 214/2025 alíquota'),
    ("reoneração", 'reoneração folha de pagamento Lei 14.973 alíquota INSS patronal'),
    ("jornada-6x1", 'fim escala 6x1 EC 141 regulamentação jornada 42 horas STF'),
    ("salário-mínimo", 'salário mínimo decreto reajuste 2027 valor'),
    ("cide-digital", 'CIDE-Digital PL 6.155 Câmara votação plataformas'),
    ("reforma-tributária", 'reforma tributária regulamentação aprovada Senado Câmara imposto'),
]

# RSS oficiais (tolerados se falharem; filtrados pelos temas abaixo)
OFFICIAL_FEEDS = [
    ("agencia-brasil", "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml"),
    ("senado", "https://www12.senado.leg.br/noticias/feed"),
    ("camara", "https://www.camara.leg.br/noticias/rss/ultimas-noticias"),
]

# Tema -> termos que identificam o assunto na manchete (normalizado)
TOPICS = {
    "cbs-ibs": ["cbs", "ibs", "contribuicao sobre bens", "imposto sobre bens e servicos"],
    "reoneração": ["reoneracao", "desoneracao da folha", "folha de pagamento", "14.973"],
    "jornada-6x1": ["6x1", "escala 6", "ec 141", "jornada de trabalho", "42 horas semanais",
                    "40 horas semanais", "fim da escala"],
    "salário-mínimo": ["salario minimo"],
    "cide-digital": ["cide-digital", "cide digital", "6.155"],
    "reforma-tributária": ["reforma tributaria"],
}

# Ação normativa nova na manchete (sem isso é só comentário/reciclagem)
ACTION = ["aprova", "aprovou", "aprovada", "aprovado", "promulga", "promulgada",
          "sanciona", "sancionada", "publica", "publicada", "fixa", "fixou",
          "define", "definiu", "decreto", "resolucao", "medida provisoria",
          "entra em vigor", "regulamenta", "regulamentacao aprovada",
          "vota", "votacao", "votou", "parecer", "relatorio aprovado",
          "aliquota de", "nova aliquota", "reajuste de", "novo valor",
          "passa a valer", "comeca a valer", "decide", "decidiu", "mantem",
          "derruba", "veto", "vetou", "suspende", "suspendeu", "prorroga",
          "adiamento", "adia", "antecipa"]

EXCLUDE = ["entenda", "o que muda", "o que e", "coluna", "opiniao", "editorial",
           "pode subir", "pode cair", "deve ser", "expectativa", "projecao",
           "simulacao", "calculadora", "e fake", "checamos", "fact-check",
           "futebol", "loteria", "horoscopo", "previsto", "previsao", "quando comeca",
           "quanto sera", "o que falta", "veja o novo valor", "tera novo valor"]

# Baseline: (regex na manchete normalizada, motivo) — já tratado, não acorda.
# Exceções são tratadas antes (percentual novo de CBS vira sinal).
KNOWN = [
    (r"((cbs|aliquota de referencia|contribuicao sobre bens e servicos)"
     r".*(10[.,]5|resolucao (n.? )?61)|10[.,]5.*(cbs|aliquota)|"
     r"aliquota de referencia da cbs|cbs definida)",
     "CBS referência 10,5% 2027 já conhecida (Resolução Senado 61/2026)"),
    (r"(10[.,]4.*ibs|cbs.*10[.,]4)",
     "CBS padrão 10,4% + IBS 0,1% já conhecida"),
    (r"(stf.*(mantem|manteve|manter).*(6x1|cronograma|jornada|42)|"
     r"(6x1|escala).*(entra em vigor|42 horas|duas folgas))",
     "EC 141/2026 42h e STF mantendo cronograma já conhecidos"),
    (r"reoneracao.*(15\s?%.*2027|20\s?%.*2028|lei 14\.973|cronograma)",
     "reoneração 15% 2027 / 20% 2028 já conhecida (Lei 14.973/2024)"),
    (r"cide.*senado.*(aprova|aprovou|texto-base)",
     "CIDE-Digital aprovada no Senado, volta à Câmara: já conhecido"),
    (r"salario minimo.*(1\.621|1621)",
     "salário mínimo R$ 1.621 já conhecido"),
]
# 39,7 = redutor p/ compras públicas da mesma Resolução 61/2026 (Poder360 11/12)
CBS_KNOWN_PCTS = {10.5, 10.4, 0.1, 11.3, 0.05, 39.7}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def fetch_rss(url, ua):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=15) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        if not title or not link:
            continue
        src = it.find("source")
        source = (src.text or "").strip() if src is not None else ""
        try:
            when = parsedate_to_datetime(it.findtext("pubDate") or "")
        except Exception:
            when = None
        items.append({"title": title, "link": link, "source": source,
                      "published": when.isoformat() if when else None})
    return items


def fetch_query(query):
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    items = fetch_rss(url, "Mozilla/5.0 vigia-leis")
    for it in items:
        if not it["source"]:
            it["source"] = "Google News"
    return items


def item_id(item):
    head = norm(item["title"]).rsplit(" - ", 1)[0]
    return hashlib.sha256(head.encode()).hexdigest()[:16]


def classify(item):
    """(classe, motivo, tema): sinal | conhecido | ruido"""
    t = norm(item["title"])
    head = t.rsplit(" - ", 1)[0] if " - " in t else t
    tema = None
    for name, terms in TOPICS.items():
        if any(re.search(r"\b" + re.escape(x) + r"\b", head) for x in terms):
            tema = name
            break
    if not tema:
        return "ruido", "nenhum tema vigiado na manchete", None
    # Percentual novo de CBS/IBS fura o baseline (é exatamente o que importa)
    if tema == "cbs-ibs":
        pcts = {float(p.replace(",", "."))
                for p in re.findall(r"(\d{1,2}[.,]\d{1,2})\s?%", head)}
        novos = pcts - CBS_KNOWN_PCTS
        if novos and any(x in head for x in ("aliquota", "cbs", "ibs")):
            return "sinal", f"CBS/IBS com percentual fora do baseline: {sorted(novos)}", tema
    for pattern, why in KNOWN:
        if re.search(pattern, head):
            return "conhecido", why, tema
    if any(x in head for x in EXCLUDE):
        return "ruido", f"{tema}: explicativo/opinião/projeção", tema
    action = [x for x in ACTION if x in head]
    if not action:
        return "ruido", f"{tema} sem ação normativa nova na manchete", tema
    return "sinal", f"{tema}: {action[0]}", tema


def collect():
    seen, items, errors, fontes = set(), [], [], {}
    jobs = [(f"google-news:{i+1}-{tema}", q) for i, (tema, q) in enumerate(QUERIES)]
    for i, (label, query) in enumerate(jobs):
        if i:
            time.sleep(2)  # Google News limita rajada (HTTP 429)
        try:
            try:
                fetched = fetch_query(query)
            except Exception:
                time.sleep(6)
                fetched = fetch_query(query)
            fontes[label] = len(fetched)
            for it in fetched:
                it["via"] = label
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    items.append(it)
        except Exception as exc:
            fontes[label] = f"erro: {exc}"
            errors.append(f"{label}: {exc}")
    for label, url in OFFICIAL_FEEDS:
        try:
            fetched = fetch_rss(url, "Mozilla/5.0 vigia-leis")
            fontes[f"oficial:{label}"] = len(fetched)
            for it in fetched:
                if not it["source"]:
                    it["source"] = label
                it["via"] = f"oficial:{label}"
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    items.append(it)
        except Exception as exc:
            fontes[f"oficial:{label}"] = f"erro: {exc}"
            errors.append(f"oficial:{label}: {exc}")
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

    items, errors, fontes = collect()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=7)

    classified = []
    for it in items:
        cls, why, tema = classify(it)
        if cls == "sinal" and it["published"]:
            if datetime.fromisoformat(it["published"]) < cutoff:
                cls, why = "antigo", "publicado há mais de 7 dias"
        classified.append({**it, "class": cls, "why": why, "tema": tema})

    counts = {}
    for c in classified:
        counts[c["class"]] = counts.get(c["class"], 0) + 1

    if args.test:
        for cls in ("sinal", "conhecido", "antigo"):
            print(f"\n== {cls.upper()} ({counts.get(cls, 0)}) ==")
            for c in [x for x in classified if x["class"] == cls][:15]:
                print(f"- [{c['published']}] {c['title']}  ({c['why']})")
                print(f"  {c['link']}")
        ok = sum(1 for v in fontes.values() if isinstance(v, int))
        print(f"\nFontes ok: {ok}/{len(fontes)} | itens por fonte: {fontes}")
        print(f"Total coletado (dedupe): {len(classified)} | por classe: {counts}")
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
                    "updated_at": now.isoformat()})
        try:
            os.makedirs(os.path.dirname(LOG), exist_ok=True)
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat()} counts={counts} "
                        f"fresh={len(fresh)} first_run={first_run} "
                        f"errors={errors}\n")
                for c in fresh:
                    f.write(f"  SINAL [{c['tema']}] {c['title']} "
                            f"{c['link']}\n")
        except Exception:
            pass

    payload = {
        "wake": wake,
        "first_run_baseline": first_run,
        "counts": counts,
        "fontes_ok": sum(1 for v in fontes.values() if isinstance(v, int)),
        "fontes_total": len(fontes),
        "fontes": fontes,
        "errors": errors,
        "items": [{k: c[k] for k in
                   ("title", "link", "source", "published", "tema", "why", "via")}
                  for c in fresh[:10]],
    }
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
