# Instrução pronta — artifact.edit emprego-no-brasil-site-e-api (16/12/2026)

Motivo deste arquivo: o subagente (depth 2) só recebeu artifact.restore/share/unshare;
artifact.edit não foi exposto nesta sessão. O pai deve executar a edição abaixo e verificar.

## Prompt para o artifact.edit (slug: emprego-no-brasil-site-e-api)

Atualize este artefato com as 7 páginas temáticas novas publicadas hoje (16/12/2026) no
GitHub, SEM republicar o link público e SEM alterar totais: 61 empresas, ~18.581 vagas,
6 estabelecimentos, quem investiu 15, promessas 10, vídeo youtu.be/WrSvfk4lkV0. Mantenha
todo o resto intacto (principal leve, páginas temáticas existentes, imagens, vídeo).

Fonte de verdade local (copie o conteúdo, adaptando só caminhos/navegação interna do
artefato): ~/workspace/site-emprego/github/<pagina>.html para:
1. mapa-calor.html — 49 casos com cidade por estado/cidade/tipo + 12 nacionais fora, com filtro.
2. relogio-caged.html — contagem regressiva JS para 30/12/2026 (data esperada), previsão
   registrada em 15/12, seção "acertamos ou erramos" a preencher.
3. termometro.html — histórico desde 15/12/2026, 27/100 frio, com gráfico.
4. quem-contratou.html — 15 vagas da região com fonte.
5. salario-real.html — cesta POA mês a mês x salário mínimo R$ 1.621, quanto sobra;
   aluguel em São Leopoldo sem dado confiável ainda (manter esse aviso, não inventar número).
6. fontes-busca.html — busca client-side; no GitHub ela lê fontes/indice.json (98 registros).
   No artefato, embuta os dados ou inclua assets/fontes/indice.json a partir de
   ~/workspace/arquivo-fontes/indice.json e ajuste o fetch — a busca precisa funcionar.
7. calendario-falencias.html — 11 itens com datas documentadas ou "sem data confiável".

Na página principal: adicione apenas os links/resumos das 7 páginas na navegação/seção de
temas (sem inchar a principal, sem duplicar o conteúdo das páginas nela).

Sincronize assets/dados.json com ~/workspace/site-emprego/dados.json, garantindo os 4
campos novos: relogio_caged, termometro_historico, salario_minimo_real,
calendario_falencias. JSON válido.

Ao terminar, reporte: links novos presentes na navegação, totais intactos
(61 / ~18.581 / 6 / 15 / 10 / vídeo WrSvfk4lkV0) e dados.json válido com os 4 campos.
NÃO compartilhe/republique o link público.

## Verificação já feita pelo subagente (fontes locais, 16/12/2026)
- dados.json local: JSON válido; total_empresas=61, vagas_afetadas_aprox=18581,
  atualizado_em=2026-12-16; estabelecimentos total=6; quem_investiu 15 casos;
  arquivo_promessas 10 casos; calendario_falencias 11 itens; os 4 campos novos presentes.
- As 7 páginas existem em ~/workspace/site-emprego/github/ e o index.html do GitHub já
  linka todas as 7 e contém o vídeo WrSvfk4lkV0.
- Observação (não corrigida, fora do escopo): a descrição de estabelecimentos_fechados
  no dados.json ainda diz "NÃO entram nas 60 empresas principais" (total segue 6).
