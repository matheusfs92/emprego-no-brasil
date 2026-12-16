#!/usr/bin/env python3
"""Coleta dos logs reais o que os scripts fizeram hoje (para o resumo das
18:30). Não inventa: só lê linhas com a data de hoje nos logs conhecidos e
imprime um rascunho factual. Quem escreve o resumo final é o agente do
cron, cruzando com o que foi confirmado/publicado e pendências.

Uso: resumo_dia.py [--data 2026-12-16]
"""
import argparse
import json
import os
from datetime import date, datetime, timezone, timedelta

HOME = os.path.expanduser("~")
LOGS = [
    ("Vigia empresas", "workspace/vigia-empresas/vigia.log"),
    ("Vigia regionais", "workspace/vigia-empresas/vigia-regionais.log"),
    ("Vigia ações", "workspace/vigia-acoes/vigia-acoes.log"),
    ("Espelho X→Facebook", "workspace/espelho-x-facebook/espelho.log.jsonl"),
]


def linhas_do_dia(path, dia):
    """Linhas do log cuja data (UTC ou local) é o dia pedido, e os SINAL
    logo abaixo delas."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            linhas = f.read().splitlines()
    except Exception:
        return None
    # logs em UTC: o dia local -03 cobre 03:00 UTC do dia até 03:00 do outro
    ini = f"{dia}T03:00"
    fim_dia = (date.fromisoformat(dia) + timedelta(days=1)).isoformat()
    fim = f"{fim_dia}T03:00"
    do_dia, sinais = [], []
    for i, linha in enumerate(linhas):
        if linha.startswith(dia) or (ini <= linha[:16] < fim and "T" in linha[:20]):
            do_dia.append(linha)
        if '"quando": "' + dia in linha or '"quando":"' + dia in linha:
            do_dia.append(linha[:300])
        if "SINAL" in linha:
            # sinal pertence ao dia se a linha anterior é do dia
            if i and (linhas[i - 1].startswith(dia) or
                      ini <= linhas[i - 1][:16] < fim):
                sinais.append(linha.strip())
    return do_dia, sinais


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None)
    args = ap.parse_args()
    dia = args.data or datetime.now(
        timezone(timedelta(hours=-3))).date().isoformat()
    print(f"Resumo bruto dos scripts — {dia} (America/Sao_Paulo)")
    for nome, rel in LOGS:
        res = linhas_do_dia(os.path.join(HOME, rel), dia)
        if res is None:
            print(f"\n{nome}: log não encontrado ({rel})")
            continue
        do_dia, sinais = res
        print(f"\n{nome}: {len(do_dia)} rodada(s)/registro(s) hoje, "
              f"{len(sinais)} sinal(is)")
        for s in sinais[:10]:
            print(f"  {s[:220]}")
        if do_dia:
            print(f"  última linha: {do_dia[-1][:220]}")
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
