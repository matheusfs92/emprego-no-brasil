# Vigia da concorrência dos importados

Script sem IA e sem login (Python, só biblioteca padrão) que vigia notícias
de importação/concorrência estrangeira pressionando a indústria brasileira:
importação disparando, dumping, imposto que favorece o produto importado
pronto contra a matéria-prima nacional, fábrica brasileira parando ou
cortando vagas. Alimenta a seção "🌏 Concorrência dos importados" do site
Emprego no Brasil (campo `concorrencia_importados` do dados.json).

## Como funciona

- Busca RSS público do Google News com 10 consultas do tema.
- Filtra: precisa ter tema de importação/concorrência E impacto na
  indústria/emprego daqui; fora ruído (esporte, bolsa, boato...).
- Dedupe contra os casos já na seção (dados.json) e contra itens já vistos
  (estado em `~/hooks/state/vigia-importados-state.json`).
- Só sinaliza notícia dos últimos 7 dias; primeira execução só semeia.
- Roda como hook `vigia-importados`, 2x ao dia. Silêncio sem sinal novo.
- Sinal novo NÃO publica nada: acorda o agente para confirmar com fonte,
  arquivar a matéria e pedir autorização ao Matheus antes de entrar caso
  novo na seção. A seção é contexto: empresa citada pode já estar na lista
  principal das empresas; não é contagem nova nem soma vagas.

## Uso manual

```bash
python3 vigia_importados.py --test     # mostra classificação, sem gravar
python3 vigia_importados.py --dry-run  # modo hook sem gravar estado
python3 vigia_importados.py            # modo hook (grava estado)
```

Log: `vigia-importados.log` nesta pasta.

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **importados.html (concorrência dos importados)**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.
