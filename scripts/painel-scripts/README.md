# Painel dos scripts + correções + promessas com prazo + CSVs

Gerador: `gerar_paginas.py` (só biblioteca padrão; reusa a leitura de logs
de `contador-scripts/resumo_dia.py`).

## O que gera (na pasta do site, `site-emprego/github/`)
- `painel-scripts.html` — última rodada de cada vigia (logs reais; log
  ausente = "sem registro"), contador de acertos, estimativa de tokens
  evitados hoje (itens varridos × ~30, rotulada estimativa) e sinais de
  hoje com botão "acordar a Muse" que COPIA o texto pronto (não existe
  link direto garantido do site para a conversa).
- `correcoes.html` — de `esteira-automatica/correcoes.md` (erro → regra).
- `promessas.html` — tabela com coluna de prazo e alerta 30/60/90 dias.
  Prazos em `dados.json: arquivo_promessas.casos[].prazo` — só quando a
  promessa/fonte documenta; sem prazo confiável, está escrito isso.
- `dados-csv/*.csv` — empresas, quem-investiu, promessas, estabelecimentos.

## Rodar na mão
`python3 ~/workspace/painel-scripts/gerar_paginas.py`
Depois publicar os arquivos gerados no GitHub (put-file) e verificar ao
vivo com cache-bust. O cron `resumo-scripts-dia` (18:33) regenera e
publica todo dia, avisa promessa vencendo e, havendo sinal pendente,
entrega o resumo com botão de um toque para o Matheus.
