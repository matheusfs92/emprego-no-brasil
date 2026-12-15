# Coletor de vagas da região (São Leopoldo / Vale do Sinos)

Script em Python (só biblioteca padrão) que vigia fontes públicas e avisa
quando aparece sinal de vaga nova de indústria/ofício manual na região.
Ele **não publica nada**: imprime `{"wake": ..., "sinais": [...]}` para um
agente (ou pessoa) conferir cada sinal — abrir o link, confirmar data,
cidade, empresa e salário — antes de atualizar a lista do site.

Sem sinal novo, a saída é só `{"wake": false, "sinais": []}` (silêncio).

## Uso

```bash
python3 coletor_vagas.py --test      # autoteste offline, sem rede
python3 coletor_vagas.py --dry-run   # busca, mas não grava o estado
python3 coletor_vagas.py             # busca e grava ids vistos em estado.json
```

Opções: `--config fontes.json`, `--estado caminho/estado.json`.

## Configuração (`--config`)

```json
{
  "fontes": [
    {"nome": "FGTAS/Sine — vagas RS", "tipo": "html",
     "url": "https://www.fgtas.rs.gov.br/agencias-fgtas-sine-oferece-mais-de-5-mil-vagas-de-emprego-no-rs"},
    {"nome": "Feed de exemplo", "tipo": "rss", "url": "https://exemplo.invalid/feed.xml"}
  ],
  "cidades": ["São Leopoldo", "Novo Hamburgo", "Sapucaia do Sul", "Esteio",
              "Canoas", "Campo Bom", "Sapiranga", "Ivoti", "Estância Velha"],
  "termos": ["auxiliar de produção", "operador de produção", "soldador",
             "mecânico", "eletricista industrial", "feirão de empregos"]
}
```

- `tipo: "rss"` lê RSS/Atom; `tipo: "html"` extrai links com título da página.
- Um item só vira sinal se o título/resumo/URL citar uma cidade da lista
  **e** um termo de indústria/ofício (comparação sem acento/caixa).
- Sem `--config`, usa a fonte padrão embutida (página pública da FGTAS/Sine
  conferida em 15/12/2026) e as cidades/termos padrão do script.
- Adicione feeds/páginas públicas reais (prefeituras, Sine, sites de vagas
  sem login) no config. Não aponte para páginas atrás de login nem tente
  burlar bloqueios; fonte que falhar entra em `"erros"` e não derruba a coleta.

## Estado e dedupe

`estado.json` guarda os ids (hash de URL+título) já vistos. Sinal = item
relevante cujo id ainda não estava no estado. `--dry-run` não grava estado,
então o mesmo sinal reaparece na próxima rodada — útil para testar.
Para "esquecer" tudo, apague o `estado.json` (a próxima rodada sinaliza
tudo que estiver nas fontes; confira antes de publicar).

## Limites honestos

- Agregadores republicam a mesma vaga com URLs diferentes: o dedupe por
  título reduz, mas não elimina duplicatas — confira manualmente.
- Página HTML só rende os links visíveis nela; vaga sem cidade/cargo no
  título do link pode escapar do filtro.
- As vagas do Sine por cidade exigem login (Emprega Brasil/Carteira de
  Trabalho Digital) ou atendimento presencial — este coletor não acessa
  conta de ninguém; ele vigia o que é público.
- Sinal ≠ vaga válida: pode estar vencida, ser republicação antiga ou
  anúncio sem empresa. Nunca publique a lista nova sem abrir cada link.

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **custo-de-vida-e-vagas.html (vagas abertas na região)**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
