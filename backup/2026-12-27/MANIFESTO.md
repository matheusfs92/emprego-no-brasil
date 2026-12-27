# Backup de 2026-12-27 — Emprego no Brasil + memorial (fontes)

Copia semanal automatica dos arquivos-fonte locais para o GitHub do
Matheus, para o projeto sobreviver mesmo sem a Muse. Gerado por
`scripts/backup-automatico/backup.py` (tambem copiado nesta pasta).

## O que entra

- `site-emprego/` — dados.json e fontes do site (index.html + páginas temáticas .html, llms.txt, atualizar_ibge.py)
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

## Arquivos desta copia (110)

| Arquivo | Bytes | SHA-256 (inicio) |
|---|---|---|
| `site-emprego/dados.json` | 191070 | `b3fede35729de165` |
| `site-emprego/artefato-atualizacao-7-paginas-2026-12-16.md` | 3003 | `1f31b8f43a12ccc9` |
| `site-emprego/artefato-atualizacao-bistek-2026-12-17.md` | 2067 | `f5d6b2db8240f12a` |
| `site-emprego/secao-leiloes-bancos-rascunho-2026-12-13.md` | 4655 | `bdc866736d03e95c` |
| `site-emprego/github/calendario-falencias.html` | 7327 | `9cadb7c8a3b7ef66` |
| `site-emprego/github/comparador.html` | 12781 | `6d46547f5160966f` |
| `site-emprego/github/correcoes.html` | 50354 | `22cc9349bfcd1ccd` |
| `site-emprego/github/custo-de-vida-e-vagas.html` | 18791 | `a605c56f3b8a9af9` |
| `site-emprego/github/custo-empregar-2027.html` | 13314 | `a421bb9db5f2d7ad` |
| `site-emprego/github/economia.html` | 12619 | `eda14b5b8e927649` |
| `site-emprego/github/estabelecimentos.html` | 14160 | `443ce85cb38d077f` |
| `site-emprego/github/fontes-busca.html` | 3292 | `05cc8961238c818c` |
| `site-emprego/github/importados.html` | 8865 | `20636d732d46d315` |
| `site-emprego/github/index.html` | 66820 | `0369fb3a1ea5241a` |
| `site-emprego/github/leiloes-sem-lance.html` | 14519 | `553397d04dd03a90` |
| `site-emprego/github/mapa-calor.html` | 19164 | `3aa35ffd06027e5f` |
| `site-emprego/github/painel-scripts.html` | 8331 | `dd5db21d2e7b8a4b` |
| `site-emprego/github/promessas.html` | 27225 | `91165839fc4f49aa` |
| `site-emprego/github/quem-contratou.html` | 10903 | `05837ef5f89d7329` |
| `site-emprego/github/quem-investiu.html` | 23819 | `2e91266b8e946abf` |
| `site-emprego/github/relogio-caged.html` | 3000 | `7ca8cd095e5a4fb0` |
| `site-emprego/github/saidas-fiscais.html` | 9876 | `93192771865e689d` |
| `site-emprego/github/salario-real.html` | 4613 | `a74cffeabdb1dab1` |
| `site-emprego/github/termometro.html` | 3564 | `3f61baa1b6dc7535` |
| `site-emprego/github/llms.txt` | 12724 | `114503bc6c1a9ca5` |
| `site-emprego/github/README.md` | 4738 | `37a6d75b0cfa6d30` |
| `site-emprego/github/atualizar_ibge.py` | 686 | `87cb4a0e050089fa` |
| `listas-empresas/corte-silencioso-2026-12-23.md` | 1360 | `6d2cefdbe693508e` |
| `listas-empresas/corte-silencioso-2026-12-24.md` | 1708 | `ba80152c483b347c` |
| `listas-empresas/corte-silencioso-2026-12-25.md` | 722 | `5d8c82e6332bc5e9` |
| `listas-empresas/corte-silencioso-2026-12-26.md` | 1029 | `3fe671c6961f04d9` |
| `listas-empresas/corte-silencioso-2026-12-27.md` | 916 | `5feff8cd0a3ffe15` |
| `listas-empresas/cron-empresas-diario-corpo-2026-12-18.md` | 18335 | `70e9a080e67c8d21` |
| `listas-empresas/cron-video-sexta-corpo-2026-12-18.md` | 8023 | `8168079993ba03f4` |
| `listas-empresas/decisoes-2026-12-20.md` | 2930 | `6461d30574813d2e` |
| `listas-empresas/empresas.md` | 104639 | `b8873993fd0333ef` |
| `listas-empresas/post-2026-12-12.md` | 1438 | `3a9c12a238719766` |
| `listas-empresas/post-2026-12-13.md` | 1884 | `3eba45f5adce6e4d` |
| `listas-empresas/post-2026-12-14.md` | 1847 | `bd6a76a8c38bcfc8` |
| `listas-empresas/post-2026-12-15.md` | 3415 | `3716dd9846d9a8e1` |
| `scripts-imagens-videos/make_audio_videos_2026-12-16.py` | 2830 | `2ae113f0eecc76ae` |
| `scripts-imagens-videos/make_audio_videos_2026-12-17.py` | 2830 | `3c468d8cb0779445` |
| `scripts-imagens-videos/make_audio_videos_67_2026-12-17.py` | 2842 | `f75513abb787ebd8` |
| `scripts-imagens-videos/make_cesta_img.py` | 3025 | `c08ae2aa3af96b3e` |
| `scripts-imagens-videos/make_comparativo_img.py` | 3061 | `437efcd61fd0cd54` |
| `scripts-imagens-videos/make_custo_empregar_2027.py` | 5872 | `20b2105d25e95ee2` |
| `scripts-imagens-videos/make_empresas_img.py` | 5207 | `8bd90790005e881f` |
| `scripts-imagens-videos/make_empresas_img_2026-12-11.py` | 5605 | `eb3f9b2a2bbebb65` |
| `scripts-imagens-videos/make_empresas_img_2026-12-12.py` | 6440 | `4ed69b9b87a48cf9` |
| `scripts-imagens-videos/make_empresas_img_2026-12-13.py` | 6916 | `6dae1c3e253ba548` |
| `scripts-imagens-videos/make_empresas_img_2026-12-14.py` | 7175 | `974a31bea734eeb0` |
| `scripts-imagens-videos/make_empresas_img_2026-12-15.py` | 7477 | `5d6d043d181b6fad` |
| `scripts-imagens-videos/make_juncao_2partes.py` | 9994 | `00fc758ac646063f` |
| `scripts-imagens-videos/make_juncao_2partes_2026-12-11.py` | 10136 | `107b2d082958cccb` |
| `scripts-imagens-videos/make_juncao_2partes_2026-12-12.py` | 10912 | `d9686641edece7b8` |
| `scripts-imagens-videos/make_juncao_3partes_2026-12-12.py` | 10793 | `ec8ddc1c0198514a` |
| `scripts-imagens-videos/make_juncao_3partes_2026-12-13.py` | 11019 | `bd3822c75db2d350` |
| `scripts-imagens-videos/make_juncao_3partes_2026-12-14.py` | 11093 | `97ec649940774fbb` |
| `scripts-imagens-videos/make_juncao_3partes_2026-12-15.py` | 11219 | `527b5dcdf52dd8e0` |
| `scripts-imagens-videos/make_juncao_rotatividade.py` | 9266 | `baa31273c191c608` |
| `scripts-imagens-videos/make_mangels_post.py` | 2318 | `de38d37b55c79f79` |
| `scripts-imagens-videos/make_moradores_rua_img.py` | 2535 | `caf9d8d5746de535` |
| `scripts-imagens-videos/make_pobreza_img.py` | 4430 | `c9fb296f4da5e6ca` |
| `scripts-imagens-videos/make_resumo_story.py` | 2734 | `18bcc669b5b6e97b` |
| `scripts-imagens-videos/make_resumo_story_2026-12-11.py` | 2835 | `8cee9648cc20493d` |
| `scripts-imagens-videos/make_resumo_story_2026-12-12.py` | 2977 | `579232ea74c59669` |
| `scripts-imagens-videos/make_resumo_story_2026-12-13.py` | 2853 | `94909bf3dd7c9979` |
| `scripts-imagens-videos/make_resumo_story_2026-12-14.py` | 2782 | `7e0118b4e91db266` |
| `scripts-imagens-videos/make_resumo_story_2026-12-15.py` | 2893 | `50aff9e239edc439` |
| `scripts-imagens-videos/make_rotatividade_10anos.py` | 2556 | `bfc1f6ded5534b44` |
| `scripts-imagens-videos/make_rotatividade_img.py` | 3181 | `886399c53b9735b9` |
| `scripts-imagens-videos/make_slides_extras_2026-12-14.py` | 8144 | `3d73ae5bf1c33eb1` |
| `scripts-imagens-videos/make_slides_youtube_2026-12-14.py` | 16801 | `2735e4de4b042863` |
| `scripts-imagens-videos/make_slides_youtube_2026-12-15.py` | 16992 | `c2319b5b0ad72c40` |
| `scripts-imagens-videos/make_slides_youtube_2026-12-16.py` | 18057 | `fa107af0cd9a3832` |
| `scripts-imagens-videos/make_slides_youtube_2026-12-17.py` | 18189 | `0ef000853b035bc2` |
| `scripts-imagens-videos/make_slides_youtube_67_2026-12-17.py` | 18571 | `616b8f38c53e6fb8` |
| `scripts-imagens-videos/make_video_slides_2026-12-12.py` | 9237 | `391ab0f910cc597c` |
| `scripts-imagens-videos/make_video_slides_2026-12-13.py` | 9608 | `5ec714f29fecca32` |
| `scripts-imagens-videos/make_video_slides_2026-12-14.py` | 10602 | `9b2346935a1f3db6` |
| `scripts-imagens-videos/make_video_slides_2026-12-15.py` | 10744 | `ea003dce10d8fc53` |
| `scripts-imagens-videos/make_video_slides_2026-12-16.py` | 12069 | `905721d0810b8938` |
| `scripts-imagens-videos/make_video_slides_2026-12-17.py` | 13389 | `da484581c77c6de1` |
| `scripts-imagens-videos/make_video_slides_67_2026-12-17.py` | 13671 | `14699089a2f2ddfe` |
| `scripts-imagens-videos/make_video_vertical_2026-12-16.py` | 1272 | `0eddfd820bb56fd3` |
| `scripts-imagens-videos/make_video_vertical_2026-12-17.py` | 1292 | `fcdde989e13b5158` |
| `scripts-imagens-videos/make_video_vertical_67_2026-12-17.py` | 1313 | `133bfb621bcb052b` |
| `scripts-imagens-videos/make_video_youtube_2026-12-14.py` | 5725 | `7cf4fbca75339b61` |
| `scripts-imagens-videos/make_video_youtube_2026-12-15.py` | 5641 | `2418006a72e55a94` |
| `scripts-imagens-videos/make_video_youtube_2026-12-16.py` | 5709 | `ebf2d5810cae25cc` |
| `scripts-imagens-videos/make_video_youtube_2026-12-17.py` | 5727 | `cd5b9c1d5287c32a` |
| `scripts-imagens-videos/make_video_youtube_67_2026-12-17.py` | 5749 | `0c29babb43e8525f` |
| `vigia-empresas/vigia.py` | 43449 | `4adacbd73906068a` |
| `vigia-empresas/vigia_regionais.py` | 31450 | `4b36cc44296f88f5` |
| `vigia-empresas/vigia_standalone.py` | 25814 | `309d775601cd6f32` |
| `vigia-empresas/README.md` | 7138 | `61d424ed5d702e9c` |
| `vigia-empresas/INSTRUCOES-WINDOWS.txt` | 2997 | `3da93eb9c7afa80f` |
| `vigia-empresas/TERMOS-REDES-SOCIAIS.txt` | 1614 | `75ba0c812ddd54c3` |
| `vigia-empresas/vigia-actions.yml.exemplo` | 2028 | `05f1330c38971fe0` |
| `continuidade-emprego/atualizar_pagina.py` | 21317 | `daf74869f90a6104` |
| `continuidade-emprego/LEIA-ME-CONTINUIDADE.txt` | 7107 | `903dd2e642f33a06` |
| `continuidade-emprego/PROMPT-PARA-IA.txt` | 3861 | `17f2a3b58651efcd` |
| `continuidade-emprego/exemplo-empresa.json` | 164 | `23e0dcf4f9ea4498` |
| `memorial-neiva-paginas/audios.html` | 232170 | `245922244cb9a9e0` |
| `memorial-neiva-paginas/fotos.html` | 9529 | `9bf72e9aeeff9c10` |
| `memorial-neiva-paginas/index.html` | 5037 | `db1dabf9e9efb47a` |
| `memorial-neiva-paginas/recados.html` | 3976 | `851ace6deeb71016` |
| `memorial-neiva-paginas/videos.html` | 9798 | `c4ccbf5881aa2e43` |
| `backup-automatico/backup.py` | 11733 | `83fcb2bb0aa3f141` |
| `backup-automatico/README.md` | 3847 | `47e92cb1da0bbe19` |
