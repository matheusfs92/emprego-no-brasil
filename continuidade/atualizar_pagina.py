#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
atualizar_pagina.py — Atualiza a página "Emprego no Brasil" sem depender de IA nenhuma.
Projeto do Matheus Farias (@matheusfs1992): https://matheusfs92.github.io/emprego-no-brasil/

O que ele faz, de uma vez só (regra de sincronização de 14/12/2026):
  1. Adiciona a empresa nova no dados.json (lista, total_empresas, atualizado_em,
     empresas_por_estado somando o total, vagas_afetadas_aprox).
  2. Atualiza o index.html (data, card de total, card de vagas, linha nova na tabela
     de empresas, gráfico por estado refeito, barra nova no histórico e cache-bust ?v=).
     Na estrutura dividida do site (15/12/2026) tabela/cards/gráfico ficam na
     página principal mesmo; as páginas temáticas não mudam com empresa nova,
     mas o mapa (principal) precisa ser regerado pelo script do mapa.
  3. Faz backup (.bak) dos dois arquivos antes de mexer.
  4. Recusa duplicar empresa que já está na lista.
  5. Imprime um checklist de verificação no final.

Funciona de 3 jeitos:
  A) Manual, por argumentos:
       python atualizar_pagina.py --empresa "Nome" --cidade-uf "Cidade/UF" ^
           --vagas "~300" --tipo "fechando fábrica/unidade" --fonte "https://..."
  B) Com arquivo JSON (gerado por qualquer IA usando o PROMPT-PARA-IA.txt):
       python atualizar_pagina.py --entrada empresa-nova.json
  C) Com IA local gratuita (Ollama no seu computador, sem chave e sem custo):
       python atualizar_pagina.py --ollama "cole aqui o texto da notícia"
     Se o Ollama não responder, o script avisa e pede os dados manualmente.

Use --simular para ver o que mudaria sem gravar nada.
Só biblioteca padrão do Python. Nenhuma chave de API. Nenhum dado sai do seu computador
(o modo Ollama conversa só com o seu próprio computador, em localhost).
"""

import argparse
import html as html_lib
import json
import re
import shutil
import sys
import unicodedata
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

UFS = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS",
    "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC",
    "SP", "SE", "TO",
}
TIPOS = [
    "fechando fábrica/unidade",
    "encerrando operações/saindo do Brasil",
    "reduzindo produção",
    "cortando vagas",
    "fechando lojas",
]
MODELO_OLLAMA_PADRAO = "qwen3.5:4b"
URL_OLLAMA = "http://localhost:11434/api/generate"


def normalizar(texto):
    """Minúsculas, sem acento, espaços únicos — para comparar nomes."""
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto.lower()).strip()


def vagas_para_numero(vagas):
    """Extrai o número de vagas de textos como '~300', '100+', 'até 50', '1.500'.
    Retorna None quando não há número (ex.: 'não informado') — nunca inventa."""
    if vagas is None:
        return None
    if isinstance(vagas, (int, float)):
        return int(vagas)
    texto = str(vagas).strip().lower()
    if not texto or "não informado" in texto or "nao informado" in texto:
        return None
    m = re.search(r"\d{1,3}(?:\.\d{3})+|\d+", texto)
    if not m:
        return None
    return int(m.group(0).replace(".", ""))


def formatar_milhar(n):
    return f"{n:,}".replace(",", ".")


def descobrir_uf(cidade_uf, uf_contagem=None):
    """UF onde a empresa conta no gráfico. Sem UF única = 'Casos nacionais'."""
    if uf_contagem:
        uf = str(uf_contagem).strip()
        if uf.lower().startswith("casos"):
            return "Casos nacionais"
        if uf.upper() in UFS:
            return uf.upper()
        raise SystemExit(f"ERRO: uf_contagem inválida: {uf_contagem!r} "
                         f"(use uma UF ou 'Casos nacionais')")
    m = re.search(r"/\s*([A-Za-z]{2})\s*$", str(cidade_uf or ""))
    if m and m.group(1).upper() in UFS:
        return m.group(1).upper()
    return "Casos nacionais"


def validar_empresa(emp):
    obrigatorios = ["empresa", "cidade_uf", "fonte"]
    faltando = [c for c in obrigatorios if not str(emp.get(c) or "").strip()]
    if faltando:
        raise SystemExit(
            "ERRO: faltam campos obrigatórios: " + ", ".join(faltando) +
            "\nSem fonte confirmada a empresa NÃO entra na lista.")
    emp = dict(emp)
    emp["empresa"] = str(emp["empresa"]).strip()
    emp["cidade_uf"] = str(emp["cidade_uf"]).strip()
    emp["fonte"] = str(emp["fonte"]).strip()
    emp["data"] = str(emp.get("data") or date.today().isoformat()).strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", emp["data"]):
        raise SystemExit(f"ERRO: data deve ser AAAA-MM-DD, veio: {emp['data']!r}")
    vagas = emp.get("vagas")
    emp["vagas"] = str(vagas).strip() if str(vagas or "").strip() else "não informado"
    tipo = str(emp.get("tipo") or "").strip()
    if tipo and tipo not in TIPOS:
        print(f"AVISO: tipo {tipo!r} fora da lista conhecida {TIPOS}. "
              "Mantido como veio; confira se está certo.")
    emp["tipo"] = tipo
    return emp


def pedir_manual():
    print("\n--- Entrada manual (sem IA) ---")
    print("Digite os dados da empresa nova. Enter vazio cancela.\n")
    def pergunta(rotulo, obrigatorio=True):
        try:
            valor = input(rotulo).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            raise SystemExit("Cancelado. Nada foi alterado.")
        if obrigatorio and not valor:
            raise SystemExit("Cancelado: campo obrigatório vazio.")
        return valor
    emp = {
        "empresa": pergunta("Nome da empresa: "),
        "cidade_uf": pergunta("Cidade/UF (ex.: Contagem/MG; ou 'Brasil' se nacional): "),
        "data": pergunta(f"Data do anúncio (AAAA-MM-DD) [Enter = {date.today()}]: ",
                         obrigatorio=False) or date.today().isoformat(),
        "vagas": pergunta("Vagas afetadas (ex.: ~300; Enter = não informado): ",
                          obrigatorio=False) or "não informado",
        "tipo": pergunta(f"Tipo {TIPOS} [Enter = vazio]: ", obrigatorio=False),
        "fonte": pergunta("Fonte (link da notícia ou nome do jornal/sindicato): "),
    }
    return emp


def formatar_com_ollama(texto_noticia, modelo):
    """Pede ao Ollama local para transformar a notícia no JSON do script.
    Retorna dict ou None (com aviso claro) se o Ollama não responder."""
    prompt = (
        "Você formata notícias para a lista de empresas fechando ou cortando vagas "
        "no Brasil do Matheus Farias. Leia a notícia abaixo e responda SOMENTE com "
        "um JSON válido, sem explicação, neste formato:\n"
        '{"empresa": "nome", "cidade_uf": "Cidade/UF ou Brasil", '
        '"data": "AAAA-MM-DD", "vagas": "~300 ou não informado", '
        '"tipo": "fechando fábrica/unidade | encerrando operações/saindo do Brasil | '
        'reduzindo produção | cortando vagas | fechando lojas", '
        '"fonte": "link ou nome da fonte"}\n'
        "Regras: só empresas no Brasil; nunca invente número de vagas — se a notícia "
        "não disser, use \"não informado\"; se não houver fonte, deixe fonte vazia.\n\n"
        "NOTÍCIA:\n" + texto_noticia
    )
    corpo = json.dumps({"model": modelo, "prompt": prompt, "stream": False}).encode()
    req = urllib.request.Request(URL_OLLAMA, data=corpo,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        print(f"\nAVISO: o Ollama local não respondeu ({e}).")
        print("Confira se ele está aberto no seu computador (comando: ollama serve, "
              f"modelo: ollama run {modelo}).")
        print("Sem problema: vamos pela entrada manual, que funciona igual.")
        return None
    resposta = dados.get("response", "")
    m = re.search(r"\{.*\}", resposta, re.DOTALL)
    if not m:
        print("\nAVISO: a IA local respondeu sem JSON válido. Vamos pela entrada manual.")
        print("Resposta dela:", resposta[:500])
        return None
    try:
        emp = json.loads(m.group(0))
    except json.JSONDecodeError:
        print("\nAVISO: JSON da IA local veio quebrado. Vamos pela entrada manual.")
        return None
    print("\nA IA local formatou assim (CONFIRA antes de aceitar):")
    print(json.dumps(emp, ensure_ascii=False, indent=2))
    if sys.stdin.isatty():
        ok = input("Está correto? [s/N]: ").strip().lower()
        if ok not in ("s", "sim", "y", "yes"):
            print("Ok, descartado. Vamos pela entrada manual.")
            return None
    return emp


def atualizar_dados(dados, emp, uf, hoje):
    empresas = dados.setdefault("empresas", [])
    chave_nova = (normalizar(emp["empresa"]), normalizar(emp["cidade_uf"]))
    for existente in empresas:
        chave = (normalizar(existente.get("empresa")),
                 normalizar(existente.get("cidade_uf")))
        if chave == chave_nova:
            raise SystemExit(
                f"PARADO: '{emp['empresa']}' ({emp['cidade_uf']}) já está na lista "
                f"(nº {existente.get('n')}). Nada foi alterado — não duplicar.")
    numero = max([int(e.get("n") or 0) for e in empresas], default=0) + 1
    registro = {"n": numero, "empresa": emp["empresa"],
                "cidade_uf": emp["cidade_uf"], "vagas": emp["vagas"]}
    if emp.get("data"):
        registro["data"] = emp["data"]
    if emp.get("tipo"):
        registro["tipo"] = emp["tipo"]
    if emp.get("fonte"):
        registro["fonte"] = emp["fonte"]
    empresas.append(registro)

    dados["total_empresas"] = len(empresas)
    dados["atualizado_em"] = hoje

    por_estado = dados.setdefault("empresas_por_estado", {})
    por_estado[uf] = int(por_estado.get(uf, 0)) + 1
    # ordena do maior para o menor, como no gráfico da página
    dados["empresas_por_estado"] = dict(
        sorted(por_estado.items(), key=lambda kv: (-kv[1], kv[0])))
    soma = sum(dados["empresas_por_estado"].values())
    if soma != dados["total_empresas"]:
        raise SystemExit(
            f"ERRO INTERNO: gráfico por estado soma {soma}, mas o total é "
            f"{dados['total_empresas']}. Nada foi gravado. Confira o dados.json.")

    vagas_num = vagas_para_numero(emp["vagas"])
    if vagas_num:
        dados["vagas_afetadas_aprox"] = int(dados.get("vagas_afetadas_aprox") or 0) + vagas_num
    return registro, vagas_num


def barra_estado(nome, valor, maior):
    largura = round(valor * 100 / maior) if maior else 0
    return (f'<div style="margin:6px 0"><span style="display:inline-block;width:130px">'
            f'{html_lib.escape(nome)}</span><span style="display:inline-block;'
            f'background:#f87171;height:18px;width:{largura}%;max-width:70%;'
            f'border-radius:4px;vertical-align:middle"></span> <b>{valor}</b></div>')


def atualizar_index(html_texto, dados, registro, hoje):
    total = dados["total_empresas"]
    vagas_total = int(dados.get("vagas_afetadas_aprox") or 0)
    avisos = []

    def trocar(padrao, substituto, descricao, flags=0):
        nonlocal html_texto
        novo, n = re.subn(padrao, substituto, html_texto, count=1, flags=flags)
        if n == 0:
            avisos.append(f"NÃO achei no index.html: {descricao} — confira à mão.")
        else:
            html_texto = novo

    # 1) data de atualização
    trocar(r"Atualizado em \d{4}-\d{2}-\d{2}", f"Atualizado em {hoje}",
           "data 'Atualizado em'")
    # 2) card do total de empresas
    trocar(r"(<div class=card><div class=big>)\d+(</div>empresas fechando ou cortando</div>)",
           rf"\g<1>{total}\g<2>", "card com total de empresas")
    # 3) card de vagas afetadas
    trocar(r"(<div class=card><div class=big>)~?[\d.]+(</div>vagas afetadas</div>)",
           rf"\g<1>~{formatar_milhar(vagas_total)}\g<2>", "card de vagas afetadas")
    # 4) linha nova na tabela de empresas
    linha = (f"<tr><td>{registro['n']}</td><td>{html_lib.escape(registro['empresa'])}</td>"
             f"<td>{html_lib.escape(registro['cidade_uf'])}</td>"
             f"<td>{html_lib.escape(str(registro['vagas']))}</td></tr>")
    pos = html_texto.find("<h2>Empresas</h2>")
    fim = html_texto.find("</table>", pos) if pos >= 0 else -1
    if fim >= 0:
        html_texto = html_texto[:fim] + linha + html_texto[fim:]
    else:
        avisos.append("NÃO achei a tabela de empresas no index.html — confira à mão.")
    # 5) gráfico por estado refeito + nota da contagem
    por_estado = dados["empresas_por_estado"]
    maior = max(por_estado.values()) if por_estado else 0
    grafico = "".join(barra_estado(nome, valor, maior)
                      for nome, valor in por_estado.items())
    padrao_grafico = (r"(<h2>Empresas fechando ou cortando, por estado</h2>)"
                      r".*?(<p><small>Contagem das )\d+( empresas)")
    novo, n = re.subn(padrao_grafico,
                      lambda m: m.group(1) + grafico + m.group(2) + str(total) + m.group(3),
                      html_texto, count=1, flags=re.DOTALL)
    if n == 0:
        avisos.append("NÃO achei o gráfico por estado no index.html — confira à mão.")
    else:
        html_texto = novo
    # 6) barra nova no histórico (escala atual da página: largura ≈ total/81)
    if f"{hoje}</span>" not in html_texto or f"<b>{total} empresas</b>" not in html_texto:
        largura = min(100, round(total * 100 / 81))
        barra = (f'<div style="margin:6px 0"><span style="display:inline-block;width:110px">'
                 f'{hoje}</span><span style="display:inline-block;background:#facc15;'
                 f'height:18px;width:{largura}%;border-radius:4px;vertical-align:middle">'
                 f'</span> <b>{total} empresas</b></div>')
        marcador = "<h2>Inflação do Brasil (IPCA) ano a ano</h2>"
        if marcador in html_texto:
            html_texto = html_texto.replace(marcador, barra + marcador, 1)
        else:
            avisos.append("NÃO achei onde inserir a barra do histórico — confira à mão.")
    # 7) estabelecimentos: contagem separada continua apontando para o total certo
    html_texto = re.sub(r"(não entram nas )\d+( empresas principais)",
                        rf"\g<1>{total}\g<2>", html_texto, count=1)
    # 8) cache-bust das imagens (?v=AAAAMMDD) — regra de 14/12/2026
    html_texto = re.sub(r"(\?v=)\d{8}", r"\g<1>" + hoje.replace("-", ""), html_texto)
    return html_texto, avisos


def checklist(dados, hoje, avisos):
    total = dados["total_empresas"]
    soma = sum(dados["empresas_por_estado"].values())
    print("\n================ CHECKLIST DE VERIFICAÇÃO ================")
    print(f"[ ] dados.json: total_empresas = {total}; empresas na lista = "
          f"{len(dados['empresas'])}; gráfico por estado soma {soma} "
          f"({'OK, bate com o total' if soma == total else 'ERRO: NÃO BATE!'})")
    print(f"[ ] dados.json: atualizado_em = {dados['atualizado_em']}; "
          f"vagas_afetadas_aprox = ~{formatar_milhar(int(dados.get('vagas_afetadas_aprox') or 0))}")
    print("[ ] index.html: data, card de total, card de vagas, tabela e gráfico "
          "por estado conferidos no navegador")
    print("[ ] ATENÇÃO: as imagens parte1/2/3 e resumo continuam sendo as da "
          "atualização anterior. Gere imagens novas ou avise no post que são da data anterior.")
    print("[ ] Regerar mapa + linha do tempo (scripts/mapa-linha-tempo) e rodar "
          "scripts/divisao-paginas/dividir_paginas.py (estrutura dividida)")
    print("[ ] Subir dados.json, index.html e páginas temáticas para o GitHub "
          "(o site atualiza sozinho em 1-2 minutos)")
    print(f"[ ] Conferir AO VIVO com link novo (evita cache velho no celular):")
    print(f"    https://matheusfs92.github.io/emprego-no-brasil/?v={hoje.replace('-', '')}")
    print(f"    https://matheusfs92.github.io/emprego-no-brasil/dados.json?v={hoje.replace('-', '')}")
    print("[ ] Só dizer 'atualizou' depois de ver o número novo na página ao vivo.")
    for aviso in avisos:
        print(f"[!] {aviso}")
    print("===========================================================")


def main():
    ap = argparse.ArgumentParser(
        description="Atualiza dados.json + index.html da página Emprego no Brasil.")
    ap.add_argument("--dados", default="dados.json", help="caminho do dados.json")
    ap.add_argument("--index", default="index.html", help="caminho do index.html")
    ap.add_argument("--entrada", help="arquivo JSON com a empresa nova "
                    "(formato do PROMPT-PARA-IA.txt)")
    ap.add_argument("--empresa")
    ap.add_argument("--cidade-uf", dest="cidade_uf")
    ap.add_argument("--data", help="data do anúncio, AAAA-MM-DD")
    ap.add_argument("--vagas", help="ex.: '~300' ou 'não informado'")
    ap.add_argument("--tipo", help="um de: " + "; ".join(TIPOS))
    ap.add_argument("--fonte", help="link da notícia ou nome da fonte")
    ap.add_argument("--uf-contagem", dest="uf_contagem",
                    help="UF onde conta no gráfico (só se diferente da cidade; "
                    "ex.: empresa em 2 estados conta em um só)")
    ap.add_argument("--ollama", nargs="?", const="",
                    help="texto da notícia para a IA local formatar "
                    "(sem texto, lê do arquivo --ollama-arquivo)")
    ap.add_argument("--ollama-arquivo", help="arquivo .txt com a notícia para o Ollama")
    ap.add_argument("--modelo", default=MODELO_OLLAMA_PADRAO,
                    help=f"modelo do Ollama (padrão: {MODELO_OLLAMA_PADRAO})")
    ap.add_argument("--atualizado-em", dest="atualizado_em",
                    help="data da atualização AAAA-MM-DD (padrão: hoje)")
    ap.add_argument("--simular", action="store_true",
                    help="mostra o que mudaria, sem gravar nada")
    args = ap.parse_args()

    hoje = args.atualizado_em or date.today().isoformat()
    caminho_dados = Path(args.dados)
    caminho_index = Path(args.index)
    if not caminho_dados.exists():
        raise SystemExit(f"ERRO: não achei {caminho_dados}. Rode na pasta do site "
                         "ou use --dados CAMINHO.")
    dados = json.loads(caminho_dados.read_text(encoding="utf-8"))

    # ---- de onde vem a empresa nova ----
    emp = None
    if args.entrada:
        emp = json.loads(Path(args.entrada).read_text(encoding="utf-8"))
        if isinstance(emp, list):  # aceita lista com 1 item
            if len(emp) != 1:
                raise SystemExit("ERRO: o JSON de entrada deve ter UMA empresa por vez.")
            emp = emp[0]
    elif args.ollama is not None or args.ollama_arquivo:
        texto = args.ollama or ""
        if args.ollama_arquivo:
            texto = Path(args.ollama_arquivo).read_text(encoding="utf-8")
        if not texto.strip():
            raise SystemExit('ERRO: passe o texto da notícia: --ollama "texto..." '
                             "ou --ollama-arquivo noticia.txt")
        emp = formatar_com_ollama(texto, args.modelo)
        if emp is None:
            emp = pedir_manual()
    elif args.empresa or args.cidade_uf:
        emp = {"empresa": args.empresa, "cidade_uf": args.cidade_uf,
               "data": args.data, "vagas": args.vagas, "tipo": args.tipo,
               "fonte": args.fonte, "uf_contagem": args.uf_contagem}
    else:
        emp = pedir_manual()

    emp = validar_empresa(emp)
    uf = descobrir_uf(emp["cidade_uf"], emp.get("uf_contagem") or args.uf_contagem)

    total_antes = dados.get("total_empresas")
    registro, vagas_num = atualizar_dados(dados, emp, uf, hoje)

    print(f"\nEmpresa nova: nº {registro['n']} — {registro['empresa']} "
          f"({registro['cidade_uf']}), vagas: {registro['vagas']}, "
          f"conta no gráfico como: {uf}")
    print(f"Total: {total_antes} -> {dados['total_empresas']} empresas; "
          f"vagas afetadas: ~{formatar_milhar(int(dados.get('vagas_afetadas_aprox') or 0))}"
          + ("" if vagas_num else " (sem número novo de vagas — não inventado)"))

    avisos = []
    html_novo = None
    if caminho_index.exists():
        html_novo, avisos = atualizar_index(
            caminho_index.read_text(encoding="utf-8"), dados, registro, hoje)
    else:
        avisos.append(f"index.html não encontrado em {caminho_index} — "
                      "só o dados.json seria atualizado.")

    if args.simular:
        print("\n--simular: NADA foi gravado. Rode sem --simular para valer.")
        checklist(dados, hoje, avisos)
        return 0

    for caminho in (caminho_dados, caminho_index):
        if caminho.exists():
            shutil.copy2(caminho, str(caminho) + ".bak")
    caminho_dados.write_text(
        json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Gravado: {caminho_dados} (backup em {caminho_dados}.bak)")
    if html_novo is not None:
        caminho_index.write_text(html_novo, encoding="utf-8")
        print(f"Gravado: {caminho_index} (backup em {caminho_index}.bak)")

    checklist(dados, hoje, avisos)
    return 0


if __name__ == "__main__":
    sys.exit(main())
