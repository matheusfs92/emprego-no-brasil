#!/usr/bin/env python3
"""Vigia de empresas fechando/cortando vagas no Brasil (sem IA, sem login).

Busca RSS público do Google News, filtra por palavras-chave, compara com a
lista conhecida (dados.json) e com o estado de itens já vistos, e só sinaliza
itens NOVOS relevantes. Feito para rodar como hook: o wrapper bash lê a última
linha JSON deste script e decide silent/wake.

Uso:
  vigia.py --test    # mostra classificação de tudo que pegou hoje, sem gravar estado
  vigia.py           # modo hook: grava estado; primeira execução só semeia (baseline)
  vigia.py --dry-run # modo hook sem gravar estado (dry_run do hook não consome detecção)
  vigia.py --test-offline # 5 casos de 17/12/2026, sem rede/estado
"""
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

HOME = os.path.expanduser("~")
DADOS_CANDIDATOS = [
    os.path.join(HOME, "workspace/site-emprego/dados.json"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados.json"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dados.json"),
    "dados.json",
]
DADOS = next((c for c in DADOS_CANDIDATOS if os.path.exists(c)),
             DADOS_CANDIDATOS[0])
STATE = os.path.join(HOME, "hooks/state/vigia-empresas-state.json")
LOG = os.path.join(HOME, "workspace/vigia-empresas/vigia.log")

# Consultas ao Google News (fechamento/demissão no Brasil). Para cobrir um
# setor/cidade que escapou, adicione uma consulta aqui e teste com --test.
# Consulta nova pode trazer ruído: confira o resultado antes de deixar rodando.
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
    # 18/12/2026: BK Bank em monitoramento (liquidação extrajudicial
    # decretada em 17/12/2026, vagas não informadas; fora da lista)
    '"BK Bank" demissões OR fechamento OR funcionários OR trabalhadores OR sindicato',
    # 19/12/2026: Metalúrgica Olivo (Siderópolis/SC) em monitoramento
    # aprovado pelo Matheus (greve desde 26/11/2026, salário atrasado
    # desde set/2026, RJ desde jun/2025, liminar 11/12/2026; sem
    # fechamento nem demissão em massa confirmados; fora da lista)
    '"Metalúrgica Olivo" demissões OR fechamento OR falência OR leilão OR trabalhadores OR greve',
    # 20/12/2026: Matheus decidiu NÃO aplicar ainda; só monitoramento.
    # Anúncio já conhecido é baseline em monitoramento_20_12(); gatilho
    # novo (número, fechamento efetivo, sentença, transferência,
    # confirmação primária, reabertura/novo ocupante) acorda.
    '"São Jorge Atacado da Construção" Taquara OR "Novo Hamburgo" demissões OR funcionários OR fechamento OR reabertura',
    '"Cia. da Terra" Brasília autofalência OR falência OR demissões OR funcionários OR reabertura',
    '"Rainha das Noivas" Esteio reabertura OR vagas OR "novo ocupante" OR fechamento',
    '"Rancho Atacadista" Candelária Monaco OR reabertura OR vagas OR fechamento',
    '"Líder Atacadista" Laguna OR Imbituba OR "Capivari de Baixo" demissões OR transferência OR fechamento OR venda',
    '"Capco Brasil" demissões OR demitidos OR funcionários OR sindicato OR empresa',
    'VRS OR DECO Mangels "Três Corações" demissões OR desligamentos OR sindicato OR trabalhadores',
    # 17/12/2026: escaparam da varredura (RD Station, Senior Sistemas,
    # Grupo Massa, Cybelar, Banco Sofisa) - sindicato de tecnologia/
    # jornalistas/bancários e rede fechando lojas no interior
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
    # 18/12/2026: Lepper Joinville escapou (encerra producao, portal regional)
    '"encerra produção" OR "encerrou a produção" fábrica trabalhadores sindicato Brasil',
    '"encerra" fábrica têxtil trabalhadores desligados sindicato Brasil',
    # 19/12/2026: Frigorifico 3 Irmaos (Braco do Norte/SC) escapou; so apareceu
    # em post de portal regional no Facebook, fora do Google News
    '"encerra atividades" frigorífico OR abatedouro trabalhadores Brasil',
    '"anuncia encerramento" OR "anunciou o encerramento" empresa trabalhadores anos Brasil',
    # 20/12/2026: Mega Outlet Guarulhos escapou (só vídeo no X, sem
    # matéria); sinal pego pelo Matheus, fechamento não confirmado.
    '"Mega Outlet Guarulhos" OR megaoutletguarulhos fechamento OR demissões OR funcionários OR reabertura',
    '"outlet" "fechando as portas" OR "fecha as portas" loja Brasil funcionários',
    # 20/12/2026: Superbom/Super Bom Rodoviária (Cidreira/RS) veio como
    # título genérico do Litoralmania no vigia-regionais; Matheus enviou
    # o comunicado oficial no Facebook e identificou rede/filial. Só
    # monitoramento/estabelecimento candidato, fora das 71/14.
    'Superbom OR "Super Bom" Cidreira OR Imbé OR "Litoral Norte" encerramento OR fechamento OR demissões OR funcionários OR transferência OR reabertura',
    '"encerramento de atividades" filial supermercado funcionários Brasil',
    '"fecha filial" supermercado funcionários OR demissões Brasil',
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
    '"loja fechando as portas" outlet OR comércio Brasil',
    '"encerramento de atividades" filial supermercado Brasil',
    '"fecha filial" supermercado OR mercado Brasil',
]

# Empresas em monitoramento (fora das 60): novidade confirmada aqui DEVE acordar.
MONITORING = ["marcopolo", "bograntex", "boca grande", "engenharia do corpo",
              "agrogalaxy", "grupo dolly", "tv cultura", "vulcabras",
              "pro-matre", "pró-matre", "grupo gt", "gt bios", "sebominas",
              "qintess", "cimcorp", "jp servicos integrados", "jp servicos",
              "bk bank", "metalurgica olivo",
              # 20/12/2026: só monitoramento por decisão do Matheus;
              # fora das 71/14, baseline/gatilhos em monitoramento_20_12().
              "sao jorge atacado", "cia da terra", "rainha das noivas",
              "rancho atacadista", "lider atacadista", "capco",
              "vrs mangels", "deco mangels", "mega outlet guarulhos",
              "superbom", "super bom rodoviaria",
              # 16/12/2026: Ditália (Monte Belo do Sul/RS) sinalizada pelo
              # vigia-regionais, fora das 61, aguardando decisão do Matheus;
              # se entrar na lista, o check de conhecido roda antes e vence.
              "ditalia"]

# Termo forte de fechamento/demissão na manchete (sem acento, minúsculo).
# Sozinho não basta: precisa de CONTEXT junto e nenhum EXCLUDE.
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
           "transportadora", "universidade", "jornalistas", "bancarios",
           "tecnologia", "emissora", "sindicato",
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
           "inscricoes abertas"]
# Fechamento fora do Brasil não entra (padrão Casa Americana/Stellantis/Danone).
# 16/12/2026: país/cidade estrangeira em qualquer posição ("Ciudad del Este,
# Paraguai" escapava do antigo "no paraguai"). Exceção em classify(): empresa
# SAINDO do Brasil para fora é caso brasileiro (categoria oficial).
FOREIGN = ["alemanha", "estados unidos", "argentina", "paraguai", "china",
           "mexico", "canada", "europa", "portugal", "espanha", "japao",
           "coreia", "america do norte", "ciudad del este", "uruguai",
           "bolivia", "peru", "colombia", "venezuela", "chile"]
SAINDO_DO_BRASIL = ["sai do brasil", "saindo do brasil", "deixa o brasil",
                    "deixando o brasil", "encerra operacao no brasil",
                    "encerra operacoes no brasil", "fecha fabrica no brasil",
                    "fecha unidade no brasil", "saiu do brasil"]

# Contexto que NÃO é caso novo (checados 15-16/12/2026, fora da lista):
# fechar aos domingos != fechamento; redução de horário/escala != demissão;
# sair da recuperação judicial != falência nova (fechamentos antigos reciclados).
EXCLUDE_CONTEXTO = [
    ("fecha aos domingos", "fechamento só aos domingos, não é fechamento (Preta Supermercados)"),
    ("fechar aos domingos", "fechamento só aos domingos, não é fechamento (Preta Supermercados)"),
    ("fechamento aos domingos", "fechamento só aos domingos, não é fechamento (Preta Supermercados)"),
    ("nao abrira aos domingos", "não abrir aos domingos não é fechamento (Preta Supermercados)"),
    ("nao abre aos domingos", "não abrir aos domingos não é fechamento (Preta Supermercados)"),
    ("deixa de abrir aos domingos", "não abrir aos domingos não é fechamento (Preta Supermercados)"),
    ("reducao de horario", "redução de horário não é demissão (Ceasa Natal 5x2)"),
    ("reduz horario", "redução de horário não é demissão (Ceasa Natal 5x2)"),
    ("horario reduzido", "redução de horário não é demissão (Ceasa Natal 5x2)"),
    ("escala 5x2", "mudança de escala 5x2 não é demissão (Ceasa Natal)"),
    ("jornada 5x2", "mudança de escala 5x2 não é demissão (Ceasa Natal)"),
    ("sai da recuperacao judicial", "saída da recuperação judicial não é falência nova (Americanas)"),
    ("saiu da recuperacao judicial", "saída da recuperação judicial não é falência nova (Americanas)"),
    ("deixa a recuperacao judicial", "saída da recuperação judicial não é falência nova (Americanas)"),
    ("deixou a recuperacao judicial", "saída da recuperação judicial não é falência nova (Americanas)"),
    ("encerra recuperacao judicial", "saída da recuperação judicial não é falência nova (Americanas)"),
    ("fim da recuperacao judicial", "saída da recuperação judicial não é falência nova (Americanas)"),
    # 18/12/2026: "Bancos vão fechar sete dias nos feriados de Natal e Ano
    # Novo" (O Sul) é o calendário da Febraban (agências fechadas 25/12,
    # 31/12 e 01/01, volta 04/01), não fechamento/demissão. Demissão real
    # em banco ("Banco Sofisa demite bancários") não casa estes padrões.
    ("fechar sete dias nos feriados", "fechamento de feriado (calendário Febraban), não é fechamento de empresa"),
    ("fechar nos feriados", "fechamento de feriado, não é fechamento de empresa"),
    ("fecham nos feriados", "fechamento de feriado, não é fechamento de empresa"),
    ("fechamento nos feriados", "fechamento de feriado, não é fechamento de empresa"),
    ("feriados de natal e ano novo", "calendário de feriado de fim de ano, não é fechamento de empresa"),
    ("funcionamento dos bancos", "calendário de funcionamento bancário, não é fechamento de empresa"),
    ("expediente bancario", "calendário de expediente bancário, não é fechamento de empresa"),
]


# Título genérico sem nome da empresa (checados 16/12/2026): o dedupe por
# nome não pega e republicação vira "novo". Padrão específico -> classe certa.
TITULO_GENERICO = [
    ("empresa de moda e vestuario fecha fabrica e transfere producao",
     "conhecido",
     "título genérico da Lunelli (Luiz Alves/SC), já nº 28 da lista",
     "lunelli"),
    ("imbroglio na venda da fabrica leiloada apos ter ido a falencia",
     "monitoramento",
     "título genérico da Ditália (Monte Belo do Sul/RS), aguardando decisão",
     "grupo ditalia"),
    ("rede de lojas de eletrodomesticos que cresceu nos anos 1980",
     "novo",
     "título genérico da Cybelar (fecha lojas no interior de SP)",
     "cybelar"),
    ("fabrica de automoveis encerra producao apos mais de 1 milhao de veiculos serem fabricados",
     "conhecido",
     "título genérico da Toyota (Indaiatuba/SP, fechou 30/06/2026), já na lista",
     "toyota"),
    ("empresa de onibus helios tem falencia decretada",
     "conhecido",
     "Hélios (Carazinho/RS), falência de 01/12/2026, já nº 54 da lista",
     "helios coletivos e cargas"),
    ("frigorifico encerra atividades apos quase 30 anos em santa catarina",
     "conhecido",
     "Frigorífico 3 Irmãos (Braço do Norte/SC), já nº 71 da lista",
     "frigorifico 3 irmaos"),
]


def contexto_nao_e_caso(texto_norm):
    """(motivo|None) p/ padrões reais que não viram caso novo. Reusado pela esteira."""
    for padrao, motivo in EXCLUDE_CONTEXTO:
        if padrao in texto_norm:
            return motivo
    return None


# Estabelecimento pequeno: termo forte + contexto de comércio local.
# Vai para a contagem separada, nunca para a lista de empresas.
STRONG_ESTAB = ["fecha as portas", "fechar as portas", "fechou as portas",
                "encerra atividades", "encerramento", "anuncia fechamento",
                "fechamento", "ultimo dia", "despedida", "encerra",
                "fecha", "fechou"]
# Tipo de comércio que conta como estabelecimento (café, restaurante, loja).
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
    except Exception as exc:  # sem lista, vigia ainda funciona, só sinaliza mais
        print(f"aviso: não li {DADOS}: {exc}", file=sys.stderr)
    return sorted(set(names))


ESTAB_CONHECIDOS = ["Oni Coffee House", "Preta Cat Café",
                   "Turnes Bike Shop (Casa Turnes)", "Babylândia",
                   "Do'Art Pizzaria"]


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


def monitoramento_20_12(head):
    """Casos que Matheus mandou só monitorar em 20/12/2026.

    Retorna (classe, motivo) ou None. O fato já conhecido é baseline e
    não acorda repetido; só gatilho novo vira classe monitoramento.
    Nada aqui entra na lista oficial nem muda contagem.
    """
    numero = bool(re.search(
        r"\b\d+\s*(funcionarios|trabalhadores|empregados|demitidos|desligados)\b",
        head))
    if "sao jorge atacado" in head:
        if (numero or any(x in head for x in (
                "fechou as lojas", "fechou lojas", "encerrou as atividades",
                "fechamento efetivo", "fecha as portas", "ultimo dia",
                "nova loja", "reabre", "reabertura", "recontrata",
                "volta a contratar"))):
            return "monitoramento", ("São Jorge Atacado: gatilho novo "
                                     "(número/fechamento efetivo/nova loja/"
                                     "recontratação)")
        return "ruido", ("São Jorge Atacado: anúncio de 18/12/2026 das lojas "
                         "de Taquara/Novo Hamburgo já conhecido, monitoramento")
    if "cia da terra" in head or "cia. da terra" in head:
        if (any(x in head for x in (
                "sentenca", "decreta falencia", "falencia decretada",
                "demissoes confirmadas", "reabre", "reabertura",
                "volta a contratar")) or
                (numero and any(x in head for x in
                                ("demit", "deslig", "funcionarios")))):
            return "monitoramento", ("Cia. da Terra: gatilho novo "
                                     "(sentença/demissões/reabertura)")
        return "ruido", ("Cia. da Terra: encerramento/autofalência pedida em "
                         "08/12/2026 já conhecidos, monitoramento")
    if "rainha das noivas" in head:
        if any(x in head for x in (
                "reabre", "reabertura", "novo ocupante", "nova loja",
                "abre vagas", "esta contratando", "volta a contratar")):
            return "monitoramento", ("Rainha das Noivas: gatilho novo "
                                     "(reabertura/novo ocupante/vagas)")
        return "ruido", ("Rainha das Noivas: encerramento anunciado em "
                         "17/12/2026 já conhecido, monitoramento")
    if "rancho atacadista" in head:
        if any(x in head for x in (
                "monaco inaugura", "monaco abre", "inaugura unidade",
                "abre unidade", "reabre", "reabertura", "novo ocupante",
                "abre vagas", "esta contratando", "volta a contratar")):
            return "monitoramento", ("Rancho Atacadista: gatilho novo "
                                     "(novo ocupante/reabertura/vagas)")
        return "ruido", ("Rancho Atacadista: encerramento de 29/11/2026 "
                         "já conhecido, monitoramento")
    if "lider atacadista" in head:
        if (numero or any(x in head for x in (
                "transferencia concluida", "funcionarios transferidos",
                "trabalhadores transferidos", "fechamento efetivo",
                "fechou as lojas", "fechou lojas", "venda concluida",
                "compradores assumem", "grupo koch assume",
                "grupo pereira assume", "demissoes", "demitidos"))):
            return "monitoramento", ("Líder Atacadista: gatilho novo "
                                     "(demissões/transferência/fechamento/"
                                     "venda concluída)")
        return "ruido", ("Líder Atacadista: fechamento/venda anunciados "
                         "até fev/2027 já conhecidos, monitoramento")
    if re.search(r"\bcapco\b", head):
        if (numero or any(x in head for x in (
                "empresa confirma", "capco confirma", "nota oficial",
                "posicionamento da empresa", "confirma demissoes",
                "demissoes confirmadas"))):
            return "monitoramento", ("Capco Brasil: gatilho novo "
                                     "(número/confirmação)")
        return "ruido", ("Capco Brasil: demissões sem número denunciadas "
                         "em 18/12/2026 já conhecidas, monitoramento")
    if re.search(r"\b(vrs|deco)\b", head) and any(x in head for x in (
            "mangels", "tres coracoes", "terceiriz")):
        if any(x in head for x in (
                "sindicato confirma", "empresa confirma", "nota oficial",
                "confirma demissoes", "demissoes confirmadas",
                "desligamentos confirmados", "confirmou os desligamentos")):
            return "monitoramento", ("VRS/DECO: confirmação primária nova; "
                                     "conferir sobreposição com Mangels")
        return "ruido", ("VRS/DECO: sinal secundário de ~450 afetados já "
                         "conhecido, sem confirmação primária, monitoramento")
    if ("superbom" in head or "super bom" in head or
            "tradicional rede de supermercados anuncia fechamento de filial "
            "no litoral norte" in head):
        if (numero or any(x in head for x in (
                "demissoes", "demitidos", "desligamentos",
                "funcionarios transferidos", "trabalhadores transferidos",
                "transferencia de funcionarios",
                "transferencia de trabalhadores", "nova filial",
                "fecha outra", "fechamento de outra", "encerra outra",
                "reabre", "reabertura", "novo ocupante",
                "abre vagas", "esta contratando", "volta a contratar"))):
            return "monitoramento", ("Superbom Cidreira: gatilho novo "
                                     "(número/transferência/outra filial/"
                                     "reabertura/novo ocupante)")
        return "ruido", ("Superbom Rodoviária Cidreira: encerramento da "
                         "filial em 19/12/2026 já conhecido, "
                         "estabelecimento candidato em monitoramento")
    return None

def classify(item, known, known_estab=()):
    """Retorna (classe, motivo): novo | estabelecimento | monitoramento |
    conhecido | ruido | estrangeiro | antigo"""
    t = norm(item["title"])
    # título do Google News vem "Manchete - Veículo"; o veículo não deve filtrar
    head = t.rsplit(" - ", 1)[0] if " - " in t else t
    monitorado = monitoramento_20_12(head)
    if monitorado:
        return monitorado
    if any(x in head for x in EXCLUDE):
        return "ruido", "termo excluído"
    nao_caso = contexto_nao_e_caso(head)
    if nao_caso:
        return "ruido", nao_caso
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
        if any(x in head for x in FOREIGN) and "no brasil" not in head and not any(x in head for x in SAINDO_DO_BRASIL):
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
    # BK Bank (monitoramento desde 18/12/2026): número de funcionários
    # sozinho acorda — vagas não foram informadas na liquidação de
    # 17/12/2026. A liquidação em si é baseline (sem STRONG, cai fora).
    if "bk bank" in head and re.search(
            r"\d+\s*(funcionarios|trabalhadores|empregados|demitidos)", head):
        return "monitoramento", "BK Bank: número de funcionários divulgado"
    if not any(x in head for x in STRONG):
        return "ruido", "sem palavra-chave forte"
    if not any(x in head for x in CONTEXT):
        return "ruido", "sem contexto de empresa/emprego"
    if any(x in head for x in FOREIGN) and "no brasil" not in head and not any(x in head for x in SAINDO_DO_BRASIL):
        return "estrangeiro", "fechamento fora do Brasil"
    for name in MONITORING:
        if name in head:
            return "monitoramento", f"empresa em monitoramento: {name}"
    return "novo", "palavra-chave forte + contexto, empresa fora da lista"


def item_id(item):
    head = norm(item["title"]).rsplit(" - ", 1)[0]
    return hashlib.sha256(head.encode()).hexdigest()[:16]


def merge_seen(seen_list, new_ids, cap=20000):
    """Acrescenta ids novos preservando a ordem de chegada.

    25/12/2026: o corte antigo era sorted(seen)[-3000:], que descartava
    para sempre os ids de hash baixo e reacordava os mesmos itens de
    hora em hora (bug visto no vigia-regionais: JBS/Katy/Jussara).
    """
    seen = set(seen_list)
    merged = list(seen_list)
    for iid in new_ids:
        if iid not in seen:
            seen.add(iid)
            merged.append(iid)
    return merged[-cap:]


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
    for manchete, esperado in [
            ("Banco Central decreta liquidação extrajudicial do BK Bank",
             "ruido"),
            ("BK Bank demite funcionários após liquidação extrajudicial",
             "monitoramento"),
            ("Sindicato diz que BK Bank tem 180 funcionários sem destino",
             "monitoramento")]:
        cls = classify({"title": manchete}, depois)[0]
        print(f"{'OK ' if cls == esperado else 'FALHA'} bk-bank={cls} "
              f"(esperado {esperado}) | {manchete}")
        if cls != esperado:
            falhas.append(manchete)
    for manchete, esperado in [
            ("Trabalhadores da Metalúrgica Olivo seguem em greve por salários atrasados",
             "ruido"),
            ("Metalúrgica Olivo demite funcionários em Siderópolis",
             "monitoramento"),
            ("Metalúrgica Olivo fecha fábrica e demite trabalhadores",
             "monitoramento")]:
        cls = classify({"title": manchete}, depois)[0]
        print(f"{'OK ' if cls == esperado else 'FALHA'} olivo={cls} "
              f"(esperado {esperado}) | {manchete}")
        if cls != esperado:
            falhas.append(manchete)
    for manchete, esperado in [
            ("São Jorge Atacado da Construção anuncia fechamento das lojas de Taquara e Novo Hamburgo com fim da escala 6x1", "ruido"),
            ("São Jorge Atacado confirma 80 funcionários demitidos em Taquara e Novo Hamburgo", "monitoramento"),
            ("Cia. da Terra anuncia encerramento e pede autofalência em Brasília", "ruido"),
            ("Justiça decreta falência da Cia. da Terra e confirma demissões em Brasília", "monitoramento"),
            ("Rainha das Noivas anuncia encerramento das atividades em Esteio", "ruido"),
            ("Rainha das Noivas reabre em Esteio e abre vagas", "monitoramento"),
            ("Rancho Atacadista encerrou atividades em Candelária e Monaco deve assumir prédio", "ruido"),
            ("Monaco inaugura unidade no antigo Rancho Atacadista de Candelária e abre vagas", "monitoramento"),
            ("Líder Atacadista anuncia fechamento de três lojas até fevereiro de 2027", "ruido"),
            ("Líder Atacadista conclui transferência de funcionários e fechou lojas em Laguna", "monitoramento"),
            ("Sindicato denuncia demissões na Capco Brasil sem informar número", "ruido"),
            ("Capco Brasil confirma 45 funcionários demitidos no Rio de Janeiro", "monitoramento"),
            ("Post cita 450 trabalhadores afetados em VRS e DECO ligadas à Mangels", "ruido"),
            ("Sindicato confirma demissões na VRS e DECO ligadas à Mangels em Três Corações", "monitoramento"),
            ("Tradicional rede de supermercados anuncia fechamento de filial no Litoral Norte - Litoralmania", "ruido"),
            ("Superbom encerra atividades da filial Rodoviária em Cidreira", "ruido"),
            ("Superbom confirma 35 funcionários transferidos após fechar filial em Cidreira", "monitoramento"),
            ("Superbom anuncia fechamento de outra filial no Litoral Norte", "monitoramento"),
            ("Fábrica de automóveis encerra produção após mais de 1 milhão de veículos serem fabricados - Agência GBC", "conhecido")]:
        cls = classify({"title": manchete}, depois)[0]
        print(f"{'OK ' if cls == esperado else 'FALHA'} monitoramento-20-12={cls} "
              f"(esperado {esperado}) | {manchete}")
        if cls != esperado:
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
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--test-offline", action="store_true")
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
    seen_list = state.get("seen", []) if state else []
    seen_ids = set(seen_list)

    fresh = [c for c in classified
             if c["class"] in ("novo", "monitoramento", "estabelecimento")
             and c["id"] not in seen_ids]

    # Baseline: primeira execução só semeia o estado, sem acordar ninguém
    # (o teste manual já mostrou o que havia hoje).
    wake = bool(fresh) and not first_run

    if not args.dry_run:
        new_seen = merge_seen(seen_list, [c["id"] for c in classified])
        save_state({"seen": new_seen,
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
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main() or 0)
