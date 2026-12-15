# Vigia de indicadores — Emprego no Brasil

Script em Python (só biblioteca padrão, sem login e sem IA) que confere
fontes públicas algumas vezes ao dia e **só sinaliza quando sai número novo**
dos indicadores do projeto [Emprego no Brasil](https://matheusfs92.github.io/emprego-no-brasil/).
Sem novidade, fica em silêncio total (zero custo de IA).

## O que ele vigia

| Indicador | Fonte pública | Sinaliza quando |
|---|---|---|
| Novo CAGED | RSS Google News (mês seguinte ao publicado) | notícia do mês novo com saldo/vagas |
| IPCA/IBGE | API BCB SGS 433 (mensal) e 13522 (12 meses) + `ibge.json` deste repo | mês mais novo que o publicado |
| Selic/Copom | API BCB SGS 432 (meta) + RSS Google News | meta mudou ou decisão nova do Copom |
| Inflação Argentina (INDEC) | RSS Google News (espanhol e português) | mês novo com o % no título (artigo de expectativa não conta) |
| Saídas fiscais (Receita/Poder360) | RSS Google News | total maior que o publicado |
| Nascimentos/óbitos (Registro Civil IBGE) | RSS Google News | ano novo publicado |

O baseline (valores já publicados) é lido de `dados.json` quando acessível;
sem ele, usa os valores conhecidos embutidos no script. O estado (links já
vistos e alertas já disparados) fica em arquivo próprio, para o mesmo número
não acordar duas vezes — se `dados.json` não for atualizado em 7 dias, o
alerta volta como lembrete.

## Como roda

Como hook do Muse (`vigia-indicadores`, polling a cada 6h): o wrapper bash
chama este script, lê a linha JSON de saída e só acorda o agente se
`"wake": true`. Ao acordar, o agente confirma o número na fonte, atualiza os
sites e o `dados.json` em sincronia, avisa o Matheus no chat com link
cache-bust novo e **nunca posta em rede social sem autorização dele**.

## Uso manual

```bash
python3 vigia_indicadores.py --test     # mostra o que vê hoje, sem gravar estado
python3 vigia_indicadores.py            # modo hook (grava estado)
python3 vigia_indicadores.py --dry-run  # modo hook sem gravar estado
```

Variáveis opcionais: `VIGIA_DADOS` (caminho do `dados.json`) e
`VIGIA_STATE` (caminho do arquivo de estado).

Projeto de Matheus Farias (@matheusfs1992). Uso livre com crédito.

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **principal (CAGED/termômetro), economia.html (IPCA/Selic), comparador.html (Argentina), saidas-fiscais.html (saídas fiscais/Registro Civil)**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
