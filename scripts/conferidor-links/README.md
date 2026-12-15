# Conferidor de links

Confere os links dos dois sites do Matheus e só avisa se algum link
**interno** quebrar. Se estiver tudo vivo, silêncio — sem gastar crédito.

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

## Agendamento (no Muse)

Hook `conferidor-links`: chama o script de hora em hora, mas com
`--janela-diaria` a conferência de verdade roda **uma vez por dia, a
partir das 06:00 (America/Sao_Paulo)**. Nas outras horas o script sai na
hora, em silêncio. Só acorda o agente se houver link interno quebrado
novo; aí o agente avisa o Matheus no chat principal, sem corrigir nem
publicar nada sem autorização dele.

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
