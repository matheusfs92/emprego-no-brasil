# Vigia de empresas fechando no Brasil

Script sem IA que vigia notícias de empresas fechando, demitindo ou cortando
produção no Brasil, para o projeto
[Emprego no Brasil](https://matheusfs92.github.io/emprego-no-brasil/).

## O que faz

- Busca RSS público do Google News (sem login) com consultas como
  "fechamento de fábrica", "demissão em massa", "encerramento de atividades",
  "PDV demissão voluntária", "falência decretada" e nomes de empresas em
  monitoramento.
- Filtra por palavras-chave e contexto (fábrica, trabalhadores, empregos...),
  excluindo ruído (esporte, política, fake news) e fechamentos fora do Brasil.
- Compara com a lista de empresas já registradas (`dados.json` deste repo) e
  com um estado de itens já vistos, para não sinalizar a mesma notícia duas vezes.
- Só sinaliza item **novo** e relevante das últimas 72 horas. Sem sinal,
  silêncio: nenhum agente de IA é acordado e nenhum crédito é gasto.

Quem executa o vigia é a Muse (hook com polling de 1h); este repositório guarda
o código como arquivo, visível para outras IAs consultarem. Quando há sinal,
um agente verifica se a notícia é real, se é no Brasil e se a empresa já não
está na lista — e nada é publicado sem autorização do Matheus.

## Uso

```bash
python3 vigia.py --test   # mostra a classificação de tudo que pegou hoje
python3 vigia.py          # modo hook: grava estado, imprime JSON com wake true/false
```

Só biblioteca padrão do Python 3. Em teste em paralelo à varredura diária
desde 15/12/2026.

## Estabelecimentos comerciais pequenos (desde 15/12/2026)

O vigia também busca comércio pequeno fechando ("fecha as portas"
restaurante/café/pizzaria/padaria, "encerra atividades" loja,
"anuncia fechamento" cafeteria, "despedida" loja etc.). Esses itens
recebem sinal **separado** (classe `estabelecimento`), para a aba
"Estabelecimentos que fecharam" no final da página — nunca entram na
contagem das empresas principais nem nas vagas afetadas. O script
compara com os estabelecimentos já registrados para não duplicar.

## E Facebook, Instagram e X?

Sendo direto: **o script não consegue varrer as redes sociais sozinho,
e não deve tentar.** Facebook, Instagram e X bloqueiam leitura
automática sem login; burlar esse bloqueio (scraping contra os termos
de uso) colocaria as contas do Matheus em risco de suspensão. A API
pública do X só lê um post conhecido pelo ID, não faz busca.

Como as redes são cobertas hoje, de forma legítima:

- A **varredura diária da Muse (10h48)**, logada nas contas do
  Matheus, lê Facebook, X e o Instagram dele (incluindo posts de
  despedida de estabelecimentos) — isso usa os conectores oficiais e
  gasta um pouco de crédito, por isso é 1x ao dia, não de hora em hora.
- Os termos dessa busca estão em `TERMOS-REDES-SOCIAIS.txt`, para
  qualquer IA ou pessoa repetir a varredura sem a Muse.
- O vigia de hora em hora cobre os jornais (Google News), que é onde
  fechamento de empresa e de comércio tradicional costuma sair com
  fonte verificável.

## Melhoria contínua (regra de 15/12/2026)

Matheus autorizou ir atualizando e melhorando o vigia sempre que ele deixar
passar um caso que a varredura com IA pegou. Cada caso perdido vira ajuste de
consulta/filtro, com teste antes de valer.

- 15/12/2026: o vigia não pegou R2 Injetados (Nazaré/BA), Nomad (fintech) e
  Grupo COT (Salvador/BA). Ajustes: 5 consultas novas ("demite funcionários",
  "anuncia demissões", layoff/demite em fintech/startup, "decreta falência"
  em hospital/clínicas/empresa, demissões com manifestação de sindicato no
  interior) e contexto ampliado (hospital, clínicas, fintech, startup,
  empregados, colaboradores etc.). Teste ao vivo: Nomad e Grupo COT passaram a
  ser coletados (já estavam na lista, classe "conhecido"); ruído não subiu
  (995 itens, só 2 "novos" sem nome, os mesmos de antes). Limite honesto: a
  R2 saiu em portal regional (Blog do Valente) que o Google News não indexa —
  nem busca direta pelo nome retorna; esse padrão continua dependendo da
  varredura diária com IA.

- 17/12/2026: o vigia deixou passar 5 casos que a varredura com IA pegou
  (RD Station, Senior Sistemas, Grupo Massa, Cybelar, Banco Sofisa —
  crédito da IA, não do script). Auditoria achou: "Sindpd" fora do contexto
  (Senior caía como ruído), "jornalista" no singular fora do contexto
  (Grupo Massa), consultas genéricas que não alcançavam os sites dos
  sindicatos e dedupe que falharia depois da entrada na lista ("na Senior",
  "família Massa", "Sofisa", título genérico da Cybelar sem nome). Correções
  em `vigia.py` e `vigia_standalone.py`: consultas dirigidas SINDPD/Sindpd
  (+ `site:sindpd.org.br`, `site:sindpdsc.org.br`), Sindijor/FENAJ
  (+ `site:fenaj.org.br`), bancários (`site:spbancarios.com.br`), rede que
  fecha/fechou lojas no interior e padrões sem nome ("dispensa coletiva",
  "onda de demissões"); contexto/termos fortes ampliados (sindpd, sindijor,
  fenaj, jornalista/bancário no singular, demissões coletivas, dispensa
  coletiva, demitiu/desligou etc.) com exclusões de esporte/política/concurso
  reforçadas; conhecido (com alias) checado antes de monitoramento e de
  palavra-chave, para manchete reciclada não virar sinal duplicado.
  Teste reproduzível sem rede/estado: `python3 vigia.py --test-offline`
  (manchetes reais dos 5 casos: novo antes da lista, conhecido depois;
  ruído e genérico conferidos). Dry-run real em 17/12/2026: 1.826 itens,
  Senior/Sofisa/Grupo Massa coletados como novo (lista ainda em 62 no
  início da rodada) e título genérico da Cybelar como novo; RD Station só
  aparece via `site:sindpdsc.org.br` e já como conhecido (lista em 67).
  Limite honesto: sindicato/portal que o Google News não indexa continua
  fora do alcance do script — a varredura diária com IA segue em paralelo.

- 20/12/2026: São Jorge Atacado da Construção, Cia. da Terra, Rainha
  das Noivas, Rancho Atacadista, Líder Atacadista, Capco e VRS/DECO
  entraram só em monitoramento por decisão do Matheus ("Não aplica
  nada ainda, só monitoramento"), fora das 71 empresas e dos 14
  estabelecimentos. O fato já conhecido é baseline e não acorda
  repetido; número novo, fechamento efetivo, sentença, transferência,
  confirmação primária, reabertura ou novo ocupante acordam como
  `monitoramento`. Teste: `python3 vigia.py --test-offline`.

- 20/12/2026: Superbom Supermercados, filial Super Rodoviária em
  Cidreira/RS, entrou só em monitoramento como estabelecimento
  candidato, fora das 71 empresas e dos 14 estabelecimentos. O
  vigia-regionais pegou primeiro o título genérico do Litoralmania;
  Matheus identificou rede/filial pelo comunicado oficial no Facebook.
  Encerramento de 19/12/2026 é baseline e não acorda repetido; número
  de empregados/demitidos/transferidos, outra filial fechando,
  reabertura ou novo ocupante acordam como `monitoramento`. Consultas
  Superbom/Cidreira/Litoral Norte no `vigia.py` e no
  `vigia_regionais.py`; testes offline cobrem título genérico,
  baseline e gatilhos sem duplicar.
