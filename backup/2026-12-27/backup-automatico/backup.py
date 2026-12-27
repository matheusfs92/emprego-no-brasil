#!/usr/bin/env python3
"""Backup semanal do projeto Emprego no Brasil + paginas do memorial.

Copia os arquivos-fonte locais (dados, listas, scripts e paginas) para a
pasta backup/AAAA-MM-DD/ do repositorio publico matheusfs92/emprego-no-brasil
no GitHub do Matheus, usando o helper do conector custom.github
(put-file). Nenhum segredo fica neste script: a autenticacao e do conector.

O que ENTRA: dados.json, index.html e demais fontes do site, a lista de
empresas (empresas.md e posts), os scripts de imagens/videos (make_*.py),
vigia-empresas, continuidade-emprego, as paginas .html do memorial e este
proprio script com o README.

O que NAO entra, e por que:
- Fotos, videos e audios do memorial (centenas de MB): ja estao no repo
  proprio matheusfs92/memorial-neiva, que e a copia duravel deles.
- Imagens .png geradas do site: ja estao na raiz do repo emprego-no-brasil
  (e o historico do Git guarda as versoes antigas) e podem ser geradas de
  novo a partir dos scripts + dados.json.
- Logs, __pycache__ e arquivos temporarios: nao sao fonte.
- A lista privada de audios removidos do memorial: assunto de familia,
  nao vai para o repo publico do projeto de emprego.
- Qualquer arquivo com cara de segredo (token, chave privada): o script
  recusa e avisa, em vez de publicar.

Uso:
  python3 ~/workspace/backup-automatico/backup.py [--dry-run] [--data AAAA-MM-DD]
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

HOME = pathlib.Path.home()
WORKSPACE = HOME / "workspace"
HELPER = WORKSPACE / "custom-connectors/custom.github/bin/github.py"
REPO = "matheusfs92/emprego-no-brasil"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO}/main"
SITE_DADOS = "https://matheusfs92.github.io/emprego-no-brasil/dados.json"
TAMANHO_MAX = 1_000_000  # 1 MB por arquivo; fonte maior que isso e suspeita
PAUSA_S = 1.0  # pausa entre envios, para nao bater no limite do GitHub

# Padroes de segredo: se aparecerem num arquivo, ele NAO e enviado.
SEGREDO = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|sk-[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
EXTENSOES_TEXTO = {".py", ".md", ".txt", ".json", ".html", ".yml", ".yaml", ".exemplo"}


def coletar():
    """Lista (arquivo_local, caminho_no_backup) de tudo que entra."""
    itens = []

    def add(local, destino):
        local = pathlib.Path(local)
        if local.is_file():
            itens.append((local, destino))
        else:
            print(f"AVISO: nao encontrado, pulando: {local}")

    def add_glob(pasta, padrao, destino_base):
        for p in sorted((WORKSPACE / pasta).glob(padrao)):
            if p.is_file():
                itens.append((p, f"{destino_base}/{p.name}"))

    # Site Emprego no Brasil: dados e fontes
    add(WORKSPACE / "site-emprego/dados.json", "site-emprego/dados.json")
    add_glob("site-emprego", "*.md", "site-emprego")
    # Site dividido (15/12/2026): principal + páginas temáticas .html
    add_glob("site-emprego/github", "*.html", "site-emprego/github")
    for nome in ("llms.txt", "README.md", "atualizar_ibge.py"):
        add(WORKSPACE / f"site-emprego/github/{nome}", f"site-emprego/github/{nome}")

    # Lista de empresas e posts da varredura
    add_glob("goals/varredura-empresas-fechando/hidden_files", "*.md", "listas-empresas")

    # Scripts que geram as imagens e videos
    add_glob(".", "make_*.py", "scripts-imagens-videos")

    # Vigia de empresas e pacote de continuidade (sem log nem cache)
    for padrao in ("*.py", "*.md", "*.txt", "*.yml.exemplo"):
        add_glob("vigia-empresas", padrao, "vigia-empresas")
    for padrao in ("*.py", "*.md", "*.txt", "*.json"):
        add_glob("continuidade-emprego", padrao, "continuidade-emprego")

    # Memorial: so as paginas .html (a midia ja esta no repo do memorial)
    add_glob("memorial-neiva", "*.html", "memorial-neiva-paginas")

    # Este script e o README, para o backup se explicar sozinho
    add(WORKSPACE / "backup-automatico/backup.py", "backup-automatico/backup.py")
    add(WORKSPACE / "backup-automatico/README.md", "backup-automatico/README.md")

    return itens


def conferir(local):
    """Devolve o motivo da recusa, ou None se o arquivo pode ir."""
    dados = local.read_bytes()
    if len(dados) > TAMANHO_MAX:
        return f"maior que {TAMANHO_MAX} bytes ({len(dados)})"
    if local.suffix.lower() in EXTENSOES_TEXTO or local.name.endswith(".yml.exemplo"):
        if SEGREDO.search(dados.decode("utf-8", errors="ignore")):
            return "contem padrao de segredo (token/chave)"
    return None


def enviar(local, caminho_repo, mensagem):
    # 409 = conflito passageiro (outro commit entrou no meio); tenta de novo.
    for tentativa in range(3):
        r = subprocess.run(
            [sys.executable, str(HELPER), "put-file", REPO, caminho_repo,
             str(local), mensagem],
            capture_output=True, text=True, timeout=180,
        )
        primeira = (r.stdout.strip().splitlines() or [""])[0]
        if r.returncode == 0 and primeira.startswith("2"):
            return True, primeira, ""
        if primeira != "409" or tentativa == 2:
            return False, primeira, r.stderr.strip()
        time.sleep(3 * (tentativa + 1))


def http_status(url):
    req = urllib.request.Request(url, headers={"User-Agent": "backup-emprego"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read()
    except Exception as e:  # noqa: BLE001 - queremos o codigo/motivo, nao travar
        return getattr(e, "code", 0), b""


def manifesto(data, enviados, recusados):
    linhas = [
        f"# Backup de {data} — Emprego no Brasil + memorial (fontes)",
        "",
        "Copia semanal automatica dos arquivos-fonte locais para o GitHub do",
        "Matheus, para o projeto sobreviver mesmo sem a Muse. Gerado por",
        "`scripts/backup-automatico/backup.py` (tambem copiado nesta pasta).",
        "",
        "## O que entra",
        "",
        "- `site-emprego/` — dados.json e fontes do site (index.html + páginas temáticas .html, llms.txt, atualizar_ibge.py)",
        "- `listas-empresas/` — lista de empresas da varredura (empresas.md) e posts",
        "- `scripts-imagens-videos/` — scripts make_*.py que geram imagens e videos",
        "- `vigia-empresas/` e `continuidade-emprego/` — scripts e instrucoes de continuidade",
        "- `memorial-neiva-paginas/` — paginas .html do memorial da Neiva",
        "- `backup-automatico/` — este script de backup e o README",
        "",
        "## O que nao entra, e por que",
        "",
        "- Fotos, videos e audios do memorial: ja estao no repo matheusfs92/memorial-neiva.",
        "- Imagens .png geradas: ja estao na raiz deste repo e sao geraveis de novo",
        "  a partir dos scripts + dados.json.",
        "- Logs, __pycache__ e temporarios: nao sao fonte.",
        "- Lista privada de audios removidos do memorial: assunto de familia,",
        "  nao vai para repo publico.",
        "- Arquivos com cara de segredo: o script recusa e registra aqui.",
        "",
        f"## Arquivos desta copia ({len(enviados)})",
        "",
        "| Arquivo | Bytes | SHA-256 (inicio) |",
        "|---|---|---|",
    ]
    for destino, tamanho, sha in enviados:
        linhas.append(f"| `{destino}` | {tamanho} | `{sha[:16]}` |")
    if recusados:
        linhas += ["", "## Recusados nesta copia", ""]
        linhas += [f"- `{d}`: {motivo}" for d, motivo in recusados]
    linhas.append("")
    return "\n".join(linhas)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="so lista, nao envia")
    ap.add_argument("--data", default=datetime.date.today().isoformat(),
                    help="data da pasta do backup (AAAA-MM-DD)")
    args = ap.parse_args()
    pasta = f"backup/{args.data}"

    itens = coletar()
    enviados, recusados, falhas = [], [], []
    for local, destino in itens:
        motivo = conferir(local)
        if motivo:
            recusados.append((destino, motivo))
            print(f"RECUSADO {destino}: {motivo}")
            continue
        dados = local.read_bytes()
        sha = hashlib.sha256(dados).hexdigest()
        if args.dry_run:
            print(f"[dry-run] {destino} ({len(dados)} bytes)")
            enviados.append((destino, len(dados), sha))
            continue
        ok, status, erro = enviar(local, f"{pasta}/{destino}",
                                  f"Backup semanal {args.data}: {destino}")
        print(f"{'OK ' if ok else 'ERRO'} {status} {pasta}/{destino}")
        if ok:
            enviados.append((destino, len(dados), sha))
        else:
            falhas.append((destino, status, erro))
        time.sleep(PAUSA_S)

    # Manifesto por ultimo, ja sabendo o que entrou
    texto = manifesto(args.data, enviados, recusados)
    if args.dry_run:
        print(f"\n[dry-run] {len(enviados)} arquivos iriam para {pasta}/ "
              f"({sum(t for _, t, _ in enviados)} bytes), {len(recusados)} recusados.")
        return 0
    tmp = pathlib.Path(f"/tmp/manifesto-backup-{args.data}.md")
    tmp.write_text(texto, encoding="utf-8")
    ok, status, erro = enviar(tmp, f"{pasta}/MANIFESTO.md",
                              f"Backup semanal {args.data}: manifesto")
    print(f"{'OK ' if ok else 'ERRO'} {status} {pasta}/MANIFESTO.md")
    if not ok:
        falhas.append(("MANIFESTO.md", status, erro))
    time.sleep(PAUSA_S)

    # O proprio script tambem fica publicado fora da pasta datada,
    # para ser achado facil: scripts/backup-automatico/
    for nome in ("backup.py", "README.md"):
        ok, status, erro = enviar(WORKSPACE / f"backup-automatico/{nome}",
                                  f"scripts/backup-automatico/{nome}",
                                  f"Backup automatico: atualiza {nome}")
        print(f"{'OK ' if ok else 'ERRO'} {status} scripts/backup-automatico/{nome}")
        if not ok:
            falhas.append((f"scripts/backup-automatico/{nome}", status, erro))
        time.sleep(PAUSA_S)

    # Verificacao ao vivo: arquivos principais respondem 200 no GitHub?
    print("\nVerificacao ao vivo (raw.githubusercontent.com):")
    verificacao = {}
    for rel in ("site-emprego/dados.json", "site-emprego/github/index.html",
                "site-emprego/github/estabelecimentos.html",
                "listas-empresas/empresas.md", "MANIFESTO.md"):
        codigo, _ = http_status(f"{RAW_BASE}/{pasta}/{rel}?v={args.data.replace('-', '')}")
        verificacao[rel] = codigo
        print(f"  {codigo} {pasta}/{rel}")

    # O dados.json do site publico nao pode ter sido alterado pelo backup:
    # ele tem que continuar igual ao arquivo local.
    codigo, corpo = http_status(f"{SITE_DADOS}?v={args.data.replace('-', '')}")
    local_sha = hashlib.sha256(
        (WORKSPACE / "site-emprego/dados.json").read_bytes()).hexdigest()
    site_igual = codigo == 200 and hashlib.sha256(corpo).hexdigest() == local_sha
    print(f"Site dados.json: HTTP {codigo}, igual ao local: {site_igual}")

    resumo = {
        "data": args.data, "pasta": pasta, "enviados": len(enviados),
        "bytes": sum(t for _, t, _ in enviados), "recusados": recusados,
        "falhas": falhas, "verificacao_http": verificacao,
        "site_dados_igual_ao_local": site_igual,
        "url": f"https://github.com/{REPO}/tree/main/{pasta}",
    }
    print("\nRESUMO " + json.dumps(resumo, ensure_ascii=False))
    return 1 if falhas or not all(c == 200 for c in verificacao.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
