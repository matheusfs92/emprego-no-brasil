# Backup de 2026-12-20 — Emprego no Brasil + memorial (fontes)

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

## Arquivos desta copia (104)

| Arquivo | Bytes | SHA-256 (inicio) |
|---|---|---|
| `site-emprego/dados.json` | 145466 | `398486277f5e7d55` |
| `site-emprego/artefato-atualizacao-7-paginas-2026-12-16.md` | 3003 | `1f31b8f43a12ccc9` |
| `site-emprego/artefato-atualizacao-bistek-2026-12-17.md` | 2067 | `f5d6b2db8240f12a` |
| `site-emprego/secao-leiloes-bancos-rascunho-2026-12-13.md` | 4655 | `bdc866736d03e95c` |
| `site-emprego/github/calendario-falencias.html` | 7327 | `67cbbd14f9d493fb` |
| `site-emprego/github/comparador.html` | 12065 | `a3a9ae622a85808e` |
| `site-emprego/github/correcoes.html` | 26836 | `dccd95b0c111eb8f` |
| `site-emprego/github/custo-de-vida-e-vagas.html` | 18179 | `c26dde8fdaab3df2` |
| `site-emprego/github/custo-empregar-2027.html` | 6986 | `41d3027de681e4b5` |
| `site-emprego/github/economia.html` | 10702 | `e60655892b860a00` |
| `site-emprego/github/estabelecimentos.html` | 10172 | `ec38197cd7fa8b8c` |
| `site-emprego/github/fontes-busca.html` | 3292 | `28351a6b5f9698b8` |
| `site-emprego/github/importados.html` | 7551 | `abe72fc43bc0fcef` |
| `site-emprego/github/index.html` | 61599 | `42cb4d3c0e4bf70b` |
| `site-emprego/github/mapa-calor.html` | 18115 | `01770a05a76be1d9` |
| `site-emprego/github/painel-scripts.html` | 8369 | `7e8730e2120d8670` |
| `site-emprego/github/promessas.html` | 24344 | `fd6d92de8c2d745c` |
| `site-emprego/github/quem-contratou.html` | 10830 | `6a620cff2151f415` |
| `site-emprego/github/quem-investiu.html` | 21108 | `97428dcf08d10a93` |
| `site-emprego/github/relogio-caged.html` | 3000 | `a0e8903988efbeae` |
| `site-emprego/github/saidas-fiscais.html` | 9876 | `93192771865e689d` |
| `site-emprego/github/salario-real.html` | 4613 | `7d6552bc3963c381` |
| `site-emprego/github/termometro.html` | 3382 | `af349e86ef833c40` |
| `site-emprego/github/llms.txt` | 9161 | `eb0ec4a0e753f518` |
| `site-emprego/github/README.md` | 4738 | `582a19a36f733761` |
| `site-emprego/github/atualizar_ibge.py` | 686 | `87cb4a0e050089fa` |
| `listas-empresas/cron-empresas-diario-corpo-2026-12-18.md` | 17898 | `193a4c0c75d25c1f` |
| `listas-empresas/cron-video-sexta-corpo-2026-12-18.md` | 7408 | `6e8b68b9eaf2a5f7` |
| `listas-empresas/decisoes-2026-12-20.md` | 1611 | `2660af5778a57cd5` |
| `listas-empresas/empresas.md` | 61766 | `440932d3d3d3b3aa` |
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
| `vigia-empresas/vigia.py` | 31443 | `5173b40aefc2d99f` |
| `vigia-empresas/vigia_regionais.py` | 27440 | `d453965e48ff59f8` |
| `vigia-empresas/vigia_standalone.py` | 25509 | `c844b2badc801bc8` |
| `vigia-empresas/README.md` | 5897 | `0f1ac2871884b10f` |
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
