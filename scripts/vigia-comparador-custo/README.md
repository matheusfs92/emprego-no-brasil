# Vigia — Comparador BR×AR×MX + Custo de vida

Coletor em Python (só biblioteca padrão) que avisa quando sai divulgação nova
dos indicadores da frente B (inflação, desemprego, indústria e salário mínimo
de Brasil/Argentina/México; cesta básica DIEESE de Porto Alegre; aluguel
FipeZAP). Ele **não** atualiza número nenhum sozinho: sinal é só um aviso para
conferir na fonte oficial (IBGE, INDEC, INEGI, DIEESE, FIPE) antes de publicar.

## Como roda

```bash
python3 vigia_comparador_custo.py            # normal: silêncio se não houver sinal
python3 vigia_comparador_custo.py --dry-run  # busca e mostra o JSON, sem gravar estado
python3 vigia_comparador_custo.py --test     # autoteste offline (sem rede)
python3 vigia_comparador_custo.py --estado /caminho/estado.json
```

Saída quando há sinal (ou em `--dry-run`):

```json
{"wake": true, "sinais": [{"tipo": "inflacao_ar", "titulo": "...", "link": "...", "fonte_consulta": "...", "publicado": "..."}]}
```

Sem sinal, em modo normal, **não imprime nada** (silêncio), para poder rodar
em cron/heartbeat sem gerar ruído.

## Fontes

- **RSS do Google News**: uma consulta por indicador (ver `CONSULTAS` no script),
  filtrada por palavras de divulgação e deduplicada por hash de link+título.
- **API pública sem chave**: BCB/SGS série 433 (IPCA mensal) — mudança do último
  valor gera sinal `api_bcb_sgs_ipca_mensal_433`.
- INEGI exige token; INDEC, DIEESE e FipeZAP não oferecem API pública simples —
  por isso ficam só no RSS. Se uma fonte cair, ela é ignorada na rodada.

## Estado

`estado.json` ao lado do script (ou `--estado`): hashes já vistos (teto de
2.000) e último valor de cada API. A **primeira rodada só semeia** o estado e
não acorda com o backlog inteiro de notícias antigas.

## Limites

- Google News pode atrasar, repetir matéria velha com título novo ou trazer
  expectativa de mercado como se fosse dado (ex.: IPC argentino antes das 16h).
  Conferir sempre período e valor na fonte oficial antes de usar.
- O filtro de palavras é heurístico: pode deixar passar ruído e pode perder
  uma divulgação com título atípico. Ajustar `PALAVRAS_SINAL`/`CONSULTAS`.

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **comparador.html (Brasil x Argentina x México) e custo-de-vida-e-vagas.html (custo de vida)**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
