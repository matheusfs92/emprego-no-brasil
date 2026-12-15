# Divisão do site em páginas

Em 15/12/2026 o Matheus aprovou dividir o site Emprego no Brasil, que
tinha ficado cheio de informação numa página só: página principal com
cartões de entrada (igual ao memorial da mãe dele) e cada tema na sua
página.

## Estrutura

- **Principal** (`index.html`, mesmo endereço): cards, termômetro do
  emprego, mapa + linha do tempo, cartões "Explore por tema", notícias,
  imagens, vídeo, tabela das empresas, empresas por estado, indicadores,
  histórico e Apoie o projeto.
- `estabelecimentos.html` — estabelecimentos que fecharam
- `quem-investiu.html` — quem investiu: o outro lado
- `promessas.html` — arquivo de promessas
- `importados.html` — concorrência dos importados
- `comparador.html` — Brasil x Argentina x México, Milei x Lula, inflação
  dos países
- `custo-de-vida-e-vagas.html` — custo de vida em São Leopoldo, vagas da
  região e cesta básica
- `custo-empregar-2027.html` — quanto custará empregar em 2027
- `saidas-fiscais.html` — saídas fiscais, nascimentos e óbitos
- `economia.html` — IPCA ano a ano, salário mínimo, impostos e dívida,
  reduflação e PNAD

Os dados continuam todos no `dados.json` (totais e campos intactos).

## Como atualizar

`dividir_paginas.py` é idempotente: recolhe cada seção pelo título
`<h2>` do `index.html` e das páginas temáticas existentes e regenera
tudo, sem perder conteúdo. Rode depois de qualquer atualização que
mexa nas seções:

```bash
python3 dividir_paginas.py   # padrão: ~/workspace/site-emprego/github
```

Depois suba `index.html`, as páginas temáticas e o `llms.txt` para o
GitHub e verifique ao vivo com link cache-bust (`?v=AAAAMMDD`).

Scripts que escrevem no site apontam para a página certa do tema
(mapa/termômetro/vídeo/empresas = principal; investimentos =
`quem-investiu.html` + `promessas.html`; comparador/custo =
`comparador.html` + `custo-de-vida-e-vagas.html`; importados =
`importados.html`; vagas = `custo-de-vida-e-vagas.html`; indicadores =
principal + `economia.html`/`saidas-fiscais.html`/`comparador.html`
conforme o número). O conferidor de links testa também as páginas
temáticas.
