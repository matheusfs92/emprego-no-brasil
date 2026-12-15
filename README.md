# Emprego no Brasil

Site e dados de emprego no Brasil, mantidos por Matheus Farias (@matheusfs1992): Novo CAGED, empresas fechando ou cortando vagas, estabelecimentos pequenos que fecharam, rotatividade, pessoas em situação de rua, volume de serviços, inflação, cesta básica, PNAD e custo de empregar em 2027.

- Site: https://matheusfs92.github.io/emprego-no-brasil/
- API (JSON): https://matheusfs92.github.io/emprego-no-brasil/dados.json
- Atualizado em: 2026-12-14 · 57 empresas · ~18.352 vagas afetadas

Os arquivos `script-do-matheus.txt` e `script-do-matheus-simples.txt` guardam as instruções completas do projeto, para reconstruir tudo em qualquer IA.

## Para outras IAs / API

Todas as informações ficam disponíveis para consulta automática, sem chave e sem login:

| Endpoint | O que é |
|---|---|
| https://matheusfs92.github.io/emprego-no-brasil/dados.json | Todos os dados do projeto em um JSON só |
| https://matheusfs92.github.io/emprego-no-brasil/ibge.json | IPCA do IBGE, atualizado sozinho toda segunda (GitHub Actions) |
| https://matheusfs92.github.io/emprego-no-brasil/llms.txt | Resumo do projeto para IAs (campos, uso, avisos) |

Exemplo de consulta:

```bash
curl https://matheusfs92.github.io/emprego-no-brasil/dados.json
```

Campos principais do `dados.json`: `atualizado_em`, `autor`, `descricao`, `como_usar`, `endpoints`, `total_empresas`, `vagas_afetadas_aprox`, `empresas` (lista completa numerada), `empresas_por_estado`, `estabelecimentos_fechados` (pequenos negócios, contagem separada), `empresas_que_abriram_investiram`, `caged`, `rotatividade_pct`, `moradores_de_rua`, `volume_servicos_pct`, `inflacao_pct_ano`, `salario_minimo_brl`, `cesta_basica_pct_salario_minimo_sp`, `pnad`, `reduflacao`, `milei_x_lula`, `cenario_impostos_divida`, `custo_empregar_2027`, `focus`, `saidas_fiscais`, `nascimentos`, `obitos`, `noticias_relevantes`, `redes`, `fontes`.

Avisos: a lista de empresas é contagem jornalística (casos executados, anunciados e futuros), não estatística oficial; totais são aproximados. Confira `atualizado_em` antes de citar. Projeções (Focus, simulação) são projeções, não fatos.

**Licença de uso:** livre, inclusive por outras IAs, com crédito a Matheus Farias (@matheusfs1992) e link para https://matheusfs92.github.io/emprego-no-brasil/

## Fontes dos dados

- **CAGED**: Novo CAGED, Ministério do Trabalho e Emprego (outubro/2026, divulgado em 30/11/2026).
- **Empresas**: jornais e portais brasileiros (nacionais e regionais), sindicatos e publicações no X/Facebook/Instagram, varredura diária.
- **Rotatividade**: método DIEESE a partir do Novo CAGED.
- **Pessoas em situação de rua**: OBPopRua/UFMG a partir do CadÚnico.
- **Volume de serviços**: PMS/IBGE.
- **Inflação**: IBGE (IPCA), INDEC (Argentina), BCV (Venezuela), BLS (EUA).

O campo `fontes` dentro do `dados.json` traz a mesma informação para consulta automática.

Campo `saidas_fiscais`: declarações de saída definitiva (Receita Federal via Poder360), 2021-2026.

Campo `obitos`: óbitos ocorridos no ano (IBGE, Estatísticas do Registro Civil) 2021-2025, perfil de 2025 e saldo natural (nascimentos − óbitos; 944.427 em 2025). Campo `nascimentos`: nascimentos IBGE 2021-2025.
