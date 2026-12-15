#!/usr/bin/env python3
"""Arquivo de verificação das fontes — Emprego no Brasil (Matheus Farias).

Lê as fontes citadas em empresas.md e dados.json (empresas + estabelecimentos),
baixa cada matéria pública e salva cópia de arquivo (texto extraído, com crédito
e link ao original) + índice JSON, para qualquer IA/pessoa verificar mesmo se a
matéria for apagada depois. Sem burlar bloqueio/paywall: registra a tentativa.

Uso:
  python3 arquivar_fontes.py                # arquiva tudo que ainda não foi
  python3 arquivar_fontes.py --forcar       # rebaixa tudo
  python3 arquivar_fontes.py --url URL --empresa "Nome" --cidade "Cidade/UF"
                                            # arquiva uma fonte nova (empresa nova)
Só biblioteca padrão.
"""
import argparse, hashlib, html, json, re, sys, time, unicodedata
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = Path(__file__).resolve().parent
COPIAS = BASE / "copias"
INDICE = BASE / "indice.json"
EMPRESAS_MD = Path.home() / "workspace/goals/varredura-empresas-fechando/hidden_files/empresas.md"
DADOS_JSON = Path.home() / "workspace/site-emprego/dados.json"
TZ = timezone(timedelta(hours=-3))
UA = "arquivo-fontes-emprego-no-brasil/1.0 (arquivo de verificacao; contato: matheusfs92.github.io/emprego-no-brasil)"


def slug(txt):
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", txt).strip("-")[:60] or "fonte"


class Extrator(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titulo, self.descricao, self.partes = "", "", []
        self._tag, self._pular = None, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "nav", "footer", "header", "aside", "noscript", "svg", "form"):
            self._pular += 1
        if tag == "meta" and (a.get("property") == "og:description" or a.get("name") == "description"):
            self.descricao = self.descricao or a.get("content", "")
        if tag in ("title", "h1", "h2", "p", "li"):
            self._tag = tag

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer", "header", "aside", "noscript", "svg", "form") and self._pular:
            self._pular -= 1
        if tag == self._tag:
            self._tag = None

    def handle_data(self, data):
        if self._pular:
            return
        t = re.sub(r"\s+", " ", data).strip()
        if not t:
            return
        if self._tag == "title" and not self.titulo:
            self.titulo = t
        elif self._tag in ("h1", "h2", "p", "li") and len(t) > 25:
            self.partes.append(t)


def coletar_fontes():
    """Retorna lista de dicts: empresa, cidade_uf, tipo, url|None, fonte_texto."""
    fontes, vistos = [], set()
    if EMPRESAS_MD.exists():
        secao_estab = False
        for linha in EMPRESAS_MD.read_text(encoding="utf-8").splitlines():
            if linha.startswith("## Estabelecimentos"):
                secao_estab = True
            elif linha.startswith("## "):
                secao_estab = False
            if secao_estab:
                continue
            linha = linha.strip()
            if not linha.startswith("- ") or " - " not in linha:
                continue
            nome = linha[2:].split(" - ")[0].strip()
            # ignora linhas de controle/monitoramento sem empresa da lista
            if nome.lower().startswith(("não adicionada", "não adicionadas", "facebook", "instagram", "x:", "caged", "economia", "atualizações", "total", "contagem")):
                continue
            urls = re.findall(r"https?://[^\s)>\]]+", linha)
            m = re.search(r"[Ff]onte:\s*(.+)$", linha)
            fonte_texto = m.group(1).strip() if m else ""
            cidade = linha[2:].split(" - ")[1].strip() if len(linha[2:].split(" - ")) > 1 else ""
            if urls:
                for u in urls:
                    u = u.rstrip(".,;")
                    if (slug(nome), u) in vistos:
                        continue
                    vistos.add((slug(nome), u))
                    fontes.append({"empresa": nome, "cidade_uf": cidade, "tipo": "empresa",
                                   "url_original": u, "fonte_texto": fonte_texto})
            elif fonte_texto:
                chave = "semurl:" + slug(nome)
                if chave not in vistos:
                    vistos.add(chave)
                    fontes.append({"empresa": nome, "cidade_uf": cidade, "tipo": "empresa",
                                   "url_original": None, "fonte_texto": fonte_texto})
    if DADOS_JSON.exists():
        d = json.loads(DADOS_JSON.read_text(encoding="utf-8"))
        for c in d.get("estabelecimentos_fechados", {}).get("casos", []):
            f = c.get("fonte", "")
            u = f if f.startswith("http") else None
            if u and (slug(c.get("nome","")), u) in vistos:
                continue
            if u:
                vistos.add((slug(c.get("nome","")), u))
            fontes.append({"empresa": c.get("nome", ""), "cidade_uf": c.get("cidade_uf", ""),
                           "tipo": "estabelecimento", "url_original": u,
                           "fonte_texto": "" if u else f})
        nomes = [set(slug(f["empresa"]).split("-")) for f in fontes]
        for e in d.get("empresas", []):
            tokens = set(slug(e["empresa"]).split("-")) - {"grupo", "brasil", "s", "a"}
            if tokens and not any(tokens <= n or n <= tokens for n in nomes):
                fontes.append({"empresa": e["empresa"], "cidade_uf": e.get("cidade_uf", ""),
                               "tipo": "empresa", "url_original": None,
                               "fonte_texto": "Varredura diária (jornais/portais/sindicatos); URL da matéria não registrada na época — registrar na próxima atualização."})
    return fontes


def baixar(url):
    req = Request(url, headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})
    with urlopen(req, timeout=25) as r:
        bruto = r.read(2_500_000)
        charset = r.headers.get_content_charset() or "utf-8"
        return r.status, r.geturl(), bruto.decode(charset, errors="replace")


def arquivar(fonte):
    agora = datetime.now(TZ).isoformat(timespec="seconds")
    reg = {**fonte, "capturado_em": agora, "status": None, "titulo": None,
           "copia": None, "http": None, "detalhe": ""}
    if not fonte["url_original"]:
        reg.update(status="sem_url_registrada",
                   detalhe="Fonte citada só em texto (jornal/rede social), sem link direto registrado. "
                           "Registrar a URL na próxima atualização para arquivar.")
        return reg
    url = fonte["url_original"]
    try:
        status, final, conteudo = baixar(url)
        reg["http"] = status
        reg["url_final"] = final
    except HTTPError as e:
        reg.update(status="bloqueada", http=e.code,
                   detalhe=f"Site respondeu HTTP {e.code} (bloqueio/paywall). Tentativa registrada, sem burlar.")
        return reg
    except (URLError, TimeoutError, OSError) as e:
        reg.update(status="erro", detalhe=f"Falha ao baixar: {e}")
        return reg
    ex = Extrator()
    try:
        ex.feed(conteudo)
    except Exception:
        pass
    titulo = html.unescape(ex.titulo).strip()
    texto = "\n\n".join(dict.fromkeys(ex.partes))  # dedupe mantendo ordem
    reg["titulo"] = titulo or None
    paywall = len(texto) < 600 or bool(re.search(r"assine (já|para|e leia)|conteúdo exclusivo para assinantes|subscribe to (read|continue)", texto, re.I))
    nome_arq = f"{slug(fonte['empresa'])}-{hashlib.sha1(url.encode()).hexdigest()[:8]}.md"
    corpo = texto[:12000]
    md = f"""# Cópia de arquivo para verificação — {fonte['empresa']}

> Arquivo de verificação do projeto Emprego no Brasil (Matheus Farias, @matheusfs1992).
> Esta é uma cópia de arquivo, com crédito, para conferência futura caso a matéria
> original seja apagada ou alterada. O conteúdo é do veículo original; leia e cite
> sempre a fonte original no link abaixo. Não é republicação como conteúdo próprio.

- Empresa/estabelecimento: {fonte['empresa']} ({fonte['cidade_uf']})
- Fonte original: {url}
- Título capturado: {titulo or '(não identificado)'}
- Capturado em: {agora} (America/Sao_Paulo)
- Status da captura: {'parcial (possível paywall/bloqueio de leitura)' if paywall else 'texto extraído'}

## Resumo/descrição da página

{html.unescape(ex.descricao).strip() or '(sem descrição)'}

## Texto extraído da matéria

{corpo or '(nenhum texto extraível — página pode exigir login/JavaScript)'}
"""
    COPIAS.mkdir(exist_ok=True)
    (COPIAS / nome_arq).write_text(md, encoding="utf-8")
    reg.update(status="parcial" if paywall else "arquivada", copia=f"copias/{nome_arq}",
               detalhe=f"{len(corpo)} caracteres de texto extraídos." + (" Possível paywall." if paywall else ""))
    return reg


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--forcar", action="store_true", help="rebaixa mesmo o que já foi arquivado")
    ap.add_argument("--url"), ap.add_argument("--empresa", default=""), ap.add_argument("--cidade", default="")
    ap.add_argument("--tipo", default="empresa", choices=["empresa", "estabelecimento"])
    args = ap.parse_args()

    indice = {"descricao": "Arquivo de verificação das fontes do projeto Emprego no Brasil: cópias com crédito "
                           "das matérias citadas, para qualquer IA/pessoa conferir mesmo se o original sumir. "
                           "Cite sempre a fonte original (url_original).",
              "autor": "Matheus Farias (@matheusfs1992)",
              "site": "https://matheusfs92.github.io/emprego-no-brasil/",
              "atualizado_em": None, "total": 0, "fontes": []}
    if INDICE.exists():
        indice = json.loads(INDICE.read_text(encoding="utf-8"))
    existentes = {(f["empresa"], f["url_original"]): f for f in indice["fontes"] if f.get("url_original")}

    if args.url:
        fila = [{"empresa": args.empresa or urlparse(args.url).netloc, "cidade_uf": args.cidade,
                 "tipo": args.tipo, "url_original": args.url, "fonte_texto": ""}]
    else:
        fila = coletar_fontes()

    novas = 0
    for fonte in fila:
        u = fonte["url_original"]
        if u and (fonte["empresa"], u) in existentes and not args.forcar and existentes[(fonte["empresa"], u)].get("status") in ("arquivada", "parcial"):
            continue
        reg = arquivar(fonte)
        novas += 1
        print(f"[{reg['status']}] {reg['empresa']} — {u or reg['fonte_texto'][:60]}")
        if u and (fonte["empresa"], u) in existentes:
            indice["fontes"][indice["fontes"].index(existentes[(fonte["empresa"], u)])] = reg
        elif not u and any(f["empresa"] == reg["empresa"] and not f.get("url_original") for f in indice["fontes"]):
            i = next(i for i, f in enumerate(indice["fontes"]) if f["empresa"] == reg["empresa"] and not f.get("url_original"))
            indice["fontes"][i] = reg
        else:
            indice["fontes"].append(reg)
        if u:
            existentes[(fonte["empresa"], u)] = reg
            time.sleep(1)  # educado com os sites

    indice["fontes"].sort(key=lambda f: (f["tipo"], f["empresa"].lower()))
    indice["total"] = len(indice["fontes"])
    indice["atualizado_em"] = datetime.now(TZ).isoformat(timespec="seconds")
    from collections import Counter
    indice["resumo_status"] = dict(Counter(f["status"] for f in indice["fontes"]))
    INDICE.write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nÍndice: {indice['total']} fontes | {indice['resumo_status']} | processadas agora: {novas}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
