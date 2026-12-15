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
