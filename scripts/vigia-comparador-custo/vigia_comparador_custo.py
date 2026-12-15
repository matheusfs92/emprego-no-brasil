#!/usr/bin/env python3
"""Vigia do comparador BR x AR x MX + custo de vida (cesta DIEESE / aluguel FipeZAP).

Biblioteca padrão apenas. Fontes:
- RSS do Google News (consultas por indicador/fonte oficial);
- APIs públicas sem chave quando existem: BCB/SGS (IPCA mensal, série 433)
  e IBGE SIDRA é evitado por instabilidade de formato; INEGI exige token e
  DIEESE/FipeZAP/INDEC não oferecem API pública simples -> ficam no RSS.
  A checagem de API guarda o último valor visto; mudança gera sinal.

Uso:
  python3 vigia_comparador_custo.py            # roda; imprime JSON só se houver sinal (silêncio sem sinal)
  python3 vigia_comparador_custo.py --dry-run  # busca, imprime {"wake":..., "sinais":[...]} e NÃO grava estado
  python3 vigia_comparador_custo.py --test     # autoteste offline (sem rede), imprime resultado e sai 0/1
  python3 vigia_comparador_custo.py --estado /caminho/estado.json

Estado: JSON com hashes já vistos (dedupe) e últimos valores de API.
Saída (quando há sinal, ou em --dry-run): {"wake": true|false, "sinais": [...]}
Cada sinal: {"tipo", "titulo", "link", "fonte_consulta", "publicado"}.
Nunca inventa número: sinal é só um aviso para conferir na fonte oficial.
"""
import argparse, hashlib, json, os, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

CONSULTAS = [
    ("inflacao_br", "IPCA IBGE inflação 12 meses"),
    ("inflacao_ar", "INDEC IPC inflación interanual Argentina"),
    ("inflacao_mx", "INEGI INPC inflación anual México"),
    ("desemprego_br", "PNAD Contínua taxa de desocupação IBGE"),
    ("desemprego_ar", "INDEC desocupación EPH Argentina trimestre"),
    ("desemprego_mx", "INEGI ENOE tasa de desocupación México"),
    ("industria_br", "IBGE produção industrial PIM outubro variação"),
    ("industria_ar", "INDEC IPI manufacturero producción industrial"),
    ("industria_mx", "INEGI IMAI actividad industrial México"),
    ("salario_minimo", "salário mínimo 2027 decreto OR salario mínimo Argentina resolución OR salario mínimo México CONASAMI"),
    ("cesta_dieese", "DIEESE cesta básica Porto Alegre"),
    ("aluguel_fipezap", "FipeZAP locação aluguel Porto Alegre novembro"),
]
# Termos que indicam divulgação nova (reduz ruído de matéria velha republicada).
PALAVRAS_SINAL = ("divulg", "public", "fica em", "subiu", "caiu", "registr", "alcanç",
                  "inflac", "inflação", "desocup", "desemprego", "cesta", "aluguel",
                  "produção industrial", "actividad industrial", "salário mínimo",
                  "salario mínimo", "ipca", "ipc", "inpc", "fipezap", "dieese")
APIS = [
    # (nome, url, extrator) -- extrator recebe o JSON decodificado e devolve string comparável
    ("bcb_sgs_ipca_mensal_433",
     "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/1?formato=json",
     lambda d: f"{d[-1].get('data')}={d[-1].get('valor')}" if isinstance(d, list) and d else None),
]

def rss_url(consulta):
    q = urllib.parse.quote(consulta)
    return f"https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"

def buscar(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "vigia-comparador-custo/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def parse_rss(xml_bytes):
    itens = []
    root = ET.fromstring(xml_bytes)
    for item in root.iter("item"):
        def txt(tag):
            el = item.find(tag)
            return (el.text or "").strip() if el is not None and el.text else ""
        titulo, link = txt("title"), txt("link")
        if titulo and link:
            itens.append({"titulo": titulo, "link": link, "publicado": txt("pubDate")})
    return itens

def chave(item):
    base = (item.get("link") or "") + "|" + (item.get("titulo") or "")
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:24]

def relevante(item):
    t = item["titulo"].lower()
    return any(p in t for p in PALAVRAS_SINAL)

def carregar_estado(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            e = json.load(f)
        e.setdefault("vistos", []); e.setdefault("api", {})
        return e
    except (OSError, ValueError):
        return {"vistos": [], "api": {}}

def salvar_estado(caminho, estado):
    estado["atualizado_em"] = datetime.now(timezone.utc).isoformat()
    estado["vistos"] = estado["vistos"][-2000:]  # teto para não crescer sem fim
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=1)
    os.replace(tmp, caminho)

def coletar(estado, buscar_fn=buscar):
    """Devolve (sinais, novo_estado). Não grava nada."""
    vistos = set(estado.get("vistos", []))
    sinais, novos = [], []
    for tipo, consulta in CONSULTAS:
        try:
            itens = parse_rss(buscar_fn(rss_url(consulta)))
        except Exception:
            continue  # fonte fora do ar não derruba o vigia
        for item in itens[:10]:
            k = chave(item)
            if k in vistos or not relevante(item):
                continue
            vistos.add(k); novos.append(k)
            sinais.append({"tipo": tipo, "titulo": item["titulo"], "link": item["link"],
                           "fonte_consulta": consulta, "publicado": item["publicado"]})
    api = dict(estado.get("api", {}))
    for nome, url, extrator in APIS:
        try:
            valor = extrator(json.loads(buscar_fn(url).decode("utf-8")))
        except Exception:
            continue
        if valor and api.get(nome) not in (None, valor):
            sinais.append({"tipo": "api_" + nome, "titulo": f"Novo valor em {nome}: {valor}",
                           "link": url, "fonte_consulta": "API pública", "publicado": ""})
        if valor:
            api[nome] = valor
    novo = {"vistos": list(estado.get("vistos", [])) + novos, "api": api}
    return sinais, novo

def autoteste():
    rss_fake = b"""<?xml version="1.0"?><rss><channel>
      <item><title>IPCA fica em 0,36% em novembro, diz IBGE</title>
      <link>https://exemplo.test/ipca</link><pubDate>Fri, 11 Dec 2026 12:00:00 GMT</pubDate></item>
      <item><title>Receita de bolo de cenoura</title>
      <link>https://exemplo.test/bolo</link><pubDate>Fri, 11 Dec 2026 12:00:00 GMT</pubDate></item>
    </channel></rss>"""
    def fake(url):
        return b'[{"data":"01/11/2026","valor":"0.36"}]' if "bcb.gov.br" in url else rss_fake
    sinais, estado = coletar({"vistos": [], "api": {}}, buscar_fn=fake)
    assert len(sinais) == 1 and sinais[0]["tipo"] in {c[0] for c in CONSULTAS}, sinais
    # dedupe: segunda rodada com o estado gravado não repete sinal
    sinais2, _ = coletar(estado, buscar_fn=fake)
    assert sinais2 == [], sinais2
    # mudança de API gera sinal
    def fake2(url):
        return b'[{"data":"01/12/2026","valor":"0.50"}]' if "bcb.gov.br" in url else rss_fake
    sinais3, _ = coletar(estado, buscar_fn=fake2)
    assert any(s["tipo"].startswith("api_") for s in sinais3), sinais3
    print(json.dumps({"test": "ok", "sinais_primeira_rodada": len(sinais),
                      "dedupe_ok": True, "api_mudanca_ok": True}, ensure_ascii=False))
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--test", action="store_true", help="autoteste offline")
    ap.add_argument("--dry-run", action="store_true", help="não grava estado; sempre imprime o JSON")
    ap.add_argument("--estado", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "estado.json"))
    args = ap.parse_args(argv)
    if args.test:
        return autoteste()
    estado = carregar_estado(args.estado)
    primeira = not estado["vistos"] and not estado["api"]
    sinais, novo = coletar(estado)
    if primeira and not args.dry_run:
        # Primeira rodada só semeia o estado: não acorda com o backlog inteiro.
        # Em --dry-run mostra os sinais para prévia, sem gravar nada.
        sinais = []
    if not args.dry_run:
        salvar_estado(args.estado, novo)
    saida = {"wake": bool(sinais), "sinais": sinais}
    if sinais or args.dry_run:
        print(json.dumps(saida, ensure_ascii=False))
    # sem sinal e sem --dry-run: silêncio (nenhuma saída)
    return 0

if __name__ == "__main__":
    sys.exit(main())
