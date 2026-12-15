# Backup de 2026-12-15 — Emprego no Brasil + memorial (fontes)

Copia semanal automatica dos arquivos-fonte locais para o GitHub do
Matheus, para o projeto sobreviver mesmo sem a Muse. Gerado por
`scripts/backup-automatico/backup.py` (tambem copiado nesta pasta).

## O que entra

- `site-emprego/` — dados.json e fontes do site (index.html, llms.txt, atualizar_ibge.py)
- `listas-empresas/` — lista de empresas da varredura (empresas.md) e posts
- `scripts-imagens-videos/` — scripts make_*.py que geram imagens e videos
- `vigia-empresas/` e `continuidade-emprego/` — scripts e instrucoes de continuidade
- `memorial-neiva-paginas/` — paginas .html do memorial da Neiva
- `backup-automatico/` — este script de backup e o README

## O que nao entra, e por que

- Fotos, videos e audios do memorial: ja estao no repo matheusfs92/memorial-neiva.
- Imagens .png geradas: ja estao na raiz deste repo e sao geraveis de novo
  a partir dos scripts + dados.json.
- Logs, __pycache__ e temporarios: nao sao fonte.
- Lista privada de audios removidos do memorial: assunto de familia,
  nao vai para repo publico.
- Arquivos com cara de segredo: o script recusa e registra aqui.

## Arquivos desta copia (58)

| Arquivo | Bytes | SHA-256 (inicio) |
|---|---|---|
| `site-emprego/dados.json` | 24182 | `54095ce77b8308f6` |
| `site-emprego/secao-leiloes-bancos-rascunho-2026-12-13.md` | 4655 | `bdc866736d03e95c` |
| `site-emprego/github/index.html` | 33845 | `91963c9aedebb28a` |
| `site-emprego/github/llms.txt` | 4035 | `71e6128ff6d3623d` |
| `site-emprego/github/README.md` | 3252 | `f8c6b65084d79145` |
| `site-emprego/github/atualizar_ibge.py` | 686 | `87cb4a0e050089fa` |
| `listas-empresas/empresas.md` | 31781 | `d5c70e1317c28c25` |
| `listas-empresas/post-2026-12-12.md` | 1438 | `3a9c12a238719766` |
| `listas-empresas/post-2026-12-13.md` | 1884 | `3eba45f5adce6e4d` |
| `listas-empresas/post-2026-12-14.md` | 1847 | `bd6a76a8c38bcfc8` |
| `scripts-imagens-videos/make_cesta_img.py` | 3025 | `c08ae2aa3af96b3e` |
| `scripts-imagens-videos/make_comparativo_img.py` | 3061 | `437efcd61fd0cd54` |
| `scripts-imagens-videos/make_custo_empregar_2027.py` | 5872 | `20b2105d25e95ee2` |
| `scripts-imagens-videos/make_empresas_img.py` | 5207 | `8bd90790005e881f` |
| `scripts-imagens-videos/make_empresas_img_2026-12-11.py` | 5605 | `eb3f9b2a2bbebb65` |
| `scripts-imagens-videos/make_empresas_img_2026-12-12.py` | 6440 | `4ed69b9b87a48cf9` |
| `scripts-imagens-videos/make_empresas_img_2026-12-13.py` | 6916 | `6dae1c3e253ba548` |
| `scripts-imagens-videos/make_empresas_img_2026-12-14.py` | 7175 | `974a31bea734eeb0` |
| `scripts-imagens-videos/make_juncao_2partes.py` | 9994 | `00fc758ac646063f` |
| `scripts-imagens-videos/make_juncao_2partes_2026-12-11.py` | 10136 | `107b2d082958cccb` |
| `scripts-imagens-videos/make_juncao_2partes_2026-12-12.py` | 10912 | `d9686641edece7b8` |
| `scripts-imagens-videos/make_juncao_3partes_2026-12-12.py` | 10793 | `ec8ddc1c0198514a` |
| `scripts-imagens-videos/make_juncao_3partes_2026-12-13.py` | 11019 | `bd3822c75db2d350` |
| `scripts-imagens-videos/make_juncao_3partes_2026-12-14.py` | 11093 | `97ec649940774fbb` |
| `scripts-imagens-videos/make_juncao_rotatividade.py` | 9266 | `baa31273c191c608` |
| `scripts-imagens-videos/make_mangels_post.py` | 2318 | `de38d37b55c79f79` |
| `scripts-imagens-videos/make_moradores_rua_img.py` | 2535 | `caf9d8d5746de535` |
| `scripts-imagens-videos/make_pobreza_img.py` | 4430 | `c9fb296f4da5e6ca` |
| `scripts-imagens-videos/make_resumo_story.py` | 2734 | `18bcc669b5b6e97b` |
| `scripts-imagens-videos/make_resumo_story_2026-12-11.py` | 2835 | `8cee9648cc20493d` |
| `scripts-imagens-videos/make_resumo_story_2026-12-12.py` | 2977 | `579232ea74c59669` |
| `scripts-imagens-videos/make_resumo_story_2026-12-13.py` | 2853 | `94909bf3dd7c9979` |
| `scripts-imagens-videos/make_resumo_story_2026-12-14.py` | 2782 | `7e0118b4e91db266` |
| `scripts-imagens-videos/make_rotatividade_10anos.py` | 2556 | `bfc1f6ded5534b44` |
| `scripts-imagens-videos/make_rotatividade_img.py` | 3181 | `886399c53b9735b9` |
| `scripts-imagens-videos/make_slides_extras_2026-12-14.py` | 8144 | `3d73ae5bf1c33eb1` |
| `scripts-imagens-videos/make_slides_youtube_2026-12-14.py` | 16801 | `2735e4de4b042863` |
| `scripts-imagens-videos/make_video_slides_2026-12-12.py` | 9237 | `391ab0f910cc597c` |
| `scripts-imagens-videos/make_video_slides_2026-12-13.py` | 9608 | `5ec714f29fecca32` |
| `scripts-imagens-videos/make_video_slides_2026-12-14.py` | 10602 | `9b2346935a1f3db6` |
| `scripts-imagens-videos/make_video_youtube_2026-12-14.py` | 5725 | `7cf4fbca75339b61` |
| `vigia-empresas/vigia.py` | 14183 | `1a4d53b121e28a54` |
| `vigia-empresas/vigia_standalone.py` | 16141 | `98186f77df7c0311` |
| `vigia-empresas/README.md` | 3067 | `313d17f2d07f50ad` |
| `vigia-empresas/INSTRUCOES-WINDOWS.txt` | 2997 | `3da93eb9c7afa80f` |
| `vigia-empresas/TERMOS-REDES-SOCIAIS.txt` | 1614 | `75ba0c812ddd54c3` |
| `vigia-empresas/vigia-actions.yml.exemplo` | 2028 | `05f1330c38971fe0` |
| `continuidade-emprego/atualizar_pagina.py` | 20906 | `55e9218b87ca644f` |
| `continuidade-emprego/LEIA-ME-CONTINUIDADE.txt` | 6202 | `7072622b8f8972a1` |
| `continuidade-emprego/PROMPT-PARA-IA.txt` | 3861 | `17f2a3b58651efcd` |
| `continuidade-emprego/exemplo-empresa.json` | 164 | `23e0dcf4f9ea4498` |
| `memorial-neiva-paginas/audios.html` | 232170 | `245922244cb9a9e0` |
| `memorial-neiva-paginas/fotos.html` | 9529 | `9bf72e9aeeff9c10` |
| `memorial-neiva-paginas/index.html` | 5037 | `db1dabf9e9efb47a` |
| `memorial-neiva-paginas/recados.html` | 3976 | `851ace6deeb71016` |
| `memorial-neiva-paginas/videos.html` | 9798 | `c4ccbf5881aa2e43` |
| `backup-automatico/backup.py` | 11517 | `f11d946327ff6cac` |
| `backup-automatico/README.md` | 3422 | `ccfcc52fde7e5503` |
