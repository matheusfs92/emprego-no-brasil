#!/usr/bin/env python3
"""Esteira automática — Emprego no Brasil (Matheus Farias).

Autorizado em 16/12/2026: "script prepara tudo, você só confirma".

Quando um vigia sinaliza caso potencialmente novo, este orquestrador prepara
o PACOTE COMPLETO em pasta de RASCUNHO:
  entrada rascunho (dados.json/empresas.md) sem tocar no oficial,
  imagens 4 partes + resumo, legenda FB + X (<=280), vídeo curto,
  fonte arquivada, checklist de confirmação e roteiro de aplicação.

LIMITES (não negociáveis):
- NÃO altera a lista oficial, NÃO sincroniza site, NÃO posta em rede social.
- A Muse confirma fonte/julgamento (verdade, caso novo vs reciclado,
  lista vs monitoramento vs promessa, número) e o Matheus autoriza postar.
- Vagas nunca estimadas: sem número na fonte = "não informado".
- Brasil só; estabelecimento pequeno em contagem separada; fonte obrigatória.

Uso:
  # pacote completo a partir de sinal estruturado
  python3 esteira.py preparar --empresa "Empresa X" --cidade-uf "Cidade/UF" \
      --categoria "Cortando vagas / demitindo" --vagas 120 \
      --fonte "https://..." --data 2026-12-16 --quem script-vigia \
      --detalhe "o que a fonte diz"
  python3 esteira.py preparar --sinal-json sinal.json
  # teste com caso já conhecido (simula a entrada, oficial intacto)
  python3 esteira.py preparar ... --simulacao-conhecido
  # hooks: registrar saída bruta de um vigia (dedupe + rascunho preliminar)
  python3 esteira.py registrar-sinal --origem vigia-empresas < saida.json

Só biblioteca padrão + scripts existentes do projeto.
"""
import argparse, hashlib, json, re, subprocess, sys, unicodedata
from datetime import datetime, timezone, timedelta
from pathlib import Path

TZ = timezone(timedelta(hours=-3))
BASE = Path(__file__).resolve().parent
WORKSPACE = BASE.parent if (BASE.parent / "site-emprego").exists() else Path.home() / "workspace"
DADOS_OFICIAL = WORKSPACE / "site-emprego" / "dados.json"
RASCUNHOS = BASE / "rascunhos"
SINAIS_VISTOS = BASE / "sinais-vistos.json"

# Categorias oficiais da lista de empresas (as mesmas do dados.json/site).
# Não invente categoria nova aqui sem mudar também site e dados.
CATEGORIAS = [
    "Fechando fábrica / unidade",
    "Saindo do Brasil / encerrando operação",
    "Reduzindo produção / paralisando",
    "Cortando vagas / demitindo",
    "Fechando lojas / varejo",
]
# Tipo do caso: só 'empresa' entra na lista/total. 'estabelecimento' é
# contagem separada; 'monitoramento', 'investimento' e 'promessa' ficam
# fora do total até confirmação (ver README principal, seção dos tipos).
TIPOS_CASO = ["empresa", "estabelecimento", "monitoramento", "investimento", "promessa"]
UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())


def agora():
    return datetime.now(TZ)


def norm(txt):
    txt = unicodedata.normalize("NFKD", str(txt or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", txt).strip()


def slug(txt):
    return re.sub(r"[^a-z0-9]+", "-", norm(txt)).strip("-")[:60] or "caso"


def carregar_oficial():
    return json.loads(DADOS_OFICIAL.read_text(encoding="utf-8"))


def parse_vagas(v):
    """Retorna (numero_ou_None, texto_para_lista). Nunca estima."""
    if v is None or str(v).strip().lower() in ("", "n/i", "ni", "não informado", "nao informado", "não informadas"):
        return None, "não informado"
    s = str(v).strip()
    m = re.fullmatch(r"[~+]?\s*(\d[\d.]*)\s*\+?", s)
    if m:
        n = int(m.group(1).replace(".", ""))
        return n, s
    return None, s  # texto livre da fonte (ex.: "não informado (demissão em massa)")


# --- Regras de contexto/tipo (casos reais 15-16/12/2026) -------------------
# Espelho dos padrões do vigia (vigia.py EXCLUDE_CONTEXTO) para a esteira
# barrar mesmo quando o sinal chega estruturado, sem passar pelo vigia.
NAO_E_CASO = [
    ("fecha aos domingos", "fechamento só aos domingos não é fechamento (Preta Supermercados)"),
    ("fechar aos domingos", "fechamento só aos domingos não é fechamento (Preta Supermercados)"),
    ("fechamento aos domingos", "fechamento só aos domingos não é fechamento (Preta Supermercados)"),
    ("nao abrira aos domingos", "não abrir aos domingos não é fechamento (Preta Supermercados)"),
    ("deixa de abrir aos domingos", "não abrir aos domingos não é fechamento (Preta Supermercados)"),
    ("reducao de horario", "redução de horário não é demissão (Ceasa Natal 5x2)"),
    ("reduz horario", "redução de horário não é demissão (Ceasa Natal 5x2)"),
    ("escala 5x2", "mudança de escala 5x2 não é demissão (Ceasa Natal)"),
    ("sai da recuperacao judicial", "saída da RJ não é falência nova (Americanas)"),
    ("saiu da recuperacao judicial", "saída da RJ não é falência nova (Americanas)"),
    ("deixa a recuperacao judicial", "saída da RJ não é falência nova (Americanas)"),
    ("deixou a recuperacao judicial", "saída da RJ não é falência nova (Americanas)"),
    ("encerra recuperacao judicial", "saída da RJ não é falência nova (Americanas)"),
]
ESTRANGEIRO_TXT = ["ciudad del este", "paraguai", "argentina", "uruguai",
                   "estados unidos", "alemanha", "china"]


def contexto_nao_e_caso(texto):
    t = norm(texto)
    for padrao, motivo in NAO_E_CASO:
        if padrao in t:
            return motivo
    return None


def sugerir_tipo_categoria(texto):
    """Tipo/categoria prováveis a partir de sinais no texto (não decide:
    a Muse confirma). Retorna dict com tipo, categoria, sinais, justificativa."""
    t = norm(texto)
    sinais = []
    def tem(*ps):
        achou = [p for p in ps if p in t]
        sinais.extend(achou)
        return bool(achou)
    # promessa: anúncio futuro de investimento (Michigan/Novo Hamburgo)
    if tem("vai investir", "anuncia investimento", "anunciou investimento",
           "promete investir", "previsao de inicio", "producao em 2027",
           "inicio da producao", "deve gerar empregos", "gerara empregos") \
            and not tem("inaugurou", "inaugura fabrica", "ja investiu", "investiu r"):
        return {"tipo": "promessa", "categoria": None, "sinais": sinais,
                "justificativa": "investimento anunciado para o futuro, sem operação/emprego ainda (padrão Michigan)"}
    if tem("investiu", "inaugurou", "nova fabrica inaugurada", "contratou",
           "gerou empregos", "ampliou a fabrica"):
        return {"tipo": "investimento", "categoria": None, "sinais": sinais,
                "justificativa": "investimento/contratação já realizado, não promessa"}
    # monitoramento: sofrimento sem corte/fechamento confirmado (Pró-Matre)
    corte_confirmado = any(p in t for p in (
        "demissao em massa", "demitiu", "demite", "fechamento da fabrica",
        "fecha fabrica", "fechou", "encerra atividades", "falencia decretada"))
    if tem("salario atrasado", "salarios atrasados", "meses de salario",
           "recuperacao judicial", "queda das acoes", "acoes caem",
           "risco de fechamento", "pode fechar") and not corte_confirmado:
        return {"tipo": "monitoramento", "categoria": None, "sinais": sinais,
                "justificativa": "salário atrasado/RJ/risco sem demissão em massa nem fechamento confirmado (padrão Pró-Matre)"}
    categoria = None
    if tem("sai do brasil", "saindo do brasil", "deixa o brasil", "encerra operacao no brasil"):
        categoria = "Saindo do Brasil / encerrando operação"
    elif tem("fecha fabrica", "fechamento da fabrica", "fecha unidade", "fechamento de fabrica"):
        categoria = "Fechando fábrica / unidade"
    elif tem("fecha lojas", "fechamento de lojas", "fecha loja"):
        categoria = "Fechando lojas / varejo"
    elif tem("paralisa", "paralisacao", "reduz producao", "suspende a producao", "layoff"):
        categoria = "Reduzindo produção / paralisando"
    elif tem("demissao", "demite", "demitiu", "corta vagas", "desligamentos", "pdv"):
        categoria = "Cortando vagas / demitindo"
    if categoria or corte_confirmado:
        return {"tipo": "empresa", "categoria": categoria, "sinais": sinais,
                "justificativa": "corte/fechamento confirmado no texto"}
    return {"tipo": "monitoramento", "categoria": None, "sinais": sinais,
            "justificativa": "sem sinal de corte/fechamento confirmado: tratar como monitoramento até a fonte provar"}


def validar(sinal, oficial):
    """Validações duras. Retorna (erros, avisos). Erro = pacote barrado."""
    erros, avisos = [], []
    empresa = (sinal.get("empresa") or "").strip()
    cidade_uf = (sinal.get("cidade_uf") or "").strip()
    fonte = (sinal.get("fonte") or "").strip()
    tipo = sinal.get("tipo_caso") or "empresa"
    pais = (sinal.get("pais") or "Brasil").strip()

    if not empresa:
        erros.append("empresa vazia")
    if not fonte or not re.match(r"https?://[^\s]+\.[^\s]+", fonte):
        erros.append("fonte obrigatória: URL http(s) válida da matéria (sem fonte, não entra)")
    if norm(pais) not in ("brasil", "brazil", "br"):
        erros.append(f"fora do Brasil ({pais}): não entra na lista (regra Casa Americana/Paraguai)")
    # estrangeiro inferido do texto/cidade mesmo sem campo pais (Casa Americana)
    texto_sinal = " ".join(str(sinal.get(k) or "") for k in ("empresa", "cidade_uf", "detalhe"))
    if any(x in norm(texto_sinal) for x in ESTRANGEIRO_TXT) \
            and not any(x in norm(texto_sinal) for x in ("sai do brasil", "deixa o brasil", "no brasil")):
        erros.append("fora do Brasil (local estrangeiro no sinal): não entra na lista (regra Casa Americana/Paraguai)")
    nao_caso = contexto_nao_e_caso(texto_sinal)
    if nao_caso and tipo == "empresa":
        erros.append(f"contexto não é caso novo: {nao_caso}")
    if tipo not in TIPOS_CASO:
        erros.append(f"tipo_caso inválido: {tipo} (use {', '.join(TIPOS_CASO)})")
    if tipo == "empresa":
        if cidade_uf and norm(cidade_uf) not in ("casos nacionais", "nacional", "brasil"):
            m = re.fullmatch(r".+/([A-Z]{2})", cidade_uf)
            if not m or m.group(1) not in UFS:
                erros.append(f"cidade_uf fora do formato Cidade/UF válido: {cidade_uf!r}")
        elif not cidade_uf:
            erros.append("cidade_uf vazia: informe Cidade/UF ou 'Casos nacionais'")
        cat = sinal.get("categoria")
        if cat and cat not in CATEGORIAS:
            erros.append(f"categoria fora da lista oficial: {cat!r} (use uma de: {'; '.join(CATEGORIAS)})")
        if not cat:
            avisos.append("categoria não informada: Muse define na confirmação (lista oficial em CATEGORIAS)")
    vagas_txt = str(sinal.get("vagas") or "")
    if re.search(r"estimativ|estimad|chute|aproximadamente\s+\d", vagas_txt, re.I) and not sinal.get("vagas_estimativa_atribuida"):
        erros.append("vagas estimadas sem atribuição da fonte: barrado — sem número explícito na fonte é 'não informado', nunca estimativa nossa")

    # duplicado empresa+cidade E empresa sozinha (lista principal e estabelecimentos).
    # Empresa sozinha barra porque manchete reciclada muda a cidade (Grupo Mateus
    # 6.673, Norte/Nordeste, reapareceu como caso novo); unidade nova de verdade
    # exige flag explícita de confirmação da Muse.
    chave = (norm(empresa), norm(cidade_uf))
    for e in oficial.get("empresas", []):
        if norm(e.get("empresa")) == norm(empresa):
            mesma_cidade = norm(e.get("cidade_uf")) == norm(cidade_uf)
            msg = (f"DUPLICADO: {empresa} ({cidade_uf}) já é a empresa nº {e.get('n')} da lista oficial"
                   if mesma_cidade else
                   f"PROVÁVEL DUPLICADO/RECICLADO: {empresa} já é a empresa nº {e.get('n')} "
                   f"({e.get('cidade_uf')}, vagas {e.get('vagas')}); cidade diferente não basta "
                   f"(padrão Grupo Mateus) — unidade nova exige confirmação explícita")
            if sinal.get("simulacao_conhecido"):
                avisos.append(msg + " — em modo simulação, a entrada é refeita no rascunho")
            elif not mesma_cidade and sinal.get("mesma_empresa_nova_unidade_confirmada"):
                avisos.append(msg + " — liberado pela flag mesma_empresa_nova_unidade_confirmada")
            else:
                erros.append(msg)
    for c in oficial.get("estabelecimentos_fechados", {}).get("casos", []):
        if (norm(c.get("nome")), norm(c.get("cidade_uf"))) == chave:
            erros.append(f"DUPLICADO: {empresa} ({cidade_uf}) já está nos estabelecimentos (contagem separada)")
    if tipo == "estabelecimento":
        avisos.append("estabelecimento pequeno: contagem separada, NUNCA entra no total de empresas nem nas vagas")
    if tipo in ("monitoramento", "promessa", "investimento"):
        avisos.append(f"tipo {tipo}: fora da lista principal; vai para a página/registro do tema após confirmação")
    return erros, avisos


def rodar(cmd, timeout=600):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {"cmd": " ".join(str(c) for c in cmd), "rc": r.returncode,
                "saida": (r.stdout or "")[-1500:], "erro": (r.stderr or "")[-800:]}
    except Exception as e:  # script auxiliar falhar não derruba o pacote
        return {"cmd": " ".join(str(c) for c in cmd), "rc": -1, "saida": "", "erro": str(e)}


def montar_rascunho_dados(sinal, oficial):
    """Cópia do dados.json oficial com a entrada simulada. Oficial intacto."""
    import copy
    dados = copy.deepcopy(oficial)
    empresa, cidade_uf = sinal["empresa"].strip(), (sinal.get("cidade_uf") or "Casos nacionais").strip()
    vagas_n, vagas_txt = parse_vagas(sinal.get("vagas"))
    detalhe = (sinal.get("detalhe") or "").strip()
    if vagas_n is None and detalhe and "não informado" in vagas_txt:
        vagas_txt = f"não informado ({detalhe})" if len(detalhe) < 120 else "não informado"

    if sinal.get("simulacao_conhecido"):
        # remove a entrada existente para refazê-la no rascunho (total volta ao mesmo)
        antes = len(dados["empresas"])
        dados["empresas"] = [e for e in dados["empresas"]
                             if not (norm(e.get("empresa")) == norm(empresa) and norm(e.get("cidade_uf")) == norm(cidade_uf))]
        removidas = antes - len(dados["empresas"])
        if removidas:
            dados["total_empresas"] -= removidas
            estado = cidade_uf.rsplit("/", 1)[-1] if "/" in cidade_uf else "Casos nacionais"
            if estado in dados.get("empresas_por_estado", {}):
                dados["empresas_por_estado"][estado] -= removidas
                if dados["empresas_por_estado"][estado] <= 0:
                    del dados["empresas_por_estado"][estado]
            # vagas da entrada removida saem do total simulado (se numéricas)
            # (Ecopaper: n/i, total não muda)
    tipo = sinal.get("tipo_caso") or "empresa"
    entrada = None
    if tipo == "empresa":
        n = dados["total_empresas"] + 1
        entrada = {"n": n, "empresa": empresa, "cidade_uf": cidade_uf, "vagas": vagas_txt, "nova": True}
        dados["empresas"].append(entrada)
        dados["total_empresas"] = n
        if vagas_n:
            dados["vagas_afetadas_aprox"] = int(dados.get("vagas_afetadas_aprox") or 0) + vagas_n
        estado = cidade_uf.rsplit("/", 1)[-1] if "/" in cidade_uf and cidade_uf.rsplit("/", 1)[-1] in UFS else "Casos nacionais"
        dados.setdefault("empresas_por_estado", {})[estado] = dados["empresas_por_estado"].get(estado, 0) + 1
        dados["novas_empresas"] = [f"{empresa} ({cidade_uf})"]
    elif tipo == "estabelecimento":
        entrada = {"nome": empresa, "cidade_uf": cidade_uf, "tipo": sinal.get("categoria") or "estabelecimento",
                   "status": "fechou", "data_anuncio": sinal.get("data") or agora().date().isoformat(),
                   "detalhe": detalhe, "fonte": sinal.get("fonte")}
        est = dados.setdefault("estabelecimentos_fechados", {"total": 0, "casos": []})
        est["casos"].append(entrada)
        est["total"] = len(est["casos"])
    dados["atualizado_em"] = sinal.get("data") or agora().date().isoformat()
    return dados, entrada, vagas_n, vagas_txt


def _extrair_data_texto(html, texto):
    """Data da matéria: meta article:published_time, JSON-LD ou dd/mm/aaaa."""
    for padrao in (r'article:published_time"[^>]*content="([^"]+)"',
                   r'"datePublished"\s*:\s*"([^"]+)"',
                   r'(\d{4}-\d{2}-\d{2})T\d{2}:\d{2}'):
        m = re.search(padrao, html or "")
        if m:
            return m.group(1)[:10]
    m = re.search(r"\b(\d{2})/(\d{2})/(\d{4})\b", texto or "")
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return None


def pre_confirmar(sinal, oficial, buscar_rede=True, texto_fonte=None):
    """Pré-confirmação assistida: evidências automáticas, sem decidir.
    Retorna dict serializável; quem confirma continua sendo a Muse."""
    import urllib.request
    fonte = (sinal.get("fonte") or "").strip()
    ev = {"empresa": sinal.get("empresa"), "cidade_uf": sinal.get("cidade_uf"),
          "fonte": fonte, "gerado_em": agora().isoformat(timespec="seconds"),
          "rede_buscada": bool(buscar_rede and not texto_fonte)}
    html, texto = "", texto_fonte or ""
    ev["fonte_http"] = {"ok": None, "status": None, "url_final": None, "erro": None}
    if texto_fonte:
        ev["fonte_http"] = {"ok": True, "status": "texto fornecido (sem rede)",
                            "url_final": fonte or None, "erro": None}
    elif buscar_rede and fonte:
        try:
            req = urllib.request.Request(fonte, headers={"User-Agent": "Mozilla/5.0 esteira-pre-confirmacao"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                bruto = resp.read(600_000)
                ev["fonte_http"] = {"ok": 200 <= resp.status < 400, "status": resp.status,
                                    "url_final": resp.geturl(), "erro": None}
            html = bruto.decode("utf-8", "ignore")
            # corpo do artigo quando existe: sidebar/relacionados geram
            # número-lixo de "vagas" (contadores, outras matérias)
            m_art = re.search(r"<article[^>]*>(.*?)</article>", html, flags=re.S | re.I)
            corpo = m_art.group(1) if m_art and len(m_art.group(1)) > 500 else html
            texto = re.sub(r"<(script|style|nav|header|footer|aside)[^>]*>.*?</\1>",
                           " ", corpo, flags=re.S | re.I)
            texto = re.sub(r"<[^>]+>", " ", texto)
            texto = re.sub(r"\s+", " ", texto)
        except Exception as e:  # fonte fora do ar/bloqueio não decide nada
            ev["fonte_http"]["erro"] = f"{type(e).__name__}: {e}"
            ev["fonte_http"]["ok"] = False
    ev["data_materia"] = _extrair_data_texto(html, texto)
    ev["data_fato_sinal"] = sinal.get("data")
    if ev["data_materia"] and sinal.get("data"):
        try:
            delta = (datetime.fromisoformat(sinal["data"]).date()
                     - datetime.fromisoformat(ev["data_materia"]).date()).days
            ev["data_vs_fato"] = (f"matéria {abs(delta)} dia(s) "
                                  + ("antes" if delta > 0 else "depois" if delta < 0 else "no mesmo dia")
                                  + " da data do sinal"
                                  + (" — ATENÇÃO: pode ser notícia reciclada/antiga" if delta > 30 else ""))
        except ValueError:
            ev["data_vs_fato"] = "datas não comparáveis automaticamente"
    else:
        ev["data_vs_fato"] = "data da matéria não extraída automaticamente — conferir na fonte"
    # cidade/UF e empresa aparecem no texto?
    cidade = (sinal.get("cidade_uf") or "").rsplit("/", 1)[0].strip()
    uf = (sinal.get("cidade_uf") or "").rsplit("/", 1)[-1].strip()
    t_norm = norm(texto)
    ev["cidade_no_texto"] = bool(cidade and norm(cidade) in t_norm) if texto else None
    ev["uf_no_texto"] = bool(uf and re.search(r"\b" + re.escape(uf) + r"\b", texto)) if texto else None
    ev["empresa_no_texto"] = bool(norm(sinal.get("empresa")) in t_norm) if texto else None
    # vagas: número explícito perto de demissão/vagas/funcionários, ou n/i
    achados = []
    for m in re.finditer(r"(\d[\d.]*)\s*(?:vagas|funcionarios|trabalhadores|empregos|demissoes|desligamentos|postos de trabalho)", t_norm):
        n = int(m.group(1).replace(".", ""))
        # ano de data colado na palavra seguinte não é vagas ("14/12/2026 Funcionários")
        if 1900 <= n <= 2099 and re.search(r"\d{1,2} \d{1,2} $", t_norm[:m.start()]):
            continue
        achados.append(m.group(0))
    for m in re.finditer(r"(?:demite|demitiu|demitir|desliga|desligou|corta|cortou)\s+(?:cerca de\s+|mais de\s+)?(\d[\d.]*)", t_norm):
        achados.append(m.group(0))
    vagas_n, vagas_txt = parse_vagas(sinal.get("vagas"))
    ev["vagas"] = {"sinal": sinal.get("vagas"), "numero_sinal": vagas_n,
                   "texto_lista": vagas_txt,
                   "explicitas_no_texto": sorted(set(achados))[:10],
                   "regra": "sem número explícito na fonte = 'não informado', nunca estimativa"}
    # duplicado contra dados.json (empresa e empresa+cidade)
    dups = [{"n": e.get("n"), "empresa": e.get("empresa"), "cidade_uf": e.get("cidade_uf"),
             "vagas": e.get("vagas"), "mesma_cidade": norm(e.get("cidade_uf")) == norm(sinal.get("cidade_uf"))}
            for e in oficial.get("empresas", []) if norm(e.get("empresa")) == norm(sinal.get("empresa"))]
    ev["duplicado"] = {"duplicado": bool(dups), "correspondencias": dups}
    erros, avisos = validar(sinal, oficial)
    ev["validacao"] = {"erros": erros, "avisos": avisos}
    texto_julgamento = " ".join([str(sinal.get("empresa") or ""), str(sinal.get("detalhe") or ""),
                                 texto[:4000]])
    ev["sugestao"] = sugerir_tipo_categoria(texto_julgamento)
    ev["nao_e_caso"] = contexto_nao_e_caso(texto_julgamento)
    ev["estrangeiro_no_texto"] = [x for x in ESTRANGEIRO_TXT if x in norm(texto_julgamento)]
    ev["decisao"] = "PENDENTE: Muse confirma fonte/julgamento; Matheus autoriza aplicar/postar"
    return ev


def pre_confirmacao_md(ev):
    def sim_nao(v):
        return "não verificado (sem texto da fonte)" if v is None else ("sim" if v else "NÃO")
    dup = ev["duplicado"]
    return f"""# Pré-confirmação assistida — {ev['empresa']} ({ev['cidade_uf']})

Gerada em {ev['gerado_em']} pela esteira. **Evidência automática, não decisão:**
a Muse confirma, o Matheus autoriza. Nada aplicado no oficial, nada postado.

- [ ] Fonte responde: {ev['fonte']} → ok={ev['fonte_http']['ok']} status={ev['fonte_http']['status']} url_final={ev['fonte_http']['url_final']} erro={ev['fonte_http']['erro']}
- [ ] Data da matéria: {ev['data_materia'] or 'não extraída'} | data do sinal/fato: {ev['data_fato_sinal']} | {ev['data_vs_fato']}
- [ ] Empresa aparece no texto da fonte: {sim_nao(ev['empresa_no_texto'])}
- [ ] Cidade aparece no texto: {sim_nao(ev['cidade_no_texto'])} | UF aparece: {sim_nao(ev['uf_no_texto'])}
- [ ] Vagas: sinal={ev['vagas']['sinal']!r} número={ev['vagas']['numero_sinal']} texto da lista={ev['vagas']['texto_lista']!r}; explícitas no texto: {ev['vagas']['explicitas_no_texto'] or 'nenhuma'} ({ev['vagas']['regra']})
- [ ] Duplicado contra dados.json: {'SIM ' + str(dup['correspondencias']) if dup['duplicado'] else 'não'}
- [ ] Tipo provável: **{ev['sugestao']['tipo']}** — {ev['sugestao']['justificativa']} (sinais: {ev['sugestao']['sinais'] or 'nenhum'})
- [ ] Categoria provável: **{ev['sugestao']['categoria'] or '(nenhuma — fora da lista principal ou definir)'}**
- [ ] Contexto que não é caso novo: {ev['nao_e_caso'] or 'não detectado'}
- [ ] Sinais de estrangeiro no texto: {ev['estrangeiro_no_texto'] or 'nenhum'}
- Validação dura: erros={ev['validacao']['erros'] or 'nenhum'} avisos={ev['validacao']['avisos'] or 'nenhum'}

**{ev['decisao']}**
"""


def checklist_md(sinal, validacao, pacote):
    return f"""# Checklist de confirmação — {sinal.get('empresa')} ({sinal.get('cidade_uf')})

Gerado pela esteira em {agora().isoformat(timespec='seconds')} a partir de sinal de **{sinal.get('quem') or 'não informado'}**.
**Nada foi aplicado no oficial nem postado.** A Muse confirma, o Matheus autoriza.

## Sinal recebido
- Empresa: {sinal.get('empresa')} — {sinal.get('cidade_uf')}
- Tipo proposto: {sinal.get('tipo_caso') or 'empresa'} | Categoria proposta: {sinal.get('categoria') or '(definir)'}
- Vagas: {sinal.get('vagas') if sinal.get('vagas') not in (None, '') else 'não informado'}
- Data: {sinal.get('data') or '(confirmar)'} | Fonte: {sinal.get('fonte')}
- Detalhe: {sinal.get('detalhe') or '(sem detalhe)'}

## Validações automáticas
- Erros (barram): {validacao['erros'] or 'nenhum'}
- Avisos: {validacao['avisos'] or 'nenhum'}
- Imagens: teste visual automático (4 partes + resumo, 1200px, lista sempre 30px, sem texto cortado/overflow) — ver `etapas.json` (`validacao_visual`); se barrar, o pacote não segue.

## A Muse confirma (julgamento, script não faz)
- [ ] A fonte diz mesmo isso? Abrir a matéria, conferir empresa, cidade, data e número.
- [ ] Caso novo ou notícia reciclada/antiga? (ex.: Grupo Mateus reciclado em 15/12)
- [ ] Lista principal, monitoramento, promessa ou investimento? (ex.: Michigan = promessa; Pró-Matre = monitoramento)
- [ ] Número de vagas confirmado na fonte ou "não informado"? Estimativa só rotulada e atribuída.
- [ ] Categoria certa entre as 5 oficiais? Estabelecimento pequeno fora da contagem?
- [ ] Não duplica empresa+cidade já na lista nem caso nacional já contado?

## Depois do sim do Matheus
Seguir `roteiro-aplicacao.md` desta pasta. Sem o sim, o pacote fica em rascunho.

## Arquivos do pacote
{chr(10).join('- ' + a for a in pacote)}
"""


def roteiro_md(sinal):
    return f"""# Roteiro de aplicação — {sinal.get('empresa')} (só após confirmação da Muse + autorização do Matheus)

1. Aplicar a entrada de `entrada-rascunho.json` no oficial: `~/workspace/site-emprego/dados.json`
   (total, vagas, empresas_por_estado somando o total, mapa/linha do tempo, termômetro)
   e trecho em `empresas-md-trecho.md` no registro de empresas.
2. Sincronizar os dois sites (GitHub + artefato Muse): imagens 4 partes + resumo desta pasta
   (ou regenerar do dados.json já aplicado), página temática do tema, vídeo do site = vídeo novo.
3. VERIFICAR AO VIVO com cache-bust `?v=AAAAMMDDHHMM`: imagens, data, totais, gráfico por estado
   somando o total, dados.json, vídeo. Mandar link cache-bustado ao Matheus.
4. Publicar com autorização: Facebook (3 imagens em ordem, Story off; vídeo com Story),
   X (legenda ≤280 desta pasta, imagens e/ou vídeo), Instagram (carrossel 4:5 + Reel),
   YouTube (landscape completo). TikTok/Kwai: entregar vertical + legenda ao Matheus.
5. Adicionar os IDs dos posts do X à denylist do espelho (`~/workspace/espelho-x-facebook/denylist.json`).
6. Registrar no contador quem pegou: `python3 ~/workspace/contador-scripts/registrar.py
   --caso "{sinal.get('empresa')} ({sinal.get('cidade_uf')})" --quem {sinal.get('quem') or 'script-outro'}`
7. Se o script errou em qualquer passo: registrar em `~/workspace/esteira-automatica/correcoes.md`
   e corrigir o filtro/regra no mesmo dia, com teste.
"""


def preparar(args):
    sinal = {}
    if args.sinal_json:
        sinal = json.loads(Path(args.sinal_json).read_text(encoding="utf-8"))
    for campo in ("empresa", "cidade_uf", "categoria", "vagas", "fonte", "data", "quem", "detalhe", "tipo_caso", "pais"):
        v = getattr(args, campo, None)
        if v not in (None, ""):
            sinal[campo] = v
    if args.simulacao_conhecido:
        sinal["simulacao_conhecido"] = True
    sinal.setdefault("data", agora().date().isoformat())

    oficial = carregar_oficial()
    erros, avisos = validar(sinal, oficial)
    resultado = {"empresa": sinal.get("empresa"), "erros": erros, "avisos": avisos,
                 "oficial": {"total_empresas": oficial["total_empresas"],
                             "vagas_afetadas_aprox": oficial["vagas_afetadas_aprox"]}}
    if erros:
        resultado["status"] = "barrado"
        print(json.dumps(resultado, ensure_ascii=False, indent=1))
        return 2

    pasta = RASCUNHOS / f"{sinal['data']}-{slug(sinal['empresa'])}"
    if pasta.exists() and (pasta / "sinal.json").exists() and not args.forcar:
        anterior = json.loads((pasta / "sinal.json").read_text(encoding="utf-8"))
        if anterior.get("fonte") == sinal.get("fonte"):
            resultado.update(status="ja_existe", pasta=str(pasta))
            print(json.dumps(resultado, ensure_ascii=False, indent=1))
            return 0
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "sinal.json").write_text(json.dumps(sinal, ensure_ascii=False, indent=1), encoding="utf-8")

    dados_rascunho, entrada, vagas_n, vagas_txt = montar_rascunho_dados(sinal, oficial)
    (pasta / "dados-rascunho.json").write_text(json.dumps(dados_rascunho, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / "entrada-rascunho.json").write_text(json.dumps(
        {"entrada": entrada, "tipo_caso": sinal.get("tipo_caso") or "empresa",
         "categoria": sinal.get("categoria"), "fonte": sinal.get("fonte"), "data": sinal["data"],
         "quem_pegou": sinal.get("quem"), "simulacao_conhecido": bool(sinal.get("simulacao_conhecido")),
         "totais_simulados": {"total_empresas": dados_rascunho["total_empresas"],
                              "vagas_afetadas_aprox": dados_rascunho["vagas_afetadas_aprox"],
                              "empresas_por_estado": dados_rascunho.get("empresas_por_estado")}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / "empresas-md-trecho.md").write_text(
        f"- {sinal['empresa']} - {sinal.get('cidade_uf')} - anúncio {sinal['data']} - vagas {vagas_txt}"
        f" - {sinal.get('detalhe') or ''} - Fonte: {sinal.get('fonte')}\n", encoding="utf-8")

    etapas = {}
    # imagens 4 partes + resumo (gerador existente, sobre o rascunho; padrão 17/12/2026)
    etapas["imagens"] = rodar([sys.executable, str(WORKSPACE / "gerador-imagens" / "gerar_imagens.py"),
                               "--dados", str(pasta / "dados-rascunho.json"),
                               "--saida", str(pasta / "imagens"), "--data", sinal["data"]])
    # teste visual automatico (16/12/2026): o gerador ja barra antes de
    # salvar; aqui a esteira confere os PNGs do disco de novo e BARRA o
    # pacote inteiro se algo sair do padrao (1200px, lista 30px, sem
    # overflow). Imagem fora do padrao nao segue para legenda/video/post.
    etapas["validacao_visual"] = rodar(
        [sys.executable, str(WORKSPACE / "gerador-imagens" / "gerar_imagens.py"),
         "--validar", str(pasta / "imagens")])
    if etapas["imagens"]["rc"] != 0 or etapas["validacao_visual"]["rc"] != 0:
        resultado.update(status="barrado_imagens_fora_do_padrao",
                         pasta=str(pasta), etapas_rc={k: v["rc"] for k, v in etapas.items()},
                         detalhe=(etapas["validacao_visual"]["erro"]
                                  or etapas["imagens"]["erro"])[-800:])
        (pasta / "etapas.json").write_text(json.dumps(etapas, ensure_ascii=False, indent=1), encoding="utf-8")
        (pasta / "checklist-confirmacao.md").write_text(
            checklist_md(sinal, {"erros": erros, "avisos": avisos},
                         sorted(str(q.relative_to(pasta)) for q in pasta.rglob("*") if q.is_file()))
            + "\n## BARRADO: imagens fora do padrao visual\n"
            + resultado["detalhe"] + "\n", encoding="utf-8")
        print(json.dumps(resultado, ensure_ascii=False, indent=1))
        return 2
    # legenda FB + X <=280 (legenda automática existente)
    etapas["legenda"] = rodar([sys.executable, str(WORKSPACE / "legenda-automatica" / "legenda.py"),
                               "--dados", str(pasta / "dados-rascunho.json"),
                               "--empresa", f"{sinal['empresa']}|{sinal.get('cidade_uf')}|{vagas_txt}",
                               "--total", str(dados_rascunho["total_empresas"]),
                               "--vagas", str(dados_rascunho["vagas_afetadas_aprox"]),
                               "--saida", str(pasta / "legenda.txt")])
    # vídeo curto (quando aplicável: caso de empresa; estado próprio do rascunho)
    if not args.sem_video and (sinal.get("tipo_caso") or "empresa") == "empresa":
        estado = {"ultimo_n": dados_rascunho["total_empresas"] - 1,
                  "observacao": "estado do rascunho da esteira; oficial não tocado"}
        (pasta / "video-estado.json").write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
        etapas["video"] = rodar([sys.executable, str(WORKSPACE / "video-curto-diario" / "video_curto.py"),
                                 "--dados", str(pasta / "dados-rascunho.json"),
                                 "--estado", str(pasta / "video-estado.json"),
                                 "--saida-dir", str(pasta / "video")], timeout=900)
    # fonte arquivada (arquivo-fontes existente; em simulação só registra o que já existe)
    indice_path = WORKSPACE / "arquivo-fontes" / "indice.json"
    ja = None
    if indice_path.exists():
        idx = json.loads(indice_path.read_text(encoding="utf-8"))
        ja = next((f for f in idx.get("fontes", [])
                   if norm(f.get("empresa")) == norm(sinal["empresa"]) and f.get("url_original") == sinal.get("fonte")), None)
    if ja:
        etapas["fonte"] = {"rc": 0, "saida": f"já arquivada: {ja.get('status')} {ja.get('copia')}", "erro": ""}
        (pasta / "fonte-registro.json").write_text(json.dumps(ja, ensure_ascii=False, indent=1), encoding="utf-8")
    elif args.sem_arquivar_fonte:
        etapas["fonte"] = {"rc": 0, "saida": "arquivamento pulado por flag", "erro": ""}
    else:
        etapas["fonte"] = rodar([sys.executable, str(WORKSPACE / "arquivo-fontes" / "arquivar_fontes.py"),
                                 "--url", sinal["fonte"], "--empresa", sinal["empresa"],
                                 "--cidade", sinal.get("cidade_uf") or "Casos nacionais",
                                 "--tipo", "estabelecimento" if sinal.get("tipo_caso") == "estabelecimento" else "empresa"])
        (pasta / "fonte-registro.json").write_text(json.dumps(
            {"url_original": sinal["fonte"], "empresa": sinal["empresa"],
             "arquivado_via": "arquivo-fontes/arquivar_fontes.py", "resultado": etapas["fonte"]["saida"][-400:]},
            ensure_ascii=False, indent=1), encoding="utf-8")

    # pré-confirmação assistida (evidências; falha de rede não derruba o pacote)
    try:
        ev = pre_confirmar(sinal, oficial, buscar_rede=not args.sem_rede_pre_confirmacao)
        (pasta / "pre-confirmacao.json").write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf-8")
        (pasta / "pre-confirmacao.md").write_text(pre_confirmacao_md(ev), encoding="utf-8")
        etapas["pre_confirmacao"] = {"rc": 0, "saida": f"tipo provável {ev['sugestao']['tipo']}", "erro": ""}
    except Exception as e:
        etapas["pre_confirmacao"] = {"rc": -1, "saida": "", "erro": str(e)}

    pacote = sorted(str(p.relative_to(pasta)) for p in pasta.rglob("*") if p.is_file())
    (pasta / "checklist-confirmacao.md").write_text(
        checklist_md(sinal, {"erros": erros, "avisos": avisos}, pacote), encoding="utf-8")
    (pasta / "roteiro-aplicacao.md").write_text(roteiro_md(sinal), encoding="utf-8")
    (pasta / "etapas.json").write_text(json.dumps(etapas, ensure_ascii=False, indent=1), encoding="utf-8")

    oficial_depois = carregar_oficial()
    resultado.update(
        status="preparado", pasta=str(pasta),
        arquivos=sorted(str(p.relative_to(pasta)) for p in pasta.rglob("*") if p.is_file()),
        etapas_rc={k: v["rc"] for k, v in etapas.items()},
        totais_simulados={"total_empresas": dados_rascunho["total_empresas"],
                          "vagas_afetadas_aprox": dados_rascunho["vagas_afetadas_aprox"]},
        oficial_intacto=(oficial_depois["total_empresas"] == oficial["total_empresas"]
                         and oficial_depois["vagas_afetadas_aprox"] == oficial["vagas_afetadas_aprox"]))
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    return 0


def extrair_itens(obj):
    itens = []
    if isinstance(obj, dict):
        for chave in ("items", "itens", "sinais", "alertas", "novos", "resultados"):
            if isinstance(obj.get(chave), list):
                itens += [i for i in obj[chave] if isinstance(i, dict)]
        if not itens and (obj.get("titulo") or obj.get("title")):
            itens.append(obj)
    elif isinstance(obj, list):
        itens = [i for i in obj if isinstance(i, dict)]
    return itens


def registrar_sinal(args):
    bruto = Path(args.arquivo).read_text(encoding="utf-8") if args.arquivo else sys.stdin.read()
    try:
        saida = json.loads(bruto) if bruto.strip() else {}
    except json.JSONDecodeError:
        saida = {}
    itens = extrair_itens(saida)
    vistos = {}
    if SINAIS_VISTOS.exists():
        vistos = json.loads(SINAIS_VISTOS.read_text(encoding="utf-8"))
    novos = []
    for item in itens:
        titulo = item.get("titulo") or item.get("title") or item.get("empresa") or ""
        link = item.get("link") or item.get("url") or item.get("fonte") or ""
        chave = hashlib.sha256((link or norm(titulo)).encode()).hexdigest()[:16]
        if chave in vistos:
            continue
        vistos[chave] = {"origem": args.origem, "titulo": titulo, "link": link,
                         "registrado_em": agora().isoformat(timespec="seconds")}
        pasta = RASCUNHOS / f"{agora().date().isoformat()}-sinal-{slug(titulo)[:40]}"
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "sinal-bruto.json").write_text(json.dumps(
            {"origem": args.origem, "item": item}, ensure_ascii=False, indent=1), encoding="utf-8")
        (pasta / "checklist-preliminar.md").write_text(f"""# Sinal preliminar — {args.origem}

- Título: {titulo}
- Link: {link}
- Registrado pela esteira em {agora().isoformat(timespec='seconds')} (dedupe por link/título).

## Próximo passo (Muse, ao acordar)
1. Abrir a fonte e confirmar: empresa, cidade/UF, categoria, vagas (ou não informado), data.
2. Julgar: lista principal, monitoramento, promessa, investimento ou ruído/reciclado.
3. Se for caso: rodar o pacote completo —
   `python3 ~/workspace/esteira-automatica/esteira.py preparar --empresa "..." --cidade-uf "..." --categoria "..." --vagas ... --fonte "{link}" --quem {args.origem}`
4. Apresentar ao Matheus e só aplicar/postar com autorização dele.
5. Se for erro do script: registrar em `~/workspace/esteira-automatica/correcoes.md` e corrigir o filtro no mesmo dia.
""", encoding="utf-8")
        novos.append({"titulo": titulo, "link": link, "pasta": str(pasta)})
    SINAIS_VISTOS.write_text(json.dumps(vistos, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"origem": args.origem, "itens_recebidos": len(itens),
                      "sinais_novos": novos, "duplicados_ignorados": len(itens) - len(novos)},
                     ensure_ascii=False, indent=1))
    return 0


def pre_confirmar_cli(args):
    sinal = json.loads(Path(args.sinal_json).read_text(encoding="utf-8"))
    texto = Path(args.texto_fonte).read_text(encoding="utf-8") if args.texto_fonte else None
    ev = pre_confirmar(sinal, carregar_oficial(),
                       buscar_rede=not args.sem_rede, texto_fonte=texto)
    if args.saida_dir:
        pasta = Path(args.saida_dir)
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "pre-confirmacao.json").write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf-8")
        (pasta / "pre-confirmacao.md").write_text(pre_confirmacao_md(ev), encoding="utf-8")
    print(pre_confirmacao_md(ev))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("preparar", help="prepara pacote completo em rascunho")
    p.add_argument("--sinal-json")
    p.add_argument("--empresa"); p.add_argument("--cidade-uf", dest="cidade_uf")
    p.add_argument("--categoria"); p.add_argument("--vagas")
    p.add_argument("--fonte"); p.add_argument("--data"); p.add_argument("--quem")
    p.add_argument("--detalhe"); p.add_argument("--tipo-caso", dest="tipo_caso", choices=TIPOS_CASO)
    p.add_argument("--pais")
    p.add_argument("--simulacao-conhecido", action="store_true",
                   help="teste com caso já na lista: refaz a entrada só no rascunho")
    p.add_argument("--sem-video", action="store_true")
    p.add_argument("--sem-rede-pre-confirmacao", action="store_true",
                   help="pré-confirmação sem buscar a fonte na rede")
    p.add_argument("--sem-arquivar-fonte", action="store_true")
    p.add_argument("--forcar", action="store_true", help="regera pacote mesmo se já existir")
    p.set_defaults(fn=preparar)
    r = sub.add_parser("registrar-sinal", help="registra saída bruta de vigia (dedupe + rascunho preliminar)")
    r.add_argument("--origem", required=True)
    r.add_argument("--arquivo", help="arquivo JSON; sem ele, lê stdin")
    r.set_defaults(fn=registrar_sinal)
    pc = sub.add_parser("pre-confirmar", help="pré-confirmação assistida de um sinal (evidências, sem decidir)")
    pc.add_argument("--sinal-json", required=True)
    pc.add_argument("--saida-dir", help="pasta do rascunho onde gravar pre-confirmacao.md/json")
    pc.add_argument("--sem-rede", action="store_true", help="não buscar a fonte (offline)")
    pc.add_argument("--texto-fonte", help="arquivo com texto da fonte (teste offline)")
    pc.set_defaults(fn=pre_confirmar_cli)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
