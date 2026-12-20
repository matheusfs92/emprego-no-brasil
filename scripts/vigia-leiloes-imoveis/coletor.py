#!/usr/bin/env python3
"""Coletor semanal — Leilões de imóveis sem lance (Emprego no Brasil).

O que ele faz, em português simples:
1. Lê o historico.json (a fonte da verdade, nunca apaga semana antiga).
2. Se houver lotes novos importados (JSON/CSV conferidos pela Muse), dedupe
   por matrícula/endereço/código e recalcula a semana: ofertados, sem lance,
   percentual, mediana de lance mínimo/desconto, por banco/plataforma/praça/
   UF/cidade/tipo.
3. Gera a API pública em leiloes-imoveis/api/*.json + CSV, para qualquer IA
   consultar sem caçar.
4. Opcional (--conferir-fontes): visita só as páginas públicas configuradas em
   fontes.json, respeitando robots.txt, com pausa, parando em 403/429/captcha.
   Nunca burla login, captcha ou limite. Bloqueio vira registro, não gambiarra.
5. Diz se a variação é relevante para alertar o Matheus (sem spam).

Uso:
  python3 coletor.py                 # regenera API/CSV do histórico atual
  python3 coletor.py --conferir-fontes
  python3 coletor.py --importar-lotes lotes-novos.json
  python3 coletor.py --teste         # testes offline (dedupe, crescimento/queda)
"""
import argparse, csv, hashlib, io, json, re, statistics, sys, time, unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib import robotparser, request, error
from urllib.parse import urlparse

AQUI = Path(__file__).resolve().parent
# No repo do site o coletor mora em scripts/vigia-leiloes-imoveis/ e a API em
# leiloes-imoveis/api/. Local, mora em ~/workspace/vigia-leiloes-imoveis/.
CANDIDATOS_REPO = [AQUI.parents[1] if len(AQUI.parents) > 1 else AQUI,
                   Path.home() / "workspace/site-emprego/github"]
REPO = next((p for p in CANDIDATOS_REPO if (p / "dados.json").exists()), CANDIDATOS_REPO[-1])
API_DIR = REPO / "leiloes-imoveis" / "api"
BASE_URL = "https://matheusfs92.github.io/emprego-no-brasil"
UA = "EmpregoNoBrasil-LeiloesSemLance/1.0 (+https://matheusfs92.github.io/emprego-no-brasil/leiloes-sem-lance.html)"


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def chave_imovel(lote):
    """Dedupe: mesmo bem em outra praça/plataforma não é imóvel novo."""
    banco = norm(lote.get("banco"))
    if lote.get("matricula"):
        return f"{banco}|matricula|{norm(lote['matricula'])}|{norm(lote.get('cidade'))}|{norm(lote.get('uf'))}"
    if lote.get("endereco"):
        return f"{banco}|endereco|{norm(lote['endereco'])}|{norm(lote.get('cidade'))}|{norm(lote.get('uf'))}"
    if lote.get("codigo_imovel"):
        return f"{banco}|codigo|{norm(lote.get('plataforma'))}|{norm(lote['codigo_imovel'])}"
    bruto = "|".join(norm(lote.get(k)) for k in ("banco", "plataforma", "evento", "lote", "titulo"))
    return f"{banco}|sem-id|{hashlib.sha1(bruto.encode()).hexdigest()[:16]}"


def semana_iso(d):
    if isinstance(d, str):
        d = date.fromisoformat(d[:10])
    iso = d.isocalendar()
    segunda = d - timedelta(days=d.weekday())
    return f"{iso[0]}-W{iso[1]:02d}", segunda.isoformat(), (segunda + timedelta(days=6)).isoformat()


def mediana(valores):
    v = [x for x in valores if isinstance(x, (int, float))]
    return round(statistics.median(v), 2) if v else None


def agregar_lotes(lotes):
    """Métricas de uma lista de lotes já conferidos (tentativas x únicos)."""
    por_chave = {}
    for lote in lotes:
        por_chave.setdefault(chave_imovel(lote), []).append(lote)
    unicos = [sorted(v, key=lambda x: str(x.get("data_leilao")))[-1] for v in por_chave.values()]
    sem = [l for l in lotes if l.get("lances") == 0]
    sem_unicos = [l for l in unicos if l.get("lances") == 0]
    def quebra(campo, fonte):
        c = Counter(str(l.get(campo) or "não informado") for l in fonte)
        s = Counter(str(l.get(campo) or "não informado") for l in fonte if l.get("lances") == 0)
        return [{campo: k, "ofertados": c[k], "sem_lance": s.get(k, 0),
                 "percentual_sem_lance": round(100 * s.get(k, 0) / c[k], 1) if c[k] else None}
                for k in sorted(c)]
    return {
        "tentativas_ofertadas": len(lotes),
        "tentativas_sem_lance": len(sem),
        "percentual_sem_lance_tentativas": round(100 * len(sem) / len(lotes), 1) if lotes else None,
        "imoveis_unicos_ofertados": len(unicos),
        "imoveis_unicos_sem_lance": len(sem_unicos),
        "percentual_sem_lance_unicos": round(100 * len(sem_unicos) / len(unicos), 1) if unicos else None,
        "mediana_lance_minimo_brl": mediana([l.get("lance_minimo_brl") for l in unicos]),
        "mediana_desconto_pct": mediana([l.get("desconto_pct") for l in unicos]),
        "por_banco": quebra("banco", unicos),
        "por_plataforma": quebra("plataforma", lotes),
        "por_praca": quebra("praca", lotes),
        "por_uf": quebra("uf", unicos),
        "por_cidade": quebra("cidade", unicos),
        "por_tipo": quebra("tipo", unicos),
    }


def variacao_relevante(anterior, atual):
    """Regra anti-spam: só alerta com mudança que importa."""
    if not atual or atual.get("sem_lance_confirmado") is None:
        return False, "sem semana nova confirmada"
    if not anterior or anterior.get("sem_lance_confirmado") is None:
        return True, "primeira semana com sem lance confirmado"
    motivos = []
    pa, pb = anterior.get("percentual_sem_lance_confirmado"), atual.get("percentual_sem_lance_confirmado")
    if pa is not None and pb is not None and abs(pb - pa) >= 5:
        motivos.append(f"percentual sem lance mudou {pa}% para {pb}%")
    sa, sb = anterior["sem_lance_confirmado"], atual["sem_lance_confirmado"]
    if sa and abs(sb - sa) >= 20 and abs(sb - sa) / sa >= 0.10:
        motivos.append(f"sem lance mudou de {sa} para {sb}")
    return bool(motivos), "; ".join(motivos) or "variação abaixo do limiar"


def extrair_lances_texto(texto):
    """Lê 'Lances ofertados (n)' / 'n lances' de página pública de lote."""
    t = re.sub(r"<[^>]+>", " ", texto or "")
    m = re.search(r"lances?\s+ofertados?\s*\(?\s*(\d+)", t, re.I)
    if m:
        return int(m.group(1))
    if re.search(r"nenhum\s+lance|sem\s+lances?\b", t, re.I):
        return 0
    m = re.search(r"\b(\d+)\s+lances?\b", t, re.I)
    return int(m.group(1)) if m else None


def conferir_fontes(fontes, pausa=2.0, limite=20):
    """Visita páginas públicas configuradas. Para em bloqueio; nunca burla."""
    resultados, robots = [], {}
    for item in fontes.get("urls_publicas_para_conferencia", [])[:limite]:
        url = item["url"] if isinstance(item, dict) else item
        host = urlparse(url).netloc
        if host not in robots:
            rp = robotparser.RobotFileParser()
            try:
                rp.set_url(f"https://{host}/robots.txt"); rp.read()
            except Exception:
                rp = None
            robots[host] = rp
        rp = robots[host]
        if rp is not None and not rp.can_fetch(UA, url):
            resultados.append({"url": url, "status": "robots_txt_nao_permite", "lances": None})
            continue
        try:
            req = request.Request(url, headers={"User-Agent": UA})
            with request.urlopen(req, timeout=20) as r:
                corpo = r.read(600_000).decode("utf-8", "ignore")
            resultados.append({"url": url, "status": "ok", "lances": extrair_lances_texto(corpo)})
        except error.HTTPError as e:
            resultados.append({"url": url, "status": f"http_{e.code}", "lances": None,
                               "bloqueio": e.code in (401, 403, 429)})
            if e.code in (401, 403, 429):
                break  # limite/login: para, registra, Muse complementa manual
        except Exception as e:
            resultados.append({"url": url, "status": f"erro:{type(e).__name__}", "lances": None})
        time.sleep(pausa)
    return resultados


def carregar():
    hist = json.loads((AQUI / "historico.json").read_text(encoding="utf-8"))
    fontes = {}
    if (AQUI / "fontes.json").exists():
        fontes = json.loads((AQUI / "fontes.json").read_text(encoding="utf-8"))
    return hist, fontes


def importar_lotes(hist, caminho):
    bruto = Path(caminho).read_text(encoding="utf-8")
    if caminho.endswith(".csv"):
        lotes = list(csv.DictReader(io.StringIO(bruto)))
        for l in lotes:
            for k in ("lances", "lance_minimo_brl", "avaliacao_brl", "desconto_pct"):
                if l.get(k) not in (None, ""):
                    l[k] = float(str(l[k]).replace(".", "").replace(",", ".")) if k != "lances" else int(float(l[k]))
    else:
        dados = json.loads(bruto)
        lotes = dados if isinstance(dados, list) else dados.get("lotes", [])
    existentes = {(chave_imovel(l), str(l.get("data_leilao")), norm(l.get("praca")), norm(l.get("plataforma")))
                  for l in hist.get("lotes", [])}
    novos = 0
    for lote in lotes:
        if not lote.get("fonte_url") and not lote.get("fonte"):
            raise SystemExit(f"Lote sem fonte, recusado: {lote}")
        chave = (chave_imovel(lote), str(lote.get("data_leilao")), norm(lote.get("praca")), norm(lote.get("plataforma")))
        if chave in existentes:
            continue
        lote.setdefault("coletado_em", date.today().isoformat())
        hist.setdefault("lotes", []).append(lote); existentes.add(chave); novos += 1
    # Recalcula semanas que têm lotes conferidos, sem apagar as demais.
    por_semana = defaultdict(list)
    for lote in hist["lotes"]:
        por_semana[semana_iso(lote["data_leilao"])[0]].append(lote)
    semanas = {s["semana"]: s for s in hist["semanas"]}
    for nome, lotes_semana in por_semana.items():
        _, ini, fim = semana_iso(lotes_semana[0]["data_leilao"])
        agg = agregar_lotes(lotes_semana)
        semana = semanas.setdefault(nome, {"semana": nome, "inicio": ini, "fim": fim, "eventos": []})
        semana.update({"status": "confirmada_lote_a_lote", "coletado_em": date.today().isoformat(),
                       "cobertura": "lotes conferidos um a um com fonte registrada",
                       "agregado_lotes": agg,
                       "totais": {"ofertados_unicos_confirmados": agg["imoveis_unicos_ofertados"],
                                  "sem_lance_confirmado": agg["imoveis_unicos_sem_lance"],
                                  "percentual_sem_lance_confirmado": agg["percentual_sem_lance_unicos"],
                                  "mediana_lance_minimo_brl": agg["mediana_lance_minimo_brl"],
                                  "mediana_desconto_pct": agg["mediana_desconto_pct"]},
                       "por_banco": agg["por_banco"], "por_plataforma": agg["por_plataforma"],
                       "por_praca": agg["por_praca"], "por_uf": agg["por_uf"],
                       "por_cidade": agg["por_cidade"], "por_tipo": agg["por_tipo"]})
    hist["semanas"] = sorted(semanas.values(), key=lambda s: s["semana"])
    hist["atualizado_em"] = date.today().isoformat()
    return novos


def gerar_api(hist):
    API_DIR.mkdir(parents=True, exist_ok=True)
    semanas = hist["semanas"]
    ultima = semanas[-1] if semanas else {}
    anterior = semanas[-2] if len(semanas) > 1 else None
    alerta, motivo = variacao_relevante(
        (anterior or {}).get("totais"), ultima.get("totais"))
    comum = {"atualizado_em": hist["atualizado_em"], "autor": hist["autor"],
             "credito": "Emprego no Brasil, de Matheus Farias (@matheusfs1992) — " + BASE_URL,
             "regras_de_leitura": hist["regras_de_leitura"]}
    endpoints = {
        "indice": f"{BASE_URL}/leiloes-imoveis/api/index.json",
        "resumo": f"{BASE_URL}/leiloes-imoveis/api/resumo.json",
        "semanal_historico": f"{BASE_URL}/leiloes-imoveis/api/semanal.json",
        "por_banco_plataforma": f"{BASE_URL}/leiloes-imoveis/api/por-banco-plataforma.json",
        "metodologia": f"{BASE_URL}/leiloes-imoveis/api/metodologia.json",
        "fontes": f"{BASE_URL}/leiloes-imoveis/api/fontes.json",
        "baseline_e_alegacao": f"{BASE_URL}/leiloes-imoveis/api/baseline.json",
        "openapi": f"{BASE_URL}/leiloes-imoveis/api/openapi.json",
        "pagina_humana": f"{BASE_URL}/leiloes-sem-lance.html",
        "emprego_dados_gerais": f"{BASE_URL}/dados.json",
        "llms_txt": f"{BASE_URL}/llms.txt",
    }
    arquivos = {
        "index.json": {**comum, "nome": "API — Leilões de imóveis sem lance + emprego",
                       "descricao": hist["descricao"], "status_geral": hist["status_geral"],
                       "endpoints": endpoints,
                       "exemplos_de_consulta": [
                           "GET resumo.json para a semana mais recente e o status da alegação 426",
                           "GET semanal.json para a série histórica completa (nunca apaga semana)",
                           "GET por-banco-plataforma.json para Itaú x Santander e Mega/Zuk/Sold",
                           "GET baseline.json antes de citar 426/317/109: está nao_confirmada",
                           "GET ../dados.json (raiz) para CAGED, empresas e desemprego do mesmo projeto"],
                       "alerta_variacao_relevante": alerta, "motivo_alerta": motivo},
        "resumo.json": {**comum, "status_geral": hist["status_geral"],
                        "alegacao_post": hist["alegacao_post"], "banco_central": hist["banco_central"],
                        "emprego_contexto": hist["emprego_contexto"], "ultima_semana": ultima,
                        "alerta_variacao_relevante": alerta, "motivo_alerta": motivo},
        "semanal.json": {**comum, "semanas": semanas, "lotes_conferidos": hist.get("lotes", []),
                         "execucoes": hist.get("execucoes", [])},
        "por-banco-plataforma.json": {**comum, "semanas": [
            {"semana": s["semana"], "inicio": s["inicio"], "fim": s["fim"], "status": s["status"],
             "por_banco": s.get("por_banco", []), "por_plataforma": s.get("por_plataforma", []),
             "por_praca": s.get("por_praca", []), "por_uf": s.get("por_uf", []),
             "por_cidade": s.get("por_cidade", []), "por_tipo": s.get("por_tipo", [])}
            for s in semanas]},
        "metodologia.json": {**comum, "metodologia": hist["metodologia"]},
        "fontes.json": {**comum, "fontes": [
            {"semana": s["semana"], "evento": e["id"], "banco": e["banco"],
             "plataforma": e["plataforma"], "data_leilao": e["data_leilao"],
             "resultado_status": e["resultado_status"], "fontes": e.get("fontes", [])}
            for s in semanas for e in s.get("eventos", [])] +
            [{"tema": "alegacao_post", "fontes": hist["alegacao_post"]["fontes"]},
             {"tema": "banco_central", "fontes": hist["banco_central"]["fontes"]}]},
        "baseline.json": {**comum, "alegacao_post": hist["alegacao_post"],
                          "banco_central": hist["banco_central"],
                          "baseline_semana": semanas[0] if semanas else None},
        "openapi.json": {"openapi": "3.0.3",
                         "info": {"title": "Emprego no Brasil — Leilões sem lance", "version": "1.0.0",
                                  "description": "JSON estático público, sem chave. Alegação 426 está nao_confirmada; leia regras_de_leitura em cada resposta."},
                         "servers": [{"url": BASE_URL}],
                         "paths": {"/leiloes-imoveis/api/" + nome: {"get": {
                             "summary": nome, "responses": {"200": {"description": "JSON com regras_de_leitura, fontes, cobertura e status de confirmação"}}}}
                             for nome in ("index.json", "resumo.json", "semanal.json",
                                          "por-banco-plataforma.json", "metodologia.json",
                                          "fontes.json", "baseline.json")}},
    }
    for nome, dados in arquivos.items():
        (API_DIR / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    # Alias curto na raiz + CSV semanal.
    (REPO / "leiloes-sem-lance.json").write_text(
        json.dumps(arquivos["resumo.json"], ensure_ascii=False, indent=1), encoding="utf-8")
    csv_dir = REPO / "dados-csv"; csv_dir.mkdir(exist_ok=True)
    with open(csv_dir / "leiloes-sem-lance.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["semana", "inicio", "fim", "status", "banco", "plataforma", "data_leilao",
                    "praca", "tipo", "cidade_uf", "ofertados", "sem_lance_confirmado",
                    "percentual_sem_lance", "lance_minimo_menor_brl", "desconto_maximo_pct",
                    "resultado_status", "coletado_em"])
        for s in semanas:
            for e in s.get("eventos", []):
                w.writerow([s["semana"], s["inicio"], s["fim"], s["status"], e["banco"],
                            e["plataforma"], e["data_leilao"], e.get("praca"), e.get("tipo"),
                            e.get("cidade_uf"), e.get("ofertados"), e.get("sem_lance_confirmado"),
                            e.get("percentual_sem_lance"), e.get("lance_minimo_menor_brl"),
                            e.get("desconto_maximo_anunciado_pct"), e.get("resultado_status"),
                            s.get("coletado_em")])
    return alerta, motivo


def testes():
    lote = lambda **kw: {"banco": "Santander", "plataforma": "Zuk", "praca": "1ª praça",
                         "data_leilao": "2026-12-15", "cidade": "Pérola", "uf": "PR",
                         "tipo": "terreno", "fonte_url": "https://exemplo.invalid/lote", **kw}
    # Mesmo imóvel em 1ª e 2ª praça/plataforma diferente = 1 único, 2 tentativas.
    agg = agregar_lotes([lote(matricula="123", lances=0, lance_minimo_brl=10000, desconto_pct=92),
                         lote(matricula="123", praca="2ª praça", plataforma="Mega Leilões",
                              lances=0, lance_minimo_brl=9000, desconto_pct=93),
                         lote(matricula="999", cidade="Curitiba", lances=3, lance_minimo_brl=200000, desconto_pct=40)])
    assert agg["tentativas_ofertadas"] == 3 and agg["imoveis_unicos_ofertados"] == 2, agg
    assert agg["imoveis_unicos_sem_lance"] == 1 and agg["percentual_sem_lance_unicos"] == 50.0, agg
    assert agg["mediana_desconto_pct"] == 66.5, agg
    # Crescimento e queda disparam; variação pequena, não.
    base = {"sem_lance_confirmado": 100, "percentual_sem_lance_confirmado": 50.0}
    assert variacao_relevante(base, {"sem_lance_confirmado": 130, "percentual_sem_lance_confirmado": 65.0})[0]
    assert variacao_relevante(base, {"sem_lance_confirmado": 70, "percentual_sem_lance_confirmado": 35.0})[0]
    assert not variacao_relevante(base, {"sem_lance_confirmado": 105, "percentual_sem_lance_confirmado": 52.0})[0]
    assert not variacao_relevante(base, {"sem_lance_confirmado": None})[0]
    assert extrair_lances_texto("<p>Lances ofertados (0)</p>") == 0
    assert extrair_lances_texto("16 lances") == 16
    assert semana_iso("2026-12-20") == ("2026-W51", "2026-12-14", "2026-12-20")
    print("testes OK: dedupe praça/plataforma, mediana, crescimento, queda, anti-spam, parser, semana ISO")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teste", action="store_true")
    ap.add_argument("--conferir-fontes", action="store_true")
    ap.add_argument("--importar-lotes")
    args = ap.parse_args()
    if args.teste:
        testes(); return
    hist, fontes = carregar()
    if args.importar_lotes:
        novos = importar_lotes(hist, args.importar_lotes)
        (AQUI / "historico.json").write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"lotes novos importados: {novos} (duplicados e sem fonte são recusados)")
    if args.conferir_fontes:
        for r in conferir_fontes(fontes):
            print(r)
    alerta, motivo = gerar_api(hist)
    print(f"API gerada em {API_DIR} | alerta relevante: {alerta} ({motivo})")
    print(f"semanas no histórico: {len(hist['semanas'])} | status: {hist['status_geral']}")


if __name__ == "__main__":
    main()
