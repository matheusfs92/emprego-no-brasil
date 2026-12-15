# Vigia de investimentos e promessas

Monitora o Google News RSS público (sem chave, sem login) atrás de notícias de
investimento/nova fábrica/contratações e de promessas (atraso, suspensão,
reagendamento, Gás do Povo, Novo PAC). Só biblioteca padrão do Python 3.

## Uso

```bash
python3 vigia_investimentos.py            # normal
python3 vigia_investimentos.py --dry-run  # busca, mostra, não grava estado
python3 vigia_investimentos.py --test     # offline, exemplo embutido
python3 vigia_investimentos.py --state /caminho/estado.json
```

## Comportamento

- **Com sinal novo:** imprime JSON `{"wake": true, "sinais": [...]}` — cada sinal
  tem `titulo`, `link`, `fonte`, `data`, `consulta` e `tipo`
  (`investimento` ou `promessa`) — e grava as chaves vistas em `estado.json`
  (ao lado do script, ou no caminho de `--state`).
- **Sem sinal (modo normal):** silêncio total, exit 0. Ideal para cron/hook:
  só acorda quem lê quando há novidade.
- `--dry-run` e `--test` sempre imprimem o JSON (mesmo vazio) e nunca gravam estado.
- Dedupe por hash de título normalizado + link; estado guarda no máximo as
  últimas 5.000 chaves.
- Falha de rede numa consulta vai para stderr e não derruba as demais.

## Limites

- RSS do Google News é manchete + resumo curto: serve como **alerta**, não como
  fonte. Antes de publicar qualquer caso, abrir a matéria e confirmar valor,
  vagas e data (número não confirmado = "não informado").
- Pode trazer duplicatas com títulos diferentes e notícias antigas reindexadas.
- Não agenda nada sozinho: quem chama (cron/hook) decide a frequência.

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **quem-investiu.html (quem investiu) e promessas.html (arquivo de promessas)**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
