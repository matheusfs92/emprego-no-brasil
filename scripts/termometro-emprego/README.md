# Termômetro do emprego
Índice didático 0-100 do projeto (não oficial): média de CAGED, ritmo de
empresas fechando/cortando, rotatividade DIEESE e volume de serviços PMS/IBGE,
em faixas públicas descritas no topo de `termometro.py`.
`python3 termometro.py --test` calcula sem gravar estado. Sem `--test`, grava
a nota e só sinaliza `wake:true` se mudar 3+ pontos — aí o agente averigua e
atualiza a seção, pedindo autorização do Matheus para mudança relevante.

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **index.html (termômetro fica na página principal)**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
