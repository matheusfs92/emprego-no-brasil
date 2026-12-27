# Backup automático — Emprego no Brasil + memorial

Cópia semanal dos arquivos-fonte do projeto **Emprego no Brasil** e das
páginas do **memorial da Neiva** para o GitHub do Matheus, para o projeto
continuar existindo mesmo se ele perder o acesso à Muse. Sem custo: usa o
repositório público que já existe.

## Onde fica

- Cada semana, uma pasta nova: `backup/AAAA-MM-DD/` no repositório
  [matheusfs92/emprego-no-brasil](https://github.com/matheusfs92/emprego-no-brasil).
  Escolhemos o mesmo repositório do site, em vez de um repositório novo,
  porque é mais simples, não custa nada e fica tudo num lugar só. Limite
  honesto: se esse repositório for apagado, o backup vai junto — por isso o
  memorial (fotos, vídeos e áudios) continua no repositório próprio dele,
  `matheusfs92/memorial-neiva`.
- Este script e este README também ficam publicados em
  `scripts/backup-automatico/`, fora das pastas datadas, para serem achados
  fácil. Cada pasta de backup traz ainda um `MANIFESTO.md` com a lista do
  que entrou, tamanhos e SHA-256.

## O que entra

- `site-emprego/` — `dados.json` e as fontes do site (`index.html`,
  `llms.txt`, `atualizar_ibge.py`, rascunhos em `.md`)
- `listas-empresas/` — a lista de empresas da varredura (`empresas.md`) e os posts
- `scripts-imagens-videos/` — os scripts `make_*.py` que geram as imagens e vídeos
- `vigia-empresas/` e `continuidade-emprego/` — scripts e instruções de continuidade
- `memorial-neiva-paginas/` — as páginas `.html` do memorial
- `backup-automatico/` — este script e o README

## O que não entra, e por quê

- **Fotos, vídeos e áudios do memorial** (centenas de MB): já estão no
  repositório `matheusfs92/memorial-neiva`, que é a cópia durável deles.
  Copiar de novo só pesaria o repositório do emprego.
- **Imagens `.png` geradas** (as 3 partes, resumo etc.): já estão na raiz
  deste repositório, o histórico do Git guarda as versões antigas, e elas
  podem ser geradas de novo a partir dos scripts + `dados.json`.
- **Logs, `__pycache__` e temporários**: não são fonte.
- **Lista privada de áudios removidos do memorial**: assunto de família,
  não vai para repositório público.
- **Qualquer arquivo com cara de segredo** (token, chave privada): o script
  recusa o arquivo e registra a recusa no manifesto, em vez de publicar.
  Nenhum segredo fica neste script: quem autentica no GitHub é o conector
  `custom.github` da Muse, pelo cofre dela.

## Quando roda

Toda semana, aos **domingos de manhã** (por volta das 10h, horário de São
Paulo), por um agendamento da Muse chamado `backup-semanal-emprego`. A cada
execução o script envia os arquivos, confere ao vivo se os principais
respondem HTTP 200 no GitHub e confere que o `dados.json` do site público
continua igual ao local (o backup nunca altera o site).

## Como rodar na mão

```bash
# Só listar o que iria, sem enviar nada:
python3 ~/workspace/backup-automatico/backup.py --dry-run

# Rodar o backup de verdade (pasta com a data de hoje):
python3 ~/workspace/backup-automatico/backup.py
```

Só usa a biblioteca padrão do Python e o helper
`~/workspace/custom-connectors/custom.github/bin/github.py`
(`put-file matheusfs92/emprego-no-brasil <caminho> <arquivo-local> <mensagem>`).
Sem a Muse, o mesmo envio pode ser feito pela página do GitHub
("Add file → Upload files") ou com `git` usando a conta do Matheus.

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **index.html + todas as páginas temáticas .html do site dividido**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
