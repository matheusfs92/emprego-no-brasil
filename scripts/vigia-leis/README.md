# Vigia de leis — Emprego no Brasil

Vigia leis/normas que mudam o custo de empregar: CBS/IBS, reoneração da
folha, fim da escala 6x1 (EC 141), salário mínimo, CIDE-Digital e reforma
tributária.

**Regime de emprego (metodologia 16/12/2026, pedido do Matheus):** sinal
separado (`tipo_sinal: regime-emprego`) para escala/jornada (6x1, 5x2,
redução/aumento), CLT, PJ/pejotização, terceirização, trabalho
intermitente/temporário, home office/teletrabalho, banco de horas,
adicional e regime de contratação. **Se houver mudança confirmada ou
proposta relevante, avisar o Matheus explicitamente** — o que mudou,
quem é afetado, desde quando e a fonte. Notícia repetida/conhecida,
vaga, concurso, curso e dica não acordam. Fechamento/demissão continua
com o vigia-empresas, sem duplicar. Nasceu em 16/12/2026 porque a alíquota da CBS 2027 (10,5%) foi
pega pela varredura com IA, não por script.

O que já é conhecido (baseline) não acorda ninguém; percentual novo de CBS
fura o baseline e vira sinal. Sinal não muda número nenhum do site: primeiro
confirma-se a fonte primária, depois o Matheus autoriza.

## Como rodar

```bash
python3 vigia_leis.py --test          # mostra o que pegou, sem gravar estado
python3 vigia_leis.py --test-offline  # teste dos filtros, sem internet
python3 vigia_leis.py --dry-run       # modo hook sem gravar estado
python3 vigia_leis.py                 # modo hook (grava estado)
```

Sozinho: hook `vigia-leis`, a cada 12h. Estado em
`~/hooks/state/vigia-leis-state.json`, log em `vigia-leis.log` nesta pasta.

## Onde ajustar (topo do arquivo, comentado)

- `QUERIES`: consultas ao Google News. `OFFICIAL_FEEDS`: RSS oficiais.
- `TOPICS`: termos que identificam cada tema na manchete.
- `KNOWN`: baseline do já tratado (não acorda). `CBS_KNOWN_PCTS`:
  percentuais de CBS já conhecidos — ao tratar um novo, adicione aqui.

Guia completo: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).
