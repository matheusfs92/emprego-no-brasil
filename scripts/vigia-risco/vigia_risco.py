#!/usr/bin/env python3
"""Alerta de empresa grande em risco ANTES da demissão (sem IA, sem login).

Item 5 autorizado pelo Matheus em 16/12/2026 (projeto Emprego no Brasil,
61 empresas, ~18.581 vagas). Complementa os vigias existentes:
  - vigia-empresas: fechamento/corte já anunciado;
  - vigia-acoes: preço de VULC3/POMO4/AGXY3 (queda forte);
  - radar-trabalhista: demissão coletiva / ação coletiva / RJ em geral.
Este vigia procura SINAIS PRECOCES em empresa grande ou já monitorada:
dívida alta, recuperação judicial, atraso de salário, ação caindo forte
(notícia) e leilão de planta/fábrica — antes de virar demissão em massa.

Regra de ouro: sinal daqui entra como MONITORAMENTO para confirmação
humana. Nunca entra direto na lista oficial, nunca altera total/vagas,
nunca posta nada. Quem confirma a fonte é gente; quem autoriza é o Matheus.

Fontes: RSS público do Google News (consultas dirigidas, sem login).
Sem burlar bloqueio. Janela de 7 dias, dedupe por título/link (estado
próprio), silêncio sem sinal novo, 1ª execução só semeia o baseline.

Baseline do já conhecido em 16/12/2026 (NÃO acorda repetido):
  - Vulcabras: ação -55% em 12 meses (monitoramento, sem demissão);
  - Hospital Pró-Matre (Juazeiro/BA): salário atrasado há 5 meses
    (atraso MAIOR que 5 meses fura o baseline e acorda);
  - Medabil: já está na lista oficial; leilão/dívida dela já tratados
    (falência/demissão nova dela acorda como atualização);
  - Engenharia do Corpo: recuperação judicial já concedida (04/12/2026);
  - Marcopolo: PDV/layoff sem número confirmado (monitoramento);
  - AgroGalaxy: recuperação judicial/dívida já conhecidas;
  - Bograntex/Boca Grande: monitoramento sem demissão confirmada
    (sinal de risco novo dela acorda normalmente);
  - Grupo Dolly: recuperação judicial antiga já conhecida;
  - TV Cultura: "demissão em massa" sem número/fonte já vista
    (com número de demitidos ou fechamento, acorda);
  - Grupo GT (Caeté/MG): plano de recuperação judicial homologado em
    15/12/2026, ~400 funcionários, sem demissão/fechamento confirmado
    (monitoramento aprovado pelo Matheus em 17/12/2026; falência,
    demissão em massa, fechamento, atraso de salário ou leilão acordam);
  - Qintess (São Paulo/SP): recuperação judicial aceita, ~1,5 mil
    funcionários, sem demissão/fechamento confirmado (monitoramento
    aprovado pelo Matheus em 17/12/2026; falência, demissão,
    fechamento, novo atraso de salário ou leilão acordam);
  - JP Serviços Integrados (Rio de Janeiro/RJ): terceirizada das
    cozinhas da PMERJ, salário atrasado e processos sancionatórios
    já conhecidos (monitoramento aprovado pelo Matheus em
    17/12/2026; demissão, fechamento, contrato rompido, falência
    ou greve acordam);
  - BK Bank: liquidação extrajudicial decretada em 17/12/2026,
    vagas/funcionários não informados (monitoramento desde
    18/12/2026; demissão, fechamento ou número de funcionários
    acordam);
  - São Jorge Atacado, Cia. da Terra, Rainha das Noivas, Rancho
    Atacadista, Líder Atacadista, Capco e VRS/DECO: decisão do
    Matheus em 20/12/2026 de NÃO aplicar ainda, só monitoramento;
    fato já conhecido é baseline, gatilho novo acorda.
  - Metalúrgica Olivo (Siderópolis/SC): greve desde 26/11/2026,
    salário atrasado desde setembro/2026, férias vencidas, FGTS
    sem depósito há ~2 anos, recuperação judicial desde
    junho/2025 (dívida ~R$ 130,7 milhões), liminar de 11/12/2026
    mandando pagar atrasados e autorizando rescisão indireta,
    quadro ~400-450 funcionários (fontes divergem), sem
    fechamento nem demissão em massa confirmados (monitoramento
    aprovado pelo Matheus em 19/12/2026: "Ok vamos acompanhar
    então"; falência, fechamento, demissão em massa/coletiva ou
    leilão de planta acordam).

Uso:
  vigia_risco.py --test         # varre ao vivo e mostra classificação, sem gravar
  vigia_risco.py --test-offline # testa filtros/baseline sem internet
  vigia_risco.py --simulacao    # prova que sinal novo acordaria (não grava)
  vigia_risco.py                # modo hook: grava estado, imprime JSON
  vigia_risco.py --dry-run      # modo hook sem gravar estado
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
STATE = os.environ.get("VIGIA_RISCO_STATE") or os.path.join(
    HOME, "hooks/state/vigia-risco-state.json")
LOG = os.environ.get("VIGIA_RISCO_LOG") or os.path.join(
    HOME, "workspace/vigia-risco/vigia-risco.log")

JANELA_DIAS = 7          # só notícia dos últimos 7 dias acorda
UA = "Mozilla/5.0 vigia-risco (projeto Emprego no Brasil; RSS publico)"

# ---------------------------------------------------------------- consultas
# (rótulo, consulta Google News). Acrescentar sempre NO FIM da lista.
# Trilha A: empresas monitoradas/grandes nomeadas (baseline abaixo).
# Trilha B: empresa grande genérica com sinal precoce no Brasil.
QUERIES = [
    ("monitorada-vulcabras",
     'Vulcabras dívida OR "recuperação judicial" OR "salário atrasado" OR leilão OR falência OR demissões'),
    ("monitorada-pro-matre",
     '"Pró-Matre" Juazeiro salário OR atraso OR demissões OR fechamento OR greve'),
    ("monitorada-marcopolo",
     'Marcopolo dívida OR "recuperação judicial" OR "salário atrasado" OR leilão OR falência OR PDV OR demissões'),
    ("monitorada-bograntex",
     'Bograntex OR "Boca Grande" dívida OR "recuperação judicial" OR "salário atrasado" OR leilão OR falência OR demissões'),
    ("monitorada-engenharia-do-corpo",
     '"Engenharia do Corpo" dívida OR "recuperação judicial" OR falência OR fechamento OR demissões'),
    ("monitorada-agrogalaxy",
     'AgroGalaxy dívida OR "recuperação judicial" OR falência OR demissões OR leilão'),
    ("monitorada-grupo-dolly",
     '"Grupo Dolly" dívida OR "recuperação judicial" OR falência OR fechamento OR demissões OR leilão'),
    ("monitorada-tv-cultura",
     '"TV Cultura" demissões OR fechamento OR dívida OR crise'),
    ("lista-medabil",
     'Medabil leilão OR dívida OR falência OR demissões OR fechamento'),
    # Trilha B — sinais precoces genéricos (empresa grande no Brasil)
    ("geral-recuperacao-judicial",
     '"recuperação judicial" empresa OR fábrica OR indústria OR rede OR grupo funcionários Brasil'),
    ("geral-salario-atrasado",
     '"salários atrasados" OR "salário atrasado" fábrica OR empresa OR funcionários OR trabalhadores Brasil'),
    ("geral-leilao-planta",
     'leilão fábrica OR planta OR indústria OR unidade empresa Brasil trabalhadores'),
    ("geral-divida-alta",
     'dívida bilionária OR "dívida de R$" empresa OR indústria OR rede recuperação judicial Brasil'),
    ("geral-acao-despenca",
     'ações despencam OR "ação despenca" empresa demissões OR dívida OR "recuperação judicial" Brasil'),
    ("geral-falencia",
     '"falência decretada" OR "decreta falência" empresa OR fábrica OR indústria OR rede Brasil'),
    # 17/12/2026: Grupo GT em monitoramento (plano de RJ homologado
    # 15/12/2026 em Caeté/MG, ~400 funcionários; aprovado pelo Matheus)
    ("monitorada-grupo-gt",
     '"Grupo GT" OR "GT Bios" OR Sebominas dívida OR "recuperação judicial" OR "salário atrasado" OR leilão OR falência OR demissões OR fechamento'),
    # 17/12/2026: Qintess em monitoramento (RJ aceita, ~1,5 mil
    # funcionários, sem demissão/fechamento confirmado; aprovado pelo Matheus)
    ("monitorada-qintess",
     'Qintess OR Cimcorp dívida OR "recuperação judicial" OR "salário atrasado" OR leilão OR falência OR demissões OR fechamento'),
    # 17/12/2026: JP Serviços Integrados em monitoramento (terceirizada
    # cozinhas PMERJ, salário atrasado/processos; aprovado pelo Matheus)
    ("monitorada-jp-servicos",
     '"JP Serviços Integrados" OR "JP Serviços" PMERJ OR cozinhas OR batalhões salário OR demissões OR fechamento OR contrato OR greve'),
    # 18/12/2026: BK Bank em monitoramento (liquidação extrajudicial
    # decretada em 17/12/2026, vagas não informadas; fora da lista)
    ("monitorada-bk-bank",
     '"BK Bank" liquidação OR demissões OR fechamento OR funcionários OR trabalhadores OR sindicato'),
    # 19/12/2026: Metalúrgica Olivo (Siderópolis/SC) em monitoramento
    # (greve/atraso salarial/RJ/liminar já conhecidos, sem fechamento
    # nem demissão em massa confirmados; aprovado pelo Matheus)
    ("monitorada-metalurgica-olivo",
     '"Metalúrgica Olivo" greve OR salário OR demissões OR fechamento OR falência OR leilão OR "rescisão indireta" OR trabalhadores'),
    # 20/12/2026: só monitoramento, sem aplicar nas 71/14.
    ("monitorada-sao-jorge-atacado",
     '"São Jorge Atacado da Construção" Taquara OR "Novo Hamburgo" demissões OR funcionários OR fechamento OR reabertura'),
    ("monitorada-cia-da-terra",
     '"Cia. da Terra" Brasília autofalência OR falência OR demissões OR funcionários OR reabertura'),
    ("monitorada-rainha-das-noivas",
     '"Rainha das Noivas" Esteio reabertura OR vagas OR "novo ocupante" OR fechamento'),
    ("monitorada-rancho-atacadista",
     '"Rancho Atacadista" Candelária Monaco OR reabertura OR vagas OR fechamento'),
    ("monitorada-lider-atacadista",
     '"Líder Atacadista" Laguna OR Imbituba OR "Capivari de Baixo" demissões OR transferência OR fechamento OR venda'),
    ("monitorada-capco",
     '"Capco Brasil" demissões OR demitidos OR funcionários OR sindicato OR empresa'),
    ("monitorada-vrs-deco",
     'VRS OR DECO Mangels "Três Corações" demissões OR desligamentos OR sindicato OR trabalhadores'),
]

# Empresas nomeadas: (nome exibido, termos normalizados na manchete)
MONITORADAS = [
    ("Vulcabras", ["vulcabras"]),
    ("Hospital Pró-Matre (Juazeiro/BA)", ["pro-matre", "pro matre"]),
    ("Marcopolo", ["marcopolo"]),
    ("Bograntex / Boca Grande", ["bograntex", "boca grande"]),
    ("Engenharia do Corpo", ["engenharia do corpo"]),
    ("AgroGalaxy", ["agrogalaxy", "agro galaxy"]),
    ("Grupo Dolly", ["grupo dolly", "dolly"]),
    ("TV Cultura", ["tv cultura", "cultura tambem corta", "cultura corta funcionarios"]),
    ("Grupo GT (Caeté/MG)", ["grupo gt", "gt bios", "sebominas"]),
    ("Qintess (São Paulo/SP)", ["qintess", "cimcorp"]),
    ("JP Serviços Integrados (Rio de Janeiro/RJ)", ["jp servicos integrados", "jp servicos"]),
    ("BK Bank", ["bk bank"]),
    ("Metalúrgica Olivo (Siderópolis/SC)", ["metalurgica olivo", "olivo sideropolis"]),
    # 20/12/2026: só monitoramento por decisão do Matheus.
    ("São Jorge Atacado da Construção (Taquara/Novo Hamburgo/RS)", ["sao jorge atacado"]),
    ("Cia. da Terra (Brasília/DF)", ["cia da terra", "cia. da terra"]),
    ("Rainha das Noivas (Esteio/RS)", ["rainha das noivas"]),
    ("Rancho Atacadista (Candelária/RS)", ["rancho atacadista"]),
    ("Líder Atacadista (Laguna/Imbituba/Capivari de Baixo/SC)", ["lider atacadista"]),
    ("Capco Brasil (Rio de Janeiro/RJ)", ["capco"]),
    ("VRS/DECO ligadas à Mangels (Três Corações/MG)", ["vrs mangels", "deco mangels", "vrs e deco", "vrs/deco"]),
    ("Medabil (já na lista oficial)", ["medabil"]),
]

# Tipos de sinal precoce: (tipo, termos normalizados)
SINAIS = [
    ("recuperacao_judicial", ["recuperacao judicial", "recuperacao extrajudicial",
                              "liquidacao extrajudicial"]),
    ("falencia", ["falencia"]),
    ("atraso_salario", ["salario atrasado", "salarios atrasados", "atraso de salario",
                        "atraso salarial", "sem receber salario", "nao pagou salario",
                        "nao pagou os salarios", "salarios em atraso", "folha atrasada", "atrasa salarios",
                        "atrasam salarios", "atraso nos salarios", "sem salario"]),
    ("leilao_planta", ["leilao"]),
    ("divida_alta", ["divida bilionaria", "divida de r$", "divida milionaria",
                     "endividamento", "inadimplencia", "calote", "nao pagou fornecedores",
                     "deve r$", "divida cresce", "divida dispara"]),
    ("acao_caindo_forte", ["acoes despencam", "acao despenca", "acoes desabam",
                           "acao desaba", "acoes caem forte", "queda forte das acoes",
                           "acoes derretem", "papel despenca", "acao cai", "acoes caem", "acao desvaloriza",
                           "acoes desvalorizam", "cai em 12 meses", "queda de 55"]),
    ("demissao_ou_fechamento", ["demissao em massa", "demissoes em massa",
                                "demite funcionarios", "demite trabalhadores",
                                "demite ", "demissoes", "demitidos",
                                "fechamento", "fecha fabrica", "fecha unidade",
                                "encerra atividades", "paralisacao da producao",
                                "suspende a producao", "greve", "encerramento",
                                "fechou", "encerrou", "transferidos",
                                "transferencia de funcionarios",
                                "trabalhadores afetados"]),
]

# Contexto de empresa grande (trilha genérica): sem isso, leilão/dívida de
# imóvel, carro ou pessoa física vira ruído.
CONTEXT = ["empresa", "fabrica", "industria", "planta", "unidade", "rede",
           "grupo", "funcionarios", "trabalhadores", "empregados", "lojas",
           "hospital", "transportadora", "varejo", "supermercado", "montadora",
           "usina", "frigorifico", "textil", "calcados", "siderurgica"]

# Ruído conhecido: esporte, política, leilão de bem público/imóvel/veículo,
# dívida pública/pessoal, opinião/explicativo.
EXCLUDE = ["futebol", "tecnico", "treinador", "jogador", "clube", "selecao",
           "pede demissao", "pediu demissao", "ministro", "secretario",
           "leilao de imovel", "leilao de imoveis", "leilao de veiculo",
           "leilao de veiculos", "leilao de carro", "leilao da receita",
           "leilao de bens", "leilao de mercadorias", "leilao do governo",
           "leilao de energia", "leilao de transmissao", "leilao de petroleo",
           "leilao de baterias", "leilao de concessao", "primeiro leilao",
           # 18/12/2026: leilão de energia/baterias vencido (venda/investimento,
           # ex. Windey em Camaçari/BA) não é leilão de planta em dificuldade;
           # a ordem "baterias após leilão" escapava do "leilao de baterias".
           "baterias apos leilao", "leilao nacional", "leiloes nacionais",
           "armazenamento de energia", "vence leilao", "venceu leilao",
           "vencedora do leilao", "vencedor do leilao", "apos vencer leilao",
           "divida publica", "divida do governo", "divida externa",
           "divida do brasil", "divida dos estados", "divida ativa",
           "cartao de credito", "nome sujo", "serasa", "concurso",
           "vagas de emprego", "esta contratando", "abre vagas", "inaugura",
           "entenda", "o que muda", "opiniao", "coluna", "editorial",
           "e fake", "checamos", "fact-check", "boato", "horoscopo",
           "loteria", "bbb", "novela", "reality"]

# Fora do Brasil não entra (padrão Casa Americana/Stellantis).
# 19/12/2026: manchete portuguesa sem o nome do país ("Fábrica da antiga
# Triumph vai hoje a leilão por 5,7 milhões de euros - RTP", Sacavém/
# Loures, Portugal, leilão de 2018 reciclado) escapava porque só o valor
# em euros denunciava ser fora do Brasil; milhões/milhão de euros fora.
FOREIGN = ["paraguai", "argentina", "mexico", "estados unidos", "eua",
           "china", "alemanha", "portugal", "espanha", "italia", "franca",
           "reino unido", "japao", "coreia", "india", "chile", "colombia",
           "uruguai", "bolivia", "peru", "venezuela", "canada", "australia",
           "milhoes de euros", "milhao de euros"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def head_of(title):
    t = norm(title)
    return t.rsplit(" - ", 1)[0] if " - " in t else t


def _meses_atraso(head):
    m = re.search(r"(\d{1,2})\s*mes(?:es)?\b", head)
    return int(m.group(1)) if m else None


def _baseline(head, empresa, tipos):
    """Motivo se a manchete repete o já conhecido; senão None.

    Piora de verdade fura o baseline: atraso maior, falência, fechamento
    ou demissão com número viram sinal mesmo em empresa monitorada.
    """
    forte_novo = ("falencia" in tipos or any(x in head for x in
                  ("demissao em massa", "demissoes em massa", "fechamento",
                   "encerra atividades", "fecha fabrica", "fecha unidade")))
    if empresa == "Vulcabras":
        # -55% em 12 meses já conhecido; notícia de queda da ação, sozinha,
        # é o monitoramento de sempre (preço quem vigia é o vigia-acoes).
        if not forte_novo and "recuperacao_judicial" not in tipos \
                and "atraso_salario" not in tipos and "leilao_planta" not in tipos:
            return "Vulcabras: queda da ação (-55% em 12m) já conhecida, monitoramento"
    if empresa and empresa.startswith("Hospital Pró-Matre"):
        meses = _meses_atraso(head)
        if meses is not None and meses > 5:
            return None  # atraso piorou além dos 5 meses conhecidos: acorda
        if not forte_novo:
            return "Pró-Matre: atraso de salário de 5 meses já conhecido, monitoramento"
    if empresa and empresa.startswith("Medabil"):
        if "falencia decretada" not in head and "decreta falencia" not in head:
            return "Medabil já está na lista oficial; leilão/dívida/fechamento já tratados"
    if empresa == "Engenharia do Corpo":
        if "recuperacao_judicial" in tipos and not forte_novo:
            return "Engenharia do Corpo: RJ já concedida em 04/12/2026, monitoramento"
    if empresa == "Marcopolo":
        if ("pdv" in head or "layoff" in head or "demissoes voluntarias" in head) and not forte_novo \
                and "recuperacao_judicial" not in tipos \
                and "atraso_salario" not in tipos and "leilao_planta" not in tipos:
            return "Marcopolo: PDV/layoff sem número confirmado já conhecido, monitoramento"
    if empresa == "AgroGalaxy":
        if "falencia decretada" in head or "decreta falencia" in head:
            return None
        if "atraso_salario" not in tipos and "leilao_planta" not in tipos \
                and "demissao em massa" not in head and "fechamento" not in head:
            return "AgroGalaxy: RJ/dívida/pedidos de falência já conhecidos, monitoramento"
    if empresa == "Grupo Dolly":
        if "demissao em massa" not in head and "fechamento" not in head \
                and "atraso_salario" not in tipos:
            return "Grupo Dolly: RJ/falência/dívida já conhecidas, monitoramento"
    if empresa and empresa.startswith("Grupo GT"):
        # Plano de RJ homologado em 15/12/2026 já conhecido; piora
        # (falência/demissão em massa/fechamento/atraso/leilão) acorda.
        if not forte_novo and "atraso_salario" not in tipos \
                and "leilao_planta" not in tipos:
            return "Grupo GT: plano de RJ homologado em 15/12/2026 já conhecido, monitoramento"
    if empresa and empresa.startswith("Qintess"):
        # RJ aceita já conhecida; piora (falência/demissão/fechamento/
        # novo atraso de salário/leilão) acorda como monitoramento.
        piora = (forte_novo or "atraso_salario" in tipos
                 or "leilao_planta" in tipos
                 or any(x in head for x in ("demissao", "demissoes", "demite",
                                            "demitidos", "desligamentos",
                                            "layoff", "greve")))
        if not piora:
            return "Qintess: RJ aceita já conhecida, monitoramento"
    if empresa and empresa.startswith("JP Serviços"):
        # Atraso de salário/processo sancionatório já conhecidos;
        # piora (demissão/fechamento/contrato rompido/falência/greve) acorda.
        piora = (forte_novo or any(x in head for x in
                 ("demissao", "demissoes", "demite", "demitidos",
                  "desligamentos", "layoff", "greve", "contrato rompido",
                  "rompe contrato", "rescisao do contrato", "rescinde contrato",
                  "contrato rescindido", "perde contrato", "encerra contrato")))
        if not piora:
            return "JP Serviços Integrados: salário atrasado/processos já conhecidos, monitoramento"
    if empresa == "BK Bank":
        # Liquidação extrajudicial de 17/12/2026 já conhecida; piora
        # (demissão/fechamento/número de funcionários) acorda.
        # "encerra atividades" sozinho NÃO é piora: é a própria liquidação
        # recontada (Plantão Brasil 17/12: "Banco Central encerra
        # atividades do BK Bank..."), por isso não usa forte_novo aqui.
        piora = (any(x in head for x in
                 ("falencia", "demissao em massa", "demissoes em massa",
                  "fechamento", "fecha fabrica", "fecha unidade",
                  "demissao", "demissoes", "demite", "demitidos",
                  "desligamentos", "layoff", "greve"))
                 or bool(re.search(r"\d+\s*(funcionarios|trabalhadores|empregados|demitidos)", head)))
        if not piora:
            return "BK Bank: liquidação extrajudicial de 17/12/2026 já conhecida, monitoramento"
    if empresa and empresa.startswith("Metalúrgica Olivo"):
        # Greve desde 26/11/2026, salário atrasado desde set/2026,
        # RJ desde jun/2025 e liminar/rescisão indireta de 11/12/2026
        # já conhecidos; piora (falência/fechamento/demissão em
        # massa ou coletiva/demitidos/leilão) acorda.
        piora = (forte_novo or "leilao_planta" in tipos
                 or any(x in head for x in
                        ("demissao em massa", "demissoes em massa",
                         "demissao coletiva", "demissoes coletivas",
                         "demite", "demitidos", "desligamentos",
                         "layoff", "pdv", "encerra atividades",
                         "fecha fabrica", "fecha unidade")))
        if not piora:
            return ("Metalúrgica Olivo: greve/atraso salarial/RJ/"
                    "liminar de 11/12/2026 já conhecidos, monitoramento")
    if empresa and empresa.startswith("São Jorge Atacado"):
        numero = bool(re.search(r"\b\d+\s*(funcionarios|trabalhadores|empregados|demitidos)\b", head))
        if not (numero or any(x in head for x in (
                "fechou as lojas", "fechou lojas", "encerrou as atividades",
                "fechamento efetivo", "fecha as portas", "nova loja",
                "reabre", "reabertura", "recontrata"))):
            return ("São Jorge Atacado: anúncio de 18/12/2026 já conhecido, "
                    "monitoramento")
    if empresa and empresa.startswith("Cia. da Terra"):
        numero = bool(re.search(r"\b\d+\s*(funcionarios|trabalhadores|empregados|demitidos)\b", head))
        if not (any(x in head for x in (
                "sentenca", "decreta falencia", "falencia decretada",
                "demissoes confirmadas", "reabre", "reabertura")) or
                (numero and any(x in head for x in ("demit", "deslig")))):
            return ("Cia. da Terra: encerramento/autofalência pedida em "
                    "08/12/2026 já conhecidos, monitoramento")
    if empresa and empresa.startswith("Rainha das Noivas"):
        if not any(x in head for x in (
                "reabre", "reabertura", "novo ocupante", "nova loja")):
            return ("Rainha das Noivas: encerramento de 17/12/2026 já "
                    "conhecido, monitoramento")
    if empresa and empresa.startswith("Rancho Atacadista"):
        if not any(x in head for x in (
                "monaco inaugura", "monaco abre", "inaugura unidade",
                "abre unidade", "reabre", "reabertura", "novo ocupante")):
            return ("Rancho Atacadista: encerramento de 29/11/2026 já "
                    "conhecido, monitoramento")
    if empresa and empresa.startswith("Líder Atacadista"):
        numero = bool(re.search(r"\b\d+\s*(funcionarios|trabalhadores|empregados|demitidos)\b", head))
        if not (numero or any(x in head for x in (
                "transferencia concluida", "funcionarios transferidos",
                "trabalhadores transferidos", "fechamento efetivo",
                "fechou as lojas", "fechou lojas", "venda concluida",
                "compradores assumem", "demissoes", "demitidos"))):
            return ("Líder Atacadista: fechamento/venda até fev/2027 já "
                    "conhecidos, monitoramento")
    if empresa and empresa.startswith("Capco"):
        numero = bool(re.search(r"\b\d+\s*(funcionarios|trabalhadores|empregados|demitidos)\b", head))
        if not (numero or any(x in head for x in (
                "empresa confirma", "capco confirma", "nota oficial",
                "posicionamento da empresa", "confirma demissoes",
                "demissoes confirmadas"))):
            return ("Capco Brasil: demissões sem número de 18/12/2026 já "
                    "conhecidas, monitoramento")
    if empresa and empresa.startswith("VRS/DECO"):
        if not any(x in head for x in (
                "sindicato confirma", "empresa confirma", "nota oficial",
                "confirma demissoes", "demissoes confirmadas",
                "desligamentos confirmados", "confirmou os desligamentos")):
            return ("VRS/DECO: sinal secundário de ~450 afetados já "
                    "conhecido, sem confirmação primária, monitoramento")
    if empresa == "TV Cultura":
        tem_numero = bool(re.search(r"\d+\s*(demitid|funcionari|trabalhador|empregad)", head))
        if not tem_numero and "fechamento" not in head and "falencia" not in head:
            return "TV Cultura: demissão sem número/fonte já vista, monitoramento"
    return None


# Padrões genéricos já conhecidos (mesmo evento, manchete sem o nome):
KNOWN_PATTERNS = [
    (r"rede de academias.*(recuperacao judicial|falencia).*(190|191)",
     "Engenharia do Corpo: RJ de R$ 190 mi já conhecida, monitoramento"),
    (r"(rejeita|nega|negou|rejeitou).*(pedido|pedidos) de falencia",
     "pedido de falência rejeitado não é piora nova"),
    (r"falencia.*(rejeitada|negada)", "falência rejeitada/negada não é piora nova"),
    (r"(estruturas metalicas|construcao metalica|gigante da construcao).*(leilao|divida|fecha|demite|encerra)",
     "Medabil (estruturas metálicas, leilão/dívida/fechamento) já na lista oficial"),
    # 17/12/2026: título genérico sem nome acordou de novo — é a Maré Mansa
    # (Currais Novos/RN, falência 26/11/2026, já na lista oficial desde
    # 13/12), republicada pela PGFN em 15/12 e pelo Portal Contábeis em 16/12.
    (r"(rede varejista|varejista de moveis).*(rn|rio grande do norte|currais novos)",
     "Maré Mansa (Currais Novos/RN, falência 26/11/2026) já na lista oficial"),
    (r"(rn|rio grande do norte|currais novos).*(rede varejista|varejista de moveis)",
     "Maré Mansa (Currais Novos/RN, falência 26/11/2026) já na lista oficial"),
    # 17/12/2026: título genérico sem nome é a JP Serviços Integrados
    # (cozinhas/ranchos da PMERJ, monitoramento aprovado pelo Matheus);
    # atraso/processo já conhecido, sem demissão/fechamento confirmado.
    (r"cozinhas? (de|dos) batalhoes.*(salario atrasado|processo)",
     "JP Serviços Integrados: salário atrasado/processos PMERJ já conhecidos, monitoramento"),
]

DADOS = os.environ.get("VIGIA_RISCO_DADOS") or os.path.join(
    HOME, "workspace/site-emprego/dados.json")
_NOMES_GENERICOS = {"inter", "record", "globo", "abb", "sbt", "nomad", "csn"}


def _listadas():
    """Nomes das 61 empresas já na lista oficial (dados.json), p/ não
    acordar de novo pelo caso já tratado — quem cobre é o vigia-empresas."""
    try:
        with open(DADOS, encoding="utf-8") as f:
            empresas = json.load(f).get("empresas", [])
    except Exception:
        return []
    nomes = []
    for e in empresas:
        bruto = re.sub(r"\(.*?\)", "", e.get("empresa", ""))
        for parte in bruto.split("/"):
            nome = norm(parte)
            if len(nome) >= 5 and nome not in _NOMES_GENERICOS:
                nomes.append(nome)
    return nomes


LISTADAS = _listadas()

# Atraso de salário genérico exige porte/contexto industrial ou número
# grande — senão vira flood de terceirizada/hospital pequeno (a trilha
# nomeada, ex. Pró-Matre, continua valendo sem isso).
CONTEXT_ATRASO = ["fabrica", "industria", "empresa", "rede", "grupo", "usina",
                  "frigorifico", "montadora", "planta", "transportadora",
                  "supermercado", "varejo"]


def classify(title):
    """(classe, empresa, tipo_sinal, motivo): sinal | conhecido | ruido.

    Sinal daqui é sempre tipo_caso=monitoramento (confirmação humana).
    """
    head = head_of(title)
    empresa = None
    for nome, termos in MONITORADAS:
        if any(t in head for t in termos):
            empresa = nome
            break
    tipos = [tipo for tipo, termos in SINAIS if any(t in head for t in termos)]
    if re.search(r"(cai\w*|queda de|despenca\w*|desaba\w*)\s+\d{1,3}\s?%", head) \
            and "acao_caindo_forte" not in tipos:
        tipos.append("acao_caindo_forte")
    # BK Bank: número de funcionários sozinho também acorda (vagas não
    # informadas na liquidação de 17/12/2026; baseline decide o resto).
    if empresa == "BK Bank" and re.search(
            r"\d+\s*(funcionarios|trabalhadores|empregados|demitidos)", head) \
            and "demissao_ou_fechamento" not in tipos:
        tipos.append("demissao_ou_fechamento")
    # 20/12/2026: número/confirmação em monitorada nova também acorda;
    # baseline decide se é só o fato já conhecido.
    if empresa and empresa.startswith(("São Jorge Atacado", "Cia. da Terra",
                                       "Líder Atacadista", "Capco")) and re.search(
            r"\b\d+\s*(funcionarios|trabalhadores|empregados|demitidos)\b", head) \
            and "demissao_ou_fechamento" not in tipos:
        tipos.append("demissao_ou_fechamento")
    if empresa and empresa.startswith("VRS/DECO") and any(x in head for x in (
            "sindicato confirma", "empresa confirma", "nota oficial")) \
            and "demissao_ou_fechamento" not in tipos:
        tipos.append("demissao_ou_fechamento")
    # PDV/layoff em monitorada também é sinal precoce (baseline decide).
    if empresa and ("pdv" in head or "layoff" in head) \
            and "demissao_ou_fechamento" not in tipos:
        tipos.append("demissao_ou_fechamento")
    if not tipos:
        return "ruido", empresa, None, "nenhum sinal precoce na manchete"
    if any(x in head for x in EXCLUDE):
        return "ruido", empresa, tipos[0], "ruído conhecido (esporte/política/leilão de bem/dívida pública)"
    if not empresa and any(x in head for x in FOREIGN):
        return "ruido", empresa, tipos[0], "fora do Brasil"
    if not empresa and not any(c in head for c in CONTEXT):
        return "ruido", empresa, tipos[0], "sinal sem contexto de empresa grande"
    if not empresa:
        for pattern, why in KNOWN_PATTERNS:
            if re.search(pattern, head):
                return "conhecido", empresa, tipos[0], why
        for nome in LISTADAS:
            if nome in head:
                return "conhecido", nome.title(), tipos[0], \
                    f"{nome} já está na lista oficial; caso já tratado"
        if tipos == ["atraso_salario"] and not any(c in head for c in CONTEXT_ATRASO) \
                and not re.search(r"\b[1-9]\d{2,}\s*(funcionarios|trabalhadores|empregados)", head):
            return "ruido", empresa, tipos[0], "atraso de salário sem contexto de empresa grande"
        if tipos == ["demissao_ou_fechamento"] and "brasil" not in head \
                and not re.search(r"\b(ac|al|ap|am|ba|ce|df|es|go|ma|mt|ms|mg|pa|pb|pr|pe|pi|rj|rn|rs|ro|rr|sc|sp|se|to)\b", head):
            return "ruido", empresa, tipos[0], "demissão genérica sem contexto Brasil (pode ser corte global)"
    if empresa:
        motivo = _baseline(head, empresa, tipos)
        if motivo:
            return "conhecido", empresa, tipos[0], motivo
    return "sinal", empresa, tipos[0], (
        f"{empresa or 'empresa grande (genérico)'}: {', '.join(tipos)} — "
        "monitoramento para confirmação humana, nunca lista direta")


# ------------------------------------------------------------------- coleta
def fetch_query(query):
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        if not title or not link:
            continue
        when = None
        try:
            when = parsedate_to_datetime(it.findtext("pubDate") or "")
        except Exception:
            when = None
        items.append({"title": title, "link": link,
                      "published": when.isoformat() if when else None})
    return items


def item_id(item):
    # Dedupe por título normalizado (sem o nome do veículo) + link.
    chave = head_of(item["title"]) + "|" + (item.get("link") or "")
    return hashlib.sha256(chave.encode()).hexdigest()[:16]


def collect():
    seen, items, errors, fontes = set(), [], [], {}
    for i, (label, query) in enumerate(QUERIES):
        if i:
            time.sleep(2)  # Google News limita rajada (HTTP 429)
        try:
            found = fetch_query(query)
            fontes[label] = len(found)
            for it in found:
                if item_id(it) in seen:
                    continue
                seen.add(item_id(it))
                it["fonte_consulta"] = label
                items.append(it)
        except Exception as exc:  # fonte que falha não quebra o vigia
            fontes[label] = f"erro: {exc}"
            errors.append(f"{label}: {exc}")
    return items, fontes, errors


def evaluate(items, now):
    """Classifica e separa sinais dentro da janela. Retorna (sinais, contagens)."""
    cutoff = now - timedelta(days=JANELA_DIAS)
    sinais, contagens = [], {"sinal": 0, "conhecido": 0, "ruido": 0, "fora_da_janela": 0}
    for it in items:
        classe, empresa, tipo, motivo = classify(it["title"])
        it["_classe"], it["_empresa"], it["_tipo"], it["_motivo"] = classe, empresa, tipo, motivo
        if it.get("published"):
            try:
                if datetime.fromisoformat(it["published"]) < cutoff:
                    contagens["fora_da_janela"] += 1
                    continue
            except Exception:
                pass
        contagens[classe] += 1
        if classe == "sinal":
            sinais.append({
                "titulo": it["title"], "title": it["title"], "link": it["link"],
                "empresa": empresa, "tipo_sinal": tipo,
                "tipo_caso": "monitoramento", "motivo": motivo,
                "published": it.get("published"),
                "fonte_consulta": it.get("fonte_consulta"),
                "id": item_id(it),
            })
    # Mesmo evento em vários veículos (títulos parecidos) acorda UMA vez:
    # agrupa por tipo + semelhança de palavras significativas da manchete.
    _stop = {"de", "da", "do", "das", "dos", "em", "no", "na", "nos", "nas",
             "para", "por", "com", "apos", "sobre", "e", "a", "o", "os", "as",
             "um", "uma", "que", "se", "ao", "contra", "empresa", "funcionarios",
             "trabalhadores", "salarios", "atrasados", "recuperacao", "judicial"}
    unicos = []
    for sinal in sinais:
        palavras = {w for w in re.findall(r"[a-z0-9]+", head_of(sinal["titulo"]))
                    if w not in _stop and len(w) > 2}
        duplicado = False
        for outro in unicos:
            if outro["tipo_sinal"] != sinal["tipo_sinal"]:
                continue
            outras = {w for w in re.findall(r"[a-z0-9]+", head_of(outro["titulo"]))
                      if w not in _stop and len(w) > 2}
            if palavras and outras and len(palavras & outras) / min(len(palavras), len(outras)) >= 0.4:
                duplicado = True
                break
        if not duplicado:
            unicos.append(sinal)
    contagens["sinal_mesmo_evento_agrupado"] = len(sinais) - len(unicos)
    return unicos, contagens


# -------------------------------------------------------------------- testes
CASOS_OFFLINE = [
    # (manchete, classe esperada) — baseline conhecido NÃO acorda
    ("Vulcabras cai 55% em 12 meses e ação segue pressionada - Valor", "conhecido"),
    ("Hospital Pró-Matre, em Juazeiro, está há 5 meses com salários atrasados - G1", "conhecido"),
    ("Medabil vai a leilão por dívida milionária - Jornal Local", "conhecido"),
    ("Engenharia do Corpo tem recuperação judicial concedida pela Justiça - G1", "conhecido"),
    ("Marcopolo abre PDV para funcionários da fábrica - Portal RS", "conhecido"),
    ("AgroGalaxy apresenta plano de recuperação judicial por dívida - Valor", "conhecido"),
    ("Grupo Dolly segue em recuperação judicial - Estadão", "conhecido"),
    ("TV Cultura faz demissão em massa, dizem funcionários - Portal", "conhecido"),
    # piora / sinal novo ACORDA (como monitoramento)
    ("Hospital Pró-Matre completa 7 meses de salários atrasados em Juazeiro - G1", "sinal"),
    ("Vulcabras pede recuperação judicial e preocupa trabalhadores - Valor", "sinal"),
    ("Bograntex atrasa salários de funcionários da fábrica - Portal SC", "sinal"),
    ("TV Cultura demite 120 funcionários em corte anunciado - Folha", "sinal"),
    ("Rede de supermercados pede recuperação judicial com dívida bilionária - G1", "sinal"),
    ("Fábrica de calçados vai a leilão e trabalhadores temem fechamento - Portal", "sinal"),
    ("Indústria atrasa salários de 800 funcionários há três meses - G1", "sinal"),
    ("Ações despencam após empresa revelar dívida bilionária e demissões - Valor", "sinal"),
    # ruído NÃO acorda
    ("Leilão de imóveis da Caixa tem casas a partir de R$ 50 mil - G1", "ruido"),
    ("Dívida pública federal sobe e preocupa economistas - Valor", "ruido"),
    ("Técnico pede demissão após derrota do clube no futebol - GE", "ruido"),
    ("Fábrica na Argentina pede recuperação judicial e demite funcionários - Agência", "ruido"),
    ("Vulcabras aprova pagamento de juros sobre capital próprio - Valor", "ruido"),
    ("Com dívida de R$ 43 milhões, dona da marca infantil Boca Grande pede recuperação judicial em Jaraguá do Sul - NSC Total", "sinal"),
    ("Rede de academias entra em recuperação judicial com R$ 190 mi - iG Economia", "conhecido"),
    ("AgroGalaxy: Justiça rejeita pedidos de falência, mas fecha cerco sobre a recuperação judicial - AgFeed", "conhecido"),
    ("Medabil fecha fábrica em Chapecó e demite cerca de 70 trabalhadores - CLICSC", "conhecido"),
    ("Spotify demite quase 400 funcionários e prepara novos cortes - NSC Total", "ruido"),
    ("Funcionários da APAE denunciam salários atrasados e incerteza sobre o 13º - Portal", "ruido"),
    ("Primeiro leilão de baterias do Brasil impulsiona a indústria com investimentos - gov.br", "ruido"),
    ("Empresa gaúcha de estruturas metálicas encerra unidade após leilão e enfrenta dívida de R$ 830 milhões - Agência GBC", "conhecido"),
    # 17/12/2026: Maré Mansa já listada (título genérico); Grupo GT entrou
    # em monitoramento aprovado pelo Matheus: homologação é baseline,
    # piora (demissão/fechamento/atraso) acorda.
    ("Justiça decreta falência de rede varejista no RN - Portal Contábeis", "conhecido"),
    ("Com mais de 32 anos de história e 400 funcionários, Grupo GT tem plano de recuperação judicial homologado - CompreRural", "conhecido"),
    ("Grupo GT anuncia demissão em massa de funcionários em Caeté - Portal MG", "sinal"),
    ("GT Bios atrasa salários de funcionários e trabalhadores protestam - Portal MG", "sinal"),
    # 17/12/2026: Qintess em monitoramento aprovado pelo Matheus:
    # RJ aceita é baseline, piora (demissão/atraso/fechamento) acorda.
    ("Qintess entra em recuperação judicial com dívida de R$ 497 milhões - Baguete", "conhecido"),
    ("Qintess anuncia demissão em massa de funcionários - Portal TI", "sinal"),
    ("Qintess atrasa salários de funcionários e sindicato protesta - Portal TI", "sinal"),
    ("Cimcorp fecha unidade e demite trabalhadores - Portal TI", "sinal"),
    # 17/12/2026: JP Serviços Integrados em monitoramento aprovado:
    # atraso/processo é baseline, piora acorda.
    ("PM abre 9º processo contra empresa das cozinhas de batalhões por salário atrasado - Ururau", "conhecido"),
    ("JP Serviços Integrados atrasa salários de funcionários das cozinhas da PM - Ururau", "conhecido"),
    ("JP Serviços Integrados demite funcionários e PM rompe contrato das cozinhas - Ururau", "sinal"),
    ("Funcionários da JP Serviços entram em greve por salários atrasados - Portal RJ", "sinal"),
    # 18/12/2026: BK Bank em monitoramento: liquidação de 17/12 é
    # baseline, demissão/fechamento/número de funcionários acordam.
    ("Banco Central decreta liquidação extrajudicial do BK Bank - Valor", "conhecido"),
    # 18/12/2026: "encerra atividades" é a liquidação de 17/12 recontada,
    # sem demissão/número — não acorda de novo.
    ("Banco Central encerra atividades do BK Bank após denúncias de elos com o crime organizado - Plantão Brasil", "conhecido"),
    ("BK Bank demite funcionários após liquidação extrajudicial - Portal", "sinal"),
    ("Sindicato diz que BK Bank tem 180 funcionários sem destino definido - Portal", "sinal"),
    # 18/12/2026: Windey vendeu no leilão nacional de baterias e implanta
    # fábrica em Camaçari/BA (investimento) — não é leilão de planta.
    ("Chinesa Windey vende R$ 244 milhões em baterias após leilão e avança com fábrica de R$ 100 milhões na Bahia - CPG Click Petróleo e Gás", "ruido"),
    # 19/12/2026: Metalúrgica Olivo em monitoramento aprovado pelo
    # Matheus: greve/atraso/liminar são baseline, piora acorda.
    ("Trabalhadores da Metalúrgica Olivo seguem em greve por salários atrasados em Siderópolis - Jornal Razão", "conhecido"),
    ("Justiça manda Metalúrgica Olivo pagar salários atrasados e autoriza rescisão indireta - Portal Conexão Sul", "conhecido"),
    ("Metalúrgica Olivo anuncia demissão em massa de funcionários em Siderópolis - Portal SC", "sinal"),
    ("Metalúrgica Olivo fecha fábrica e demite trabalhadores em Siderópolis - Portal SC", "sinal"),
    ("Planta da Metalúrgica Olivo vai a leilão e trabalhadores temem fechamento - Portal SC", "sinal"),
    # 20/12/2026: só monitoramento; baseline não acorda, gatilho acorda.
    ("São Jorge Atacado da Construção anuncia fechamento das lojas de Taquara e Novo Hamburgo - Portal RS", "conhecido"),
    ("São Jorge Atacado confirma 80 funcionários demitidos em Taquara - Portal RS", "sinal"),
    ("Cia. da Terra anuncia encerramento e pede autofalência em Brasília - Portal DF", "conhecido"),
    ("Justiça decreta falência da Cia. da Terra em Brasília - Portal DF", "sinal"),
    ("Rainha das Noivas anuncia encerramento das atividades em Esteio - Portal RS", "conhecido"),
    ("Rancho Atacadista encerrou atividades em Candelária - Folha de Candelária", "conhecido"),
    ("Líder Atacadista anuncia fechamento de três lojas até fevereiro de 2027 - Portal SC", "conhecido"),
    ("Líder Atacadista tem funcionários transferidos após fechou lojas em Laguna - Portal SC", "sinal"),
    ("Sindicato denuncia demissões na Capco Brasil sem número - Sindipetro", "conhecido"),
    ("Capco Brasil confirma 45 funcionários demitidos - Portal RJ", "sinal"),
    ("VRS e DECO ligadas à Mangels têm 450 trabalhadores afetados, diz post - LinkedIn", "conhecido"),
    ("Sindicato confirma demissões na VRS e DECO ligadas à Mangels - Portal MG", "sinal"),
    # 19/12/2026: antiga Triumph de Sacavém/Loures (Portugal), leilão de
    # 2018 reciclado; título sem o país, só o valor em euros denunciava.
    ("Fábrica da antiga Triumph vai hoje a leilão por 5,7 milhões de euros - RTP", "ruido"),
]


def test_offline():
    falhas = 0
    for manchete, esperado in CASOS_OFFLINE:
        classe, empresa, tipo, motivo = classify(manchete)
        ok = classe == esperado
        falhas += 0 if ok else 1
        print(f"{'OK ' if ok else 'FALHOU'} [{classe:9s}] esperado={esperado:9s} "
              f"empresa={empresa} tipo={tipo} :: {manchete}")
        if not ok:
            print(f"         motivo: {motivo}")
    print(f"{len(CASOS_OFFLINE) - falhas}/{len(CASOS_OFFLINE)} casos offline passaram")
    return 1 if falhas else 0


def simulacao():
    """Prova, sem gravar nada, que sinal novo acordaria e conhecido não."""
    now = datetime.now(timezone.utc)
    fake = [
        {"title": "Fábrica Exemplo de calçados pede recuperação judicial com dívida bilionária - Portal Teste",
         "link": "https://exemplo.invalid/materia-simulada",
         "published": now.isoformat(), "fonte_consulta": "simulacao"},
        {"title": "Vulcabras cai 55% em 12 meses e ação segue pressionada - Valor",
         "link": "https://exemplo.invalid/conhecido",
         "published": now.isoformat(), "fonte_consulta": "simulacao"},
    ]
    sinais, contagens = evaluate(fake, now)
    print(json.dumps({"simulacao": True, "wake_seria": bool(sinais),
                      "sinais": sinais, "contagens": contagens},
                     ensure_ascii=False, indent=1))
    return 0 if len(sinais) == 1 else 1


# ---------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--test-offline", action="store_true")
    ap.add_argument("--simulacao", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.test_offline:
        return test_offline()
    if args.simulacao:
        return simulacao()

    now = datetime.now(timezone.utc)
    items, fontes, errors = collect()
    sinais, contagens = evaluate(items, now)

    if args.test:
        print(f"Consultas: {len(QUERIES)} | itens varridos (dedupe): {len(items)} "
              f"| janela {JANELA_DIAS} dias")
        for label, n in fontes.items():
            print(f"  fonte {label}: {n}")
        print(f"Classificação na janela: {contagens}")
        for it in items:
            if it["_classe"] in ("sinal", "conhecido") and it.get("published") \
                    and datetime.fromisoformat(it["published"]) >= now - timedelta(days=JANELA_DIAS):
                print(f"[{it['_classe']}] {it.get('published')} {it['title']}")
                print(f"    -> {it['_motivo']}")
        if errors:
            print("Erros:", errors)
        return 0

    state = None
    try:
        with open(STATE, encoding="utf-8") as f:
            state = json.load(f)
    except Exception:
        pass
    first_run = state is None
    vistos = set((state or {}).get("vistos", []))
    novos = [s for s in sinais if s["id"] not in vistos]
    wake = bool(novos) and not first_run

    if not args.dry_run:
        todos = vistos | {item_id(it) for it in items}
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"vistos": sorted(todos)[-2000:],
                       "updated_at": now.isoformat()}, f,
                      ensure_ascii=False, indent=1)
        os.replace(tmp, STATE)
        try:
            os.makedirs(os.path.dirname(LOG), exist_ok=True)
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat()} varridos={len(items)} "
                        f"contagens={contagens} novos={len(novos)} "
                        f"first_run={first_run} errors={errors}\n")
                for s in novos:
                    f.write(f"  SINAL {json.dumps(s, ensure_ascii=False)}\n")
        except Exception:
            pass

    print(json.dumps({"wake": wake, "first_run_baseline": first_run,
                      "itens_varridos": len(items), "fontes": fontes,
                      "contagens": contagens, "sinais": novos if wake else [],
                      "sinais_na_janela": len(sinais), "errors": errors},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
