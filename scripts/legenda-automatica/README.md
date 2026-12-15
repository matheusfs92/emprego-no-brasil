# Legenda automática — Emprego no Brasil

Script em Python (só biblioteca padrão) que lê o `dados.json` do projeto
Emprego no Brasil, detecta as empresas mais recentes da lista e monta a
legenda pronta para copiar e colar:

- **Facebook**: texto completo, no estilo do Matheus — fechamentos e cortes
  são "más notícias" (nunca "novidades"), com pergunta para o público e o
  rodapé `Dados completos e fontes: matheusfs92.github.io/emprego-no-brasil`.
- **X**: no máximo **280 caracteres** (a conta não tem Plus). O script
  encurta com segurança — pergunta menor, nome sem sufixo, sem cidade —
  até caber, e confere a contagem antes de entregar.

O script **não posta nada** em rede social. Ele só imprime as duas
legendas e salva num arquivo `.txt`.

## Uso

```bash
# Com os dados atuais (lê ~/workspace/site-emprego/dados.json)
python3 legenda.py

# Destacar as 3 empresas mais recentes
python3 legenda.py --novas 3

# Quando houver atualização, informando as empresas novas na mão
python3 legenda.py --empresa "Empresa X|Cidade/UF|~100" --empresa "Empresa Y|Outra/UF"

# Se o total já mudou e o dados.json ainda não
python3 legenda.py --total 58 --vagas 18500 --empresa "Empresa X|Cidade/UF|~100"

# Outro dados.json / outro arquivo de saída
python3 legenda.py --dados caminho/dados.json --saida legenda.txt
```

## Como detecta as mais recentes

Se as empresas tiverem campo de data (`data_entrada`, `data_anuncio`,
`data`, `entrou_em`), usa a data. Senão, usa a ordem da lista numerada
(campo `n`): as últimas são as mais recentes.

## Saída

Imprime no terminal e salva em `legenda-<data>.txt` ao lado do script
(ou no caminho de `--saida`), com as seções `=== FACEBOOK ===` e
`=== X (N/280 caracteres) ===`.

Projeto: https://matheusfs92.github.io/emprego-no-brasil
