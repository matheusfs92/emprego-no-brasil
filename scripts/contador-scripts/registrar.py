#!/usr/bin/env python3
"""Registra quem pegou cada caso novo e mostra a taxa dos scripts.

Uso:
  registrar.py --caso "Empresa (Cidade/UF)" --quem script-vigia \
      --data 2026-12-16 --obs "como pegou"
  registrar.py --taxa
"""
import argparse
import os
import re
from collections import Counter
from datetime import date

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "acertos.md")
QUEM = ["script-vigia", "script-regionais", "script-acoes", "script-espelho",
        "script-outro", "ia", "matheus", "outro"]


def ler_casos():
    casos = []
    with open(ARQUIVO, encoding="utf-8") as f:
        for linha in f:
            m = re.match(r"\|\s*(\d{4}-\d{2}-\d{2})\s*\|([^|]+)\|([^|]+)\|",
                         linha)
            if m:
                casos.append((m.group(1), m.group(2).strip(),
                              m.group(3).strip()))
    return casos


def taxa():
    casos = ler_casos()
    cont = Counter(q for _, _, q in casos)
    scripts = sum(v for k, v in cont.items() if k.startswith("script"))
    total = len(casos)
    print(f"Casos registrados: {total}")
    for quem in QUEM:
        if cont.get(quem):
            print(f"  {quem}: {cont[quem]} ({cont[quem]/total:.0%})")
    if total:
        print(f"Scripts pegaram {scripts}/{total} ({scripts/total:.0%}); "
              f"IA {cont.get('ia', 0)}, Matheus {cont.get('matheus', 0)}.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--caso")
    ap.add_argument("--quem", choices=QUEM)
    ap.add_argument("--data", default=date.today().isoformat())
    ap.add_argument("--obs", default="")
    ap.add_argument("--taxa", action="store_true")
    args = ap.parse_args()

    if args.taxa:
        taxa()
        return
    if not args.caso or not args.quem:
        ap.error("informe --caso e --quem, ou use --taxa")
    caso = args.caso.replace("|", "/")
    obs = args.obs.replace("|", "/")
    with open(ARQUIVO, "a", encoding="utf-8") as f:
        f.write(f"| {args.data} | {caso} | {args.quem} | {obs} |\n")
    print(f"Registrado: {args.data} | {caso} | {args.quem}")
    taxa()


if __name__ == "__main__":
    main()
