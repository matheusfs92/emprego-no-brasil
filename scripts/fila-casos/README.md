# Fila de casos enviados pelo site

A página principal do Emprego no Brasil tem a barra **"Viu uma empresa
fechando ou demitindo?"**: a pessoa cola o link, a empresa e a cidade, e o
caso entra na fila pública do projeto no GitHub (issue com título começando
por `[CASO-ENVIADO]`, já preenchida — só confirmar; precisa de conta gratuita
no GitHub). Sem conta, o botão "Copiar texto" gera o mesmo texto para mandar
no chat da Muse.

## Como os scripts olham a fila

```bash
python3 ~/workspace/fila-casos/fila_casos.py              # só mostra a fila
python3 ~/workspace/fila-casos/fila_casos.py --registrar  # registra na esteira
```

- Lê as issues abertas do repositório pela API pública (sem token).
- Marca `parece_ja_na_lista` quando o nome já aparece no registro oficial —
  esses não são registrados de novo.
- Com `--registrar`, os casos novos vão para a esteira automática
  (`registrar-sinal --origem fila-site`, dedupe por link), que prepara o
  rascunho e o checklist de confirmação.
- Nada entra na lista oficial pelo script: a Muse confirma a fonte
  (empresa, cidade, vagas — nunca estimar) e o Matheus autoriza, igual aos
  casos que ele mesmo manda no chat.
- A fila atual fica salva em `fila.json` nesta pasta.
