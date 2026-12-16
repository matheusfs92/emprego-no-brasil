# Radar trabalhista — Emprego no Brasil

Procura sinais que aparecem antes ou fora da manchete comum: demissão
coletiva, ação trabalhista coletiva e recuperação judicial, via Google News
RSS + RSS público de centrais sindicais. (Diário Oficial direto bloqueia
daqui; entra via Google News — não burle bloqueio.)

Sinal do radar não entra na lista sozinho: salário atrasado sem número nem
fechamento confirmado é **monitoramento** (caso Hospital Pró-Matre, 16/12/2026).

## Como rodar

```bash
python3 radar_trabalhista.py --test     # mostra o que pegou, sem gravar
python3 radar_trabalhista.py --dry-run  # modo hook sem gravar estado
python3 radar_trabalhista.py            # modo hook (grava estado)
```

Sozinho: hook `radar-trabalhista`, a cada 6h. Estado em
`~/hooks/state/radar-trabalhista-state.json`, log em
`radar-trabalhista.log` nesta pasta.

## Onde ajustar (topo do arquivo, comentado)

- `QUERIES`: consultas ao Google News. `FEEDS`: RSS sindicais.
- `STRONG`/`CLEAR`: termos coletivos fortes (frase clara dispensa número;
  senão exige número de trabalhadores na manchete).
- `EXCLUDE`/`FOREIGN`: ruído conhecido e caso fora do Brasil.

Guia completo: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).
