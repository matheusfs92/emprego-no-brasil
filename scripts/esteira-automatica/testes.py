#!/usr/bin/env python3
"""Testes de regressão — vigias + esteira (Emprego no Brasil).

Casos reais de erro/limite (15-16/12/2026). Stdlib, sem rede (rede só com
--com-rede, marcada e pulável), roda em segundos. Falha alto: exit != 0 e
lista de falhas. Não altera oficial, não posta, não grava estado de vigia.

Uso: python3 testes.py [--com-rede]
"""
import copy
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
WS = BASE.parent
sys.path.insert(0, str(WS / "vigia-empresas"))
sys.path.insert(0, str(WS / "legenda-automatica"))


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


esteira = carregar("esteira", BASE / "esteira.py")
vigia = carregar("vigia", WS / "vigia-empresas" / "vigia.py")
regionais = carregar("vigia_regionais", WS / "vigia-empresas" / "vigia_regionais.py")
legenda = carregar("legenda", WS / "legenda-automatica" / "legenda.py")
gerador = carregar("gerar_imagens", WS / "gerador-imagens" / "gerar_imagens.py")

OFICIAL = esteira.carregar_oficial()
KNOWN = vigia.known_names()
KNOWN_ESTAB = vigia.known_estab_names()

falhas, total = [], 0


def check(nome, cond, detalhe=""):
    global total
    total += 1
    print(("OK   " if cond else "FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(f"{nome}: {detalhe}")


def cls(titulo, kind="empresa"):
    return vigia.classify({"title": titulo, "kind": kind}, KNOWN, KNOWN_ESTAB)


def sinal(**kw):
    base = {"empresa": "Empresa Teste", "cidade_uf": "Manaus/AM",
            "categoria": "Cortando vagas / demitindo", "vagas": "não informado",
            "fonte": "https://exemplo.com.br/materia", "data": "2026-12-16"}
    base.update(kw)
    return base


# 1. Duplicados: Grupo Mateus reciclado (mesma e outra cidade) e Ecopaper
for cidade in ("Norte/Nordeste", "São Luís/MA"):
    erros, _ = esteira.validar(sinal(empresa="Grupo Mateus", cidade_uf=cidade, vagas="6673"), OFICIAL)
    check(f"duplicado Grupo Mateus barrado ({cidade})", any("DUPLICADO" in e for e in erros), str(erros))
erros, _ = esteira.validar(sinal(empresa="Ecopaper"), OFICIAL)
check("duplicado Ecopaper barrado", any("DUPLICADO" in e for e in erros), str(erros))
erros, avisos = esteira.validar(sinal(empresa="Ecopaper", simulacao_conhecido=True), OFICIAL)
check("Ecopaper em simulação vira aviso, não erro", not erros and any("DUPLICADO" in a for a in avisos), f"{erros} {avisos}")
check("vigia: Grupo Mateus reciclado = conhecido",
      cls("Grupo Mateus anuncia redução de 6.673 vagas e demissões de funcionários - Portal")[0] == "conhecido")

# 2. Casa Americana / fora do Brasil
erros, _ = esteira.validar(sinal(empresa="Casa Americana", cidade_uf="Ciudad del Este",
                                 pais="Paraguai", detalhe="loja em Ciudad del Este, Paraguai"), OFICIAL)
check("Casa Americana barrada na esteira", any("fora do Brasil" in e for e in erros), str(erros))
check("vigia: Casa Americana Ciudad del Este = estrangeiro",
      cls("Casa Americana fecha loja em Ciudad del Este, Paraguai, e demite funcionários - Portal")[0] == "estrangeiro")
check("vigia: sair do Brasil p/ Paraguai continua caso brasileiro",
      cls("Empresa anuncia que sai do Brasil para o Paraguai e demite funcionários da fábrica - Portal")[0] == "novo")

# 3. Polícia Militar não é investimento (vigia regionais)
check("Polícia Militar não é investimento",
      regionais.classify_invest({"title": "Polícia Militar anuncia investimento de R$ 10 milhões em batalhão"}) is None)
check("investimento real continua sinalizando",
      regionais.classify_invest({"title": "Empresa anuncia investimento de R$ 50 milhões e nova fábrica com empregos diretos"}) is not None)

# 4. Preta / Ceasa / Americanas não viram caso novo
casos_ruido = [
    ("Preta Supermercados fecha aos domingos a partir de 20/12 - Portal", "Preta domingo"),
    ("Preta Supermercados não abrirá aos domingos; funcionários terão folga - Portal", "Preta não abre domingo"),
    ("Ceasa Natal adota escala 5x2 com redução de horário dos funcionários - Portal", "Ceasa 5x2"),
    ("Americanas sai da recuperação judicial após dois anos - Portal", "Americanas saída RJ"),
    ("Americanas saiu da recuperação judicial; relembre fechamento de lojas e demissões - Portal", "Americanas reciclado"),
]
for titulo, nome in casos_ruido:
    c, why = cls(titulo)
    check(f"{nome} não é caso novo (vigia)", c == "ruido", f"{c}: {why}")
for detalhe, nome in [("fecha aos domingos a partir de 20/12", "Preta"),
                      ("redução de horário, escala 5x2", "Ceasa"),
                      ("saiu da recuperação judicial", "Americanas")]:
    erros, _ = esteira.validar(sinal(empresa=nome + " Teste", detalhe=detalhe), OFICIAL)
    check(f"{nome} barrado na esteira por contexto", any("não é caso novo" in e for e in erros), str(erros))

# 5. Michigan = promessa; Pró-Matre = monitoramento
sug = esteira.sugerir_tipo_categoria(
    "Michigan anuncia investimento em Novo Hamburgo, produção em 2027, deve gerar empregos")
check("Michigan sugerido como promessa", sug["tipo"] == "promessa", str(sug))
sug = esteira.sugerir_tipo_categoria(
    "Hospital Pró-Matre Juazeiro: 5 meses de salário atrasado, médicos cobram pagamento")
check("Pró-Matre sugerido como monitoramento", sug["tipo"] == "monitoramento", str(sug))
check("vigia: Pró-Matre = monitoramento",
      cls("Hospital Pró-Matre em Juazeiro atrasa salário e demite funcionários - Portal")[0] == "monitoramento")
sug = esteira.sugerir_tipo_categoria("Empresa demite 200 funcionários em Manaus")
check("demissão confirmada = empresa/cortando vagas",
      sug["tipo"] == "empresa" and sug["categoria"] == "Cortando vagas / demitindo", str(sug))

# 6. Vagas n/i nunca estimadas; sem fonte barrado
check("vagas None -> não informado", esteira.parse_vagas(None) == (None, "não informado"))
check("vagas n/i -> não informado", esteira.parse_vagas("n/i") == (None, "não informado"))
erros, _ = esteira.validar(sinal(vagas="estimativa de 300"), OFICIAL)
check("vagas estimadas sem atribuição barradas", any("estimad" in e for e in erros), str(erros))
erros, _ = esteira.validar(sinal(fonte=""), OFICIAL)
check("sem fonte barrado", any("fonte obrigatória" in e for e in erros), str(erros))
erros, _ = esteira.validar(sinal(fonte="não é url"), OFICIAL)
check("fonte inválida barrada", any("fonte obrigatória" in e for e in erros), str(erros))

# 7. Legenda X <= 280 (inclusive nome gigante e dados reais)
x = legenda.montar_x(OFICIAL, [{"empresa": "Empresa Com Nome Extremamente Longo Industrial Holding Brasil",
                                "cidade_uf": "Cidade Muito Longa/RS", "vagas": "não informado"}] * 3)
check("legenda X <= 280 com nomes gigantes", legenda.cabe_no_x(x), f"{len(x)}: {x}")
x = legenda.montar_x(OFICIAL, legenda.detectar_recentes(OFICIAL["empresas"], 2))
check("legenda X <= 280 com dados reais", legenda.cabe_no_x(x), f"{len(x)}: {x}")

# 8. Pré-confirmação offline (texto fornecido, sem rede)
ev = esteira.pre_confirmar(
    sinal(empresa="Ecopaper", detalhe="demissão em massa; protesto em 14/12/2026"),
    OFICIAL, buscar_rede=False,
    texto_fonte="Manaus/AM 14/12/2026 Funcionários da Ecopaper fazem protesto e cobram "
                "rescisões após demissão em massa em Manaus.")
check("pré-confirmação: duplicado detectado", ev["duplicado"]["duplicado"] is True, str(ev["duplicado"]))
check("pré-confirmação: cidade/empresa no texto", ev["cidade_no_texto"] and ev["empresa_no_texto"], str(ev))
check("pré-confirmação: data extraída", ev["data_materia"] == "2026-12-14", str(ev["data_materia"]))
check("pré-confirmação: vagas sem número = n/i, sem estimar",
      ev["vagas"]["numero_sinal"] is None and ev["vagas"]["explicitas_no_texto"] == [], str(ev["vagas"]))
check("pré-confirmação: tipo empresa", ev["sugestao"]["tipo"] == "empresa", str(ev["sugestao"]))
md = esteira.pre_confirmacao_md(ev)
check("pré-confirmação: md gerado com pendência explícita", "PENDENTE" in md and "Ecopaper" in md)

# 9. Oficial intacto pela suíte
depois = esteira.carregar_oficial()
check("oficial intacto (total/vagas)", depois["total_empresas"] == OFICIAL["total_empresas"]
      and depois["vagas_afetadas_aprox"] == OFICIAL["vagas_afetadas_aprox"])

# 10. Teste visual das imagens (16/12/2026): certa passa, errada barra
check("visual: parametros no padrao (lista 30px)",
      gerador.validar_parametros_padrao() == []
      and gerador.PADRAO_VISUAL["tam_lista_px"] == 30)
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    caminhos = gerador.gerar(copy.deepcopy(OFICIAL), td / "certa",
                             OFICIAL["atualizado_em"])
    rel = gerador.validar_pasta_visual(td / "certa")
    check("visual: 5 imagens certas passam (4 partes+resumo, 1200px, lista 30px)",
          len(caminhos) == 5 and len(rel) == 5
          and all(r["tamanho"][0] == 1200 for r in rel)
          and all(r["metadados"]["tam_lista_px"] == "30" for r in rel)
          and all(r["metadados"]["total_empresas"] == str(OFICIAL["total_empresas"])
                  for r in rel), str(rel))
    # dimensao errada: parte4 encolhida para 1000px de largura
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo
    certa3 = next(c for c in caminhos if "parte4de4" in c.name)
    with Image.open(certa3) as im:
        meta = PngInfo()
        for k, v in im.info.items():
            meta.add_text(k, str(v))
        im.resize((1000, round(im.size[1] * 1000 / 1200))).save(
            td / certa3.name, pnginfo=meta)
    try:
        gerador.validar_arquivo_png(td / certa3.name)
        check("visual: largura 1000px barrada", False, "nao barrou")
    except gerador.ErroVisual as e:
        check("visual: largura 1000px barrada", "largura 1000px" in str(e), str(e))
    # fonte da lista menor: TAM_LISTA=24 barra antes de salvar
    gerador.TAM_LISTA = 24
    try:
        gerador.gerar(copy.deepcopy(OFICIAL), td / "fonte-menor",
                      OFICIAL["atualizado_em"])
        check("visual: lista 24px barrada sem salvar", False, "nao barrou")
    except gerador.ErroVisual as e:
        check("visual: lista 24px barrada sem salvar",
              "tam_lista_px=24" in str(e)
              and not list((td / "fonte-menor").glob("*.png")), str(e))
    finally:
        gerador.TAM_LISTA = 30
    # overflow: nome de empresa numa palavra gigante nao cabe na caixa
    dados_ruim = copy.deepcopy(OFICIAL)
    dados_ruim["empresas"][0]["empresa"] = "X" * 90
    try:
        gerador.gerar(dados_ruim, td / "overflow", OFICIAL["atualizado_em"])
        check("visual: overflow de texto barrado sem salvar", False, "nao barrou")
    except gerador.ErroVisual as e:
        check("visual: overflow de texto barrado sem salvar",
              "overflow" in str(e)
              and not list((td / "overflow").glob("*.png")), str(e))

# 11. Rede opcional, marcada
if "--com-rede" in sys.argv:
    ev = esteira.pre_confirmar(json.loads((BASE / "rascunhos/2026-12-16-ecopaper/sinal.json")
                                           .read_text(encoding="utf-8")), OFICIAL, buscar_rede=True)
    print(f"[rede] fonte Ecopaper: {ev['fonte_http']} data={ev['data_materia']}")
    check("[rede] fonte Ecopaper responde", ev["fonte_http"]["ok"] is True, str(ev["fonte_http"]))
else:
    print("[rede] pulada (use --com-rede)")

print(f"\n{total - len(falhas)}/{total} testes passaram")
if falhas:
    print("FALHAS:")
    for f in falhas:
        print(" -", f)
    sys.exit(1)
print("Todos os testes passaram.")
