#!/usr/bin/env python3
# VERSÃO STANDALONE para rodar no computador do Matheus (Windows) ou em
# qualquer lugar, sem depender da Muse. Só biblioteca padrão do Python 3.
# Uso:  python vigia_standalone.py --teste     (mostra o que pegou hoje)
#       python vigia_standalone.py             (uma varredura; grava sinais.txt)
#       python vigia_standalone.py --continuo 3600   (repete de hora em hora)
# Sinais novos são impressos no terminal e gravados em sinais.txt, ao lado
# deste arquivo. Estado em vigia_estado.json, para não repetir o mesmo sinal.

import argparse
import hashlib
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

BASE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(BASE, "dados.json")  # opcional: se existir ao lado, usa a lista dele
STATE = os.path.join(BASE, "vigia_estado.json")
LOG = os.path.join(BASE, "sinais.txt")

QUERIES = [
    '"fechamento de fábrica" Brasil',
    '"fecha fábrica" demite trabalhadores Brasil',
    '"encerramento de atividades" empresa trabalhadores Brasil',
    '"demissão em massa" empresa Brasil',
    '"demissões" fábrica trabalhadores sindicato Brasil',
    '"PDV" "demissão voluntária" fábrica Brasil',
    '"falência decretada" empresa funcionários Brasil',
    '"paralisação da produção" fábrica demissões Brasil',
    # 15/12/2026: padrões que escaparam (R2, Nomad, Grupo COT)
    '"demite funcionários" empresa Brasil',
    '"anuncia demissões" funcionários empresa Brasil',
    '"layoff" OR "demite" fintech OR startup funcionários Brasil',
    '"decreta falência" OR "falência decretada" hospital OR clínicas OR empresa Brasil',
    '"demissões" funcionários fábrica manifestação sindicato interior Brasil',
    # monitoramento: ainda fora da lista, entram se confirmarem corte/fechamento
    'Marcopolo OR Bograntex OR "Engenharia do Corpo" OR AgroGalaxy demissões fechamento',
    # 16/12/2026: Vulcabras entrou em monitoramento (ação -55% em 12 meses,
    # sem demissão/fechamento confirmado; pedido do Matheus)
    'Vulcabras demissões OR fechamento OR fábrica OR trabalhadores',
    # 16/12/2026: Hospital Pró-Matre Juazeiro/BA em monitoramento (salário atrasado 5 meses,
    # demitidos sem número, sem fechamento confirmado; sinal do radar trabalhista, pedido do Matheus)
    '"Pró-Matre" Juazeiro demissões OR fechamento OR salário OR hospital',
    # 17/12/2026: Grupo GT (Caeté/MG) em monitoramento aprovado pelo
    # Matheus (plano de RJ homologado 15/12/2026, ~400 funcionários,
    # sem demissão/fechamento confirmado; fora da lista oficial)
    '"Grupo GT" OR "GT Bios" OR Sebominas demissões OR fechamento OR falência OR trabalhadores',
    # 17/12/2026: Qintess (São Paulo/SP) em monitoramento aprovado pelo
    # Matheus (RJ aceita, ~1,5 mil funcionários, sem demissão/fechamento
    # confirmado; fora da lista oficial)
    'Qintess OR Cimcorp demissões OR fechamento OR falência OR trabalhadores',
    # 17/12/2026: JP Serviços Integrados (RJ) em monitoramento aprovado
    # pelo Matheus (terceirizada cozinhas PMERJ, salário atrasado,
    # sem demissão/fechamento confirmado; fora da lista oficial)
    '"JP Serviços Integrados" OR "JP Serviços" PMERJ demissões OR fechamento OR contrato OR greve OR trabalhadores',
    # 17/12/2026: escaparam da varredura (RD Station, Senior Sistemas,
    # Grupo Massa, Cybelar, Banco Sofisa)
    '"demissões coletivas" OR "demissão coletiva" sindicato empresa tecnologia Brasil',
    '"demissões" jornalistas emissora sindicato Brasil',
    '"fecha lojas" OR "fechou lojas" rede varejo interior Brasil funcionários',
    '"demite" OR "demissões" bancários sindicato banco Brasil',
    # 17/12/2026 rodada 2 (auditoria dos 5 casos): consultas dirigidas aos
    # sindicatos que publicaram os casos; site: pega a fonte primária mesmo
    # quando a manchete não traz nome/contexto que o filtro reconheça.
    'SINDPD OR Sindpd demissões tecnologia',
    'site:sindpd.org.br demissões',
    'site:sindpdsc.org.br demissões',
    'Sindijor OR FENAJ demissões jornalistas emissora',
    'site:fenaj.org.br demissões jornalistas',
    '"dispensa coletiva" OR "demissões coletivas" trabalhadores sindicato Brasil',
    '"onda de demissões" trabalhadores sindicato Brasil',
    '"fecha lojas no interior" OR "fechou lojas no interior" funcionários rede',
    'site:spbancarios.com.br demissões banco',
    '"fechou lojas" interior funcionários rede varejo',
]

# Estabelecimentos comerciais pequenos: sinal SEPARADO, para a aba
# "Estabelecimentos que fecharam" no final da página. Nunca entram na
# contagem das empresas principais nem nas vagas.
ESTAB_QUERIES = [
    '"fecha as portas" restaurante OR café OR pizzaria OR padaria Brasil',
    '"encerra atividades" loja OR restaurante OR café "anos de história" Brasil',
    '"anuncia fechamento" cafeteria OR restaurante OR loja tradicional Brasil',
    '"último dia" "fecha as portas" comércio Brasil',
    '"despedida" "fecha as portas" loja OR restaurante Brasil',
    '"fechamento" "loja tradicional" comércio cidade Brasil',
]

# Empresas em monitoramento (fora das 61): novidade confirmada aqui DEVE acordar.
MONITORING = ["marcopolo", "bograntex", "boca grande", "engenharia do corpo",
              "agrogalaxy", "grupo dolly", "tv cultura", "vulcabras",
              "pro-matre", "pró-matre", "grupo gt", "gt bios", "sebominas",
              "qintess", "cimcorp", "jp servicos integrados", "jp servicos",
              "ditalia"]

STRONG = ["fechamento", "fecha ", "fechar", "encerra", "encerramento",
          "demite", "demissoes", "demissao em massa", "demissao coletiva",
          "demitidos", "desligamentos", "layoff", "lay-off", "pdv",
          "falencia", "paralisacao", "suspende a producao",
          "suspensao de contratos", "corte de vagas", "corta vagas",
          "corta funcionarios", "reducao de quadro", "reduz quadro",
          "desliga funcionarios", "fecha unidade", "encerra operacoes",
          "fechou",
          "demissoes coletivas", "dispensa coletiva", "dispensas coletivas",
          "demitiu", "demitiram", "desligou", "desligaram", "desligados",
          "onda de demissoes", "fecha lojas", "fechou lojas",
          "fechamento de lojas", "corta empregos", "cortes de funcionarios"]
# 15/12/2026: hospital/clínicas/fintech entraram (Grupo COT e Nomad escaparam
# por falta de contexto); empregados/colaboradores são sinônimos comuns.
CONTEXT = ["fabrica", "trabalhadores", "funcionarios", "empresa", "unidade",
           "lojas", "empregos", "vagas", "industria", "planta", "hospital",
           "clinicas", "fintech", "startup", "banco", "varejo",
           "supermercado", "empregados", "colaboradores", "quadro",
           "transportadora", "universidade", "jornalistas",
           "bancarios", "tecnologia", "emissora", "sindicato",
           "jornalista", "bancario", "sindpd", "sindijor", "fenaj",
           "sindicato dos bancarios", "redacao", "emissoras"]
# Ruído conhecido: esporte, política (pedido de demissão), vagas abertas etc.
EXCLUDE = ["tecnico", "treinador", "jogador", "futebol", "clube", "selecao",
           "pede demissao", "pediu demissao", "entrega o cargo", "ministro",
           "secretario", "concurso", "vagas de emprego", "esta contratando",
           "abre vagas", "inaugura", "novo investimento", "vai investir",
           "bbb", "novela", "reality", "e fake", "e falso", "checamos",
           "fact-check", "boato",
           "campeonato", "rebaixamento", "torcida", "renuncia",
           "pede exoneracao", "exonerado", "deixa o cargo",
           "deixa o governo", "edital de concurso", "provas do concurso",
           "inscricoes abertas",
           # 18/12/2026: calendário da Febraban, não fechamento de empresa
           "fechar sete dias nos feriados", "fechar nos feriados",
           "fecham nos feriados", "fechamento nos feriados",
           "feriados de natal e ano novo", "funcionamento dos bancos",
           "expediente bancario"]
# Fechamento fora do Brasil não entra (padrão Casa Americana/Stellantis/Danone).
FOREIGN = ["alemanha", "estados unidos", "argentina", "paraguai", "china",
           "mexico", "canada", "europa", "portugal", "espanha", "japao",
           "coreia", "america do norte", "ciudad del este", "uruguai",
           "bolivia", "peru", "colombia", "venezuela", "chile"]


STRONG_ESTAB = ["fecha as portas", "fechar as portas", "fechou as portas",
                "encerra atividades", "encerramento", "anuncia fechamento",
                "fechamento", "ultimo dia", "despedida", "encerra",
                "fecha", "fechou"]
CONTEXT_ESTAB = ["restaurante", "cafe", "cafeteria", "pizzaria", "padaria",
                 "sorveteria", "lanchonete", "barbearia", "livraria",
                 "papelaria", "loja", "comercio", "mercado", "bar ",
                 "anos de historia", "tradicional", "bike shop"]
# "fecha" em manchete de finanças/esporte/acordo não é estabelecimento.
EXCLUDE_ESTAB = ["fecha acordo", "fecha contrato", "fecha parceria",
                 "fecha negocio", "fecha patrocinio", "no vermelho",
                 "bolsa fecha", "dolar fecha", "mercado fecha",
                 "fecha a semana", "fecha a rodada", "fecha etapa",
                 "fecha com vitoria", "fecha com derrota", "fecha o ano",
                 "fecha o mes", "fecha trimestre", "fecha semestre",
                 "fecha 20", "fecha em alta", "fecha em baixa",
                 "fecha aquisicao", "fecha compra", "fecha venda"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


EMPRESAS_CONHECIDAS = ['Grupo Bimbo', 'ABB', 'Toyota', 'Kohler', 'Isover', 'Adama', 'Medabil', 'Parker Hannifin', 'Sasazaki', 'Morita Motors', 'Gerdau', 'Cisam', 'JMN Mineração', 'Cabo Verde Mineração', 'Vetorial', 'Nutrien Brasil', 'Yaskawa', 'Mangels', 'Globo / Jornal Extra', 'Grupo Mateus', 'Casas Bahia', 'Banco BV', 'Inter', 'Itaú', 'Fernanda Yamamoto', 'SBT', 'TV Gazeta', 'Lunelli', 'Grupo Cativa', 'Super Barão', 'Metalgráfica Iguaçu / CSN', 'Karsten', 'Haribo', 'Häagen-Dazs / General Mills', 'Mosaic', 'Lavoro Agro Holding', 'Âncora Consórcios', 'Primo Tedesco', 'Pérola Supermercados', 'Cerâmica Incefra', 'Calçados Tabita', 'Móveis Três Irmãos', 'Fredini Alimentos (Grupo Fictor)', 'BrasPine', 'Clicksign', 'Sankhya', 'Record', 'Nubank', 'Galapagos Capital', 'Diários Associados (Estado de Minas e Correio Braziliense)', '+Energia', 'J. Jacometi', 'Calçados Q-Sonho', 'Hélios Coletivos e Cargas', 'Maré Mansa', 'Inonibrás', 'Rotavi Industrial', 'R2 Injetados Nordeste (RDois)', 'Nomad', 'Grupo COT / Hospital COT', 'Ecopaper', 'Grupo Ditália', 'RD Station (grupo TOTVS)', 'Senior Sistemas', 'Grupo Massa (Rede Massa)', 'Cybelar', 'Banco Sofisa']  # 67 em 17/12/2026

def known_names():
    """Nomes (normalizados) das empresas já na lista, de dados.json."""
    names = []
    try:
        with open(DADOS, encoding="utf-8") as f:
            data = json.load(f)
        for e in data.get("empresas", []):
            raw = e.get("empresa", "")
            for part in re.split(r"[/()]", raw):
                p = norm(part)
                # nomes genéricos/curtos demais geram falso positivo (Inter, Record...)
                if len(p) >= 4 and p not in ("inter", "record", "globo", "sbt"):
                    names.append(p)
        # aliases curtos mas inequívocos
        names += ["sbt", "tv globo", "jornal extra", "abb"]
    except Exception:
        # sem dados.json ao lado (uso no computador do Matheus): lista embutida
        for raw in EMPRESAS_CONHECIDAS:
            for part in re.split(r"[/()]", raw):
                p = norm(part)
                if len(p) >= 4 and p not in ("inter", "record", "globo", "sbt"):
                    names.append(p)
        names += ["sbt", "tv globo", "jornal extra", "abb"]
    return sorted(set(names))


ESTAB_CONHECIDOS = ["Oni Coffee House", "Preta Cat Café",
                   "Turnes Bike Shop (Casa Turnes)", "Babylândia",
                   "Do'Art Pizzaria", "Seu Miyagi Sushi Lounge"]


def known_estab_names():
    """Nomes dos estabelecimentos já na aba separada (dedupe do sinal)."""
    raw_names = []
    try:
        with open(DADOS, encoding="utf-8") as f:
            data = json.load(f)
        for c in data.get("estabelecimentos_fechados", {}).get("casos", []):
            raw_names.append(c.get("nome", ""))
    except Exception:
        pass
    if not raw_names:
        raw_names = ESTAB_CONHECIDOS
    names = []
    for raw in raw_names:
        for part in re.split(r"[/()]", raw):
            p = norm(part)
            if len(p) >= 4:
                names.append(p)
    return sorted(set(names))


def fetch(query):
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 vigia-empresas"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = it.findtext("pubDate") or ""
        source = ""
        src = it.find("source")
        if src is not None:
            source = (src.text or "").strip()
        try:
            when = parsedate_to_datetime(pub)
        except Exception:
            when = None
        items.append({"title": title, "link": link, "source": source,
                      "published": when.isoformat() if when else None,
                      "query": query})
    return items


# Título genérico sem nome (17/12/2026): dedupe por nome não pega.
TITULO_GENERICO = [
    ("rede de lojas de eletrodomesticos que cresceu nos anos 1980",
     "novo", "título genérico da Cybelar (fecha lojas no interior de SP)",
     "cybelar"),
    ("empresa de onibus helios tem falencia decretada", "conhecido",
     "Hélios já nº 54 da lista", "helios coletivos e cargas"),
    ("frigorifico encerra atividades apos quase 30 anos em santa catarina",
     "conhecido", "Frigorífico 3 Irmãos já nº 71 da lista",
     "frigorifico 3 irmaos"),
]

# Alias de dedupe (17/12/2026): manchete nem sempre traz o nome canônico da
# lista ("na Senior", "família Massa", "Sofisa"). Alias só vale se o nome
# canônico estiver na lista conhecida; antes disso o caso é "novo" normal.
# "massa" sozinho NÃO é alias: casaria com "demissão em massa".
KNOWN_ALIASES = {"senior sistemas": ["senior"],
                 "banco sofisa": ["sofisa"],
                 "grupo massa": ["familia massa"]}


def expand_known(known):
    out = list(known)
    for canonico, aliases in KNOWN_ALIASES.items():
        if canonico in known:
            out += aliases
    return out

def classify(item, known, known_estab=()):
    """Retorna (classe, motivo): novo | estabelecimento | monitoramento |
    conhecido | ruido | estrangeiro | antigo"""
    t = norm(item["title"])
    # título do Google News vem "Manchete - Veículo"; o veículo não deve filtrar
    head = t.rsplit(" - ", 1)[0] if " - " in t else t
    if any(x in head for x in EXCLUDE):
        return "ruido", "termo excluído"
    if item.get("kind") == "estabelecimento":
        if any(x in head for x in EXCLUDE_ESTAB):
            return "ruido", "fecha de finanças/acordo, não estabelecimento"
        for name in known_estab:
            if re.search(r"\b" + re.escape(name) + r"\b", head):
                return "conhecido", f"já está na aba de estabelecimentos: {name}"
        for name in known:
            if re.search(r"\b" + re.escape(name) + r"\b", head):
                return "conhecido", f"já está na lista principal: {name}"
        if not any(x in head for x in STRONG_ESTAB):
            return "ruido", "sem palavra de fechamento (estabelecimento)"
        if not any(x in head for x in CONTEXT_ESTAB):
            return "ruido", "sem contexto de comércio (estabelecimento)"
        if any(x in head for x in FOREIGN) and "brasil" not in head:
            return "estrangeiro", "fechamento fora do Brasil"
        return "estabelecimento", ("comércio pequeno fechando: vai para a aba "
                                    "separada, fora da contagem principal")
    for name in expand_known(known):
        if re.search(r"\b" + re.escape(name) + r"\b", head):
            return "conhecido", f"já está na lista: {name}"
    for padrao, classe, motivo, canonico in TITULO_GENERICO:
        if padrao in head:
            if canonico in known:
                return "conhecido", f"já está na lista: {canonico}"
            return classe, motivo
    if not any(x in head for x in STRONG):
        return "ruido", "sem palavra-chave forte"
    if not any(x in head for x in CONTEXT):
        return "ruido", "sem contexto de empresa/emprego"
    if any(x in head for x in FOREIGN) and "no brasil" not in head:
        return "estrangeiro", "fechamento fora do Brasil"
    for name in MONITORING:
        if name in head:
            return "monitoramento", f"empresa em monitoramento: {name}"
    return "novo", "palavra-chave forte + contexto, empresa fora da lista"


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
    import time
    seen, items, errors = set(), [], []
    all_queries = [(q, "empresa") for q in QUERIES] + \
                  [(q, "estabelecimento") for q in ESTAB_QUERIES]
    for i, (q, kind) in enumerate(all_queries):
        if i:
            time.sleep(2)  # Google News limita rajada (HTTP 429)
        try:
            try:
                fetched = fetch(q)
            except Exception:
                time.sleep(6)
                fetched = fetch(q)  # uma retentativa
            for it in fetched:
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    it["kind"] = kind
                    items.append(it)
        except Exception as exc:
            errors.append(f"{q}: {exc}")
    return items, errors



# Manchetes reais dos 5 casos que escaparam em 17/12/2026 (fontes arquivadas
# em arquivo-fontes/copias/; Grupo Massa: Gazeta do Paraná/SindijorPR).
# Quem pegou foi a IA/varredura, não o script (contador IA, não script).
CASOS_17_12 = [
    ("rd station",
     "LUCROS MILIONÁRIOS E TRABALHADORES DESCARTADOS: SINDPD/SC ATUA PARA "
     "REVERTER DEMISSÕES NA RD STATION E NA SENIOR | SINDPD/SC"),
    ("senior sistemas",
     "Sindpd vai acionar Justiça após demissões coletivas na Senior Sistemas"),
    ("grupo massa",
     "Grupo da família Massa demite jornalista em tratamento contra o câncer"),
    ("cybelar",
     "Cybelar fecha lojas no interior de SP, enfrenta reclamações de "
     "clientes e denúncias de ex-funcionários - Portal São Manuel Conectado"),
    ("banco sofisa",
     "Banco Sofisa demite bancários, inclusive com câncer, em reunião "
     "coletiva pelo Teams | Sindicato dos Bancários"),
]


def test_offline():
    """Sem rede e sem gravar estado: os 5 casos de 17/12/2026 têm que ser
    'novo' antes de entrar na lista e 'conhecido' depois (dedupe/alias),
    mesmo que dados.json já tenha os 67. Ruído esporte/política/concurso
    continua 'ruido'; manchete genérica sem nome continua 'novo'."""
    canonicos = [c for c, _ in CASOS_17_12]
    base = [k for k in known_names() if k not in canonicos]
    depois = base + canonicos
    falhas = []
    for canonico, manchete in CASOS_17_12:
        antes = classify({"title": manchete}, base)[0]
        apos = classify({"title": manchete}, depois)[0]
        ok = antes == "novo" and apos == "conhecido"
        print(f"{'OK ' if ok else 'FALHA'} {canonico}: antes={antes} "
              f"depois={apos} | {manchete[:80]}")
        if not ok:
            falhas.append(canonico)
    for manchete in [
            "Clube demite técnico após derrota no campeonato",
            "Ministro pede demissão e deixa o cargo",
            "Concurso abre vagas de emprego para bancários",
            "Empresa anuncia novo investimento e abre vagas"]:
        cls = classify({"title": manchete}, depois)[0]
        print(f"{'OK ' if cls == 'ruido' else 'FALHA'} ruido={cls} | {manchete}")
        if cls != "ruido":
            falhas.append(manchete)
    for manchete in [
            "Sindicato denuncia demissões coletivas em empresa de tecnologia",
            "Rede fecha lojas no interior e demite funcionários"]:
        cls = classify({"title": manchete}, depois)[0]
        print(f"{'OK ' if cls == 'novo' else 'FALHA'} generico={cls} | {manchete}")
        if cls != "novo":
            falhas.append(manchete)
    consultas = " ".join(QUERIES).lower()
    for termo in ("sindpd", "sindijor", "fenaj", "spbancarios",
                  "fecha lojas no interior", "demissões coletivas"):
        if termo not in consultas:
            print(f"FALHA consulta sem termo: {termo}")
            falhas.append(termo)
    print("test-offline:", "5/5 casos + ruído/genérico OK" if not falhas
          else f"FALHOU {falhas}")
    return 1 if falhas else 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", "--teste", action="store_true")
    ap.add_argument("--test-offline", action="store_true")
    ap.add_argument("--continuo", type=int, default=0, help="repete a cada N segundos (ex.: 3600)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.test_offline:
        return test_offline()

    known = known_names()
    known_estab = known_estab_names()
    items, errors = collect()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=72)

    classified = []
    for it in items:
        cls, why = classify(it, known, known_estab)
        recent = True
        if it["published"]:
            recent = datetime.fromisoformat(it["published"]) >= cutoff
        if cls in ("novo", "monitoramento", "estabelecimento") and not recent:
            cls, why = "antigo", "publicado há mais de 72h"
        classified.append({**it, "class": cls, "why": why})

    counts = {}
    for c in classified:
        counts[c["class"]] = counts.get(c["class"], 0) + 1

    if args.test:
        for cls in ("novo", "estabelecimento", "monitoramento", "conhecido"):
            print(f"\n== {cls.upper()} ({counts.get(cls, 0)}) ==")
            for c in classified:
                if c["class"] == cls:
                    print(f"- [{c['published']}] {c['title']}  ({c['why']})")
        print(f"\nTotal coletado: {len(classified)} | por classe: {counts}")
        if errors:
            print("Erros de coleta:", errors)
        return

    state = load_state()
    first_run = state is None
    seen_ids = set(state.get("seen", [])) if state else set()

    fresh = [c for c in classified
             if c["class"] in ("novo", "monitoramento", "estabelecimento")
             and c["id"] not in seen_ids]

    # Baseline: primeira execução só semeia o estado, sem acordar ninguém
    # (o teste manual já mostrou o que havia hoje).
    wake = bool(fresh) and not first_run

    if not args.dry_run:
        new_seen = seen_ids | {c["id"] for c in classified}
        # mantém o estado enxuto: últimos 3000 ids
        save_state({"seen": sorted(new_seen)[-3000:],
                    "updated_at": now.isoformat(),
                    "known_companies": len(known)})
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat()} counts={counts} fresh={len(fresh)} "
                        f"first_run={first_run} errors={errors}\n")
                for c in fresh:
                    f.write(f"  SINAL [{c['class']}] {c['title']} {c['link']}\n")
        except Exception:
            pass

    payload = {
        "wake": wake,
        "first_run_baseline": first_run,
        "counts": counts,
        "errors": errors,
        "items": [{k: c[k] for k in ("title", "link", "source", "published", "class", "why")}
                  for c in fresh[:10]],
    }
    if fresh and not first_run:
        print("\n*** SINAL NOVO ***")
        for c in fresh:
            print(f"- {c['title']}\n  {c['link']}")
        print("Sinais gravados em sinais.txt")
    elif first_run:
        print("Primeira execução: gravei o que já existe para não repetir. "
              "Da próxima vez, só aviso o que for novo.")
    else:
        print("Nada novo por enquanto.")
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    import time as _time
    _args = sys.argv[1:]
    _cont = 0
    for _i, _a in enumerate(_args):
        if _a == "--continuo" and _i + 1 < len(_args):
            _cont = int(_args[_i + 1])
    while True:
        main()
        if not _cont:
            break
        print(f"\nAguardando {_cont} segundos... (Ctrl+C para parar)")
        _time.sleep(_cont)
