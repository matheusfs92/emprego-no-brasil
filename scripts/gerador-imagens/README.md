# Gerador de imagens — Emprego no Brasil

Gera automaticamente, direto do `dados.json`, as imagens do projeto:

- `caged-empresas-parte1de4-AAAA-MM-DD.png` — Novo CAGED + resumo das empresas + início da lista numerada
- `caged-empresas-parte2de4-AAAA-MM-DD.png` — lista continua + caixa de rotatividade
- `caged-empresas-parte3de4-AAAA-MM-DD.png` — lista continua + pessoas em situação de rua
- `caged-empresas-parte4de4-AAAA-MM-DD.png` — fim da lista + volume de serviços + "o que isso mostra"
- `caged-empresas-resumo-AAAA-MM-DD.png` — resumo menor e limpo, para o Story

A junção é **em 4 partes por padrão, com letra maior** (lista sempre 30px): regra do Matheus de 17/12/2026, porque em 3 partes a imagem estava ficando muito longa (parte 3 das 67 tinha 3.426px de altura; em 4 partes a maior fica em 2.326px). `--partes 3` reproduz o formato antigo só para pacote já publicado. A lista sai completa e numerada do `dados.json` — nenhuma empresa fica de fora, e o programa avisa no terminal se `total_empresas`, a numeração ou `empresas_por_estado` não baterem com a lista. Ele **não altera** o `dados.json` nem os totais, e **não publica** nada: só gera os PNGs na pasta que você indicar.

## Formato padrão (aprovado em 16/12/2026)

Estes são os parâmetros exatos das imagens aprovadas. Para mudar o visual na mão, mexa nas constantes no topo de `gerar_imagens.py` (estão comentadas lá) e nos tamanhos citados abaixo — não precisa caçar número no meio do código.

- **Largura:** 1200px em todas. Caixas com margem lateral de 20px, respiro interno de 25px, cantos arredondados de raio 16, espaço de 20px entre caixas. No resumo, a margem é de 40px.
- **Fonte:** DejaVu Sans (Linux) / Arial ou Segoe UI (Windows), normal e negrito.
- **Cabeçalho azul:** faixa de 150px, título 42px negrito branco, subtítulo 28px azul-claro `(180, 200, 230)`.
- **Lista de empresas (regra principal):** TODOS os itens em **30px**, altura de linha de **46px**, título da caixa 32px negrito. Item longo **nunca encolhe a fonte**: quebra de linha mantendo os 30px, com recuo de 45px na linha seguinte, e a caixa cresce em altura. (Até 16/12/2026 o script encolhia item longo até 24px — foi o que deixou os itens 59, 60 e 61 menores que o resto. Corrigido: uma fonte só para a lista inteira, constante `TAM_LISTA`.)
- **Títulos de caixa de gráfico:** 30px negrito; se forem longos, quebram de linha (também nunca encolhem).
- **Outros tamanhos:** saldo do CAGED 38px negrito, total de empresas 36px negrito, vagas 32px negrito, textos das colunas 27px, conclusão 29px, notas de gráfico 28px negrito e 24px, rótulos e valores das barras 28px negrito (barras com 60px de altura por linha). Resumo: título 58px negrito, saldo 44px, empresas 48px, vagas 44px, últimas entradas 30px negrito.
- **Cores:** azul-escuro `(10, 30, 70)` (cabeçalho e títulos), fundo `(240, 243, 248)`, caixas brancas, texto `(30, 30, 30)`, cinza `(90, 90, 90)`, vermelho `(200, 0, 0)`, verde `(0, 120, 60)`, barra azul `(10, 90, 180)`, laranja `(220, 120, 20)`. Caixas coloridas: conclusão azul-clara `(220, 235, 250)`, rotatividade amarela `(255, 243, 205)`, situação de rua `(235, 240, 250)`, serviços `(255, 243, 230)`, últimas entradas do resumo rosa `(255, 235, 235)`.
- **Divisão da lista:** 4 partes equilibrando a altura (parte 1 com CAGED+resumo e parte 4 com serviços+conclusão recebem menos itens; ex.: 67 empresas = 1–12, 13–33, 34–54, 55–67).

## Como rodar

Pré-requisito: Python 3 com Pillow.

```bash
pip install Pillow
python3 gerar_imagens.py --dados caminho/para/dados.json --saida pasta-de-saida
```

Sem `--dados`, ele procura o `dados.json` ao lado do script, na pasta atual, em `../site-emprego/` e na raiz do repositório (é o caso de `scripts/gerador-imagens/` neste repo: basta rodar de dentro da pasta). Sem `--saida`, gera em `./saida`. A data do nome dos arquivos e do cabeçalho vem de `atualizado_em` do `dados.json`; para forçar outra, use `--data AAAA-MM-DD`.

Exemplo neste repositório:

```bash
cd scripts/gerador-imagens
python3 gerar_imagens.py --saida ../../imagens-novas
```

## No Windows

1. Instale o Python de [python.org](https://www.python.org/downloads/) marcando **"Add python.exe to PATH"**.
2. Abra o PowerShell na pasta do script e instale o Pillow uma única vez:

```powershell
py -m pip install Pillow
```

3. Gere as imagens (ajuste os caminhos para onde estão o `dados.json` e a pasta de saída):

```powershell
py gerar_imagens.py --dados dados.json --saida imagens
```

As fontes são procuradas automaticamente (DejaVu/Liberation no Linux, Arial/Segoe UI no Windows). Acentos e cedilha funcionam normalmente.

## O que ele lê do dados.json

`atualizado_em`, `total_empresas`, `vagas_afetadas_aprox`, `empresas` (`n`, `empresa`, `cidade_uf`, `vagas`), `empresas_por_estado`, `estabelecimentos_fechados.total` (contagem separada, fora das empresas e das vagas), `caged` (`mes`, `saldo`, `admissoes`, `desligamentos`, `acumulado_ano`, `estoque_emprego_formal`), `rotatividade_pct`, `moradores_de_rua`, `volume_servicos_pct` e `focus`.

Campos **opcionais** — se um dia entrarem no `dados.json`, aparecem nas imagens sem mexer no código:

- por empresa: `data`, `detalhe` e `nova: true` (marca `*NOVA*` e vira "novas nesta atualização" no resumo);
- `categorias_empresas` (ex.: `{"fechando fábrica/unidade": 23, "cortando vagas": 18}`) — substitui o "onde estão" por estado;
- `novas_empresas` (lista das empresas novas da atualização);
- no `caged`: `salario_medio_brl`, `variacao_anual_pct`, `saldo_ano_anterior`, `setores` e `proximo_caged`;
- `texto_o_que_mostra` — texto próprio para a conclusão da parte 3 (sem ele, a conclusão é montada dos números).

Sem `nova`/`novas_empresas`, o resumo mostra as **últimas entradas da lista** (as 3 mais recentes), com esse rótulo — sem inventar que são novidade do dia.

---

Dados: Emprego no Brasil, de Matheus Farias (@matheusfs1992) — https://matheusfs92.github.io/emprego-no-brasil/

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **as imagens vão para a página principal (index.html) e para os posts; nenhuma página temática usa as imagens em 4 partes**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.

## Teste visual automático (16/12/2026)

Toda geração passa por validação visual **antes de salvar** — imagem fora do padrão é barrada e nenhum PNG sai (não há flag para pular). O que é conferido:

- **Parâmetros do padrão** (`PADRAO_VISUAL` no script, literais independentes): largura 1200px, margem 20px, respiro 25px, **lista sempre 30px**, linha da lista 46px, recuo de quebra 45px, título da lista 32px. Mexer numa constante (ex.: `TAM_LISTA = 24`) barra a geração.
- **Registro do desenho:** cada texto desenhado é registrado com o tamanho real da fonte usada, a largura medida e o limite direito da caixa. Barra se algum item da lista não estiver em 30px, se os itens por parte/total não baterem com a lista, se algum texto passar da caixa (overflow/corte) ou ficar abaixo do mínimo legível (23px). É assim que a fonte é conferida de forma confiável — **no ato do desenho**, porque medir o tamanho da fonte olhando o PNG pronto (OCR/glifo) não é confiável.
- **Pixels:** dimensões (1200px de largura, altura mínima e igual à calculada pelos blocos), faixa azul do cabeçalho, bordas laterais e rodapé limpos (texto encostando na borda = corte/overflow) e presença de conteúdo (imagem vazia barra).
- **Metadados no PNG:** `projeto`, `tipo`, `data`, `total_empresas`, `tam_lista_px=30`, `largura_px=1200`, `validacao_visual=aprovada-v1`. Depois de salvar, cada arquivo é relido do disco e reconferido.

Para conferir imagens já geradas (a esteira faz isso e barra o pacote inteiro se falhar):

```bash
python3 gerar_imagens.py --validar pasta-das-imagens   # ou um PNG só
# saída 0 = ok; 1 = fora do padrão (motivo no terminal)
```

Limite honesto: PNG gerado antes de 16/12/2026 ou por outro programa não tem os metadados e é barrado pelo `--validar` — regenere com este script. Evidências (certa passa; fonte 24px, largura 1000px, sem metadados e overflow barram): pasta `teste-visual-2026-12-16/` no computador da Muse, com `RELATORIO.md`. A suíte `esteira-automatica/testes.py` cobre o teste visual (41/41 em 16/12/2026).
