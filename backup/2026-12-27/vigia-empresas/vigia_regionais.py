#!/usr/bin/env python3
"""Vigia de portais regionais (RSS/API pública/Google News, sem IA, sem login).

Complementa o vigia.py (Google News nacional): cobre o Vale do Sinos/RS e
capitais por três rotas legítimas, todas públicas e sem login/paywall:
  1. RSS direto de portais regionais e prefeituras (FEEDS);
  2. API pública wp-json de portais WordPress (WP_FEEDS) — o RSS desses
     portais só traz os 10 itens mais recentes e uma manchete de
     investimento some da janela em menos de 1h em portal de alto volume
     (caso Michigan/Expansão em 16/12/2026); o wp-json traz 30-50;
  3. Google News RSS com consultas dirigidas por cidade do Vale do Sinos
     e por site: dos portais bloqueados daqui (Berlinda, ABC Mais/Jornal
     NH, DuduNews) — o índice do Google News alcança o que a rede daqui
     não alcança, sem burlar bloqueio nenhum (GN_QUERIES).

Aplica os MESMOS filtros/dedupe do vigia principal (importa classify e
known_names de vigia.py) e um filtro próprio de investimento regional
(padrão Michigan/Novo Hamburgo, que escapou em 15-16/12/2026: anúncio só
em rede social no dia 15; a matéria da prefeitura/Expansão só saiu em
16/12 e foi achada pela consulta dirigida do Google News).

Só sinaliza item NOVO relevante (fechamento/demissão, monitoramento,
estabelecimento ou investimento regional) publicado nas últimas 72h e ainda
não visto. Silêncio sem novidade. Primeira execução só semeia o estado.
Investimento de empresa já em quem-investiu/arquivo de promessas
(dados.json) classifica "conhecido" e não acorda de novo.

Uso:
  vigia_regionais.py --test     # mostra o que pegou hoje, sem gravar estado
  vigia_regionais.py --selftest # regressão offline dos filtros (sem rede)
  vigia_regionais.py            # modo hook: grava estado, imprime JSON
  vigia_regionais.py --dry-run  # modo hook sem gravar estado

Limites honestos (testado em 16/12/2026, tarde): Berlinda News (403 em
/feed/, /feed/rss2/, sitemap e wp-json) e ABC Mais/Jornal NH, Jornal do
Comércio, Correio do Povo, GZH, Jornal VS e Gazeta do Sul (403 de túnel da
rede daqui) não respondem direto daqui — entram via site: no Google News.
Prefeituras de Novo Hamburgo/São Leopoldo (403/conexão fechada), Canoas,
Esteio, Dois Irmãos (conexão fechada), Estância Velha/Montenegro (404 em
/feed/), Ivoti/Portão (feed malformado) também não respondem direto; as
que responderam (Sapucaia do Sul, Campo Bom, Sapiranga) entraram. Anúncio
que só existe em rede social (Instagram/Facebook) segue fora do alcance
sem login — a varredura diária logada continua em paralelo.
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vigia import DADOS, classify, known_estab_names, known_names, norm, item_id  # noqa: E402

HOME = os.path.expanduser("~")
STATE = os.environ.get("VIGIA_REGIONAIS_STATE") or os.path.join(HOME, "hooks/state/vigia-regionais-state.json")
LOG = os.environ.get("VIGIA_REGIONAIS_LOG") or os.path.join(HOME, "workspace/vigia-empresas/vigia-regionais.log")
UA = {"User-Agent": "Mozilla/5.0 vigia-regionais (projeto emprego-no-brasil)"}

# (nome, url do RSS) — testados ao vivo em 16/12/2026; Berlinda (403) e
# ABC Mais (403 de túnel) ficam com erro tolerado e cobertura via Google
# News site: abaixo; podem responder de outra rede (ex.: GitHub Actions).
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
    # 16/12/2026 (tarde): portais RS/Vale e prefeituras que responderam
    ("Jornal Exclusivo (Novo Hamburgo/calçados)", "https://exclusivo.com.br/feed/"),
    ("Expansão (RS)", "https://expansao.co/feed/"),
    ("Portal Martin Behrend (São Leopoldo)", "https://martinbehrend.com.br/feed/"),
    ("Jornal Repercussão (Sapiranga)", "https://www.jornalrepercussao.com.br/feed/"),
    ("Prefeitura de Sapucaia do Sul", "https://www.sapucaiadosul.rs.gov.br/feed/"),
    ("Prefeitura de Campo Bom", "https://www.campobom.rs.gov.br/feed/"),
    ("Prefeitura de Sapiranga", "https://www.sapiranga.rs.gov.br/feed/"),
]

# API pública wp-json (WordPress): janela de 30-50 itens contra 10 do RSS.
# Só onde respondeu sem login em 16/12/2026 (Martin Behrend/Repercussão
# deram 403 no wp-json e ficam só no RSS; Sapiranga deu 404).
WP_FEEDS = [
    ("Expansão (RS) wp-json", "https://expansao.co/wp-json/wp/v2/posts?per_page=50&_fields=title,link,date_gmt"),
    ("DuduNews (Vale do Sinos) wp-json", "https://dudunews.com.br/wp-json/wp/v2/posts?per_page=50&_fields=title,link,date_gmt"),
    ("Jornal Exclusivo (NH) wp-json", "https://exclusivo.com.br/wp-json/wp/v2/posts?per_page=30&_fields=title,link,date_gmt"),
    ("Prefeitura de Sapucaia do Sul wp-json", "https://www.sapucaiadosul.rs.gov.br/wp-json/wp/v2/posts?per_page=30&_fields=title,link,date_gmt"),
    ("Prefeitura de Campo Bom wp-json", "https://www.campobom.rs.gov.br/wp-json/wp/v2/posts?per_page=30&_fields=title,link,date_gmt"),
]

# Google News dirigido: cidades do Vale do Sinos + site: dos bloqueados.
# when:3d casa com o corte de 72h e reduz item velho/reciclado.
GN_QUERIES = [
    ("Google News NH/SL/Canoas investimento",
     '("Novo Hamburgo" OR "São Leopoldo" OR Canoas) '
     '(investimento OR fábrica OR indústria OR empregos) when:3d'),
    ("Google News NH/SL/Canoas fechamento",
     '("Novo Hamburgo" OR "São Leopoldo" OR Canoas) '
     '(demissões OR fechamento OR "fecha fábrica" OR "encerra atividades") when:3d'),
    ("Google News Esteio/Sapucaia/Campo Bom/Estância Velha",
     '("Esteio" OR "Sapucaia do Sul" OR "Campo Bom" OR "Estância Velha") '
     '(investimento OR fábrica OR demissões OR fechamento) when:3d'),
    ("Google News Ivoti/Dois Irmãos/Montenegro/Portão/Sapiranga",
     '("Ivoti" OR "Dois Irmãos" OR Montenegro OR Portão OR Sapiranga) '
     '(investimento OR fábrica OR demissões OR fechamento) when:3d'),
    ("Google News Vale do Sinos",
     '"Vale do Sinos" (investimento OR fábrica OR demissões OR fechamento '
     'OR empregos) when:3d'),
    ("Google News prefeitura anuncia empresa",
     'prefeitura ("Novo Hamburgo" OR "São Leopoldo" OR Canoas) anuncia '
     '(empresa OR investimento OR fábrica) when:3d'),
    ("Google News site:berlinda.com.br",
     'site:berlinda.com.br (investimento OR fábrica OR demissões OR '
     'fechamento OR empregos) when:3d'),
    ("Google News site:abcmais.com",
     'site:abcmais.com (investimento OR fábrica OR demissões OR '
     'fechamento OR empregos) when:3d'),
    ("Google News site:dudunews.com.br",
     'site:dudunews.com.br (investimento OR fábrica OR demissões OR '
     'fechamento OR empregos) when:3d'),
    # 20/12/2026: Superbom Rodoviária/Cidreira chegou como título
    # genérico do Litoralmania; Matheus identificou pelo Facebook oficial.
    ("Google News Litoral Norte/Cidreira fechamento",
     '(Cidreira OR Imbé OR Tramandaí OR Osório OR "Litoral Norte") '
     '(Superbom OR "Super Bom" OR supermercado) '
     '(encerramento OR fechamento OR demissões OR funcionários OR '
     'transferência) when:3d'),
]

# Investimento/emprego novo na região: sinal separado, para quem-investiu/
# promessas. Não entra em contagem nenhuma sem confirmação de fonte.
# ATENÇÃO (bug corrigido em 16/12/2026): NÃO usar o EXCLUDE do vigia.py
# aqui — ele contém "vai investir", "novo investimento" e "inaugura",
# que são justamente o sinal de investimento; com ele, manchete tipo
# "Empresa vai investir R$ X e gerar empregos" era descartada.
INVEST_STRONG = ["anuncia investimento", "vai investir", "investimento de r$",
                 "investe r$", "investira r$", "novo investimento",
                 "recebe investimento", "anuncia fabrica",
                 "nova industria", "nova empresa", "grande empresa",
                 "instala unidade", "instalar unidade", "vai instalar",
                 "nova fabrica", "mega fabrica", "nova planta",
                 "nova unidade industrial", "nova unidade",
                 "nova montadora",
                 "empregos diretos", "gerar empregos", "gera empregos",
                 "geracao de empregos", "centenas de empregos",
                 "novos empregos", "centro de distribuicao",
                 "expansao da fabrica", "amplia a fabrica",
                 "instala fabrica", "instalar fabrica", "se instala",
                 "fabrica em", "industria em", "parque industrial",
                 "distrito industrial", "adere ao invest",
                 "aderir ao invest", "investnh", "invest nh",
                 "inaugura fabrica", "inaugura unidade",
                 "inaugura centro", "investimento milionario",
                 "anuncia expansao", "amplia unidade"]
INVEST_CONTEXT = ["empregos", "vagas", "trabalhadores", "fabrica", "industria",
                  "industrial", "milhoes", "bilhoes",
                  "unidade", "planta", "empresa", "montadora", "producao"]
INVEST_EXCLUDE = ["futebol", "clube", "jogador", "tecnico", "treinador",
                  "selecao", "show", "festival", "concurso",
                  "policia", "batalhao", "brigada militar",
                  "corpo de bombeiros", "guarda municipal",
                  # 19/12/2026: centro de triagem da Penitenciária de
                  # Osório acordou como investimento — as 108 vagas são
                  # prisionais, não empregos; obra pública penal não é
                  # caso de empresa do projeto.
                  "penitenciaria", "presidio", "sistema prisional",
                  "vagas prisionais", "unidade prisional",
                  "complexo prisional", "policia penal",
                  "investimento em saude", "investimento em educacao",
                  # 21/12/2026: UBSI Ypu em Grajaú/MA (Ministério da
                  # Saúde, R$ 1,1 milhão) acordou por "nova unidade" —
                  # obra pública de saúde, sem empresa/vagas novas.
                  "unidade de saude", "saude indigena", "ubsi",
                  "unidade basica de saude", "posto de saude",
                  "obras de pavimentacao", "pavimentacao", "asfalto",
                  "drenagem", "mobilidade urbana", "maternidade",
                  "escola", "creche", "praca", "obras de drenagem",
                  "enfermagem", "hospital", "sesi", "senac",
                  "cursos", "centro de convencoes", "furto",
                  "nao comemora", "associacao das montadoras",
                  "memorial", "pao dos pobres",
                  # 24/12/2026: troca de prestadora da coleta de lixo
                  # municipal (Jussara, oreporter.net) acordou como
                  # investimento — sem empresa, valor nem vagas.
                  "coleta de lixo", "coleta de residuos",
                  # 25/12/2026: edital público do GDF de R$ 5 milhões
                  # p/ o Carnaval de rua 2027 (Metrópoles) acordou como
                  # investimento — fomento cultural público, sem empresa
                  # investindo e sem vagas informadas p/ 2027.
                  "carnaval", "bloco carnavalesco", "blocos carnavalescos",
                  # 26/12/2026: "investe R$ 60 milhões em bolões" p/ a
                  # Mega da Virada (Coluna do Meio) acordou como
                  # investimento — é aposta coletiva de loteria (soma
                  # de cotas, Fortaleza/CE), sem vagas nem investimento
                  # produtivo.
                  "bolao", "boloes", "mega da virada", "mega-sena",
                  "lotofacil", "apostas coletivas"]
# "hospital" fora: investimento público em hospital não é caso de empresa
# do projeto (fechamento/demissão em hospital segue pelo classify normal).
# 17/12/2026: "Restauração em rodovia do Paraná teve investimento de
# R$ 558 milhões" (Bem Paraná) acordou como investimento — é obra pública
# do DER/PR, sem empresa abrindo/investindo e sem vagas. Obra pública de
# rodovia/infraestrutura só acorda se o título trouxer empresa/concessionária
# ou emprego/vaga (concessão privada com vagas continua sinal válido).
PUBLIC_WORKS = ["rodovia", "restauracao em concreto", "duplicacao da pr",
                "duplicacao da br", "obra publica", "obras publicas",
                "der/pr", "der-pr", "departamento de estradas",
                "pavimentacao de estrada", "ponte sobre o rio",
                "viaduto", "contorno viario", "anel viario"]
PUBLIC_WORKS_OK = ["empregos", "vagas", "trabalhadores", "concessionaria",
                   "empresa", "fabrica", "industria", "contratacao",
                   "contratacoes"]


def known_invest_names():
    """Empresas já em quem-investiu/promessas (dados.json): investimento
    delas classifica "conhecido", não acorda de novo (caso Michigan, já
    promessa registrada, cuja matéria de portal saiu depois do anúncio)."""
    generic = {"grupo", "governo", "novo", "cooperativa", "empresa",
               "prefeitura", "mercado", "general", "asia", "brasil"}
    names = set()
    try:
        with open(DADOS, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return []
    raw = [c.get("empresa", "") for c in
           data.get("quem_investiu", {}).get("casos", [])]
    raw += [c.get("empresa", "") for c in
            data.get("empresas_que_abriram_investiram", [])]
    raw += [c.get("quem_prometeu", "").split("/")[0] for c in
            data.get("arquivo_promessas", {}).get("casos", [])]
    raw += [c.get("tema", "").split("—")[0] for c in
            data.get("arquivo_promessas", {}).get("casos", [])]
    for item in raw:
        clean = re.sub(r"\(.*?\)", "", item or "")
        for part in re.split(r"[/]", clean):
            p = norm(part)
            if len(p) >= 4:
                names.add(p)
            first = p.split(" ")[0] if p else ""
            if len(first) >= 3 and first not in generic:
                names.add(first)
    return sorted(names)


def _rss_items(name, data, query_label):
    root = ET.fromstring(data)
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
                          "query": query_label, "kind": "empresa"})
    return items


def fetch_feed(name, url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return _rss_items(name, resp.read(), url)


def fetch_wp_json(name, url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as resp:
        posts = json.loads(resp.read().decode("utf-8", "replace"))
    items = []
    for post in posts if isinstance(posts, list) else []:
        title = html.unescape(re.sub(
            r"<[^>]+>", "", (post.get("title") or {}).get("rendered", ""))).strip()
        link = (post.get("link") or "").strip()
        when = None
        raw_date = post.get("date_gmt") or ""
        try:
            when = datetime.fromisoformat(raw_date).replace(
                tzinfo=timezone.utc)
        except Exception:
            pass
        if title and link:
            items.append({"title": title, "link": link, "source": name,
                          "published": when.isoformat() if when else None,
                          "query": url, "kind": "empresa"})
    return items


def fetch_gnews(name, query):
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as resp:
        items = _rss_items(name, resp.read(), query)
    for it in items:
        # título do Google News vem "Manchete - Veículo": o veículo é a fonte
        if " - " in it["title"]:
            vehicle = it["title"].rsplit(" - ", 1)[1].strip().lstrip("| ").strip()
            if vehicle:
                it["source"] = f"{vehicle} via {name}"
    return items


# Título genérico sem nome da empresa, mas de caso já registrado:
# (trechos que precisam aparecer juntos, nome conhecido exigido, rótulo).
# 16/12/2026 19:39: Jornal do Comércio "Empresa de tratores confirma
# instalação de fábrica em Novo Hamburgo" era a Michigan (promessa já
# registrada, anúncio 15/12) — acordou como investimento novo.
GENERIC_KNOWN_INVEST = [
    (("tratores", "instalacao de fabrica", "novo hamburgo"),
     "michigan", "Michigan tratores Novo Hamburgo/RS (título genérico)"),
]


def classify_invest(item, known_invest=()):
    t = norm(item["title"])
    head = t.rsplit(" - ", 1)[0] if " - " in t else t
    if any(x in head for x in INVEST_EXCLUDE):
        return None
    if (any(x in head for x in PUBLIC_WORKS)
            and not any(x in head for x in PUBLIC_WORKS_OK)):
        return None
    if not (any(x in head for x in INVEST_STRONG) and
            any(x in head for x in INVEST_CONTEXT)):
        return None
    for name in known_invest:
        if re.search(r"\b" + re.escape(name) + r"\b", head):
            return "conhecido", f"já em quem-investiu/promessas: {name}"
    for trechos, nome, rotulo in GENERIC_KNOWN_INVEST:
        if nome in known_invest and all(x in head for x in trechos):
            return "conhecido", f"já em quem-investiu/promessas: {rotulo}"
    return "investimento", "anúncio de investimento/emprego em portal regional"


def collect():
    seen, items, errors = set(), [], []
    stats = {}

    def add(name, fetched):
        stats[name] = len(fetched)
        for it in fetched:
            iid = item_id(it)
            if iid not in seen:
                seen.add(iid)
                it["id"] = iid
                items.append(it)

    for name, url in FEEDS:
        try:
            add(name, fetch_feed(name, url))
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    for name, url in WP_FEEDS:
        try:
            add(name, fetch_wp_json(name, url))
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    for i, (name, query) in enumerate(GN_QUERIES):
        if i:
            time.sleep(2)  # Google News limita rajada (HTTP 429)
        try:
            add(name, fetch_gnews(name, query))
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    return items, errors, stats


def merge_seen(seen_list, new_ids, cap=20000):
    """Acrescenta ids novos preservando a ordem de chegada.

    25/12/2026: o corte antigo era sorted(seen)[-3000:], que descartava
    para sempre os ids de hash baixo (JBS Couros 45b3..., Katy 6109...,
    Jussara 382f...) e reacordava os mesmos 3 itens de hora em hora.
    """
    seen = set(seen_list)
    merged = list(seen_list)
    for iid in new_ids:
        if iid not in seen:
            seen.add(iid)
            merged.append(iid)
    return merged[-cap:]


def selftest():
    """Regressão offline: caso Michigan, falso positivo PM e o bug do
    EXCLUDE. Não acessa a rede nem grava estado."""
    cases = [
        # (título, known_invest, classe esperada de classify_invest)
        ("Montadora Michigan do Brasil é a primeira grande empresa a "
         "aderir ao InvestNH", [], "investimento"),
        ("Montadora de tratores Michigan do Brasil adere ao InvestNH",
         [], "investimento"),
        ("Gigante dos tratores vai instalar mega fábrica em Novo Hamburgo, "
         "gerando centenas de empregos e mais de R$ 100 milhões",
         [], "investimento"),
        ("Montadora Michigan do Brasil é a primeira grande empresa a "
         "aderir ao InvestNH", ["michigan"], "conhecido"),
        ("Polícia Militar investirá R$ 18 milhões em novas construções "
         "no 8º BPM", [], None),
        ("MRV investe R$ 50 milhões em Canoas", [], "investimento"),
        ("Empresa vai investir R$ 80 milhões e gerar empregos em "
         "São Leopoldo", [], "investimento"),
        ("Prefeitura de Canoas anuncia investimentos em obras de "
         "drenagem e mobilidade urbana", [], None),
        ("Clube anuncia investimento em nova fábrica de craques", [], None),
        ("Esquema de furto de peças de montadora de luxo é alvo de "
         "operação no Paraná", [], None),
        ("Associação das montadoras não comemora o crescimento da "
         "produção de carros no Brasil", [], None),
        ("Nova unidade do Sesi para cursos em Sapucaia do Sul vai abrir "
         "mais 100 vagas", [], None),
        ("Memorial do Pão dos Pobres será inaugurado com investimento "
         "de R$ 500 mil", [], None),
        ("Taurus inaugura centro em São Leopoldo e projeta investir "
         "mais de R$ 500 milhões", ["taurus"], "conhecido"),
        # 16/12/2026: título genérico do Jornal do Comércio, sem nome —
        # era a Michigan já em promessas, não investimento novo.
        ("Empresa de tratores confirma instalação de fábrica em "
         "Novo Hamburgo - Jornal do Comércio", ["michigan"], "conhecido"),
        ("Empresa de tratores confirma instalação de fábrica em "
         "Novo Hamburgo - Jornal do Comércio", [], "investimento"),
        # 17/12/2026: obra pública do DER/PR sem empresa/vagas não acorda;
        # concessão com vagas continua acordando.
        ("Restauração em rodovia do Paraná teve investimento de "
         "R$ 558 milhões", [], None),
        ("Concessionária vai investir R$ 2 bilhões na rodovia e gerar "
         "empregos", [], "investimento"),
        # 19/12/2026: vagas prisionais não são vagas de emprego.
        ("Penitenciária de Osório terá novo centro de triagem com 108 "
         "vagas e investimento de R$ 10,7 milhões - Litoralmania",
         [], None),
        # 21/12/2026: obra pública de saúde indígena não é empresa.
        ("Nova unidade de saúde indígena é inaugurada na zona rural "
         "de Grajaú", [], None),
        # 24/12/2026: troca de prestadora de coleta de lixo municipal
        # não é investimento produtivo.
        ("Jussara anuncia a nova empresa da coleta de lixo que inicia "
         "na próxima segunda - oreporter.net", [], None),
        # 26/12/2026: bolão de loteria não é investimento produtivo.
        ("Empresário investe R$ 60 milhões em bolões para vencer o "
         "prêmio bilionário da Mega da Virada - Coluna do Meio",
         [], None),
    ]
    failures = 0
    for title, known, expected in cases:
        got = classify_invest({"title": title}, known)
        got_cls = got[0] if got else None
        ok = got_cls == expected
        failures += 0 if ok else 1
        print(f"{'OK ' if ok else 'FALHA'} esperado={expected} "
              f"obtido={got_cls} | {title[:90]}")
    # 16/12/2026: título genérico sem nome era a Lunelli, já nº 28 da
    # lista (republicação do Exclusivo) — tem que ser conhecido, não novo.
    cls, why = classify(
        {"title": "Empresa de moda e vestuário fecha fábrica e transfere "
                  "produção; medida impacta 100 trabalhadores",
         "kind": "empresa"}, [], [])
    ok = cls == "conhecido"
    failures += 0 if ok else 1
    print(f"{'OK ' if ok else 'FALHA'} Lunelli título genérico "
          f"esperado=conhecido obtido={cls} ({why})")
    cls, why = classify(
        {"title": "Imbróglio na venda da fábrica leiloada após ter ido "
                  "à falência - GZH",
         "kind": "empresa"}, [], [])
    ok = cls == "monitoramento"
    failures += 0 if ok else 1
    print(f"{'OK ' if ok else 'FALHA'} Ditália título genérico "
          f"esperado=monitoramento obtido={cls} ({why})")
    # 18/12/2026: calendário da Febraban acordou como "novo" — fechar nos
    # feriados de Natal/Ano Novo não é fechamento; demissão em banco segue.
    for title, expected in [
            ("Bancos vão fechar sete dias nos feriados de Natal e Ano Novo",
             "ruido"),
            ("Banco Sofisa demite bancários em reunião coletiva pelo Teams",
             "novo"),
            # 20/12/2026: título genérico real era Superbom/Cidreira;
            # baseline não duplica, gatilho de transferência acorda.
            ("Tradicional rede de supermercados anuncia fechamento de "
             "filial no Litoral Norte - Litoralmania", "ruido"),
            ("Superbom confirma transferência de funcionários da filial "
             "fechada em Cidreira", "monitoramento")]:
        cls, why = classify({"title": title, "kind": "empresa"}, [], [])
        ok = cls == expected
        failures += 0 if ok else 1
        print(f"{'OK ' if ok else 'FALHA'} feriado bancário "
              f"esperado={expected} obtido={cls} ({why}) | {title[:70]}")
    known_invest = known_invest_names()
    ok = "michigan" in known_invest
    failures += 0 if ok else 1
    print(f"{'OK ' if ok else 'FALHA'} known_invest_names contém michigan: "
          f"{ok} (total {len(known_invest)} nomes de dados.json)")
    # 25/12/2026: id de hash baixo não pode cair do estado (reacordava
    # JBS/Katy/Jussara de hora em hora com sorted(seen)[-3000:]).
    merged = merge_seen(["382f39ef9f6da044"] +
                        [f"{i:016x}" for i in range(5000, 9000)],
                        ["45b314d6a12f7b6c", "382f39ef9f6da044"])
    ok = ("382f39ef9f6da044" in merged and "45b314d6a12f7b6c" in merged
          and merged.count("382f39ef9f6da044") == 1)
    failures += 0 if ok else 1
    print(f"{'OK ' if ok else 'FALHA'} merge_seen preserva id de hash "
          f"baixo sem duplicar: {ok}")
    print(f"selftest: {len(cases) + 8 - failures}/{len(cases) + 8} passaram")
    return 1 if failures else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())

    known = known_names()
    known_estab = known_estab_names()
    known_invest = known_invest_names()
    items, errors, stats = collect()
    total_sources = len(FEEDS) + len(WP_FEEDS) + len(GN_QUERIES)
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=72)

    classified = []
    for it in items:
        head = norm(it["title"]).rsplit(" - ", 1)[0]
        if any(x in head for x in ("encerra 20", "encerra o ano",
                                   "fechamento do ano", "cafe empresarial",
                                   "fecha o ano", "encerra a temporada")):
            classified.append({**it, "class": "ruido",
                               "why": "evento/ano encerrando, não fechamento"})
            continue
        cls, why = classify(it, known, known_estab)
        if cls == "ruido":
            inv = classify_invest(it, known_invest)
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
        print(f"\nTotal coletado (dedupe): {len(classified)} | por classe: {counts}")
        print(f"Fontes que responderam: {total_sources - len(errors)}/{total_sources}"
              f" (RSS {len(FEEDS)} + wp-json {len(WP_FEEDS)} + "
              f"Google News {len(GN_QUERIES)})")
        for name in sorted(stats):
            print(f"  fonte OK: {name}: {stats[name]} itens")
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
    seen_list = state.get("seen", []) if state else []
    seen_ids = set(seen_list)

    fresh = [c for c in classified
             if c["class"] in ("novo", "monitoramento", "estabelecimento",
                               "investimento")
             and c["id"] not in seen_ids]
    wake = bool(fresh) and not first_run

    if not args.dry_run:
        new_seen = merge_seen(seen_list, [c["id"] for c in classified])
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"seen": new_seen,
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
        "feeds_ok": total_sources - len(errors),
        "feeds_total": total_sources,
        "errors": errors,
        "items": [{k: c[k] for k in ("title", "link", "source", "published",
                                     "class", "why")} for c in fresh[:10]],
    }
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
