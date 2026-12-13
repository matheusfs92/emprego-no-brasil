# Emprego no Brasil

Site e dados de emprego no Brasil, mantidos por Matheus Farias (@matheusfs1992): Novo CAGED, empresas fechando ou cortando vagas, rotatividade, pessoas em situação de rua e volume de serviços.

- Site: https://matheusfs92.github.io/emprego-no-brasil/
- API (JSON): https://matheusfs92.github.io/emprego-no-brasil/dados.json
- Atualizado em: 2026-12-12 · 49 empresas · ~17850 vagas afetadas

Os arquivos `script-do-matheus.txt` e `script-do-matheus-simples.txt` guardam as instruções completas do projeto, para reconstruir tudo em qualquer IA.

## Fontes dos dados

- **CAGED**: Novo CAGED, Ministério do Trabalho e Emprego (outubro/2026, divulgado em 30/11/2026).
- **Empresas**: jornais e portais brasileiros (nacionais e regionais), sindicatos e publicações no X/Facebook, varredura diária.
- **Rotatividade**: método DIEESE a partir do Novo CAGED.
- **Pessoas em situação de rua**: OBPopRua/UFMG a partir do CadÚnico.
- **Volume de serviços**: PMS/IBGE.

O campo `fontes` dentro do `dados.json` traz a mesma informação para consulta automática.
