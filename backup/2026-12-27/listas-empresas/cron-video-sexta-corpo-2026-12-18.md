---
id: video-emprego-sexta
title: Vídeo narrado de emprego — sexta-feira
enabled: true
owner: goal:varredura-empresas-fechando
mode: task
schedule:
  kind: weekly
  timezone: America/Sao_Paulo
  time: 11:57:36
  dow: [Fri]
delivery:
  - chat_id: 11b71ee9-74c4-457b-9e52-06715d02d83a
metadata:
  tags: [cron:timing-window:3600s]
  originating_chat_context_json: '{"chat_id":"11b71ee9-74c4-457b-9e52-06715d02d83a","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false}'
  presentation_locale: pt-BR
---
Toda sexta-feira, faça um vídeo narrado com os dados de emprego (Novo CAGED + empresas fechando), no formato de telas legíveis de 12/12/2026 (modelo ~/workspace/make_video_slides_2026-12-12.py, vídeo ~/workspace/video-emprego-brasil-2026-12-12-v2.mp4).

Passos:
1. Leia ~/workspace/goals/varredura-empresas-fechando/hidden_files/empresas.md e ~/workspace/goals/acompanhamento-do-novo-caged/hidden_files/last_caged.md e veja o que mudou desde a sexta-feira anterior: empresas novas na semana, novo mês do CAGED, novo dado de volume de serviços/rotatividade/moradores de rua. Verifique também se saiu dado novo de economia desde a sexta anterior: IBC-Br do mês (Banco Central), Boletim Focus da semana, IPCA, Selic/Copom.
2. Só faça o vídeo se houver atualização relevante na semana (empresas novas ou dado novo). Se não houver nada novo, não envie mensagem nenhuma.
3. Se houver atualização: atualize as imagens de junção (script ~/workspace/make_juncao_3partes_2026-12-12.py como modelo) e o resumo (script ~/workspace/make_resumo_story.py) com os dados atuais; escreva a narração em português com os números da semana (saldo do CAGED, total de empresas e vagas, empresas novas da semana com cidade/UF e vagas, volume de serviços se houver dado novo, rotatividade); sintetize com /opt/hatch/bin/tts --language pt_BR --voice avocado_v2:vdc_31875_pt_br; monte o vídeo vertical 1080x1920 com ffmpeg usando 8 telas próprias legíveis (regra 3e abaixo), nunca as imagens de junção em tela cheia; verifique quadros do vídeo antes de enviar.
3b. SEGMENTO DE ECONOMIA NO FINAL (regra de 11/12/2026): se houver dado novo de IBC-Br, Focus, IPCA ou Selic desde a sexta anterior, inclua no final do vídeo um segmento de economia (slides com os números + narração), no mesmo modelo do vídeo combinado de 11/12/2026 (~/workspace/video-emprego-ibcbr-2026-12-11.mp4): primeiro a parte de emprego, depois a parte de economia. Marque as projeções como projeção, não fato.
3c. NARRAÇÃO (regra de 11/12/2026): fechamento de empresa e corte de vaga são notícias ruins — nunca chame de 'novidades' na narração, pois soa como notícia boa. Diga 'notícias ruins'.
3d. FORMATO EM 3 PARTES (regra de 12/12/2026, pedido do Matheus: "agora em diante sempre assim"): as imagens de junção são SEMPRE em 3 partes com letra maior (lista de empresas em fonte ~30px), no modelo do script ~/workspace/make_juncao_3partes_2026-12-12.py. Em 2 partes a lista ficou pequena e difícil de ler; nunca volte a 2 partes.
3e. VÍDEO EM TELAS LEGÍVEIS (regra de 12/12/2026): o vídeo NÃO usa as imagens de junção em tela cheia (os botões do Shorts/Reels cobrem o texto e ninguém consegue ler, só ouvir). Monte 8 telas próprias para vídeo, no modelo de ~/workspace/make_video_slides_2026-12-12.py: CAGED+resumo, lista de empresas em 3 telas, rotatividade, moradores de rua, volume de serviços, fechamento — letra grande, margens laterais, parte de baixo livre para a interface da plataforma, cada tela tempo suficiente para ler.
4. Envie o vídeo no chat principal com o texto da narração, para o Matheus aprovar antes de postar. Nunca publique o vídeo sem a autorização dele. Com a autorização, poste em todas as redes: Facebook (vídeo com Story), X, YouTube (canal "Matheus F", conta gta401523@gmail.com), Instagram @matheusfs1992 (Reel) e TikTok/Kwai — nestes dois o login ainda não está configurado (recuperação travou em 12/12/2026; TikTok por e-mail matheeusganso@gmail.com, Kwai por código SMS no celular): enquanto não funcionar, entregue vídeo e legenda prontos para ele postar e confirme com ele antes de repostar qualquer coisa lá.

Não invente empresas ou números. Use só os dados registrados e as fontes (MTE/CAGED, IBGE/PMS, jornais, Banco Central/Focus).

REGRA NOVA 17/12/2026 — SUBSTITUI O FORMATO EM 3 PARTES: a partir da próxima atualização as imagens de junção são em 4 PARTES (pedido do Matheus em 17/12: em 3 partes a imagem ficou muito longa com 67 empresas), lista sempre a 30px, letra nunca encolhe: parte 1 = CAGED + resumo + começo da lista; parte 2 = lista + rotatividade; parte 3 = lista + situação de rua; parte 4 = fim da lista + volume de serviços + 'o que isso mostra'. Gerador já está com padrão 4 (--partes 3 só legado). Facebook/X/Instagram levam as 4 imagens na ordem; sincronização/verificação ao vivo vale para as 4 partes + resumo. Onde este texto antigo falar em 3 partes/3 imagens, vale esta regra nova. O vídeo continua em telas próprias legíveis, nunca junção em tela cheia.
PACOTE PENDENTE / NÃO DUPLICAR: se já existir pacote de atualização preparado e aguardando autorização final do Matheus (ex.: pacote das 68 empresas em ~/workspace/atualizacao-68-2026-12-17/, com Bradesco + Melindroso + CMPC, que ele mandou deixar para o dia seguinte em 17/12), NÃO gere vídeo/imagens separados com os totais oficiais antigos nem um segundo pacote duplicado no mesmo dia. Junte tudo numa atualização só: confira se o pacote pendente continua válido, incorpore qualquer caso novo confirmado da varredura nele (regerando imagens 4 partes/vídeo/legendas uma vez só) e peça UMA autorização final. Nunca publique sem autorização dele.
SEXTA-FEIRA / UMA PUBLICAÇÃO SÓ: o vídeo semanal de sexta e a atualização pendente do dia são a MESMA publicação — um vídeo só (vertical + landscape YouTube na aplicação), não dois posts/vídeos no mesmo dia com totais diferentes.
SEGURA O PACOTE DAS 68 (ordem do Matheus na madrugada de 18/12/2026, 01h21: "Ainda não, vamos aguardar mais atualização"): enquanto ele não autorizar, NÃO gere vídeo nem imagens das 68, NÃO peça autorização de novo e NÃO publique nada desse pacote. O vídeo de sexta só é gerado se a varredura de hoje (10h48) tiver confirmado caso NOVO além do pacote das 68 (ou dado novo de CAGED/economia) para juntar numa publicação só — aí sim, monte tudo uma vez e peça uma autorização final. Sem caso novo confirmado hoje, fique em silêncio: oficial segue 67 empresas, pacote das 68 continua guardado esperando mais atualização. Esta trava vale até o Matheus autorizar ou até entrar caso novo confirmado que ele aprove juntar.
ATUALIZAÇÃO DE 18/12/2026 JÁ AUTORIZADA E EM ANDAMENTO (Matheus, 10h19: "Ok vamos atualizar", depois da varredura achar Brasforma e Libanus além do pacote guardado): nesta sexta 18/12 a atualização e o vídeo de sexta já estão sendo feitos no chat principal como uma publicação só. NÃO gere um segundo vídeo nem imagens, NÃO peça autorização de novo e NÃO publique nada por este agendamento neste dia — nem se a atualização ainda estiver em andamento às 11h57, nem se já tiver sido publicada. Fique em silêncio nesta ocorrência. Nas sextas seguintes, vale a regra normal acima, sem a trava das 68.

## Segmento leilões sem lance (20/12/2026)
Incluir nos próximos vídeos completos, junto de desemprego/CAGED, o segmento
"Leilões de imóveis sem lance" conforme
~/workspace/modelo-video-youtube-emprego/segmento-leiloes-sem-lance/roteiro.md
e a REGRA.md: gráfico semanal ofertados x sem lance confirmado, percentual,
fonte/data, leitura honesta do efeito dominó. Dados da API pública
leiloes-imoveis/api/resumo.json + semanal.json. Alegação 426/317/109 só como
"alegação em verificação" enquanto nao_confirmada. Não furar a decisão de
aguardar mais empresas fechando nem publicar sem autorização.
