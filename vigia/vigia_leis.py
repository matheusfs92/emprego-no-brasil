#!/usr/bin/env python3
"""Vigia de leis/normas que afetam o projeto Emprego no Brasil.

Nasceu em 16/12/2026 (pedido do Matheus) porque a alíquota de referência
da CBS 2027 (10,5%, Resolução do Senado 61/2026) foi pega pela varredura
da IA, não por script: número que muda por lei/resolução não estava em
nenhum vigia.

Vigia: CBS/IBS (alíquota de referência/padrão, resoluções do Senado,
regulamentação da LC 214/2025), reoneração da folha (Lei 14.973/2024),
fim da 6x1/jornada (EC 141/2026, STF, regulamentação), salário mínimo
(decreto/MP), CIDE-Digital (PL 6.155/2026) e reforma tributária em geral.

Mudança de metodologia 16/12/2026 (pedido do Matheus): também vigia
REGIME DE EMPREGO como sinal SEPARADO de empresa fechando — escala/jornada
(6x1, 5x2, redução/aumento), CLT, PJ/pejotização, terceirização, trabalho
intermitente/temporário, home office/teletrabalho, banco de horas, adicional
e regime de contratação. Só alerta mudança relevante com fonte; vaga,
concurso, curso e dica não acordam. Fechamento/demissão continua com o
vigia-empresas, para não duplicar.

Fontes: RSS público do Google News (consultas dirigidas, sem login,
incl. consultas dirigidas ao DOU) + RSS oficiais que responderem daqui,
filtrados pelos mesmos temas. Sem burlar bloqueio.

Fontes oficiais testadas em 16/12/2026 (poucas requisições, user-agent
honesto vigia-leis):
- RESPONDE: Planalto/gov.br RSS (RDF, notícias reais) — integrado.
  in.gov.br raiz/consulta responde 200 mas é só a casca SPA (sem RSS nem
  conteúdo utilizável); /rss/dou e /web/dou dão 403 do próprio site.
- BLOQUEADO NO TÚNEL DESTA VM (403 imediato, nem chega ao site — não é o
  site bloqueando): camara.leg.br, senado.leg.br, dados abertos da Câmara
  (dadosabertos.camara.leg.br), legis.senado.leg.br e Agência Brasil
  (agenciabrasil.ebc.com.br). Continuam na lista: se o túnel liberar,
  entram sozinhos; enquanto isso falham rápido e são tolerados.
- Caminhos RSS tentados de Fazenda/Trabalho no gov.br deram 404.
DOU, portanto, entra via indexação (consultas Google News dirigidas a
"Diário Oficial"/site:in.gov.br) — limite real, documentado.

Fonte nova (consulta ou feed que estreia) tem baseline próprio: na 1ª
rodada os sinais dela não acordam nem entram no "vistos" (se forem norma
nova de verdade, acordam na rodada seguinte); da 2ª em diante, sinal novo
acorda normalmente. Isso evita acordar à toa só porque uma consulta nova
trouxe manchete antiga com título diferente.

Baseline do já conhecido (NÃO acorda): CBS referência 10,5% 2027
(padrão 10,4% + IBS 0,1%), EC 141/2026 42h com STF mantendo cronograma,
reoneração 15% em 2027/20% em 2028, CIDE aprovada no Senado voltando à
Câmara, salário mínimo R$ 1.621. Manchete repetindo isso é "conhecido".
Percentual novo de CBS/IBS, norma nova, votação nova = sinal.

Só acorda (wake=true) com sinal NOVO (dedupe por estado próprio, janela
de 7 dias) para confirmação humana — nunca altera número do site sozinho.

Uso:
  vigia_leis.py --test    # mostra classificação, sem gravar estado
  vigia_leis.py           # modo hook: grava estado; 1ª vez só semeia
  vigia_leis.py --dry-run # modo hook sem gravar estado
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
STATE = os.environ.get("VIGIA_LEIS_STATE") or os.path.join(
    HOME, "hooks/state/vigia-leis-state.json")
LOG = os.environ.get("VIGIA_LEIS_LOG") or os.path.join(
    HOME, "workspace/vigia-leis/vigia-leis.log")

# (tema, consulta Google News)
QUERIES = [
    ("cbs-ibs", 'CBS alíquota referência OR padrão Senado resolução reforma tributária'),
    ("cbs-ibs", 'IBS CBS regulamentação LC 214/2025 alíquota'),
    ("reoneração", 'reoneração folha de pagamento Lei 14.973 alíquota INSS patronal'),
    ("jornada-6x1", 'fim escala 6x1 EC 141 regulamentação jornada 42 horas STF'),
    ("salário-mínimo", 'salário mínimo decreto reajuste 2027 valor'),
    ("cide-digital", 'CIDE-Digital PL 6.155 Câmara votação plataformas'),
    ("reforma-tributária", 'reforma tributária regulamentação aprovada Senado Câmara imposto'),
    # Consultas dirigidas ao DOU/norma (o DOU direto não é legível daqui;
    # a norma publicada aparece indexada/noticiada com estes termos).
    # Acrescentar sempre NO FIM: o rótulo da fonte usa a posição, e fonte
    # nova estreia com baseline próprio (ver docstring).
    ("cbs-ibs", '"Diário Oficial" resolução Senado CBS alíquota de referência'),
    ("cbs-ibs", 'site:in.gov.br CBS resolução alíquota'),
    ("salário-mínimo", '"Diário Oficial" decreto salário mínimo novo valor'),
    ("jornada-6x1", 'EC 141/2026 regulamentação decreto jornada 42 horas'),
    ("reoneração", 'reoneração folha de pagamento 2027 portaria decreto alíquota INSS patronal'),
    # Regime de emprego (metodologia 16/12/2026) — sempre no FIM, fonte
    # nova estreia com baseline próprio e não acorda na 1ª rodada.
    ("regime-emprego", 'escala 5x2 OR 6x1 jornada trabalho empresa adota muda Brasil'),
    ("regime-emprego", 'pejotização OR terceirização CLT PJ decisão STF TST lei Brasil'),
    ("regime-emprego", 'trabalho intermitente OR temporário regime contratação lei mudança Brasil'),
    ("regime-emprego", 'home office teletrabalho empresa volta presencial híbrido Brasil funcionários'),
    ("regime-emprego", 'banco de horas adicional noturno jornada redução aumento acordo coletivo Brasil'),
    ("regime-emprego", '"regime de contratação" OR "regime de trabalho" mudança lei decreto Brasil emprego'),
]

# RSS oficiais (tolerados se falharem; filtrados pelos temas abaixo).
# Planalto responde daqui; os demais caem no túnel da VM (403 imediato)
# e ficam na lista para entrarem sozinhos se o túnel liberar.
OFFICIAL_FEEDS = [
    ("agencia-brasil", "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml"),
    ("senado", "https://www12.senado.leg.br/noticias/feed"),
    ("camara", "https://www.camara.leg.br/noticias/rss/ultimas-noticias"),
    ("planalto", "https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/noticias/RSS"),
]

UA = "vigia-leis/1.1 (projeto Emprego no Brasil; leitura publica oficial)"

# Tema -> termos que identificam o assunto na manchete (normalizado)
TOPICS = {
    "cbs-ibs": ["cbs", "ibs", "contribuicao sobre bens", "imposto sobre bens e servicos"],
    "reoneração": ["reoneracao", "desoneracao da folha", "folha de pagamento", "14.973"],
    "jornada-6x1": ["6x1", "escala 6", "ec 141", "jornada de trabalho", "42 horas semanais",
                    "40 horas semanais", "fim da escala"],
    "salário-mínimo": ["salario minimo"],
    "cide-digital": ["cide-digital", "cide digital", "6.155"],
    "reforma-tributária": ["reforma tributaria"],
    "regime-emprego": ["5x2", "6x1", "escala de trabalho", "jornada de trabalho",
                       "pejotizacao", "terceirizacao", "terceirizados",
                       "trabalho intermitente", "trabalho temporario",
                       "home office", "teletrabalho", "trabalho hibrido",
                       "banco de horas", "adicional noturno",
                       "regime de contratacao", "regime de trabalho",
                       "contratacao pj", "contratados como pj", "sem clt",
                       "carteira assinada", "vinculo empregaticio"],
}

# Ação normativa nova na manchete (sem isso é só comentário/reciclagem)
ACTION = ["aprova", "aprovou", "aprovada", "aprovado", "promulga", "promulgada",
          "sanciona", "sancionada", "publica", "publicada", "fixa", "fixou",
          "define", "definiu", "decreto", "resolucao", "medida provisoria",
          "entra em vigor", "regulamenta", "regulamentacao aprovada",
          "vota", "votacao", "votou", "parecer", "relatorio aprovado",
          "aliquota de", "nova aliquota", "reajuste de", "novo valor",
          "passa a valer", "comeca a valer", "decide", "decidiu", "mantem",
          "derruba", "veto", "vetou", "suspende", "suspendeu", "prorroga",
          "adiamento", "adia", "antecipa",
          # mudança de regime na empresa/setor (não só norma)
          "adota", "adotou", "migra", "migrou", "passa a", "passara a",
          "anuncia", "anunciou", "determina", "determinou", "obrigatorio",
          "proibe", "proibiu", "libera", "liberou", "reconhece", "reconheceu",
          "reduz jornada", "aumenta jornada", "volta ao presencial",
          "retorno ao presencial", "fim do home office", "acordo coletivo",
          "convencao coletiva", "greve", "paralisacao"]

# Manchete de explicação/opinião/coluna não é norma nova: não acorda.
EXCLUDE = ["entenda", "o que muda", "o que e", "coluna", "opiniao", "editorial",
           "pode subir", "pode cair", "deve ser", "expectativa", "projecao",
           "simulacao", "calculadora", "e fake", "checamos", "fact-check",
           "futebol", "loteria", "horoscopo", "previsto", "previsao", "quando comeca",
           "quanto sera", "o que falta", "veja o novo valor", "tera novo valor",
           # pedido de setor/entidade nao e norma (caso 14/12/2026:
           # "setor de servicos pede adiamento da CBS" virou sinal)
           "pede adiamento", "pedem adiamento", "pede prorrogacao",
           "solicita adiamento", "defende adiamento",
           # regime: anúncio de vaga/curso/dica não é mudança de regime
           "vagas de emprego", "vaga de emprego", "concurso", "curso gratuito",
           "dicas para", "como conseguir", "curriculo", "entrevista de emprego",
           "processo seletivo", "inscricoes abertas", "salario de ate"]

# Baseline: (regex na manchete normalizada, motivo) — já tratado, não acorda.
# Exceções são tratadas antes (percentual novo de CBS vira sinal).
KNOWN = [
    (r"((cbs|aliquota de referencia|contribuicao sobre bens e servicos)"
     r".*(10[.,]5|resolucao (n.? )?61)|10[.,]5.*(cbs|aliquota)|"
     r"aliquota de referencia da cbs|cbs definida)",
     "CBS referência 10,5% 2027 já conhecida (Resolução Senado 61/2026)"),
    (r"(10[.,]4.*ibs|cbs.*10[.,]4)",
     "CBS padrão 10,4% + IBS 0,1% já conhecida"),
    (r"(stf.*(mantem|manteve|manter).*(6x1|cronograma|jornada|42)|"
     r"(6x1|escala).*(entra em vigor|42 horas|duas folgas))",
     "EC 141/2026 42h e STF mantendo cronograma já conhecidos"),
    (r"reoneracao.*(15\s?%.*2027|20\s?%.*2028|lei 14\.973|cronograma)",
     "reoneração 15% 2027 / 20% 2028 já conhecida (Lei 14.973/2024)"),
    (r"cide.*senado.*(aprova|aprovou|texto-base)",
     "CIDE-Digital aprovada no Senado, volta à Câmara: já conhecido"),
    (r"salario minimo.*(1\.621|1621)",
     "salário mínimo R$ 1.621 já conhecido"),
]
# 39,7 = redutor p/ compras públicas da mesma Resolução 61/2026 (Poder360 11/12)
# Percentuais de CBS já conhecidos/tratados (baseline). Percentual FORA
# deste conjunto fura o baseline e vira sinal. Ao tratar um percentual novo,
# adicione-o aqui (e registre em KNOWN se for caso encerrado).
CBS_KNOWN_PCTS = {10.5, 10.4, 0.1, 11.3, 0.05, 39.7}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def fetch_rss(url, ua=UA):
    """RSS 2.0, RDF (gov.br/Planalto) e Atom, sem depender de namespace."""
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=10) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for it in root.iter():
        if _local(it.tag) not in ("item", "entry"):
            continue
        campos = {}
        for filho in it:
            nome = _local(filho.tag)
            if nome == "link" and filho.get("href"):  # Atom
                campos.setdefault("link", filho.get("href"))
            elif filho.text and filho.text.strip():
                campos.setdefault(nome, filho.text.strip())
        title, link = campos.get("title", ""), campos.get("link", "")
        if not title or not link:
            continue
        when = None
        for campo_data in ("pubDate", "date", "published", "updated"):
            bruto = campos.get(campo_data)
            if not bruto:
                continue
            try:
                when = parsedate_to_datetime(bruto)
            except Exception:
                try:
                    when = datetime.fromisoformat(bruto.replace("Z", "+00:00"))
                except Exception:
                    when = None
            if when:
                break
        items.append({"title": title, "link": link,
                      "source": campos.get("source", ""),
                      "published": when.isoformat() if when else None})
    return items


def fetch_query(query):
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(query) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
    items = fetch_rss(url, "Mozilla/5.0 vigia-leis")
    for it in items:
        if not it["source"]:
            it["source"] = "Google News"
    return items


def item_id(item):
    head = norm(item["title"]).rsplit(" - ", 1)[0]
    return hashlib.sha256(head.encode()).hexdigest()[:16]


def classify(item):
    """(classe, motivo, tema): sinal | conhecido | ruido"""
    t = norm(item["title"])
    head = t.rsplit(" - ", 1)[0] if " - " in t else t
    tema = None
    for name, terms in TOPICS.items():
        if any(re.search(r"\b" + re.escape(x) + r"\b", head) for x in terms):
            tema = name
            break
    if not tema:
        return "ruido", "nenhum tema vigiado na manchete", None
    # Percentual novo de CBS/IBS fura o baseline (é exatamente o que importa)
    if tema == "cbs-ibs":
        pcts = {float(p.replace(",", "."))
                for p in re.findall(r"(\d{1,2}[.,]\d{1,2})\s?%", head)}
        novos = pcts - CBS_KNOWN_PCTS
        if novos and any(x in head for x in ("aliquota", "cbs", "ibs")):
            return "sinal", f"CBS/IBS com percentual fora do baseline: {sorted(novos)}", tema
    for pattern, why in KNOWN:
        if re.search(pattern, head):
            return "conhecido", why, tema
    if any(x in head for x in EXCLUDE):
        return "ruido", f"{tema}: explicativo/opinião/projeção", tema
    if tema == "regime-emprego":
        # Fechamento/demissão é do vigia-empresas: não duplicar aqui.
        if any(x in head for x in ("fecha as portas", "fechamento da fabrica",
                                   "demissao em massa", "demite ", "demissoes",
                                   "falencia", "encerra as atividades")):
            return "ruido", "fechamento/demissão: vigia-empresas, não regime", tema
        # Sem termo de regime forte, "carteira assinada" solto é ruído.
        fortes = [x for x in TOPICS["regime-emprego"]
                  if x not in ("carteira assinada",) and x in head]
        if not fortes:
            return "ruido", "regime sem termo forte na manchete", tema
    action = [x for x in ACTION if x in head]
    if not action:
        return "ruido", f"{tema} sem ação normativa nova na manchete", tema
    return "sinal", f"{tema}: {action[0]}", tema


def collect():
    seen, items, errors, fontes = set(), [], [], {}
    jobs = [(f"google-news:{i+1}-{tema}", q) for i, (tema, q) in enumerate(QUERIES)]
    for i, (label, query) in enumerate(jobs):
        if i:
            time.sleep(2)  # Google News limita rajada (HTTP 429)
        try:
            try:
                fetched = fetch_query(query)
            except Exception:
                time.sleep(6)
                fetched = fetch_query(query)
            fontes[label] = len(fetched)
            for it in fetched:
                it["via"] = label
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    items.append(it)
        except Exception as exc:
            fontes[label] = f"erro: {exc}"
            errors.append(f"{label}: {exc}")
    for label, url in OFFICIAL_FEEDS:
        try:
            fetched = fetch_rss(url)  # UA honesto identificando o vigia
            fontes[f"oficial:{label}"] = len(fetched)
            for it in fetched:
                if not it["source"]:
                    it["source"] = label
                it["via"] = f"oficial:{label}"
                iid = item_id(it)
                if iid not in seen:
                    seen.add(iid)
                    it["id"] = iid
                    items.append(it)
        except Exception as exc:
            fontes[f"oficial:{label}"] = f"erro: {exc}"
            errors.append(f"oficial:{label}: {exc}")
    return items, errors, fontes


def fonte_antiga(via):
    """Fontes que já existiam antes do baseline por fonte (migração do
    estado antigo, que não tinha fontes_semeadas)."""
    if via.startswith("google-news:"):
        try:
            return int(via.split(":", 1)[1].split("-", 1)[0]) <= 7
        except ValueError:
            return False
    return via in ("oficial:agencia-brasil", "oficial:senado",
                   "oficial:camara")


def selecionar_fresh(classified, seen_ids, fontes_semeadas):
    """(fresh, baseline): sinal novo de fonte já semeada acorda; sinal de
    fonte estreante é baseline (não acorda agora e NÃO entra no 'vistos',
    para acordar na próxima rodada se for norma nova de verdade)."""
    fresh, baseline = [], []
    for c in classified:
        if c["class"] != "sinal" or c["id"] in seen_ids:
            continue
        if c.get("via") in fontes_semeadas:
            # mesmo fato em outro veículo não acorda duas vezes:
            # manchetes com 4+ palavras significativas em comum = duplicado
            palavras = {w for w in norm(c["title"]).rsplit(" - ", 1)[0].split()
                        if len(w) > 3}
            if any(len(palavras & {w for w in norm(f["title"]).rsplit(" - ", 1)[0].split()
                                   if len(w) > 3}) >= 4 for f in fresh):
                continue
            fresh.append(c)
        else:
            baseline.append(c)
    return fresh, baseline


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


def test_offline():
    """Simulação controlada: conhecido não acorda, norma nova acordaria.
    Não toca rede nem estado."""
    casos = [
        ("Senado publica resolução que fixa alíquota de referência da CBS "
         "em 10,5% para 2027 - G1", "conhecido"),
        ("Diário Oficial traz resolução do Senado com CBS de 10,5% - Agência",
         "conhecido"),
        ("Nova resolução fixa alíquota da CBS em 11,9% a partir de 2028 - G1",
         "sinal"),
        ("Salário mínimo de R$ 1.621 entra em vigor - Agência Brasil",
         "conhecido"),
        ("Decreto publicado no Diário Oficial fixa salário mínimo em "
         "R$ 1.700 - G1", "sinal"),
        ("Decreto regulamenta a EC 141 e define jornada de 42 horas "
         "semanais - Agência Brasil", "sinal"),
        ("STF mantém cronograma do fim da escala 6x1 e jornada de 42 horas "
         "- G1", "conhecido"),
        ("Reoneração da folha terá alíquota de 15% em 2027, confirma "
         "governo - Valor", "conhecido"),
        ("Governo antecipa reoneração da folha: alíquota de 20% já em 2027 "
         "- Valor", "sinal"),
        ("Câmara aprova CIDE-Digital e texto volta ao Senado - G1", "sinal"),
        ("Reforma tributária: setor de serviços pede adiamento da CBS "
         "- NCNews", "ruido"),
        # regime de emprego (metodologia 16/12/2026)
        ("Rede de supermercados adota escala 5x2 e reduz jornada dos "
         "funcionários - G1", "sinal"),
        ("STF decide que terceirização de atividade-fim é legal e reconhece "
         "contratação PJ - Valor", "sinal"),
        ("Empresa anuncia fim do home office e retorno ao presencial "
         "obrigatório - Exame", "sinal"),
        ("Câmara aprova projeto que regulamenta trabalho intermitente "
         "- Agência Câmara", "sinal"),
        ("Fábrica fecha as portas e demissão em massa atinge 300 "
         "trabalhadores em escala 6x1 - G1", "ruido"),
        ("Vagas de emprego home office com carteira assinada, inscrições "
         "abertas - Portal", "ruido"),
        ("Entenda o que muda na escala 5x2 para o trabalhador - G1", "ruido"),
    ]
    for titulo, esperado in casos:
        cls, why, tema = classify({"title": titulo})
        assert cls == esperado, (titulo, cls, esperado, why)
        print(f"  {cls:9s} [{tema}] {titulo} ({why})")
    # estado controlado: sinal já visto não acorda; novo de fonte semeada
    # acorda; novo de fonte estreante é baseline e acorda na rodada seguinte
    def item(titulo, via):
        cls, why, tema = classify({"title": titulo})
        it = {"title": titulo, "link": "https://exemplo.invalid/x",
              "source": "teste", "published": None, "via": via,
              "class": cls, "why": why, "tema": tema}
        it["id"] = item_id(it)
        return it
    norma_nova = "Nova resolução fixa alíquota da CBS em 11,9% - G1"
    semeadas = {"google-news:1-cbs-ibs"}
    fresh, base = selecionar_fresh(
        [item(norma_nova, "google-news:1-cbs-ibs")], set(), semeadas)
    assert len(fresh) == 1 and not base, "norma nova deveria acordar"
    fresh, base = selecionar_fresh(
        [item(norma_nova, "google-news:1-cbs-ibs")],
        {item(norma_nova, "google-news:1-cbs-ibs")["id"]}, semeadas)
    assert not fresh and not base, "sinal já visto não acorda de novo"
    fresh, base = selecionar_fresh(
        [item(norma_nova, "oficial:planalto")], set(), semeadas)
    assert not fresh and len(base) == 1, "fonte estreante = baseline"
    fresh, base = selecionar_fresh(
        [item(norma_nova, "oficial:planalto")], set(),
        semeadas | {"oficial:planalto"})
    assert len(fresh) == 1, "rodada seguinte, fonte semeada acorda"
    dup = [item("EBC adota escala 5x2 para todos os empregados - Jornal A",
                "google-news:13-regime-emprego"),
           item("EBC adota medidas para implantar escala 5x2 para todos os "
                "empregados - Jornal B", "google-news:13-regime-emprego")]
    fresh, _ = selecionar_fresh(dup, set(), {"google-news:13-regime-emprego"})
    assert len(fresh) == 1, "mesmo fato em outro veículo não duplica alerta"
    print("test_offline OK: conhecido não acorda; norma nova acordaria; "
          "fonte estreante vira baseline por 1 rodada")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--test-offline", action="store_true",
                    help="simulação de baseline sem rede nem estado")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.test_offline:
        return test_offline()

    items, errors, fontes = collect()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=7)

    classified = []
    for it in items:
        cls, why, tema = classify(it)
        if cls == "sinal" and it["published"]:
            if datetime.fromisoformat(it["published"]) < cutoff:
                cls, why = "antigo", "publicado há mais de 7 dias"
        classified.append({**it, "class": cls, "why": why, "tema": tema,
                           "tipo_sinal": ("regime-emprego" if tema == "regime-emprego"
                                          or "regime-emprego" in it.get("via", "")
                                          else "lei-norma")})

    counts = {}
    for c in classified:
        counts[c["class"]] = counts.get(c["class"], 0) + 1

    if args.test:
        for cls in ("sinal", "conhecido", "antigo"):
            print(f"\n== {cls.upper()} ({counts.get(cls, 0)}) ==")
            for c in [x for x in classified if x["class"] == cls][:15]:
                c.setdefault("tipo_sinal", "regime-emprego" if c["tema"] == "regime-emprego" else "lei-norma")
                print(f"- [{c['published']}] {c['title']}  ({c['why']})")
                print(f"  {c['link']}")
        ok = sum(1 for v in fontes.values() if isinstance(v, int))
        print(f"\nFontes ok: {ok}/{len(fontes)} | itens por fonte: {fontes}")
        print(f"Total coletado (dedupe): {len(classified)} | por classe: {counts}")
        if errors:
            print("Erros de coleta:", errors)
        return

    state = load_state()
    first_run = state is None
    seen_ids = set(state.get("seen", [])) if state else set()
    if state and "fontes_semeadas" in state:
        fontes_semeadas = set(state["fontes_semeadas"])
    elif state:  # migração: fontes antigas já estavam semeadas
        fontes_semeadas = {via for via in fontes if fonte_antiga(via)}
    else:
        fontes_semeadas = set()
    fresh, baseline = selecionar_fresh(classified, seen_ids, fontes_semeadas)
    wake = bool(fresh) and not first_run

    if not args.dry_run:
        # baseline de fonte estreante fica fora do 'vistos' de propósito
        ids_baseline = {c["id"] for c in baseline}
        new_seen = seen_ids | {c["id"] for c in classified
                               if c["id"] not in ids_baseline}
        save_state({"seen": sorted(new_seen)[-3000:],
                    "fontes_semeadas": sorted(fontes_semeadas | set(fontes)),
                    "updated_at": now.isoformat()})
        try:
            os.makedirs(os.path.dirname(LOG), exist_ok=True)
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{now.isoformat()} counts={counts} "
                        f"fresh={len(fresh)} first_run={first_run} "
                        f"errors={errors}\n")
                for c in fresh:
                    f.write(f"  SINAL [{c['tema']}] {c['title']} "
                            f"{c['link']}\n")
        except Exception:
            pass

    payload = {
        "wake": wake,
        "first_run_baseline": first_run,
        "baseline_fontes_novas": len(baseline),
        "counts": counts,
        "fontes_ok": sum(1 for v in fontes.values() if isinstance(v, int)),
        "fontes_total": len(fontes),
        "fontes": fontes,
        "errors": errors,
        "items": [{k: c.get(k) for k in
                   ("title", "link", "source", "published", "tema", "why", "via",
                    "tipo_sinal")}
                  for c in fresh[:10]],
    }
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
