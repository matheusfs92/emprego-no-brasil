# Vídeo curto diário — Emprego no Brasil

Se entrou empresa nova na lista desde o último vídeo, gera um vídeo vertical
curto narrado em pt-BR (voz calma masculina). Sem caso novo, não gera nada —
fechamento/corte é notícia ruim, nunca "novidade" boa na narração.

Precisa de ffmpeg e do TTS da Muse (`/opt/hatch/bin/tts`, voz
`avocado_v2:vdc_31875_pt_br`). Fora da Muse, o roteiro em texto ainda sai,
mas a narração não. O script **não posta** nada: postar exige autorização
do Matheus.

## Como rodar

```bash
python3 video_curto.py --teste   # exemplo com a última empresa, sem marcar estado
python3 video_curto.py           # gera se houver caso novo desde o estado
```

Opções: `--dados`, `--estado`, `--saida-dir`.

## Onde ajustar

- `estado.json`: último caso já virado vídeo. Não apague (gera repetido) nem
  avance na mão sem gerar o vídeo (pula um caso).
- `VOZ_TTS` no topo do script: não trocar sem o Matheus pedir.
- Texto/roteiro: montado do `dados.json` no próprio script; número só o que
  a fonte diz, vaga sem número é "não informado".

Guia completo: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).
