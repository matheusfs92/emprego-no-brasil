#!/usr/bin/env python3
"""Vigia da concorrência dos importados (sem IA, sem login).

Busca RSS público do Google News por casos em que importação/concorrência
estrangeira pressiona a indústria brasileira (importação disparando, dumping,
imposto que favorece o produto importado pronto, fábrica brasileira parando),
filtra por palavras-chave, compara com os casos já na seção
`concorrencia_importados` do dados.json e com o estado de itens já vistos, e
só sinaliza itens NOVOS relevantes. Feito para rodar como hook (2x ao dia):
o wrapper bash lê a última linha JSON deste script e decide silent/wake.
Sinal novo NÃO publica nada: acorda o agente para confirmar com fonte e pedir
autorização ao Matheus antes de entrar caso novo na seção.

Uso:
  vigia_importados.py --test    # mostra classificação, sem gravar estado
  vigia_importados.py           # modo hook: grava estado; 1ª execução semeia
  vigia_importados.py --dry-run # modo hook sem gravar estado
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
DADOS = os.path.join(HOME, "workspace/site-emprego/dados.json")
STATE = os.path.join(HOME, "hooks/state/vigia-importados-state.json")
LOG = os.path.join(HOME, "workspace/vigia-importados/vigia-importados.log")
JANELA_DIAS = 7  # só sinaliza notícia recente; o resto é baseline

# Consultas ao Google News (importação/dumping pressionando indústria daqui).
# Adicione consulta aqui para cobrir setor que escapou; teste com --test.
QUERIES = [
    '"importação" China fábrica Brasil demissões',
    '"produto importado" "indústria nacional" fábrica Brasil',
    '"concorrência chinesa" fábrica Brasil fechamento OR demissões',
    '"dumping" indústria brasileira fábrica Brasil',
    '"imposto de importação" indústria fábrica Brasil tarifa',
    '"importações" disparam indústria brasileira produção',
    '"antidumping" Brasil indústria fábrica',
    '"produto chinês" mercado brasileiro indústria fábrica',
    '"importado" "fecha fábrica" OR "paralisa produção" Brasil',
    '"Camex" tarifa importação indústria Brasil',
]

# Precisa ter tema de importação/concorrência estrangeira...
TEMA = ["importacao", "importacoes", "importado", "importados", "importada",
        "dumping", "antidumping", "concorrencia chinesa", "produto chines",
        "china", "chines", "chinesa", "tarifa", "camex", "estrangeiro",
        "estrangeira"]
# ...e impacto na indústria/emprego daqui.
IMPACTO = ["fabrica", "industria", "producao", "demissoes", "demite",
           "fechamento", "fecha", "paralisa", "paralisacao", "empregos",
           "trabalhadores", "vagas", "mercado brasileiro", "nacional"]
# Ruído conhecido.
EXCLUDE = ["futebol", "tecnico", "treinador", "jogador", "clube", "novela",
           "reality", "bbb", "concurso", "bolsa", "dolar fecha", "ibovespa",
           "e fake", "e falso", "checamos", "fact-check", "boato",
           "inaugura", "novo investimento", "vai investir", "abre vagas",
           "esta contratando"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def known_cases():
    """Empresas/setores já na seção concorrencia_importados do dados.json."""
    names = []
    try:
        with open(DADOS, encoding="utf-8") as f:
            data = json.load(f)
        for c in data.get("concorrencia_importados", {}).get("casos", []):
            for raw in (c.get("empresa", ""), c.get("setor", "")):
                for part in re.split(r"[/()]", raw):
                    p = norm(part)
                    if len(p) >= 4:
                        names.append(p)
    except Exception as exc:
        print(f"aviso: não li {DADOS}: {exc}", file=sys.stderr)
    return sorted(set(names))


def fetch(query):
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 vigia-importados"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = it.findtext("pubDate") or ""
        src = it.find("source")
        source = (src.text or "").strip() if src is not None else ""
        try:
            when = parsedate_to_datetime(pub)
        except Exception:
            when = None
        items.append({"title": title, "link": link, "source": source,
                      "published": when.isoformat() if when else None,
                      "query": query})
    return items


def classify(item, known):
    """Retorna (classe, motivo): novo | conhecido | ruido | antigo"""
    t = norm(item["title"])
    head = t.rsplit(" - ", 1)[0] if " - " in t else t
    if any(x in head for x in EXCLUDE):
        return "ruido", "termo excluído"
    if not any(x in head for x in TEMA):
        return "ruido", "sem tema de importação/concorrência"
    if not any(x in head for x in IMPACTO):
        return "ruido", "sem impacto na indústria/emprego"
    for name in known:
        if re.search(r"\b" + re.escape(name) + r"\b", head):
            return "conhecido", f"já está na seção: {name}"
    return "novo", "importação/concorrência + impacto, fora da seção"


def item_id(item):
    head = norm(item["title"]).rsplit(" - ", 1)[0]
    return hashlib.sha256(head.encode()).hexdigest()[:16]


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


def collect():
    seen, items, errors = set(), [], []
    for i, q in enumerate(QUERIES):
        if i:
            time.sleep(2)  # Google News limita rajada (HTTP 429)
        try:
            for it in fetch(q):
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    items.append(it)
        except Exception as exc:
            errors.append(f"{q}: {exc}")
    return items, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    known = known_cases()
    items, errors = collect()
    cutoff = datetime.now(timezone.utc) - timedelta(days=JANELA_DIAS)
    counts, novos = {}, []
    for it in items:
        classe, motivo = classify(it, known)
        if classe == "novo":
            pub = it.get("published")
            try:
                when = datetime.fromisoformat(pub) if pub else None
            except Exception:
                when = None
            if when is not None and when < cutoff:
                classe, motivo = "antigo", f"fora da janela de {JANELA_DIAS} dias"
        it["classe"], it["motivo"] = classe, motivo
        counts[classe] = counts.get(classe, 0) + 1
        if classe == "novo":
            novos.append(it)

    if args.test:
        for it in items:
            if it["classe"] in ("novo", "conhecido"):
                print(f"[{it['classe']}] {it['title']} ({it['motivo']})")
        print(f"\nTotal coletado: {len(items)} | por classe: {counts} | "
              f"erros: {errors}")
        return

    state = load_state()
    first_run = state is None
    seen_ids = set(state.get("seen", [])) if state else set()
    fresh = [it for it in novos if it["id"] not in seen_ids]
    # primeira execução só semeia a baseline, sem acordar ninguém
    wake = bool(fresh) and not first_run
    if not args.dry_run:
        save_state({"seen": sorted(seen_ids | {it["id"] for it in items}),
                    "updated_at": datetime.now(timezone.utc).isoformat()})
    out = {"wake": wake, "first_run": first_run, "counts": counts,
           "fresh": [{k: it[k] for k in ("title", "link", "source",
                                          "published", "motivo")}
                     for it in fresh],
           "errors": errors}
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": datetime.now(timezone.utc).isoformat(),
                            **out}, ensure_ascii=False) + "\n")
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
