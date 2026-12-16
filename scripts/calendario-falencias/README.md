# Calendário de falências — Emprego no Brasil

Avisa se alguma data documentada no campo `calendario_falencias` do
`dados.json` estiver a 7 dias ou menos, ou tiver vencido nos últimos 3 dias
e ainda não tiver sido avisada. Silêncio caso contrário.

## Como rodar

```bash
python3 calendario_falencias.py --dry-run  # só mostra, não marca aviso
python3 calendario_falencias.py            # modo hook (marca o que avisou)
```

Sozinho: hook `calendario-falencias`, 1x/dia. Estado (datas já avisadas) em
`estado.json` nesta pasta — não apague, senão o aviso repete.

## Onde ajustar

- As datas em si ficam no `dados.json` (`calendario_falencias`), não aqui.
  Data nova só entra com fonte documentada, como todo o resto do projeto.
- Janela de aviso (7 dias antes / 3 dias depois): constantes no topo do script.

Guia completo: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).
