# Contador de acertos — Emprego no Brasil

Registro honesto de quem detectou primeiro cada caso novo: script (qual),
varredura com IA, Matheus ou outro. Serve para medir a taxa real dos scripts
e melhorar onde eles falham. **Nunca credite um script com o que ele não fez**
(nem a IA com o que o script fez).

- `acertos.md` — a tabela dos casos (é o dado; não apague linhas).
- `registrar.py` — adiciona caso e mostra a taxa.
- `resumo_dia.py` — lê os logs reais do dia e monta o rascunho factual do
  resumo das 18:33 (cron `resumo-scripts-dia`). Não inventa: só lê log.

## Como rodar

```bash
python3 registrar.py --caso "Empresa (Cidade/UF)" --quem script-vigia \
  --data 2026-12-16 --obs "como pegou"
python3 registrar.py --taxa
python3 resumo_dia.py            # ou --data AAAA-MM-DD
```

Valores de `--quem`: `script-vigia`, `script-regionais`, `script-acoes`,
`script-espelho`, `script-outro`, `ia`, `matheus`, `outro`.

## Onde ajustar

- Script novo que passa a detectar caso: adicione o valor em `QUEM` no
  `registrar.py` e documente aqui.
- Log novo para o resumo: adicione o caminho em `LOGS` no `resumo_dia.py`.

Guia completo: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).
