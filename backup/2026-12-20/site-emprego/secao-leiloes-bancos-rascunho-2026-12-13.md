# Rascunho — seção didática para os sites (NÃO publicado; aguarda autorização do Matheus)
Preparado em 2026-12-13, a partir do post do @ZattarRafael que o Matheus enviou.
Só nos sites (Muse + GitHub) e no dados.json, como as outras seções extras — não entra nas imagens nem no vídeo.

## Título sugerido
Juros altos tiram gente de casa: os leilões dos bancos

## Texto pronto
Nesta semana, quatro bancos colocam mais de 1,1 mil imóveis em leilão: Itaú, Santander, Caixa e Bradesco. Não é promoção de construtora — boa parte são imóveis retomados de quem não conseguiu pagar o financiamento.

Como isso acontece, passo a passo:
1. Com a Selic em 13,75% ao ano, o financiamento da casa fica caro (juros na casa de 13% a 15% ao ano).
2. Quem perde o emprego ou a renda atrasa as parcelas.
3. No financiamento com alienação fiduciária (Lei 9.514/1997), depois das notificações e dos prazos, o banco consolida a propriedade do imóvel.
4. Banco não quer casa, quer dinheiro de volta. Então leiloa — e aceita lance bem abaixo da avaliação para vender rápido.
5. Quem tem caixa compra barato; quem perdeu a casa, perde também o que já tinha pago.

É o outro lado do emprego que some: sem renda, a parcela não fecha, e o imóvel vai a leilão.

## Tabela da semana (conferida em 13/12/2026)
| Banco | Data | Imóveis | Leiloeira | Observação |
|---|---|---|---|---|
| Itaú | seg 14/12, a partir das 10h | 133, em 18 estados | Mega Leilões | residenciais, comerciais e terrenos |
| Santander | seg 14/12, 16h | comerciais (prédios, lojas, galpões) | Mega Leilões | leilão separado |
| Santander | ter 15/12 | ~388 em dois catálogos (195 via Sold/Superbid + 193 via Zuk) | Sold e Zuk | lances a partir de R$ 10 mil; desconto de até 92% |
| Caixa | ter 15/12, 10h | catálogo original de 572 em 22 estados (68 no RS) | Deonizia Leilões | 2ª rodada: só entram os que não venderam na 1ª, em 09/12 |
| Bradesco | sex 18/12, a partir das 11h | mais de 70 (75 lotes), em 19 estados | Zuk | desconto de até 81% |

## Cuidados (para não cair em cilada)
- O desconto de "até 92%" é só em alguns lotes e é calculado sobre o valor de avaliação do catálogo, não sobre o preço de mercado. O exemplo dos 92% é um terreno em Pérola (PR) com lance inicial de R$ 10 mil.
- Imóvel de leilão pode estar ocupado — a desocupação pode virar processo e custo para o comprador.
- Pode haver dívida de condomínio e IPTU; quem paga depende do edital. Leia o edital lote a lote.
- Tem custo extra: comissão do leiloeiro (na Caixa, 5% sobre a proposta, fora do lance), ITBI, cartório e eventuais reformas.
- Na Caixa, a 2ª rodada de 15/12 só tem os imóveis que sobraram da 1ª rodada (09/12) — não são os 572 inteiros de novo.
- Somando os catálogos anunciados dá mais de 1,1 mil imóveis na semana (133 + ~388 + 572 do catálogo original da Caixa + 70 e poucos do Bradesco), não exatamente 1.200 disponíveis ao mesmo tempo.

## Crédito e fontes
- Ideia e post original: @ZattarRafael no X — https://x.com/ZattarRafael/status/2132075199193370776
- Catálogos/editais oficiais das leiloeiras (Mega Leilões, Zuk, Sold/Superbid, Deonizia) e imprensa:
  - http://targetw.com/noticia/economia/bancos-reunem-mais-de-1-1-mil-imoveis-em-leiloes-com-lances-a-partir-de-r-10-mil-e-descontos-de-ate-92/
  - https://www.politicalivre.com.br/2026/12/bancos-levam-mais-de-700-imoveis-a-leilao-na-reta-final-do-ano-com-descontos-de-ate-92
  - https://condominiointerativo.com.br/noticias/caixa-leiloa-572-imoveis-retomados-por-inadimplencia-em-22-estados-veja-os-cuidados-para-comprar
  - Edital oficial da Caixa (1º leilão 09/12, 2º leilão 15/12, Deonizia): https://venda-imoveis.caixa.gov.br/editais/EL00550226CPARE.PDF

## Sugestão de entrada no dados.json
"leiloes_bancos": {
  "atualizado_em": "2026-12-13",
  "resumo": "Mais de 1,1 mil imóveis em leilões de Itaú, Santander, Caixa e Bradesco na semana de 14 a 18/12/2026, boa parte retomados por inadimplência.",
  "credito": "@ZattarRafael (X)",
  "leiloes": [
    {"banco": "Itaú", "data": "2026-12-14", "imoveis": 133, "estados": 18, "leiloeira": "Mega Leilões"},
    {"banco": "Santander", "data": "2026-12-15", "imoveis": 388, "leiloeira": "Sold/Superbid e Zuk", "lance_minimo": 10000, "desconto_max_pct": 92},
    {"banco": "Caixa", "data": "2026-12-15", "imoveis_catalogo_original": 572, "estados": 22, "imoveis_rs": 68, "leiloeira": "Deonizia Leilões", "obs": "2ª rodada; só os não vendidos em 09/12"},
    {"banco": "Bradesco", "data": "2026-12-18", "imoveis": 75, "estados": 19, "leiloeira": "Zuk", "desconto_max_pct": 81}
  ]
}
