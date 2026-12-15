#!/usr/bin/env python3
"""Vigia de indicadores do projeto Emprego no Brasil (sem IA, sem login).

Confere fontes públicas e só sinaliza quando sai número NOVO de:
  - Novo CAGED (mês novo)                  -> RSS Google News
  - IPCA/IBGE (mês novo)                   -> API BCB SGS 433/13522 + ibge.json do repo
  - Selic/Copom (decisão nova)             -> API BCB SGS 432 + RSS Google News
  - Inflação Argentina INDEC (mês novo)    -> RSS Google News (es/pt)
  - Saídas fiscais Receita/Poder360        -> RSS Google News
  - Nascimentos/óbitos Registro Civil IBGE -> RSS Google News

Baseline = valores já publicados em dados.json (lido se existir; senão usa
os valores conhecidos embutidos abaixo). Estado (links vistos + assinaturas
de alertas já disparados) fica em ~/hooks/state/vigia-indicadores-state.json,
para não acordar de novo pelo mesmo número. Sem novidade = wake=false
(silêncio total, zero crédito de IA).

Uso:
  vigia_indicadores.py --test     # mostra o que vê hoje, sem gravar estado
  vigia_indicadores.py            # modo hook: grava estado, imprime 1 linha JSON
  vigia_indicadores.py --dry-run  # modo hook sem gravar estado (não consome detecção)

Variáveis de ambiente opcionais: VIGIA_DADOS (caminho do dados.json),
VIGIA_STATE (caminho do arquivo de estado).
Só biblioteca padrão do Python 3.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

HOME = os.path.expanduser("~")
DADOS = os.environ.get("VIGIA_DADOS", os.path.join(HOME, "workspace/site-emprego/dados.json"))
STATE = os.environ.get("VIGIA_STATE", os.path.join(HOME, "hooks/state/vigia-indicadores-state.json"))
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vigia-indicadores.log")
IBGE_JSON_URL = "https://matheusfs92.github.io/emprego-no-brasil/ibge.json"

# Itens RSS só contam se publicados a partir daqui (antes disso já é conhecido:
# Copom 09/12/2026, saídas fiscais até 13/12, Registro Civil 2025 em 09/12).
RSS_CUTOFF = datetime(2026, 12, 15, tzinfo=timezone.utc)
# Mesmo alerta não acorda de novo por 7 dias; se dados.json não for atualizado
# nesse prazo, volta a acordar (lembrete).
SUPPRESS_DAYS = 7

MESES_PT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
            "agosto", "setembro", "outubro", "novembro", "dezembro"]
MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
            "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

# Valores conhecidos em 15/12/2026 (fallback se dados.json não estiver acessível)
BASELINE_FALLBACK = {
    "caged_mes": "2026-10", "caged_saldo": 3271,
    "ipca_mes": "2026-11", "ipca_mensal": 0.36, "ipca_12m": 4.82,
    "selic": 13.75,
    "argentina_mes": "2026-10", "argentina_12m": 33.1,
    "saidas_ano": 2026, "saidas_total": 48131,
    "registro_ano": 2025, "nascimentos": 2447694, "obitos": 1503267,
}

EXPECTATIVA = ["espera", "expectativa", "previs", "proje", "podera", "poderia",
               "podria", "estim", "deve ficar", "deve ser", "daria", "seria",
               "a conocer", "da a conocer", "que numero", "cuanto llegaria",
               "mercado espera", "consenso"]


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 vigia-indicadores"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_json(url):
    return json.loads(fetch(url).decode("utf-8", "replace"))


def rss(query, hl="pt-BR", gl="BR", ceid="BR:pt-419"):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": query, "hl": hl, "gl": gl, "ceid": ceid})
    root = ET.fromstring(fetch(url))
    items = []
    for it in root.findall(".//item"):
        try:
            pub = parsedate_to_datetime(it.findtext("pubDate") or "")
            if pub.tzinfo is None:
                pub = pub.replace(tzinfo=timezone.utc)
        except Exception:
            pub = None
        desc = re.sub(r"<[^>]+>", " ", it.findtext("description") or "")
        items.append({"title": (it.findtext("title") or "").strip(),
                      "link": (it.findtext("link") or "").strip(),
                      "pub": pub, "desc": desc.strip()})
    return items


def next_month(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    m += 1
    if m > 12:
        y, m = y + 1, 1
    return f"{y:04d}-{m:02d}"


def month_label(ym, meses):
    return f"{meses[int(ym[5:7]) - 1]} de {ym[:4]}"


def load_baseline():
    b = dict(BASELINE_FALLBACK)
    try:
        d = json.load(open(DADOS, encoding="utf-8"))
        if d.get("caged", {}).get("mes"):
            b["caged_mes"] = d["caged"]["mes"]
            b["caged_saldo"] = d["caged"].get("saldo", b["caged_saldo"])
        infl = d.get("inflacao_pct_ano", {})
        for k in infl.get("brasil_ipca", {}):
            m = re.match(r"(\d{4})_12_meses_ate_([a-z]{3})", k)
            if m:
                idx = [x[:3] for x in MESES_PT].index(m.group(2)) + 1
                b["ipca_mes"] = f"{m.group(1)}-{idx:02d}"
                b["ipca_12m"] = infl["brasil_ipca"][k]
        for k in infl.get("argentina_ipc_indec", {}):
            m = re.match(r"(\d{4})_12_meses_ate_([a-z]{3})", k)
            if m:
                idx = [x[:3] for x in MESES_PT].index(m.group(2)) + 1
                b["argentina_mes"] = f"{m.group(1)}-{idx:02d}"
                b["argentina_12m"] = infl["argentina_ipc_indec"][k]
        if d.get("cenario_impostos_divida", {}).get("selic_pct"):
            b["selic"] = d["cenario_impostos_divida"]["selic_pct"]
        saidas = d.get("saidas_fiscais", {}).get("declaracoes_por_ano", {})
        if saidas:
            ano = max(saidas, key=lambda a: int(a))
            b["saidas_ano"], b["saidas_total"] = int(ano), saidas[ano]
        nasc = d.get("nascimentos", {}).get("por_ano", {})
        if nasc:
            ano = max(nasc, key=lambda a: int(a))
            b["registro_ano"], b["nascimentos"] = int(ano), nasc[ano]
        ob = d.get("obitos", {}).get("ocorridos_por_ano", {})
        if ob:
            b["obitos"] = ob[max(ob, key=lambda a: int(a))]
    except Exception:
        pass
    return b


def load_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {"seen_links": [], "wakes": {}, "last_check": None}


def save_state(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    state["seen_links"] = state.get("seen_links", [])[-500:]
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    base = load_baseline()
    state = load_state()
    seen = set(state.get("seen_links", []))
    wakes = state.get("wakes", {})
    novidades, obs, erros = [], {}, []

    def alert(indicador, assinatura, detalhe, fonte, link=""):
        last = wakes.get(assinatura)
        if last:
            try:
                if now - datetime.fromisoformat(last) < timedelta(days=SUPPRESS_DAYS):
                    obs.setdefault("suprimidos", []).append(assinatura)
                    return
            except Exception:
                pass
        wakes[assinatura] = now.isoformat()
        novidades.append({"indicador": indicador, "detalhe": detalhe,
                          "fonte": fonte, "link": link})

    def rss_novos(query, hl="pt-BR", gl="BR", ceid="BR:pt-419"):
        out = []
        for it in rss(query, hl, gl, ceid):
            if it["pub"] and it["pub"] >= RSS_CUTOFF and it["link"] not in seen:
                out.append(it)
        return out

    def marca_vistos(items):
        for it in items:
            seen.add(it["link"])

    # ---------- IPCA: BCB SGS 433 (mensal) + 13522 (12 meses) + ibge.json ----------
    try:
        mensal = fetch_json("https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/2?formato=json")
        doze = fetch_json("https://api.bcb.gov.br/dados/serie/bcdata.sgs.13522/dados/ultimos/2?formato=json")
        ult = mensal[-1]
        mes = f"{ult['data'][6:10]}-{ult['data'][3:5]}"
        obs["ipca"] = {"mes": mes, "mensal_pct": float(ult["valor"]),
                       "acumulado_12m_pct": float(doze[-1]["valor"])}
        if mes > base["ipca_mes"]:
            alert("ipca", f"ipca:{mes}",
                  f"IPCA de {month_label(mes, MESES_PT)} saiu: {ult['valor']}% no mês, "
                  f"{doze[-1]['valor']}% em 12 meses (baseline era {base['ipca_mes']}).",
                  "BCB SGS 433/13522")
    except Exception as e:
        erros.append(f"ipca_bcb: {e}")
    try:
        ibge = fetch_json(IBGE_JSON_URL).get("ipca", {})
        obs["ibge_json"] = ibge
        m = re.match(r"(\w+) (\d{4})", norm(ibge.get("periodo", "")))
        if m and m.group(1) in MESES_PT:
            mes = f"{m.group(2)}-{MESES_PT.index(m.group(1)) + 1:02d}"
            if mes > base["ipca_mes"]:
                alert("ipca", f"ipca:{mes}",
                      f"ibge.json do repo já traz IPCA de {ibge.get('periodo')}: "
                      f"{ibge.get('mensal_pct')}% no mês, {ibge.get('acumulado_12m_pct')}% em 12 meses.",
                      "ibge.json (GitHub Actions/SIDRA)", IBGE_JSON_URL)
    except Exception as e:
        erros.append(f"ibge_json: {e}")

    # ---------- Selic: BCB SGS 432 (meta) ----------
    try:
        selic = fetch_json("https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json")
        valor = float(selic[-1]["valor"])
        obs["selic"] = {"meta_pct": valor, "data_serie": selic[-1]["data"]}
        if abs(valor - float(base["selic"])) > 1e-9:
            alert("selic", f"selic:{valor}",
                  f"Meta Selic mudou: {base['selic']}% -> {valor}% (BCB SGS 432).",
                  "BCB SGS 432")
    except Exception as e:
        erros.append(f"selic_bcb: {e}")

    # ---------- Copom: decisão nova mesmo mantendo a taxa (RSS) ----------
    try:
        items = rss_novos("Copom Selic decisão Banco Central mantém OR corta OR eleva OR reduz")
        obs["copom_rss_itens_novos"] = len(items)
        for it in items:
            t = norm(it["title"])
            if ("copom" in t or "selic" in t) and re.search(
                    r"\b(mantem|manteve|corta|cortou|reduz|reduziu|eleva|elevou|sobe|subiu|baixa|baixou)\b", t) \
                    and "%" in it["title"] and not any(x in t for x in EXPECTATIVA):
                alert("copom", f"copom:{it['link']}",
                      f"Decisão nova do Copom na notícia: \"{it['title']}\"",
                      "Google News RSS", it["link"])
        marca_vistos(items)
    except Exception as e:
        erros.append(f"copom_rss: {e}")

    # ---------- Novo CAGED: mês seguinte ao baseline (RSS) ----------
    try:
        prox = next_month(base["caged_mes"])
        nome = MESES_PT[int(prox[5:7]) - 1]
        items = rss_novos(f"Novo CAGED {nome} {prox[:4]} saldo empregos formais")
        obs["caged"] = {"baseline_mes": base["caged_mes"], "procurando": prox,
                        "rss_itens_novos": len(items)}
        for it in items:
            t = norm(it["title"])
            if nome in t and any(k in t for k in ("caged", "emprego", "vaga", "saldo")) \
                    and re.search(r"(\d{1,3}([.,]\d{3})+|\d+[.,]?\d*\s*mil|criou|gerou|fechou|perdeu|saldo)", t) \
                    and not any(x in t for x in EXPECTATIVA):
                alert("caged", f"caged:{prox}",
                      f"CAGED de {month_label(prox, MESES_PT)} parece ter saído: \"{it['title']}\" "
                      f"(baseline {base['caged_mes']}, saldo {base['caged_saldo']}).",
                      "Google News RSS", it["link"])
        marca_vistos(items)
    except Exception as e:
        erros.append(f"caged_rss: {e}")

    # ---------- Argentina INDEC: mês seguinte ao baseline (RSS es + pt) ----------
    try:
        prox = next_month(base["argentina_mes"])
        nome_es = MESES_ES[int(prox[5:7]) - 1]
        nome_pt = MESES_PT[int(prox[5:7]) - 1]
        items = rss_novos(f"INDEC inflación {nome_es} {prox[:4]}", "es-419", "AR", "AR:es-419")
        items += rss_novos(f"inflação Argentina {nome_pt} {prox[:4]} INDEC")
        obs["argentina"] = {"baseline_mes": base["argentina_mes"], "procurando": prox,
                            "rss_itens_novos": len(items)}
        for it in items:
            t = norm(it["title"])
            # exige o número (%) no próprio título: artigo de expectativa não acorda
            if (nome_es in t or nome_pt in t) and re.search(r"\d+[.,]\d+\s*%", it["title"]) \
                    and any(k in t for k in ("inflacion", "inflacao", "ipc", "indec")) \
                    and not any(x in t for x in EXPECTATIVA):
                alert("argentina_indec", f"argentina:{prox}",
                      f"Inflação da Argentina de {month_label(prox, MESES_PT)} (INDEC) parece ter saído: "
                      f"\"{it['title']}\" (baseline {base['argentina_mes']}, 12m {base['argentina_12m']}%).",
                      "Google News RSS", it["link"])
        marca_vistos(items)
    except Exception as e:
        erros.append(f"argentina_rss: {e}")

    # ---------- Saídas fiscais: total maior que o baseline (RSS) ----------
    try:
        items = rss_novos('"saída definitiva" OR "saídas fiscais" Receita Federal declarações')
        obs["saidas_fiscais"] = {"baseline_ano": base["saidas_ano"],
                                 "baseline_total": base["saidas_total"],
                                 "rss_itens_novos": len(items)}
        for it in items:
            t = norm(it["title"] + " " + it["desc"])
            if not any(k in t for k in ("saida definitiva", "saidas fiscais", "saida fiscal")):
                continue
            achou = None
            for num in re.findall(r"\b(\d{1,3}(?:\.\d{3})+)\b", it["title"] + " " + it["desc"]):
                v = int(num.replace(".", ""))
                if base["saidas_total"] < v < 500000:
                    achou = v
                    break
            if achou is None:
                for num in re.findall(r"\b(\d{2,3}(?:[.,]\d)?)\s*mil\b", t):
                    v = int(float(num.replace(",", ".")) * 1000)
                    if v > base["saidas_total"] + 500:
                        achou = v
                        break
            if achou:
                alert("saidas_fiscais", f"saidas:{achou}",
                      f"Saídas fiscais parecem ter número novo (~{achou}, baseline "
                      f"{base['saidas_total']} em {base['saidas_ano']}): \"{it['title']}\"",
                      "Google News RSS", it["link"])
        marca_vistos(items)
    except Exception as e:
        erros.append(f"saidas_rss: {e}")

    # ---------- Registro Civil IBGE: ano novo de nascimentos/óbitos (RSS) ----------
    try:
        ano_novo = base["registro_ano"] + 1
        items = rss_novos(f"IBGE registro civil nascimentos óbitos {ano_novo}")
        obs["registro_civil"] = {"baseline_ano": base["registro_ano"],
                                 "procurando": ano_novo, "rss_itens_novos": len(items)}
        for it in items:
            t = norm(it["title"])
            if str(ano_novo) in t and any(k in t for k in ("nascimento", "obito", "morte", "registro civil")) \
                    and any(k in t for k in ("ibge", "registro civil")):
                alert("registro_civil", f"registro:{ano_novo}",
                      f"Estatísticas do Registro Civil {ano_novo} parecem ter saído: \"{it['title']}\" "
                      f"(baseline {base['registro_ano']}: {base['nascimentos']} nascimentos, "
                      f"{base['obitos']} óbitos).",
                      "Google News RSS", it["link"])
        marca_vistos(items)
    except Exception as e:
        erros.append(f"registro_rss: {e}")

    resultado = {
        "wake": bool(novidades),
        "checked_at": now.isoformat(),
        "baseline": base,
        "observacoes": obs,
        "novidades": novidades,
        "erros": erros,
    }

    if not (args.test or args.dry_run):
        state["seen_links"] = sorted(seen)
        state["wakes"] = wakes
        state["last_check"] = now.isoformat()
        save_state(state)
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps({"checked_at": now.isoformat(), "wake": resultado["wake"],
                                    "novidades": [n["indicador"] for n in novidades],
                                    "erros": erros}, ensure_ascii=False) + "\n")
        except Exception:
            pass

    if args.test:
        print(json.dumps(resultado, ensure_ascii=False, indent=1))
    else:
        print(json.dumps(resultado, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
