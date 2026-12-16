# Contador de acertos — quem pegou cada caso

Registro honesto de quem detectou primeiro cada caso novo do projeto
Emprego no Brasil: script (qual), varredura com IA (Muse), Matheus ou
outro. Serve para medir a taxa real dos scripts e melhorar onde eles
falham — nunca creditar script com o que ele não fez.

Como registrar um caso novo:
`python3 ~/workspace/contador-scripts/registrar.py --caso "Nome (Cidade/UF)" --quem script-vigia --data 2026-12-16 --obs "como pegou"`
Valores de --quem: script-vigia, script-regionais, script-acoes,
script-espelho, script-outro, ia, matheus, outro.
Ver a taxa: `python3 ~/workspace/contador-scripts/registrar.py --taxa`

| Data | Caso | Quem pegou | Observação |
|---|---|---|---|
| 2026-12-15 | R2 Injetados Nordeste (Nazaré/BA) | ia | Varredura com IA; vigia não pegou (portal regional fora do Google News), filtro melhorado no mesmo dia |
| 2026-12-15 | Nomad (fintech, Brasil) | ia | Varredura com IA; vigia não pegou, consultas de fintech/layoff adicionadas |
| 2026-12-15 | Grupo COT/Hospital COT (Salvador/BA) | ia | Varredura com IA; vigia não pegou, contexto hospital/falência adicionado |
| 2026-12-15 | Inflação Argentina nov/2026 (comparador) | ia | Conferência agendada com IA; vigia-indicadores não pegou (limite Google News) |
| 2026-12-16 | Ecopaper (Manaus/AM) | script-vigia | Vigia de empresas sinalizou 07:45, Muse confirmou a fonte |
| 2026-12-16 | Michigan tratores (Novo Hamburgo/RS) | matheus | Matheus mandou print do Instagram; vigia não pegou, consultas RS/Vale do Sinos adicionadas |
| 2026-12-16 | Vulcabras (monitoramento, ação -55% em 12 meses) | matheus | Matheus mandou print do X; entrou em monitoramento e nasceu o vigia de ações |
| 2026-12-16 | Repost Chequei Brasil (X→Facebook) | ia | Leitura logada da Muse; script espelho bloqueado nas fontes públicas, só preparou print/legenda com o ID |
