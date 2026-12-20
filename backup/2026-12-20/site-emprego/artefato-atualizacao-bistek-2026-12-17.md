# Instrução pronta — artifact.edit emprego-no-brasil-site-e-api (17/12/2026, Bistek)

Motivo: subagente depth 2 só recebe artifact.restore/share/unshare; artifact.edit
não é exposto nesta sessão. O pai deve executar a edição abaixo e verificar.
NÃO republicar o link público sem o Matheus pedir.

## Prompt para o artifact.edit (slug: emprego-no-brasil-site-e-api)

Inclua Bistek Supermercados como 21º caso de "Quem investiu" (era 20), autorizado
por Matheus em 17/12/2026. Fora da lista principal: total segue 67 empresas e
~19.169 vagas afetadas, estabelecimentos seguem 12. Não poste em rede social.

Caso: Bistek Supermercados — Florianópolis/SC (Itacorubi), inaugurou em
16/12/2026 a 5ª loja na capital e 29ª da rede, 1.000 m², investimento de
R$ 20 milhões, 115 empregos diretos, status inaugurado.
Fonte: ACATS (Associação Catarinense de Supermercados), com informações da
assessoria do Bistek —
https://www.acats.org.br/acats-noticias/bistek-amplia-presenca-em-florianopolis-com-nova-loja-no-bairro-itacorubi/

Onde mexer no artefato (mesmo padrão dos outros 20 casos):
1. Seção "Quem investiu: o outro lado": "Estas 20 empresas" → "Estas 21 empresas"
   e novo card do Bistek ao final da lista de cards.
2. Card/resumo de temas na principal: "20 casos" → "21 casos" (Quem investiu).
3. assets/dados.json: sincronizar com ~/workspace/site-emprego/dados.json
   (quem_investiu.casos = 21, último caso Bistek; total_empresas=67,
   vagas_afetadas_aprox=19169). JSON válido.
4. assets/dados-csv/quem-investiu.csv: 21 linhas de dados (nova linha Bistek,
   igual à de ~/workspace/site-emprego/github/dados-csv/quem-investiu.csv) e,
   se houver texto "(20 linhas)" junto ao link do CSV, trocar para "(21 linhas)".

GitHub já atualizado e verificado ao vivo pelo subagente (quem-investiu.html,
dados.json, index.html contador, CSV, fontes/indice.json 118 + cópia da fonte).
Ao terminar, reporte: 21 casos, card Bistek presente, totais intactos
(67 / ~19.169 / 12 estabelecimentos) e dados.json válido. Sem republicar link.
