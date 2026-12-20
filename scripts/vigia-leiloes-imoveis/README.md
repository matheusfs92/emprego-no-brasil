# Vigia de leilões de imóveis sem lance

Acompanha, semana a semana, imóveis de bancos que foram a leilão e **não
receberam nenhum lance** — junto dos dados de emprego/desemprego do site
**Emprego no Brasil** (CAGED + empresas fechando/cortando vagas). É o outro
lado do efeito dominó: perde o emprego/renda → atrasa o financiamento →
o banco retoma → o imóvel volta a leilão → se nem com desconto aparece
comprador, pode ser falta de dinheiro/crédito (mas também preço alto,
imóvel ocupado ou documentação).

Página: https://matheusfs92.github.io/emprego-no-brasil/leiloes-sem-lance.html
API para qualquer IA: https://matheusfs92.github.io/emprego-no-brasil/leiloes-imoveis/api/index.json

## Regra de ouro

O número do post que originou o acompanhamento (**426 sem lance = 317
Santander + 109 Itaú**, Rafael Zattar, 20/12/2026) está **não confirmado**:
não foi reproduzido em resultado agregado oficial das leiloeiras. Ele fica
registrado como alegação em verificação, fora da série confirmada. Já a
parte do Banco Central é fato: previsão do PIB de 2027 cortada de **1,4%
para 0,7%** no Relatório de Política Monetária de 17/12/2026.

## Arquivos

- `historico.json` — fonte da verdade. Semanas, eventos, lotes conferidos,
  alegação, Banco Central, metodologia e regras de leitura. **Nunca apagar
  semana antiga.**
- `fontes.json` — plataformas acompanhadas e páginas públicas de conferência.
- `coletor.py` — dedupe, métricas, API/CSV, conferência de fontes públicas
  e regra de alerta. Só biblioteca padrão do Python.

## Como atualizar na mão (passo a passo)

1. Ache o leilão da semana nas plataformas oficiais (Mega Leilões, Zuk,
   Sold/Superbid) e guarde o link do evento/edital.
2. Se houver **resultado público lote a lote**, monte `lotes-novos.json`
   (lista com `banco`, `plataforma`, `praca`, `data_leilao`, `cidade`, `uf`,
   `tipo`, `matricula` ou `endereco`, `lances`, `lance_minimo_brl`,
   `desconto_pct`, `fonte_url`) e rode:

   ```bash
   python3 coletor.py --importar-lotes lotes-novos.json
   ```

   Lote duplicado (mesma matrícula/endereço, mesma data/praça/plataforma)
   e lote sem fonte são recusados. O mesmo imóvel em 1ª e 2ª praça conta
   como **um imóvel único** e duas tentativas.
3. Se só houver catálogo **sem resultado**, registre o evento no
   `historico.json` com `sem_lance_confirmado: null`. Nunca invente número.
4. Regenere a API e teste:

   ```bash
   python3 coletor.py --teste
   python3 coletor.py
   python3 coletor.py --conferir-fontes   # só páginas públicas; para em bloqueio
   ```
5. Publique no GitHub e confira ao vivo (página + API) antes de avisar.

## O que o script pega e o que fica manual

- **Script:** dedupe, percentual, medianas, quebras por banco/plataforma/
  praça/UF/cidade/tipo, API/CSV, conferência de páginas públicas de lote
  (lê “Lances ofertados (n)”), decisão de alerta.
- **Manual (Muse):** achar o evento da semana, confirmar fonte primária,
  montar a lista de lotes quando a plataforma não entrega lista pública,
  julgar sobreposição entre plataformas e pedir autorização para postar.
- **Nunca:** burlar login/captcha/limite, somar catálogos como imóveis
  únicos, tratar alegação como fato, apagar semana antiga.

## Alerta sem spam

Avisa o Matheus só com semana nova confirmada ou variação relevante
(percentual ±5 pontos, ou sem lance ±10% e pelo menos 20 imóveis, ou
banco/plataforma novo). Coleta semanal no GitHub Actions
(`.github/workflows/leiloes-imoveis.yml`, segunda de manhã) + vigia semanal
da Muse que confirma a fonte antes de qualquer aviso/post.
