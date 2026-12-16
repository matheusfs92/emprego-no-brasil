#!/usr/bin/env python3
"""Vigia do calendário de falências: acorda se alguma data documentada
em dados.json (calendario_falencias) estiver a <=7 dias ou tiver vencido
nos últimos 3 dias e ainda não avisada. Silêncio caso contrário."""
import json, pathlib, datetime, sys

BASE = pathlib.Path.home() / "workspace"
estado_path = BASE / "calendario-falencias/estado.json"
hoje = datetime.date.today()
if "--dry-run" in sys.argv:
    pass
d = json.loads((BASE / "site-emprego/dados.json").read_text())
estado = json.loads(estado_path.read_text()) if estado_path.exists() else {"avisados": []}
sinais = []
for i in d.get("calendario_falencias", {}).get("itens", []):
    data = i.get("data")
    if not data or len(data) != 10:
        continue
    try:
        dt = datetime.date.fromisoformat(data)
    except ValueError:
        continue
    dias = (dt - hoje).days
    chave = f"{i['empresa']}|{data}"
    if -3 <= dias <= 7 and chave not in estado["avisados"]:
        sinais.append({"empresa": i["empresa"], "data": data, "dias": dias, "tipo": i["tipo"]})
        estado["avisados"].append(chave)
if "--dry-run" not in sys.argv:
    estado_path.write_text(json.dumps(estado, ensure_ascii=False))
print(json.dumps({"wake": bool(sinais), "sinais": sinais, "hoje": str(hoje)}, ensure_ascii=False))
