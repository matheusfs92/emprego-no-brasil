# Vigia de recontratação — Emprego no Brasil

Procura reabertura/recontratação nas empresas da lista + monitoradas
(Google News RSS, sem login). Se uma empresa voltar a contratar, o projeto
precisa saber — e corrigir a página se for o caso. Silêncio sem sinal novo.

## Como rodar

```bash
python3 vigia_recontratacao.py --test     # mostra o que pegou, sem gravar
python3 vigia_recontratacao.py --dry-run  # modo hook sem gravar estado
python3 vigia_recontratacao.py            # modo hook (grava estado)
```

Sozinho: hook `vigia-recontratacao`, a cada 12h. Estado em
`~/hooks/state/vigia-recontratacao-state.json`, log em
`vigia-recontratacao.log` nesta pasta.

## Onde ajustar (topo do arquivo, comentado)

- `MONITORADAS`: empresas fora da lista que também são acompanhadas.
- `POSITIVE`/`NEGATIVE`: termos de volta por cima x termos de corte.
- `GENERIC`: nome genérico/curto que exige contexto de empresa junto.
- `CONTEXT`/`FOREIGN`/`EXCLUDE`: contexto exigido, fora do Brasil, ruído.

Guia completo: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).

Atualização 20/12/2026: São Jorge Atacado da Construção, Cia. da
Terra, Rainha das Noivas, Rancho Atacadista, Líder Atacadista, Capco
Brasil e VRS/DECO Mangels entraram nas monitoradas para reabertura,
recontratação, vagas ou novo ocupante, sem aplicar nas 71/14.
