#!/usr/bin/env python3
"""Coleta dos logs reais o que os scripts fizeram hoje (para o resumo das
18:33). Não inventa: só lê linhas com a data de hoje nos logs conhecidos e
imprime um rascunho factual. Quem escreve o resumo final é o agente do
cron, cruzando com o que foi confirmado/publicado e pendências.

Inclui estimativa de tokens evitados: itens varridos nas rodadas de hoje
(soma dos counts de cada rodada, com repetição entre rodadas — é o
trabalho de leitura que a IA faria a cada rodada) x ~30 tokens por item
(manchete + fonte). É estimativa de ordem de grandeza, não medidor:
não conta o custo de construir/testar os scripts nem o que a IA gastou
confirmando sinais.

Uso: resumo_dia.py [--data 2026-12-16]
"""
import argparse
import ast
import json
import os
import re
from datetime import date, datetime, timezone, timedelta

HOME = os.path.expanduser("~")
LOGS = [
    ("Vigia empresas", "workspace/vigia-empresas/vigia.log"),
    ("Vigia regionais", "workspace/vigia-empresas/vigia-regionais.log"),
    ("Vigia ações", "workspace/vigia-acoes/vigia-acoes.log"),
    ("Vigia indicadores", "workspace/vigia-indicadores/vigia-indicadores.log"),
    ("Vigia importados", "workspace/vigia-importados/vigia-importados.log"),
    ("Radar trabalhista", "workspace/radar-trabalhista/radar-trabalhista.log"),
    ("Vigia recontratação", "workspace/vigia-recontratacao/vigia-recontratacao.log"),
    ("Conferidor de links", "workspace/conferidor-links/log.jsonl"),
    ("Espelho X→Facebook", "workspace/espelho-x-facebook/espelho.log.jsonl"),
]
# Estimativa grosseira só para o resumo do dia; não é medição de custo.
TOKENS_POR_ITEM = 30  # manchete + fonte, estimativa conservadora
TS = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})")
COUNTS = re.compile(r"""['"]?counts['"]?\s*[:=]\s*(\{[^}]*\})""")


def no_dia(linha, dia):
    """Timestamp da linha dentro do dia local (UTC-3): 03:00 UTC do dia
    até 03:00 UTC do dia seguinte. Timestamps já em -03 caem pelo prefixo
    da data local."""
    m = TS.search(linha[:80])
    if not m:
        return False
    ts = m.group(1)
    if "-03:00" in linha[:80]:
        return ts.startswith(dia)
    fim_dia = (date.fromisoformat(dia) + timedelta(days=1)).isoformat()
    return f"{dia}T03:00" <= ts < f"{fim_dia}T03:00"


def itens_da_linha(linha):
    """Itens varridos numa rodada: soma dos counts, ou total de links
    testados no conferidor. 0 quando o log não registra volume."""
    m = COUNTS.search(linha)
    if m:
        try:
            d = ast.literal_eval(m.group(1))
            return sum(v for v in d.values() if isinstance(v, int))
        except Exception:
            pass
    m = re.search(r'"total_links_testados":\s*(\d+)', linha)
    return int(m.group(1)) if m else 0


def linhas_do_dia(path, dia):
    """Linhas do log do dia pedido, os SINAL logo abaixo delas e o total
    de itens varridos nas rodadas do dia."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            linhas = f.read().splitlines()
    except Exception:
        return None
    do_dia, sinais, itens = [], [], 0
    for i, linha in enumerate(linhas):
        if no_dia(linha, dia):
            do_dia.append(linha)
            itens += itens_da_linha(linha)
        if "SINAL" in linha and i and no_dia(linhas[i - 1], dia):
            sinais.append(linha.strip())
    return do_dia, sinais, itens


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None)
    args = ap.parse_args()
    dia = args.data or datetime.now(
        timezone(timedelta(hours=-3))).date().isoformat()
    print(f"Resumo bruto dos scripts — {dia} (America/Sao_Paulo)")
    total_rodadas = total_itens = 0
    for nome, rel in LOGS:
        res = linhas_do_dia(os.path.join(HOME, rel), dia)
        if res is None:
            print(f"\n{nome}: log não encontrado ({rel})")
            continue
        do_dia, sinais, itens = res
        total_rodadas += len(do_dia)
        total_itens += itens
        extra = f", {itens} itens varridos" if itens else ""
        print(f"\n{nome}: {len(do_dia)} rodada(s)/registro(s) hoje, "
              f"{len(sinais)} sinal(is){extra}")
        for s in sinais[:10]:
            print(f"  {s[:220]}")
        if do_dia:
            print(f"  última linha: {do_dia[-1][:220]}")
    est = total_itens * TOKENS_POR_ITEM
    print(f"\nEstimativa de tokens evitados hoje: {total_rodadas} rodadas, "
          f"{total_itens} itens varridos (com repetição entre rodadas) "
          f"x ~{TOKENS_POR_ITEM} tokens/item ≈ {est} tokens "
          f"(~{est // 1000} mil). Ordem de grandeza, não medidor exato; "
          f"não desconta custo de construir/testar nem confirmações da IA.")
    try:
        with open(os.path.join(HOME, "workspace/site-emprego/dados.json"),
                  encoding="utf-8") as f:
            d = json.load(f)
        print(f"\nDados atuais: {d.get('total_empresas')} empresas, "
              f"atualizado_em {d.get('atualizado_em')}")
    except Exception as exc:
        print(f"\ndados.json não lido: {exc}")
    print("\nContador de acertos:")
    os.system(f"python3 {HOME}/workspace/contador-scripts/registrar.py --taxa")


if __name__ == "__main__":
    main()
