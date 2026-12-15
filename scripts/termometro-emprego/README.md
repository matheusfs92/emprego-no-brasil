# Termômetro do emprego
Índice didático 0-100 do projeto (não oficial): média de CAGED, ritmo de
empresas fechando/cortando, rotatividade DIEESE e volume de serviços PMS/IBGE,
em faixas públicas descritas no topo de `termometro.py`.
`python3 termometro.py --test` calcula sem gravar estado. Sem `--test`, grava
a nota e só sinaliza `wake:true` se mudar 3+ pontos — aí o agente averigua e
atualiza a seção, pedindo autorização do Matheus para mudança relevante.
