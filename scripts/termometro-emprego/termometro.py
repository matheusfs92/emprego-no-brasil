#!/usr/bin/env python3
"""Termômetro do emprego (índice do projeto, NÃO é índice oficial).
Lê dados.json e calcula 0-100 (100 = emprego forte) com 4 componentes
em faixas públicas e simples, para qualquer pessoa conferir a conta:
 1) CAGED saldo do mês: <=0:10 | 0-10 mil:25 | 10-50 mil:45 | 50-100 mil:65 | 100-200 mil:80 | >200 mil:92
 2) Ritmo de empresas fechando/cortando (média de casos/mês nos 2 meses mais
    recentes da linha do tempo): >=15:15 | 8-15:30 | 4-8:45 | 2-4:60 | <2:75
 3) Rotatividade anual DIEESE (%): >=55:20 | 50-55:35 | 45-50:50 | 40-45:65 | <40:80
 4) Volume de serviços PMS/IBGE (% ano): <=-2:15 | -2 a 0:32 | 0 a 2:50 | 2 a 4:68 | >4:85
Nota final = média simples dos 4. Sem precisão inventada: é um resumo didático.
Uso: termometro.py [--dados CAMINHO] [--test|--dry-run]
Saída JSON {wake, termometro:{...}}; wake=true se a nota mudou >=3 pontos
desde o último estado (arquivo ao lado do script). Silêncio = wake false.
"""
import argparse, json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
ESTADO = os.path.join(BASE, "termometro_estado.json")

def faixa(v, cortes):
    for limite, nota in cortes:
        if v <= limite: return nota
    return cortes[-1][1]

def calcular(d):
    saldo = d["caged"]["saldo"]
    n_caged = faixa(saldo, [(0,10),(10000,25),(50000,45),(100000,65),(200000,80),(10**12,92)])
    meses = sorted(d.get("linha_do_tempo",{}).get("por_mes",[]), key=lambda m:m["mes"])
    ult2 = meses[-2:] if len(meses)>=2 else meses
    ritmo = sum(m["empresas"] for m in ult2)/max(len(ult2),1)
    n_emp = 15 if ritmo>=15 else 30 if ritmo>=8 else 45 if ritmo>=4 else 60 if ritmo>=2 else 75
    rot_anos = {k:v for k,v in d["rotatividade_pct"].items() if k.isdigit()}
    ano_rot = max(rot_anos); rot = rot_anos[ano_rot]
    n_rot = 20 if rot>=55 else 35 if rot>=50 else 50 if rot>=45 else 65 if rot>=40 else 80
    serv = d["volume_servicos_pct"]; chave_serv = sorted(serv)[-1]; vs = serv[chave_serv]
    n_serv = 15 if vs<=-2 else 32 if vs<0 else 50 if vs<2 else 68 if vs<=4 else 85
    nota = round((n_caged+n_emp+n_rot+n_serv)/4)
    rotulo = "gelado" if nota<20 else "frio" if nota<35 else "morno" if nota<50 else "aquecendo" if nota<65 else "quente"
    return {"nota_0_100":nota,"rotulo":rotulo,"atualizado_em":d.get("atualizado_em"),
      "componentes":[
        {"nome":"CAGED do mês","valor":f"saldo {saldo:+,} em {d['caged']['mes']}".replace(",","."),"nota":n_caged,"fonte":"Novo CAGED/MTE"},
        {"nome":"Empresas fechando/cortando","valor":f"média de {ritmo:.1f} casos/mês nos 2 meses mais recentes da lista","nota":n_emp,"fonte":"Varredura do projeto (linha do tempo)"},
        {"nome":"Rotatividade","valor":f"{rot}% em {ano_rot}","nota":n_rot,"fonte":"DIEESE/Novo CAGED"},
        {"nome":"Volume de serviços","valor":f"{vs}% em {chave_serv} (ano)","nota":n_serv,"fonte":"PMS/IBGE"}],
      "como_calcula":"Média simples de 4 notas em faixas públicas (ver termometro.py). Índice didático do projeto, não é índice oficial nem previsão.",
      "leitura":"Perto de 0 = emprego fraco (pouca vaga nova, muito fechamento, troca-troca alto, serviços caindo). Perto de 100 = emprego forte."}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--dados",default=os.path.expanduser("~/workspace/site-emprego/dados.json"))
    ap.add_argument("--test",action="store_true"); ap.add_argument("--dry-run",action="store_true"); a=ap.parse_args()
    d=json.load(open(a.dados)); t=calcular(d); wake=False
    if not (a.test or a.dry_run):
        antigo=None
        if os.path.exists(ESTADO):
            try: antigo=json.load(open(ESTADO)).get("nota_0_100")
            except Exception: pass
        wake = antigo is not None and abs(t["nota_0_100"]-antigo)>=3
        json.dump({"nota_0_100":t["nota_0_100"]}, open(ESTADO,"w"))
    print(json.dumps({"wake":wake,"termometro":t},ensure_ascii=False,indent=1))
if __name__=="__main__": main()
