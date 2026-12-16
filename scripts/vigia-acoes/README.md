# Vigia de ações — Emprego no Brasil

Olha 1x/dia o preço das empresas em monitoramento com ação na B3 (hoje
Vulcabras VULC3, Marcopolo POMO4, AgroGalaxy AGXY3) e notícias de
demissão/fechamento delas. Acorda em queda forte ou notícia nova.

**Queda de ação sozinha não entra na lista de empresas** — é só
monitoramento. Entra na lista só com fechamento/demissão confirmado com fonte.

## Como rodar

```bash
python3 vigia_acoes.py --test     # mostra preços/sinais, sem gravar estado
python3 vigia_acoes.py --dry-run  # modo hook sem gravar estado
python3 vigia_acoes.py            # modo hook (grava estado)
```

Sozinho: hook `vigia-acoes`, 1x/dia; também roda no GitHub Actions
(`.github/workflows/vigia.yml`). Estado em `~/hooks/state/vigia-acoes-state.json`,
log em `vigia-acoes.log` nesta pasta.

## Onde ajustar (topo do arquivo, comentado)

- `EMPRESAS`: (nome, ticker) — só adicione com ticker conferido na B3.
- `LIMIAR_DIA` (-10% no pregão) e `LIMIAR_30D` (-25% em ~30 dias).
- `CARENCIA_DIAS`/`PIORA_PP`: não repetir o mesmo aviso toda hora.

Guia completo: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).
