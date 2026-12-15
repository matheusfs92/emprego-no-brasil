# Espelho X → Facebook (preparado por script)

Script autorizado por Matheus em 15/12/2026 para economizar créditos: em vez de
um agente abrir o X toda hora, um script leve (stdlib + Pillow) descobre se há
post/repost novo de [@matheusfs1992](https://x.com/matheusfs1992), prepara o
material e só então acorda o agente — que mostra ao Matheus e publica no
Facebook **somente após autorização dele**. O script nunca publica nada.

## Como funciona

1. **Descoberta** — x.com bloqueia leitura automatizada (403/cooldown), então o
   script tenta uma lista configurável de fontes públicas RSS/HTML (espelhos
   tipo Nitter, RSSHub, TwStalker; ver `FONTES_PADRAO` em `espelho.py` ou
   `config.json` opcional com a chave `fontes`). O status de cada fonte vai no
   JSON de saída e no log. Se **todas** falharem: resultado `inconclusivo`,
   `wake=false`, silêncio — sem burlar bloqueio e sem inventar post. O cron
   diário faz então a leitura logada de fallback.
2. **Dedupe** — IDs já tratados = todos os IDs citados no watermark
   (`~/workspace/goals/x-para-facebook-autom-tico/hidden_files/last_x_post.md`)
   + `denylist.json` (posts promocionais já publicados no Facebook, ex.:
   atualização das empresas — nunca voltam) + `estado.json` (já preparados).
   A varredura para após 3 itens conhecidos seguidos na timeline (o resto é
   histórico antigo; regra de não acumular).
3. **Preparo (só o mais recente)** — via API pública syndication do X
   (`cdn.syndication.twimg.com/tweet-result`, token calculado do ID), gera em
   `~/workspace/x-fb-AAAA-MM-DD/`:
   - `print-<id>.png` — print fiel estilo X, com **avatar real** do autor
     (e do citado, em quote: comentário dele acima, post citado abaixo).
     Se o avatar não baixar, o preparo aborta — nunca placeholder.
   - `legenda.txt` — texto dele + texto citado + link do X. Texto estrangeiro
     ganha marcador `[TRADUCAO PENDENTE]` com o original (o agente traduz ao
     acordar; o print fica no idioma original).
   - mídia baixada (fotos/vídeo do post e do citado), quando houver.
   - `item.json` — metadados e caminhos.
   Os demais candidatos são só listados como `aguardando_decisao` (lote só se
   o Matheus pedir).
4. **Saída** — JSON em stdout com `wake: true/false` + log em
   `espelho.log.jsonl`. Um hook horário (`~/hooks/scripts/espelho-x-facebook.sh`)
   acorda o agente só quando há item preparado.

## Modos

```bash
python3 espelho.py            # normal: descobre, prepara o mais recente, JSON wake
python3 espelho.py --dry-run  # descobre e relata; não prepara nem grava estado
python3 espelho.py --test     # autoteste offline
python3 espelho.py --id ID    # prepara um post conhecido manualmente
python3 espelho.py --id ID --dry-run  # renderiza em pasta temporária, sem pendência
```

## Regras do Matheus embutidas

- Print fiel com foto real; quote com contexto completo.
- Legenda em pt-BR com texto dele + citado + link; estrangeiro traduzido na
  legenda (pelo agente), print original.
- Só o item mais recente; não acumular.
- Publicar só após autorização; Facebook sem Story (Story só com vídeo).
- Fechamentos/cortes de empresas são notícias ruins, nunca "novidades"
  (vale para o agente que publica, não para este script).

## Limites honestos

- Espelhos públicos são instáveis e frequentemente bloqueiam (anti-bot,
  rate-limit, suspensão). Nesses períodos o resultado é `inconclusivo` e nada
  é preparado — a rede de segurança é o cron diário com leitura logada.
- Repost simples só é detectado se a fonte mostrar a timeline com reposts.
- A API syndication pode trazer texto editado diferente do exibido no X.
- Sem segredos: o código só conhece o handle público. Estado pessoal
  (watermark, `estado.json`, pastas `x-fb-*`) fica fora do repositório.
