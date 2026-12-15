# Gerador de imagens — Emprego no Brasil

Gera automaticamente, direto do `dados.json`, as imagens do projeto:

- `caged-empresas-parte1de3-AAAA-MM-DD.png` — Novo CAGED + resumo das empresas + início da lista numerada
- `caged-empresas-parte2de3-AAAA-MM-DD.png` — lista continua + caixa de rotatividade
- `caged-empresas-parte3de3-AAAA-MM-DD.png` — fim da lista + pessoas em situação de rua + volume de serviços + "o que isso mostra"
- `caged-empresas-resumo-AAAA-MM-DD.png` — resumo menor e limpo, para o Story

A junção é **sempre em 3 partes, com letra maior** (lista em ~30px), como definido pelo Matheus. A lista sai completa e numerada do `dados.json` — nenhuma empresa fica de fora, e o programa avisa no terminal se `total_empresas`, a numeração ou `empresas_por_estado` não baterem com a lista. Ele **não altera** o `dados.json` nem os totais, e **não publica** nada: só gera os PNGs na pasta que você indicar.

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

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **as imagens vão para a página principal (index.html) e para os posts; nenhuma página temática usa as imagens em 3 partes**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
