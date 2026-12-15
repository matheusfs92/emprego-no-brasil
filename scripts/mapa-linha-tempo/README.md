# Mapa das empresas + linha do tempo

Gera, a partir do `dados.json` da lista de empresas:

- **Mapa** do Brasil (SVG, sem API externa) com um ponto clicável por
  empresa com cidade identificada — nome, cidade/UF, categoria, vagas e
  data do anúncio/notícia. Casos nacionais / sem cidade única ficam numa
  lista à parte, sem coordenada inventada.
- **Linha do tempo** mês a mês (data do anúncio/notícia registrada na
  varredura): quantas empresas entraram e quantas vagas somam, com acumulado.

Também grava os campos `mapa_empresas` e `linha_do_tempo` no `dados.json`
e insere/atualiza as seções no `index.html` entre os marcadores
`<!-- MAPA-LINHA-TEMPO:INICIO -->` e `<!-- MAPA-LINHA-TEMPO:FIM -->`.

## Como rodar

```bash
python3 gerar_mapa_linha_tempo.py            # caminhos padrão do projeto
python3 gerar_mapa_linha_tempo.py --dados dados.json --index index.html
python3 gerar_mapa_linha_tempo.py --sem-index  # só dados.json + snippet
```

Só biblioteca padrão do Python. Coordenadas aproximadas das cidades e
categoria/mês de cada empresa ficam nas tabelas `COORDENADAS` e
`METADADOS` do script — ao entrar empresa nova, adicione a linha dela
(categoria, mês do anúncio e, se for cidade nova, a coordenada).
Empresa sem metadado/coordenada não quebra nada: fica sem data ou na
lista "sem ponto", nunca com dado inventado.

Dados: Emprego no Brasil, de Matheus Farias (@matheusfs1992) —
matheusfs92.github.io/emprego-no-brasil

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **index.html (mapa + linha do tempo ficam em destaque na página principal do site dividido)**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
