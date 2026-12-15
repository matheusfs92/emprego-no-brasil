#!/usr/bin/env python3
"""Coletor de sinais de vagas (indústria/ofício) — São Leopoldo e Vale do Sinos.

Somente biblioteca padrão. Busca RSS/Atom e páginas públicas configuráveis,
filtra por cidade + termos de indústria/ofício, deduplica por estado JSON e
imprime {"wake": bool, "sinais": [...]} para um agente conferir ANTES de
publicar qualquer lista nova. Sem sinal novo: {"wake": false, "sinais": []}
(silêncio — nada a publicar). Nunca publica nada sozinho.

Uso:
  python3 coletor_vagas.py --test
  python3 coletor_vagas.py --dry-run [--config fontes.json] [--estado estado.json]
  python3 coletor_vagas.py [--config fontes.json] [--estado estado.json]

Config (JSON): {"fontes": [{"nome": "...", "url": "https://...", "tipo": "rss"|"html"}],
                "cidades": [...], "termos": [...]}  (cidades/termos opcionais)
Sem --config, usa FONTES_PADRAO abaixo.
"""
import argparse, hashlib, html, json, re, sys, unicodedata
import urllib.request, urllib.error
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

CIDADES = ["sao leopoldo", "novo hamburgo", "sapucaia do sul", "esteio",
           "canoas", "campo bom", "sapiranga", "ivoti", "estancia velha"]
TERMOS = ["auxiliar de producao", "operador de producao", "operador de maquina",
          "soldador", "mecanico", "eletricista industrial", "auxiliar de manutencao",
          "pintor industrial", "caldeireiro", "usinagem", "linha de producao",
          "feirao de empregos", "vagas de emprego", "sine"]
# Páginas públicas conferidas em 2026-12-15 (notícias FGTAS/Sine). Troque/adicione
# feeds RSS de prefeituras e páginas de vagas no --config; nenhum feed foi inventado.
FONTES_PADRAO = [
    {"nome": "FGTAS/Sine — vagas RS", "tipo": "html",
     "url": "https://www.fgtas.rs.gov.br/agencias-fgtas-sine-oferece-mais-de-5-mil-vagas-de-emprego-no-rs"},
]

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()

def item_id(url, titulo):
    return hashlib.sha1((norm(url) + "|" + norm(titulo)).encode()).hexdigest()[:16]

def relevante(texto, cidades, termos):
    t = norm(texto)
    return any(c in t for c in cidades) and any(x in t for x in termos)

def baixar(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "coletor-vagas/1.0 (uso pessoal; contato via site)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")

def parse_rss(xml_text, fonte):
    itens = []
    root = ET.fromstring(xml_text)
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1] in ("item", "entry"):
            d = {}
            for ch in el:
                tag = ch.tag.rsplit("}", 1)[-1]
                if tag == "link":
                    d["url"] = ch.get("href") or (ch.text or "").strip()
                elif tag in ("title", "description", "summary", "pubDate", "published", "updated"):
                    d[tag] = re.sub(r"<[^>]+>", " ", html.unescape(ch.text or "")).strip()
            if d.get("url") and d.get("title"):
                itens.append({"titulo": d["title"], "url": d["url"], "fonte": fonte,
                              "resumo": (d.get("description") or d.get("summary") or "")[:300],
                              "publicado_em": d.get("pubDate") or d.get("published") or d.get("updated") or ""})
    return itens

class Links(HTMLParser):
    def __init__(self, base):
        super().__init__(); self.base, self.itens, self._href, self._txt = base, [], None, []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href"); self._txt = []
    def handle_data(self, data):
        if self._href is not None: self._txt.append(data)
    def handle_endtag(self, tag):
        if tag == "a" and self._href:
            titulo = " ".join("".join(self._txt).split())
            if len(titulo) >= 12:
                self.itens.append({"titulo": titulo, "url": urljoin(self.base, self._href)})
            self._href = None

def parse_html(pagina, fonte, base_url):
    p = Links(base_url); p.feed(pagina)
    vistos, out = set(), []
    for i in p.itens:
        if i["url"] not in vistos:
            vistos.add(i["url"]); out.append({**i, "fonte": fonte, "resumo": "", "publicado_em": ""})
    return out

def coletar(config, buscar=baixar):
    cidades = [norm(c) for c in config.get("cidades", CIDADES)]
    termos = [norm(t) for t in config.get("termos", TERMOS)]
    achados, erros = [], []
    for f in config.get("fontes", FONTES_PADRAO):
        try:
            bruto = buscar(f["url"])
            itens = parse_rss(bruto, f["nome"]) if f.get("tipo") == "rss" else parse_html(bruto, f["nome"], f["url"])
        except Exception as e:  # fonte fora do ar não derruba a coleta
            erros.append({"fonte": f.get("nome", f.get("url", "?")), "erro": str(e)[:200]}); continue
        for i in itens:
            if relevante(i["titulo"] + " " + i["resumo"] + " " + i["url"], cidades, termos):
                achados.append({**i, "id": item_id(i["url"], i["titulo"])})
    # dedupe dentro da própria coleta (mesma vaga em vários agregadores: mesmo título+cidade)
    unicos, chaves = [], set()
    for i in achados:
        k = norm(i["titulo"])[:80]
        if k not in chaves:
            chaves.add(k); unicos.append(i)
    return unicos, erros

def rodar(config, estado_path, dry_run=False, buscar=baixar):
    estado = {"vistos": []}
    if estado_path and Path(estado_path).exists():
        estado = json.loads(Path(estado_path).read_text(encoding="utf-8"))
    vistos = set(estado.get("vistos", []))
    achados, erros = coletar(config, buscar)
    sinais = [i for i in achados if i["id"] not in vistos]
    if not dry_run and estado_path:
        estado["vistos"] = sorted(vistos | {i["id"] for i in achados})
        Path(estado_path).write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")
    saida = {"wake": bool(sinais), "sinais": sinais}
    if erros: saida["erros"] = erros
    if dry_run: saida["dry_run"] = True
    return saida

FIXTURE_RSS = """<?xml version="1.0"?><rss><channel>
<item><title>Auxiliar de Produção — São Leopoldo/RS</title><link>https://exemplo.invalid/vaga/1</link>
<description>Indústria metalúrgica contrata.</description><pubDate>Mon, 15 Dec 2026 10:00:00 -0300</pubDate></item>
<item><title>Vendedor — Porto Alegre/RS</title><link>https://exemplo.invalid/vaga/2</link><description>Loja.</description></item>
</channel></rss>"""

def teste():
    cfg = {"fontes": [{"nome": "fixture", "tipo": "rss", "url": "https://exemplo.invalid/feed"}]}
    buscar = lambda url: FIXTURE_RSS
    r1 = rodar(cfg, None, dry_run=True, buscar=buscar)
    assert r1["wake"] is True and len(r1["sinais"]) == 1, r1
    assert "São Leopoldo" in r1["sinais"][0]["titulo"]
    # dedupe por estado: segunda rodada com o id já visto = silêncio
    import tempfile, os
    with tempfile.TemporaryDirectory() as d:
        est = os.path.join(d, "estado.json")
        assert rodar(cfg, est, buscar=buscar)["wake"] is True
        r2 = rodar(cfg, est, buscar=buscar)
        assert r2 == {"wake": False, "sinais": []}, r2
    # filtro: sem cidade/termo da região, nada acorda
    cfg2 = {"fontes": [{"nome": "x", "tipo": "html", "url": "https://exemplo.invalid/"}]}
    r3 = rodar(cfg2, None, dry_run=True, buscar=lambda u: '<a href="/a">Recepcionista em Curitiba PR</a>')
    assert r3["wake"] is False, r3
    print(json.dumps({"test": "ok", "sinais_fixture": 1, "dedupe": "ok", "silencio_sem_sinal": "ok"}, ensure_ascii=False))
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", help="JSON com fontes/cidades/termos")
    ap.add_argument("--estado", default=str(Path(__file__).with_name("estado.json")))
    ap.add_argument("--dry-run", action="store_true", help="não grava o estado")
    ap.add_argument("--test", action="store_true", help="autoteste offline (fixture embutida)")
    a = ap.parse_args(argv)
    if a.test: return teste()
    config = json.loads(Path(a.config).read_text(encoding="utf-8")) if a.config else {}
    print(json.dumps(rodar(config, a.estado, dry_run=a.dry_run), ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
