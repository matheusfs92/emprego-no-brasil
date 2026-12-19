#!/usr/bin/env python3
"""Fila de casos enviados pela barra do site Emprego no Brasil.

A barra do site (seção "Viu uma empresa fechando ou demitindo?") abre uma
issue pública já preenchida no repositório, com o título começando por
[CASO-ENVIADO]. Este script lê essa fila (API pública do GitHub, sem token),
extrai empresa/cidade/tipo/link, marca o que já parece estar na lista oficial
e, com --registrar, entrega os casos novos para a esteira automática
(registrar-sinal, com dedupe por link). Nada entra na lista oficial aqui:
a Muse confirma a fonte e o Matheus autoriza, como nos outros sinais.

Uso:
  python3 fila_casos.py                 # só mostra a fila (não grava nada)
  python3 fila_casos.py --registrar     # registra casos novos na esteira
  python3 fila_casos.py --offline arq.json   # teste com issues salvas em arquivo
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
import urllib.request
from pathlib import Path

REPO = "matheusfs92/emprego-no-brasil"
API = f"https://api.github.com/repos/{REPO}/issues?state=open&per_page=100"
MARCADOR = "[CASO-ENVIADO]"
BASE = Path(__file__).resolve().parent
EMPRESAS_MD = Path.home() / "workspace/goals/varredura-empresas-fechando/hidden_files/empresas.md"
ESTEIRA = Path.home() / "workspace/esteira-automatica/esteira.py"


def norm(texto):
    texto = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in texto if not unicodedata.combining(c)).lower()


def buscar_issues(offline=None):
    if offline:
        return json.loads(Path(offline).read_text(encoding="utf-8"))
    import os
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "fila-casos-emprego"}
    token = os.environ.get("GITHUB_TOKEN")  # opcional; sem ele vale o limite público
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(API, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 403:
            print(json.dumps({"erro": "GitHub limitou a leitura pública (403). "
                              "Tente de novo mais tarde ou rode com GITHUB_TOKEN."},
                             ensure_ascii=False))
            sys.exit(2)
        raise


def extrair(issue):
    corpo = issue.get("body") or ""
    titulo = (issue.get("title") or "").replace(MARCADOR, "").strip()
    def campo(nome):
        m = re.search(rf"^-\s*{nome}:\s*(.+)$", corpo, re.M)
        return m.group(1).strip() if m else ""
    link = campo("Link")
    if not link:
        m = re.search(r"https?://\S+", corpo)
        link = m.group(0) if m else ""
    empresa, _, cidade = titulo.partition(" — ")
    return {
        "issue": issue.get("number"),
        "issue_url": issue.get("html_url"),
        "criado_em": issue.get("created_at"),
        "empresa": empresa.strip(),
        "cidade_uf": cidade.strip(),
        "tipo": campo("Tipo"),
        "link": link,
        "observacao": campo("Observação"),
        "titulo": titulo,
    }


def ja_na_lista(caso, texto_lista):
    nome = norm(caso["empresa"])
    return bool(nome and len(nome) > 3 and nome in texto_lista)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--registrar", action="store_true",
                    help="registra casos novos na esteira (dedupe por link)")
    ap.add_argument("--offline", help="arquivo JSON com issues (teste, sem rede)")
    args = ap.parse_args()

    issues = [i for i in buscar_issues(args.offline)
              if MARCADOR in (i.get("title") or "") and "pull_request" not in i]
    texto_lista = norm(EMPRESAS_MD.read_text(encoding="utf-8")) if EMPRESAS_MD.exists() else ""
    casos = []
    for issue in issues:
        caso = extrair(issue)
        caso["parece_ja_na_lista"] = ja_na_lista(caso, texto_lista)
        casos.append(caso)

    novos = [c for c in casos if not c["parece_ja_na_lista"] and c["link"]]
    resultado = {"fila_total": len(casos), "casos": casos,
                 "para_conferir": len(novos)}
    (BASE / "fila.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1),
                                    encoding="utf-8")

    if args.registrar and novos and ESTEIRA.exists():
        itens = [{"titulo": c["titulo"] or c["empresa"], "link": c["link"],
                  "empresa": c["empresa"], "cidade_uf": c["cidade_uf"],
                  "tipo": c["tipo"], "observacao": c["observacao"],
                  "issue_url": c["issue_url"]} for c in novos]
        proc = subprocess.run(
            [sys.executable, str(ESTEIRA), "registrar-sinal", "--origem", "fila-site"],
            input=json.dumps({"itens": itens}, ensure_ascii=False),
            capture_output=True, text=True)
        resultado["esteira"] = proc.stdout.strip() or proc.stderr.strip()

    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
