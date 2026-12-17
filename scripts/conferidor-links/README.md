# Conferidor de links

Confere os links dos dois sites do Matheus e só avisa se algum link
**interno** quebrar — ou se o vídeo do site de emprego estiver
**desatualizado** em relação ao canal do YouTube. Se estiver tudo vivo
e atual, silêncio — sem gastar crédito.

Sites conferidos:

- Emprego no Brasil — https://matheusfs92.github.io/emprego-no-brasil/
- Memorial da mãe (Neiva) — https://matheusfs92.github.io/memorial-neiva/
  (página principal + fotos, vídeos, áudios e recados)

## Como funciona

- Python só com biblioteca padrão (`conferidor.py`), sem instalar nada.
- Baixa as páginas principais e as páginas internas ligadas a partir
  delas, extrai links `href`/`src`/`srcset`/`poster`/`data-src` e também
  os caminhos das listas em JavaScript (é assim que o memorial lista
  fotos e vídeos; os áudios ficam em `data-src`). Âncoras (`#...`) e
  `mailto:` são ignorados.
- Testa cada link único com HEAD (GET leve de reserva), timeout de 8s,
  no máximo 4 pedidos em paralelo e intervalo mínimo de 0,1s entre o
  início de cada pedido, para não martelar o GitHub Pages (em série a
  rodada passava de 10 minutos por causa da latência de cada pedido).
  Erro de rede ou 5xx ganha uma nova tentativa antes de concluir.
- Classifica cada link: **ok**, **quebrado** (404 etc.),
  **inconclusivo** (site externo bloqueando robô: 401/403/429, ou 5xx) e
  **erro de rede**.
- Link **externo** quebrado só entra no relatório/log — não é culpa do
  Matheus e não gera aviso.
- Só sinaliza (`wake: true`) se houver link **interno** quebrado **novo**
  em relação ao último estado; o mesmo link quebrado no dia seguinte não
  repete o aviso. Se quase tudo der erro de rede, considera a conexão
  daqui inconclusiva e fica em silêncio (tenta de novo na hora seguinte).
- **Vídeo do site x canal (15/12/2026):** baixa a página do site de
  emprego, extrai os IDs de vídeo do YouTube linkados/embutidos e
  compara com o vídeo mais recente do canal "Matheus F" (@matheus4424)
  pelo RSS público do canal
  (`youtube.com/feeds/videos.xml?channel_id=UCt3vh7PRPcTl9EDextPJZVw`,
  sem login; o `channel_id` saiu da página pública do canal). Link vivo
  mas velho também é problema: se o site apontar para vídeo mais antigo
  que o último do canal — ou não tiver vídeo nenhum — sinaliza
  `wake: true` **uma vez** (a combinação site/canal fica no estado, sem
  repetir o aviso) para o agente trocar link/thumbnail/cache-bust,
  verificar ao vivo e avisar o Matheus. Atualizado ou inconclusivo
  (falha de rede/RSS): silêncio. O resultado vai no campo `video_site`
  do JSON/log.

## Agendamento (no Muse)

Hook `conferidor-links`: chama o script de hora em hora, mas com
`--janela-diaria` a conferência de verdade roda **uma vez por dia, a
partir das 06:00 (America/Sao_Paulo)**. Nas outras horas o script sai na
hora, em silêncio. Só acorda o agente se houver link interno quebrado
novo ou vídeo do site desatualizado em relação ao canal; aí o agente
avisa o Matheus no chat principal (e, no caso do vídeo, corrige o site
e verifica ao vivo, como combinado em 15/12/2026).

Estado em `~/hooks/state/` e log (uma linha JSON por conferência) em
`log.jsonl` ao lado do script.

## Uso manual

```bash
python3 conferidor.py --humano   # resumo legível
python3 conferidor.py            # uma linha JSON (formato do hook)
python3 conferidor.py --dry-run  # não grava estado
```

Limitação conhecida: links gerados no navegador a partir do
`dados.json` do site de emprego (fontes externas das notícias) não
entram; entram os links que estão nas páginas.

## Estrutura dividida do site (15/12/2026)

O site foi dividido em página principal + páginas temáticas (script `scripts/divisao-paginas/dividir_paginas.py`). Este script alimenta/confere: **principal + as 9 páginas temáticas (semeadas explicitamente em PAGINAS_TEMATICAS_EMPREGO, todas testadas)**. Atualização nova entra na página do tema, nunca jogada de volta na principal; depois de mexer nas seções, rode o divisor e verifique ao vivo com cache-bust.

## Conferência da atualização (17/12/2026)

Bug que o Matheus pegou: o site mostrava imagem e vídeo das **61**
empresas com texto/dados já nas **62**, e o conferidor não avisou —
ele só testava se o link respondia, não se o conteúdo era o atual.

Agora, além dos links, ele confere a atualização do site de emprego:

- Baixa ao vivo as imagens **4 partes + resumo** (legado 3 detectado) e compara
  **hash (md5) e tamanho** com os arquivos do pacote atual
  (`~/workspace/atualizacao-*-<data do dados.json>`, ou `--pacote`).
  Imagem velha/divergente = erro.
- Confere a **identidade do vídeo**: link tem que ser o vídeo mais
  novo do canal (ou `--video-esperado ID`), nenhum vídeo antigo
  linkado, capa (`imagens/video-thumb.jpg`) com hash igual à
  thumbnail do pacote, texto da seção com total e data atuais, e
  nota **"pendente"/"ainda não publicado" = erro**.
- Barra **texto velho** de total de empresas, vagas afetadas e data
  de atualização nas seções principais quando o `dados.json` já
  mudou. Notícias e Histórico ficam fora (lá total antigo é registro).
- Divergência = `status: "erro"` no campo `atualizacao_site`,
  `wake: true` uma vez por combinação de erros. **Não dizer
  "atualizado" enquanto isso não passar.**

Na mão, rápido (só essa parte, sai 1 se divergir):

```bash
python3 conferidor.py --so-atualizacao --humano --cache-bust 20261217b
python3 conferidor.py --test-offline   # reproduz o bug 61 vs 62
```
