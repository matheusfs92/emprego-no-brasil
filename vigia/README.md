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
