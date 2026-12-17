# Emprego no Brasil — guia completo dos scripts (para mexer na mão)

Projeto do Matheus Farias (@matheusfs1992). Site: https://matheusfs92.github.io/emprego-no-brasil/
Repositório: https://github.com/matheusfs92/emprego-no-brasil

Este guia foi pedido pelo Matheus em 16/12/2026: *"Deixa tudo documentado para
caso eu ou alguém queira fazer mudança manuais de fácil entendimento"*.
Ele explica, em português simples, o que cada script faz, como rodar na mão,
como ajustar e como aplicar uma atualização. Última revisão: 16/12/2026
(61 empresas, ~18.581 vagas afetadas).

**Onde este guia mora (duas cópias, mesmo conteúdo):**

- No computador da Muse: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md`
- No GitHub do projeto: `scripts/README.md`
  (https://github.com/matheusfs92/emprego-no-brasil/blob/main/scripts/README.md)

Se mudar um, copie para o outro.

---

## 1. A ideia em 1 minuto

O projeto acompanha, **com fonte**, as empresas que estão fechando ou cortando
vagas no Brasil, mais o Novo CAGED e dados de economia/emprego.

O trabalho é dividido assim:

1. **Vigias** (scripts simples, sem IA) olham notícias e dados públicos de
   tempos em tempos. Se acharem algo **novo e relevante**, avisam ("acordam"
   a Muse). Se não houver nada, ficam em silêncio — é assim que economizam
   créditos.
2. **Esteira** prepara o pacote da atualização em **rascunho** (imagens,
   legenda, vídeo curto, checklist), sem tocar em nada oficial.
3. **Uma pessoa (ou a Muse) confirma a fonte**: é verdade? É no Brasil? Já
   está na lista? Quantas vagas a fonte diz? Script nenhum decide isso.
4. **Matheus autoriza.** Só depois disso a atualização é aplicada nos sites e
   postada nas redes.

Regra de ouro: **script prepara e avisa; quem confirma é gente; quem autoriza
postar é o Matheus.**

### Os tipos de caso (não misture)

| Tipo | O que é | Entra no total de empresas? |
|---|---|---|
| `empresa` | Fechamento/corte confirmado, com fonte, no Brasil | **Sim** |
| `estabelecimento` | Café, restaurante, loja pequena que fechou | Não — contagem separada |
| `monitoramento` | Sinal preocupante sem fechamento/demissão em massa confirmado (ex.: salário atrasado, ação caindo) | Não — só acompanha |
| `investimento` | Empresa que investiu/inaugurou/contratou de verdade | Não — vai para "quem investiu" |
| `promessa` | Investimento anunciado, ainda não realizado | Não — vai para "promessas" |
| `regime-emprego` | Mudança de escala/jornada, CLT/PJ, terceirização, intermitente/temporário, home office, banco de horas, adicional ou regime de contratação | Não — **avisar o Matheus explicitamente** se confirmada ou proposta relevante, com fonte; repetida não acorda |

### Onde ficam as coisas

- **Dados oficiais:** `~/workspace/site-emprego/dados.json` (e o `dados.json`
  da raiz do GitHub). É a fonte da verdade: lista completa numerada, totais,
  CAGED, seções temáticas. Quem lê o projeto (inclusive outras IAs) lê daqui,
  com crédito ao Matheus.
- **Registro de empresas (texto):** `~/workspace/goals/varredura-empresas-fechando/hidden_files/empresas.md`
- **Scripts locais:** pastas em `~/workspace/` (vigia-empresas, esteira-automatica etc.)
- **Scripts no GitHub:** pasta `scripts/` (um subdiretório por script) e pasta
  `vigia/` (os vigias que também rodam no GitHub Actions e no Windows).
- **Estado dos vigias** (o que já foi visto, para não avisar duas vezes):
  `~/hooks/state/*-state.json` e arquivos `estado.json` dentro das pastas.
  **Não apague estado sem querer:** sem ele, o vigia pode avisar de novo
  notícia velha — ou, na primeira rodada, ele só "semeia" (guarda o que já
  existe como conhecido) e não avisa nada. Isso é proposital.
- **Logs** (diário do que cada script fez): arquivos `.log` / `.jsonl` nas
  pastas dos scripts. É neles que o resumo do dia se baseia.

---

## 2. Mapa de todos os scripts

Como ler: **o que faz** / **quando roda sozinho** / **como rodar na mão** /
**onde ajustar**. Todos rodam com Python 3. Quase todos usam só a biblioteca
padrão (nada para instalar); as exceções estão marcadas (Pillow para imagens,
ffmpeg para vídeo).

> **Cuidado ao rodar na mão:** sem `--dry-run`/`--test`, muitos vigias gravam
> estado (marcam itens como vistos). Para só espiar, use `--test` ou
> `--dry-run`. Rodar no modo normal consome o aviso: o hook depois não acorda
> por aquele item.

### 2.1 Vigias (procuram notícia/dado novo e avisam)

#### vigia-empresas/vigia.py — o vigia principal
- **Faz:** busca no Google News (RSS público, sem login) fechamentos e cortes
  de vagas no Brasil, compara com a lista conhecida (`dados.json`) e com o que
  já foi visto, e só sinaliza item **novo** relevante. Também sinaliza
  estabelecimento pequeno (separado) e novidade de empresa em monitoramento.
- **Sozinho:** hook `vigia-empresas`, de hora em hora. Também roda no GitHub
  Actions (versão standalone, ver abaixo).
- **Na mão:** `python3 ~/workspace/vigia-empresas/vigia.py --test`
  (mostra o que pegou hoje, sem gravar) · `--dry-run` (modo hook sem gravar) ·
  sem nada (modo hook, grava estado).
- **Arquivos:** estado `~/hooks/state/vigia-empresas-state.json`, log
  `~/workspace/vigia-empresas/vigia.log`.
- **Ajustar:** no topo do arquivo, tudo comentado — `QUERIES` (consultas),
  `ESTAB_QUERIES` (estabelecimentos), `MONITORING` (empresas em
  monitoramento), `STRONG`/`CONTEXT` (termos que indicam caso),
  `EXCLUDE`/`EXCLUDE_CONTEXTO` (ruído conhecido), `FOREIGN` (fora do Brasil).

#### vigia-empresas/vigia_regionais.py — portais regionais (36 fontes)
- **Faz:** complementa o principal cobrindo portais regionais (Vale do
  Sinos/RS e capitais) por 3 rotas públicas: RSS direto de 22 portais,
  API pública de 5 portais WordPress e 9 consultas dirigidas no Google News
  (cidades do Vale + portais bloqueados daqui). Usa os mesmos filtros do
  vigia principal e um filtro próprio de **investimento regional**.
- **Sozinho:** hook `vigia-regionais`, de hora em hora. Também no GitHub Actions.
- **Na mão:** `python3 ~/workspace/vigia-empresas/vigia_regionais.py --test` ·
  `--selftest` (teste dos filtros, sem internet) · `--dry-run`.
- **Arquivos:** estado `~/hooks/state/vigia-regionais-state.json`, log
  `~/workspace/vigia-empresas/vigia-regionais.log`.
- **Ajustar:** `FEEDS`, `WP_FEEDS`, `GN_QUERIES` (fontes/consultas) e
  `INVEST_STRONG`/`INVEST_CONTEXT`/`INVEST_EXCLUDE` (filtro de investimento),
  todos comentados no topo. Portal que dá 403 daqui entra via Google News —
  não tente burlar bloqueio.

#### vigia-empresas/vigia_standalone.py — versão para Windows/GitHub
- **Faz:** o mesmo vigia principal, em arquivo único, para rodar no computador
  do Matheus (Windows) ou no GitHub Actions, sem depender das pastas da Muse.
- **Sozinho:** GitHub Actions (`.github/workflows/vigia.yml`, de hora em hora;
  se houver sinal, abre uma Issue no repositório). No Windows, roda na mão.
- **Na mão:** `python3 vigia_standalone.py --test` · `--dry-run` ·
  `--continuo` (fica rodando). Instruções: `vigia-empresas/INSTRUCOES-WINDOWS.txt`.
- **Arquivos:** ao lado do script — `vigia_estado.json`, `sinais.txt` e, se
  existir, `dados.json` (lista conhecida).
- **Atenção:** é uma cópia dos filtros do `vigia.py`. Mudou filtro num, mude
  no outro (e no `vigia/vigia.py` do GitHub).

#### vigia-leis/vigia_leis.py — leis e normas que mudam o custo de empregar
- **Faz:** vigia CBS/IBS, reoneração da folha, fim da escala 6x1 (EC 141),
  salário mínimo, CIDE-Digital, reforma tributária e, desde 16/12/2026,
  **regime de emprego** (escala/jornada, CLT/PJ/pejotização, terceirização,
  intermitente/temporário, home office, banco de horas, adicional, regime
  de contratação) como sinal separado `regime-emprego`. Mudança confirmada
  ou proposta relevante = **avisar o Matheus explicitamente** com fonte;
  notícia repetida, vaga, concurso e dica não acordam. Nasceu em 16/12/2026
  porque a alíquota da CBS 2027 (10,5%) foi pega pela varredura com IA, não
  por script. O que já é conhecido (baseline) não acorda; percentual novo de
  CBS fura o baseline.
- **Sozinho:** hook `vigia-leis`, a cada 12h.
- **Na mão:** `python3 ~/workspace/vigia-leis/vigia_leis.py --test` ·
  `--test-offline` (sem internet) · `--dry-run`.
- **Arquivos:** estado `~/hooks/state/vigia-leis-state.json`, log
  `~/workspace/vigia-leis/vigia-leis.log`.
- **Ajustar:** `QUERIES` (consultas), `OFFICIAL_FEEDS` (RSS oficiais),
  `TOPICS` (temas), `KNOWN` (baseline do já tratado) e `CBS_KNOWN_PCTS`
  (percentuais já conhecidos). Ao tratar um número novo, adicione ao baseline
  para não acordar de novo.

#### vigia-acoes/vigia_acoes.py — ação de empresa monitorada caindo
- **Faz:** 1x/dia olha o preço das empresas em monitoramento com ação na B3
  (hoje Vulcabras VULC3, Marcopolo POMO4, AgroGalaxy AGXY3) e notícias de
  demissão/fechamento delas. Acorda em queda forte ou notícia nova.
  **Queda de ação sozinha não entra na lista** — é só monitoramento.
- **Sozinho:** hook `vigia-acoes`, 1x/dia. Também no GitHub Actions.
- **Na mão:** `python3 ~/workspace/vigia-acoes/vigia_acoes.py --test` · `--dry-run`.
- **Arquivos:** estado `~/hooks/state/vigia-acoes-state.json`, log
  `~/workspace/vigia-acoes/vigia-acoes.log`.
- **Ajustar:** `EMPRESAS` (nome + ticker, só com ticker conferido),
  `LIMIAR_DIA` (-10% no pregão), `LIMIAR_30D` (-25% em ~30 dias),
  `CARENCIA_DIAS`/`PIORA_PP` (não repetir o mesmo aviso).

#### vigia-risco/vigia_risco.py — empresa grande em risco, antes da demissão
- **Faz:** procura sinais precoces (dívida alta, recuperação judicial,
  atraso de salário, ação caindo forte na notícia, leilão de planta/fábrica)
  nas empresas monitoradas (Vulcabras, Pró-Matre Juazeiro/BA, Marcopolo,
  Bograntex/Boca Grande, Engenharia do Corpo, AgroGalaxy, Grupo Dolly,
  TV Cultura; Medabil já está na lista) e em empresa grande genérica no
  Brasil. Nasceu em 16/12/2026 (item 5 autorizado pelo Matheus). **Sinal
  daqui é monitoramento para confirmação humana — nunca entra direto na
  lista oficial.** Baseline do já conhecido não acorda (Vulcabras -55% em
  12m, Pró-Matre atraso de 5 meses — atraso maior fura o baseline —,
  Medabil leilão/dívida, Engenharia do Corpo RJ concedida, Marcopolo PDV
  sem número, AgroGalaxy RJ/dívida, Grupo Dolly RJ/falência/dívida,
  TV Cultura demissão sem número); empresa já nas 61 também não acorda de
  novo; mesmo evento em vários veículos acorda uma vez só.
- **Sozinho:** hook `vigia-risco`, a cada 12h (registra o sinal na esteira
  ao acordar).
- **Na mão:** `python3 ~/workspace/vigia-risco/vigia_risco.py --test` ·
  `--test-offline` (filtros/baseline, sem internet) · `--simulacao`
  (prova que sinal novo acordaria, sem gravar) · `--dry-run`.
- **Arquivos:** estado `~/hooks/state/vigia-risco-state.json`, log
  `~/workspace/vigia-risco/vigia-risco.log`.
- **Ajustar:** `QUERIES`, `MONITORADAS`, `SINAIS`/`CONTEXT`/`EXCLUDE`,
  `_baseline()`/`KNOWN_PATTERNS` (ao tratar caso novo, some ao baseline),
  `JANELA_DIAS` (7). Limite: manchete genérica sem nome pode ser caso já
  tratado com outro título — a confirmação humana filtra.

#### radar-trabalhista/radar_trabalhista.py — sinais antes da manchete
- **Faz:** procura demissão coletiva, ação trabalhista coletiva e recuperação
  judicial via Google News + RSS de centrais sindicais — sinais que aparecem
  antes ou fora da manchete comum. (Diário Oficial direto bloqueia daqui;
  entra via Google News.)
- **Sozinho:** hook `radar-trabalhista`, a cada 6h.
- **Na mão:** `python3 ~/workspace/radar-trabalhista/radar_trabalhista.py --test` · `--dry-run`.
- **Arquivos:** estado `~/hooks/state/radar-trabalhista-state.json`, log
  `~/workspace/radar-trabalhista/radar-trabalhista.log`.
- **Ajustar:** `QUERIES`, `FEEDS` (RSS sindicais), `STRONG`/`CLEAR` (termos
  coletivos), `EXCLUDE`, `FOREIGN`.

#### vigia-investimentos/vigia_investimentos.py — quem investiu / promessas
- **Faz:** procura investimento, inauguração e contratação no Brasil (com
  consultas dirigidas ao RS/Vale do Sinos). Sinal vai para as páginas
  "quem investiu" ou "promessas" — **nunca para a lista de fechamentos**.
- **Sozinho:** hook `vigia-investimentos`, a cada 12h.
- **Na mão:** `python3 ~/workspace/vigia-investimentos/vigia_investimentos.py --test` · `--dry-run`.
- **Arquivos:** `~/workspace/vigia-investimentos/estado.json`.
- **Ajustar:** `CONSULTAS` e `TERMOS` no topo.

#### vigia-recontratacao/vigia_recontratacao.py — empresa da lista voltando
- **Faz:** procura reabertura/recontratação nas empresas da lista + monitoradas.
  Se uma empresa voltar a contratar, o projeto precisa saber (e corrigir).
- **Sozinho:** hook `vigia-recontratacao`, a cada 12h.
- **Na mão:** `python3 ~/workspace/vigia-recontratacao/vigia_recontratacao.py --test` · `--dry-run`.
- **Arquivos:** estado `~/hooks/state/vigia-recontratacao-state.json`, log
  `~/workspace/vigia-recontratacao/vigia-recontratacao.log`.
- **Ajustar:** `MONITORADAS`, `POSITIVE`/`NEGATIVE`, `GENERIC` (nome genérico
  exige contexto), `CONTEXT`, `FOREIGN`.

#### vigia-indicadores/vigia_indicadores.py — número novo de indicador
- **Faz:** avisa quando sai número novo de Novo CAGED, IPCA, Selic/Copom,
  inflação da Argentina, saídas fiscais ou nascimentos/óbitos (Registro
  Civil), comparando com o que já está no `dados.json`.
- **Sozinho:** hook `vigia-indicadores`, a cada 6h.
- **Na mão:** `python3 ~/workspace/vigia-indicadores/vigia_indicadores.py --test` · `--dry-run`.
- **Arquivos:** estado `~/hooks/state/vigia-indicadores-state.json`, log
  `~/workspace/vigia-indicadores/vigia-indicadores.log`.
- **Ajustar:** `RSS_CUTOFF` (só notícia a partir desta data conta),
  `SUPPRESS_DAYS` (não repetir o mesmo alerta por 7 dias),
  `BASELINE_FALLBACK` (valores conhecidos se o dados.json não abrir).

#### vigia-importados/vigia_importados.py — concorrência dos importados
- **Faz:** procura caso novo de importação/dumping pressionando a indústria
  brasileira (página `importados.html`).
- **Sozinho:** hook `vigia-importados`, a cada 12h.
- **Na mão:** `python3 ~/workspace/vigia-importados/vigia_importados.py --test` · `--dry-run`.
- **Arquivos:** estado `~/hooks/state/vigia-importados-state.json`, log
  `~/workspace/vigia-importados/vigia-importados.log`.
- **Ajustar:** `QUERIES`, `TEMA`, `IMPACTO`, `EXCLUDE`, `JANELA_DIAS`.

#### vigia-comparador-custo/vigia_comparador_custo.py — comparador e custo de vida
- **Faz:** vigia dados novos do comparador Brasil x Argentina x México e do
  custo de vida (cesta DIEESE, aluguel FipeZAP).
- **Sozinho:** hook `vigia-comparador-custo`, a cada 12h.
- **Na mão:** `python3 ~/workspace/vigia-comparador-custo/vigia_comparador_custo.py --test` · `--dry-run`.
- **Arquivos:** `~/workspace/vigia-comparador-custo/estado.json`.
- **Ajustar:** `CONSULTAS`, `PALAVRAS_SINAL`, `APIS`.

#### coletor-vagas/coletor_vagas.py — vagas de indústria/ofício na região
- **Faz:** coleta sinais de vagas (indústria/ofício) em São Leopoldo e Vale do
  Sinos, para a página de custo de vida e vagas.
- **Sozinho:** hook `coletor-vagas`, 1x/dia.
- **Na mão:** `python3 ~/workspace/coletor-vagas/coletor_vagas.py --test` · `--dry-run`.
- **Arquivos:** `~/workspace/coletor-vagas/estado.json`.
- **Ajustar:** `CIDADES`, `TERMOS`, `FONTES_PADRAO`.

#### termometro-emprego/termometro.py — termômetro do emprego (0 a 100)
- **Faz:** calcula o índice do projeto (não é índice oficial) a partir do
  `dados.json`, com conta simples e pública. Avisa se mudar.
- **Sozinho:** hook `termometro-emprego`, a cada 12h.
- **Na mão:** `python3 ~/workspace/termometro-emprego/termometro.py --test` · `--dry-run`.
- **Arquivos:** `~/workspace/termometro-emprego/termometro_estado.json`.
- **Ajustar:** as faixas dos componentes estão no próprio arquivo, comentadas.
  Mudou a conta, explique no site — o termômetro tem que ser conferível.

#### calendario-falencias/calendario_falencias.py — datas que vencem
- **Faz:** avisa se alguma data do calendário de falências (no `dados.json`)
  estiver a 7 dias ou menos, ou tiver vencido há até 3 dias sem aviso.
- **Sozinho:** hook `calendario-falencias`, 1x/dia.
- **Na mão:** `python3 ~/workspace/calendario-falencias/calendario_falencias.py --dry-run`.
- **Arquivos:** `~/workspace/calendario-falencias/estado.json`. As datas em si
  ficam no campo `calendario_falencias` do `dados.json`.

### 2.2 Esteira (prepara a atualização em rascunho)

#### esteira-automatica/esteira.py — "script prepara tudo, você só confirma"
- **Faz:** quando um vigia sinaliza, registra o sinal (sem duplicar) e prepara
  o **pacote completo em rascunho**: entrada para o `dados.json`/registro de
  empresas **sem tocar no oficial**, imagens em 4 partes + resumo, legenda
  Facebook + X (≤280 caracteres), vídeo curto, fonte arquivada, checklist de
  confirmação e roteiro de aplicação.
- **Sozinho:** os hooks dos vigias chamam `registrar-sinal` automaticamente
  quando acordam. O `preparar` é rodado depois da confirmação da fonte.
- **Na mão:**
  ```bash
  cd ~/workspace/esteira-automatica
  # registrar um sinal bruto (JSON do vigia na entrada):
  python3 esteira.py registrar-sinal --origem vigia-empresas < saida-do-vigia.json
  # preparar o pacote depois de confirmar a fonte na matéria:
  python3 esteira.py preparar --empresa "Empresa X" --cidade-uf "Cidade/UF" \
    --categoria "Cortando vagas / demitindo" --vagas 120 \
    --fonte "https://link-da-materia" --data 2026-12-16 \
    --quem script-vigia --detalhe "o que a fonte diz"
  ```
  Vagas não informadas: `--vagas "não informado"`. Fora da lista:
  `--tipo-caso monitoramento|promessa|investimento|estabelecimento`.
  Testar com caso já conhecido sem tocar no oficial: `--simulacao-conhecido`.
- **Arquivos:** rascunhos em `esteira-automatica/rascunhos/<data>-<empresa>/`,
  sinais já vistos em `esteira-automatica/sinais-vistos.json`.
- **Validações que barram erro:** duplicado empresa+cidade, caso fora do
  Brasil, estabelecimento na lista errada, vagas estimadas sem fonte, fonte
  ausente/inválida e imagem fora do padrão visual (teste visual do gerador,
  acima). Se barrar, leia o motivo — não force.
- **Ajustar:** `CATEGORIAS` e `TIPOS_CASO` no topo (não invente categoria nova
  sem mudar site e dados juntos).

#### esteira-automatica/testes.py — testes de regressão (41 testes)
- **Faz:** roda os casos reais de erro/limite de 15–16/12/2026 contra os
  vigias e a esteira, sem internet. Se algo quebrar, ele falha alto.
- **Na mão:** `python3 ~/workspace/esteira-automatica/testes.py`
  (com internet: `--com-rede`). **Rode depois de qualquer mudança em filtro,
  consulta ou regra.** Tem que terminar com `41/41 testes passaram` (ou mais,
  se você adicionar teste novo).

#### esteira-automatica/correcoes.md — o diário de erros que viraram regra
- Todo erro de script (falso positivo, notícia reciclada, categoria errada)
  vira regra/filtro novo testado **no mesmo dia** e registrado aqui.
  Ver seção 5 deste guia.

### 2.3 Geradores (imagens, legenda, vídeo, páginas)

#### gerador-imagens/gerar_imagens.py — imagens em 4 partes + resumo
- **Faz:** gera direto do `dados.json` as 4 partes da junção CAGED+empresas e
  o resumo de Story. Lista completa e numerada, **sempre em 4 partes (desde 17/12/2026; em 3 ficava muito longa), lista
  sempre em 30px** (item longo quebra de linha, nunca encolhe a fonte).
  Avisa se total/numeração/gráfico por estado não baterem. Não altera dados,
  não publica. Precisa de Pillow (`pip install Pillow`).
- **Na mão:** `python3 ~/workspace/gerador-imagens/gerar_imagens.py --dados ~/workspace/site-emprego/dados.json --saida pasta-de-saida`
- **Ajustar:** constantes comentadas no topo (`TAM_LISTA = 30` é regra do
  Matheus — não diminua). Formato padrão completo no README da pasta.
- **Teste visual automático (16/12/2026):** antes de salvar, o gerador
  confere parâmetros do padrão (1200px, lista 30px, linha 46px), o registro
  de cada texto desenhado (fonte real usada, largura, limite da caixa —
  overflow e fonte abaixo de 23px barram), dimensões/bordas/conteúdo nos
  pixels e grava metadados no PNG (`tam_lista_px=30`,
  `validacao_visual=aprovada-v1`). Fora do padrão = **barrado, nenhum PNG
  sai**, sem flag para pular. Conferir pasta já gerada:
  `python3 ~/workspace/gerador-imagens/gerar_imagens.py --validar pasta`
  (0 = ok, 1 = fora do padrão; PNG antigo sem metadados barra — regenere).
  A esteira roda esse `--validar` e barra o pacote inteiro se falhar
  (`etapas.json` → `validacao_visual`). Limite honesto: a fonte é conferida
  no desenho + metadados, não medida no PNG pronto (não é confiável).
  Evidências em `gerador-imagens/teste-visual-2026-12-16/RELATORIO.md`.

#### legenda-automatica/legenda.py — legenda Facebook + X
- **Faz:** monta a legenda completa do Facebook e a versão curta do X
  (máximo 280 caracteres — a conta do Matheus não tem Plus), a partir do
  `dados.json`. Fecha com a pergunta para comentários.
- **Na mão:** `python3 ~/workspace/legenda-automatica/legenda.py` (opções:
  `--empresa`, `--novas`, `--total`, `--vagas`, `--saida`).
- **Ajustar:** `LIMITE_X`, `LINK`, `PERGUNTA` no topo. Fechamento/corte é
  **notícia ruim** — nunca escreva "novidade" como se fosse coisa boa.

#### video-curto-diario/video_curto.py — vídeo curto narrado
- **Faz:** se entrou empresa nova desde o último vídeo, gera vídeo vertical
  curto narrado (pt-BR). Sem caso novo, não gera nada. Precisa de ffmpeg e do
  TTS da Muse (voz `avocado_v2:vdc_31875_pt_br`) — fora da Muse, o roteiro
  em texto ainda sai, mas a narração não.
- **Na mão:** `python3 ~/workspace/video-curto-diario/video_curto.py --teste`
  (exemplo com a última empresa, sem marcar estado).
- **Arquivos:** `~/workspace/video-curto-diario/estado.json` (último caso já
  virado vídeo). Não apague, senão gera vídeo repetido.

#### site-emprego-paginas/gerar_paginas_novas.py — páginas temáticas novas
- **Faz:** gera do `dados.json` as páginas mapa de calor, relógio do CAGED,
  termômetro, quem contratou, salário real, busca de fontes e calendário de
  falências. Sem dado confiável, escreve isso — nunca inventa número.
- **Na mão:** `python3 ~/workspace/site-emprego-paginas/gerar_paginas_novas.py`

#### site-emprego-paginas/dividir_paginas.py — site dividido em páginas
- **Faz:** divide o site em página principal leve + páginas temáticas.
  **Atualização nova entra na página do tema, nunca de volta na principal.**
- **Na mão:** `python3 ~/workspace/site-emprego-paginas/dividir_paginas.py`
  (opções `--pasta`, `--dados`). Depois, verifique ao vivo com cache-bust.

#### mapa-linha-tempo/gerar_mapa_linha_tempo.py — mapa + linha do tempo
- **Faz:** gera o mapa das empresas e a linha do tempo a partir do `dados.json`.
- **Na mão:** `python3 ~/workspace/mapa-linha-tempo/gerar_mapa_linha_tempo.py`
  (opções `--dados`, `--index`, `--snippet`, `--sem-index`).
- **Ajustar:** `COORDENADAS`/`COORD_POR_N` (cidade nova pode precisar de
  coordenada nova; empresa nacional fica fora do mapa, em "casos nacionais").

### 2.4 Apoio (fontes, links, backup, contador, espelho, curtidas)

#### arquivo-fontes/arquivar_fontes.py — cópia guardada de cada fonte
- **Faz:** baixa a matéria de cada fonte citada e guarda cópia em
  `arquivo-fontes/copias/` + índice `arquivo-fontes/indice.json`. Se a matéria
  sair do ar, a prova continua guardada. **Caso novo entra com fonte arquivada
  no mesmo dia.**
- **Na mão:** `python3 ~/workspace/arquivo-fontes/arquivar_fontes.py --empresa "Nome" --cidade "Cidade/UF" --url "https://..."` (ou sem argumentos para arquivar o que falta; `--forcar` refaz).

#### conferidor-links/conferidor.py — link quebrado, vídeo velho e imagem velha no site
- **Faz:** testa os links dos dois sites (emprego + memorial), confere se o
  vídeo do YouTube no site é o mais recente do canal e, desde 17/12/2026
  (bug das 61 vs 62 que o Matheus pegou), baixa ao vivo as imagens 3
  partes + resumo e compara hash/tamanho com o pacote atual, confere
  capa/texto/data do vídeo ("pendente" = erro) e barra texto velho de
  total/vagas/data nas seções principais. Só acorda com link **interno**
  quebrado novo, vídeo desatualizado ou atualização divergente. Link
  externo quebrado é só relatório. Divergência barra dizer "atualizado":
  `python3 ~/workspace/conferidor-links/conferidor.py --so-atualizacao --humano`
  sai 1 se algo estiver velho.
- **Sozinho:** hook `conferidor-links` de hora em hora, mas confere de verdade
  1x/dia depois das 06:00 (nas outras horas sai em silêncio).
- **Na mão:** `python3 ~/workspace/conferidor-links/conferidor.py --humano`
- **Arquivos:** estado `~/hooks/state/conferidor-links.json`, log
  `~/workspace/conferidor-links/log.jsonl`.

#### backup-automatico/backup.py — backup semanal no GitHub
- **Faz:** copia dados, listas, scripts e páginas para `backup/AAAA-MM-DD/` no
  repositório público. Recusa arquivo com cara de segredo (token/chave).
- **Sozinho:** cron `backup-semanal-emprego`, domingo ~10:48.
- **Na mão:** `python3 ~/workspace/backup-automatico/backup.py --dry-run`
  (mostra o que faria) · sem `--dry-run` publica o backup.

#### contador-scripts/registrar.py + resumo_dia.py — quem pegou cada caso
- **Faz:** `registrar.py` anota em `acertos.md` quem detectou cada caso novo
  (script, IA, Matheus) e mostra a taxa real dos scripts. `resumo_dia.py` lê
  os logs do dia e monta o rascunho factual do resumo das 18:33.
  **Nunca credite um script com o que ele não fez.**
- **Na mão:**
  ```bash
  python3 ~/workspace/contador-scripts/registrar.py --caso "Empresa (Cidade/UF)" --quem script-vigia --data 2026-12-16 --obs "como pegou"
  python3 ~/workspace/contador-scripts/registrar.py --taxa
  python3 ~/workspace/contador-scripts/resumo_dia.py
  ```
- **Sozinho:** cron `resumo-scripts-dia`, todo dia ~18:33 (mesmo sem novidade).

#### espelho-x-facebook/espelho.py — post novo do X preparado para o Facebook
- **Faz:** descobre post/repost novo de @matheusfs1992 em fontes públicas e
  prepara **só o mais recente** (print fiel com avatar real + legenda + mídia)
  em `~/workspace/x-fb-AAAA-MM-DD/`. **Nunca publica** — quem publica é a Muse
  depois da autorização do Matheus. Fonte bloqueada entra em cache
  (`fontes-mortas.json`) e só é tentada de novo depois do tempo de espera.
  Se nenhuma fonte responder: "inconclusivo" (não quer dizer "sem novidade").
- **Sozinho:** hook `espelho-x-facebook`, de hora em hora. A leitura logada de
  verdade é feita pelos crons `x-para-facebook-diario` (~09:24) e
  `x-para-facebook-tarde` (~17:38).
- **Na mão:** `python3 ~/workspace/espelho-x-facebook/espelho.py --test` ·
  `--dry-run` · `--forcar` (ignora cache) · `--id ID` (prepara um post conhecido).
- **Arquivos:** `estado.json`, `denylist.json` (posts já publicados no Facebook
  que nunca voltam), `fontes-mortas.json`, `espelho.log.jsonl`.
- **Ajustar:** `FONTES_PADRAO`/`TTL_FALHA` no topo, ou `config.json` com a
  chave `fontes`. Print genérico com bolinha no lugar da foto é proibido:
  se o avatar real não baixar, o preparo aborta.

#### curtidas-comentarios/coletor.py — curtidas e comentários
- **Faz:** coleta (só leitura) comentários e curtidas novos no Facebook e
  Instagram pelos conectores oficiais. X e YouTube precisam de leitura logada
  e ficam marcados como não verificados — nunca inventados.
- **Sozinho:** hook `curtidas-comentarios` a cada 6h (comentários) + cron
  `curtidas-x-facebook-diario` ~10:11 (relatório de curtidas) + cron
  `comentarios-diario` ~19:51.
- **Na mão:** `python3 ~/workspace/curtidas-comentarios/coletor.py --comentarios --dry-run` · `--curtidas`.
- **Arquivos:** `estado.json`, `config.json`, `resumo.txt` na pasta.
- **Regra:** nunca curtir/descurtir/responder/repostar por conta própria.

#### continuidade-emprego/atualizar_pagina.py — atualizar sem a Muse
- **Faz:** atualiza `dados.json` + `index.html` com empresa nova, com backup
  automático, bloqueio de duplicado e checklist no final. Aceita JSON pronto,
  IA local (Ollama) ou dados digitados. É o plano de emergência — ver seção 7.
- **Na mão:** `python3 atualizar_pagina.py --simular` primeiro; depois sem
  `--simular`. Guia completo: `continuidade-emprego/LEIA-ME-CONTINUIDADE.txt`.

#### atualizar_ibge.py (raiz do GitHub) — IBGE automático
- **Faz:** atualiza o `ibge.json` do repositório sozinho, via GitHub Actions
  (`.github/workflows/ibge.yml`, segundas). É o único dado que se atualiza
  sem gente. Não mexa sem necessidade.

### 2.5 Hooks (o relógio dos vigias)

Hook = scriptzinho em `~/hooks/scripts/*.sh` que roda o vigia Python de tempos
em tempos e decide: **silêncio** (nada novo, não gasta crédito) ou **acordar**
a Muse com o sinal. Quando acordam, os hooks de empresa/investimento/leis/
ações/radar/recontratação/regionais também registram o sinal na esteira
automaticamente.

| Hook | De quanto em quanto | Roda o quê |
|---|---|---|
| vigia-empresas | 1h | vigia-empresas/vigia.py |
| vigia-regionais | 1h | vigia-empresas/vigia_regionais.py |
| espelho-x-facebook | 1h | espelho-x-facebook/espelho.py |
| conferidor-links | 1h (confere 1x/dia, após 06:00) | conferidor-links/conferidor.py |
| vigia-indicadores | 6h | vigia-indicadores/vigia_indicadores.py |
| radar-trabalhista | 6h | radar-trabalhista/radar_trabalhista.py |
| curtidas-comentarios | 6h | curtidas-comentarios/coletor.py |
| vigia-leis | 12h | vigia-leis/vigia_leis.py |
| vigia-risco | 12h | vigia-risco/vigia_risco.py |
| vigia-investimentos | 12h | vigia-investimentos/vigia_investimentos.py |
| vigia-recontratacao | 12h | vigia-recontratacao/vigia_recontratacao.py |
| vigia-importados | 12h | vigia-importados/vigia_importados.py |
| vigia-comparador-custo | 12h | vigia-comparador-custo/vigia_comparador_custo.py |
| termometro-emprego | 12h | termometro-emprego/termometro.py |
| vigia-acoes | 1x/dia | vigia-acoes/vigia_acoes.py |
| coletor-vagas | 1x/dia | coletor-vagas/coletor_vagas.py |
| calendario-falencias | 1x/dia | calendario-falencias/calendario_falencias.py |

Para testar um hook sem acordar ninguém, rode o script Python dele com
`--dry-run`/`--test` (comandos na seção 2.1). Para mudar a frequência ou
desligar um hook, peça à Muse (ferramenta de hooks) — não edite o `.sh` na
mão sem testar depois, porque um erro nele silencia o vigia inteiro.

No GitHub, o equivalente é `.github/workflows/vigia.yml` (de hora em hora,
abre Issue se houver sinal) e `.github/workflows/ibge.yml` (segundas).

### 2.6 Crons (tarefas com hora marcada, feitas pela Muse)

Cron = tarefa agendada que acorda a Muse com instruções. Os do projeto:

| Cron | Quando (aprox.) | O que faz |
|---|---|---|
| caged-diario | todo dia ~09:15 | acompanha o Novo CAGED |
| x-para-facebook-diario | todo dia ~09:24 | leitura logada do X → prepara Facebook |
| curtidas-x-facebook-diario | todo dia ~10:11 | relatório de curtidas X/Facebook |
| empresas-fechando-diario | todo dia ~10:48 | varredura diária com IA (paralela aos vigias) |
| x-para-facebook-tarde | todo dia ~17:38 | leitura logada do X (fim de tarde) |
| resumo-scripts-dia | todo dia ~18:33 | resumo do dia dos scripts/projeto |
| comentarios-diario | todo dia ~19:51 | comentários nas publicações |
| video-emprego-sexta | sexta ~11:57 | vídeo narrado da semana (se houver atualização) |
| backup-semanal-emprego | domingo ~10:48 | backup do projeto + memorial |

A varredura diária com IA continua existindo porque vigia nenhum pega tudo
(portal pequeno fora do Google News, post só em rede social). Script e IA se
complementam; o contador de acertos mede quem pegou o quê.

---

## 3. Como adicionar coisas (passo a passo)

### 3.1 Empresa nova na lista
Não adicione na mão direto no oficial. O caminho certo:

1. Confirme a fonte (matéria aberta, lida): empresa, cidade/UF, o que
   aconteceu, quantas vagas **a fonte diz** (sem número = "não informado").
2. Confira se já não está na lista (procure o nome no site/`dados.json`;
   mesma empresa + mesma cidade entra uma vez só).
3. Rode a esteira `preparar` (comando na seção 2.2). Ela barra duplicado,
   estrangeiro, estabelecimento na lista errada e vaga inventada.
4. Leia o `checklist-confirmacao.md` do rascunho e confirme item por item.
5. **Peça autorização ao Matheus.** Só com o sim dele, aplique (seção 6).

### 3.2 Empresa em monitoramento
1. Adicione o nome (minúsculo, sem acento também vale) em `MONITORING` no
   `vigia-empresas/vigia.py` **e** no `vigia_standalone.py`.
2. Se tiver ação na B3 com ticker conferido, adicione em `EMPRESAS` no
   `vigia-acoes/vigia_acoes.py`.
3. Adicione em `MONITORADAS` no `vigia-recontratacao/vigia_recontratacao.py`.
4. Rode `python3 ~/workspace/esteira-automatica/testes.py` e um `--test` dos
   vigias mexidos. Monitoramento **não** entra no total nem nas vagas.

### 3.3 Consulta nova num vigia (setor/cidade que escapou)
1. Ache a lista `QUERIES`/`CONSULTAS` no topo do vigia (está comentada).
2. Adicione a consulta no mesmo formato das outras.
3. Rode o vigia com `--test` e leia o que voltou: se vier muito ruído,
   ajuste a consulta ou adicione termo em `EXCLUDE`/`EXCLUDE_CONTEXTO`.
4. Rode os testes da esteira. Registre em `correcoes.md` se foi correção de
   um caso que escapou (seção 5).

### 3.4 Fonte nova no vigia de regionais
1. Portal com RSS: adicione `(nome, url do feed)` em `FEEDS`.
   Portal WordPress: teste se `.../wp-json/wp/v2/posts` responde sem login e
   adicione em `WP_FEEDS`. Portal bloqueado daqui: adicione consulta
   `site:dominio ...` em `GN_QUERIES` (Google News alcança; não burle bloqueio).
2. Rode `vigia_regionais.py --test` e `--selftest`.
3. Fonte que falha sempre não quebra nada (erro é tolerado), mas não deixe
   fonte morta fingindo cobertura: anote no comentário ao lado dela.

### 3.5 Número/baseline novo (lei, indicador, percentual)
Quando um número novo for tratado e entrar no site (ex.: alíquota nova de
CBS), adicione-o ao baseline do vigia correspondente (`KNOWN`/`CBS_KNOWN_PCTS`
no vigia-leis; o próprio `dados.json` atualizado serve de baseline para o
vigia-indicadores). Sem isso, o vigia acorda de novo pelo mesmo número.

---

## 4. Como testar qualquer mudança

```bash
# 1) testes de regressão (obrigatório depois de mexer em filtro/regra)
python3 ~/workspace/esteira-automatica/testes.py

# 2) vigia mexido, sem gravar estado
python3 ~/workspace/vigia-empresas/vigia.py --test
python3 ~/workspace/vigia-empresas/vigia_regionais.py --selftest

# 3) imagens geradas de verdade e olhadas (não confie só no "gerou")
python3 ~/workspace/gerador-imagens/gerar_imagens.py --dados ~/workspace/site-emprego/dados.json --saida /tmp/imagens-teste
```

Teste que passa não dispensa olhar o resultado: abra a imagem, leia a
legenda, confira o total. O Matheus confere ao vivo — chegue antes dele.

---

## 5. Errou? Falso positivo vira regra (no mesmo dia)

Regra do Matheus (16/12/2026): todo erro de script vira regra/filtro novo
testado no mesmo dia. Nada de só descartar o sinal e seguir.

1. **Entenda o erro:** era falso positivo? Notícia reciclada? Categoria
   errada? Caso que era monitoramento/promessa e não lista? Duplicado?
2. **Corrija no lugar certo:** termo em `EXCLUDE`/`EXCLUDE_CONTEXTO`, consulta
   ajustada, baseline atualizado, tipo de caso corrigido — no vigia **e** nas
   cópias dele (`vigia_standalone.py`, GitHub `vigia/`).
3. **Adicione um teste** em `esteira-automatica/testes.py` com a manchete real
   que errou, para o erro nunca voltar calado.
4. **Rode** `python3 ~/workspace/esteira-automatica/testes.py` — tudo verde.
5. **Registre** uma linha em `esteira-automatica/correcoes.md`, no formato:
   `- AAAA-MM-DD | caso | erro | correção aplicada (arquivo/filtro) | teste`
6. **Publique** a correção no GitHub (seção 6.3) para as cópias não divergirem.
7. Se o erro foi um caso que o vigia **não pegou**, registre também no
   contador quem pegou de verdade:
   `python3 ~/workspace/contador-scripts/registrar.py --caso "..." --quem ia --obs "..."`

Exemplos reais já registrados: "PM" (Polícia Militar) casando com investimento;
manchete reciclada do Grupo Mateus parecendo caso novo; Michigan (promessa,
não investimento); Hospital Pró-Matre (monitoramento, não lista); CBS 10,5%
(buraco de cobertura que criou o vigia-leis).

---

## 6. Aplicar uma atualização aprovada (passo a passo)

Só depois de: fonte confirmada + checklist do rascunho conferido +
**autorização do Matheus**. O roteiro gerado pela esteira
(`rascunhos/<data>-<empresa>/roteiro-aplicacao.md`) é a versão específica do
caso; o resumo geral é este:

1. **Dados oficiais:** aplique a entrada no `dados.json`
   (`~/workspace/site-emprego/dados.json`): empresa numerada no fim da lista,
   `total_empresas` +1, `vagas_afetadas_aprox` somando só o que a fonte diz,
   `empresas_por_estado` somando o total (empresa nacional = "Casos
   nacionais", nunca "Brasil" como estado), `atualizado_em` = hoje, fonte
   registrada. Atualize também o registro `empresas.md`.
2. **Fonte arquivada:** `arquivo-fontes/arquivar_fontes.py` com a URL da matéria.
3. **Imagens e legenda:** gerador de imagens (4 partes + resumo) e legenda
   automática — use os scripts, não faça na mão. Confira as imagens abertas:
   lista completa, 30px, total novo.
4. **Vídeo:** vídeo curto do caso novo; na atualização completa, vídeo
   vertical (Shorts/Reels/TikTok) e deitado 1920x1080 (YouTube). Nunca imagem
   da junção em tela cheia no vídeo (a interface cobre o texto).
5. **Sites em sincronia:** site da Muse e site do GitHub com os mesmos dados,
   imagens, data, totais, gráfico por estado e vídeo mais recente do canal.
   Atualização de tema entra na página do tema, não na principal.
6. **Publicar no GitHub** (ver 6.3) e **verificar ao vivo** (ver 6.4).
7. **Postar** (só com autorização): Facebook (texto completo + 3 imagens na
   ordem; Story só se tiver vídeo), X (legenda ≤280), Instagram (carrossel +
   Reel), YouTube (deitado). TikTok/Kwai: o Matheus posta (login não está
   resolvido) — entregue vídeo vertical + legenda para ele.
8. **Fechar o ciclo:** post promocional do projeto entra na `denylist.json`
   do espelho (para não voltar como "post novo"), caso registrado no contador
   de acertos, e resumo mostrado ao Matheus com links que furam o cache.

### 6.3 Publicar arquivo no GitHub (pelo helper da Muse)

O token do GitHub fica no cofre da Muse; o helper usa sem mostrar:

```bash
# ler (conferir antes de mudar)
python3 ~/workspace/custom-connectors/custom.github/bin/github.py get /repos/matheusfs92/emprego-no-brasil/contents/scripts/README.md

# publicar/atualizar um arquivo (cria ou substitui, com mensagem)
python3 ~/workspace/custom-connectors/custom.github/bin/github.py put-file \
  matheusfs92/emprego-no-brasil scripts/README.md \
  ~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md "Documentação completa dos scripts"
```

Sem a Muse, o caminho é o site do GitHub (editar arquivo → Commit changes)
ou `git add`/`git commit`/`git push` — ver guia de continuidade (seção 7).

### 6.4 Verificar ao vivo (regra cobrada em 14/12/2026)

Nunca diga "atualizou" sem ver o número novo na página ao vivo. O celular
guarda versão velha (cache), então use link com data no fim:

```bash
curl -s -o /dev/null -w "%{http_code}\n" "https://matheusfs92.github.io/emprego-no-brasil/?v=AAAAMMDD"
curl -s "https://matheusfs92.github.io/emprego-no-brasil/dados.json?v=AAAAMMDD" | head -c 500
```

Confira, nos **dois** sites: imagens novas (4 partes + resumo, com
`?v=AAAAMMDD` no `index.html`), data de hoje, total novo, gráfico por estado
somando o total, `dados.json` com total/data certos, vídeo do site igual ao
mais recente do canal e a página temática certa atualizada. Erro que já
aconteceu duas vezes: headline nova com imagem/vídeo velho. Confira o todo,
não só o pedaço que você mexeu. Entregue ao Matheus o link com `?v=`.

---

## 7. Emergência / continuidade (sem a Muse)

Se um dia o Matheus perder a Muse, o projeto continua: site e dados vivem no
GitHub dele, de graça. O pacote está em `continuidade/` no repositório e em
`~/workspace/continuidade-emprego/`:

- `LEIA-ME-CONTINUIDADE.txt` — guia passo a passo para atualizar na mão
- `PROMPT-PARA-IA.txt` — texto pronto para colar em qualquer IA
- `atualizar_pagina.py` — script que atualiza dados + página (com backup)
- `exemplo-empresa.json` — formato de entrada do script

E este guia (`scripts/README.md` no GitHub) é o mapa dos scripts. Comece por
ele, depois pelo guia de continuidade. O vigia do GitHub Actions continua
abrindo Issue quando aparecer sinal novo, mesmo sem ninguém olhando.

---

## 8. O que NUNCA fazer

- **Nunca inventar número** (vagas, total, percentual, data). Sem número na
  fonte = "não informado". Sem dado confiável, escreva que não há.
- **Nunca postar sem autorização do Matheus** — nem atualização, nem repost
  X→Facebook, nem vídeo. Script nenhum posta sozinho; se um dia postar, é bug.
- **Nunca duplicar empresa** (mesma empresa + mesma cidade = uma vez só) e
  nunca deixar empresa de fora da lista completa (nada de "destaques").
- **Nunca expor token/segredo**: não fotografar, não colar em chat, não
  colocar em arquivo do repositório público. O backup recusa segredo; você também.
- **Nunca encolher a fonte da lista** das imagens (30px sempre; item longo
  quebra de linha) nem voltar para 2 partes.
- **Nunca chamar notícia ruim de "novidade"**: fechamento e corte são
  notícias ruins/más notícias, na legenda, no vídeo e no post.
- **Nunca misturar as contagens:** estabelecimento pequeno fora do total de
  empresas e das vagas; monitoramento/promessa/investimento fora do total.
- **Nunca dizer "atualizou" sem verificar ao vivo** nos dois sites, com
  link que fura o cache (seção 6.4).
- **Nunca creditar script com o que ele não fez** (nem a IA com o que o
  script fez). O contador de acertos é honesto ou não serve para nada.
- **Nunca burlar bloqueio** de site/portal: fonte que bloqueia entra por rota
  pública (Google News, RSS, API pública) ou fica de fora, anotado.
- **Nunca apagar estado/log** dos vigias sem saber o efeito (aviso repetido
  ou silêncio indevido). Na dúvida, copie antes.

---

Dados: Emprego no Brasil, de Matheus Farias (@matheusfs1992) —
https://matheusfs92.github.io/emprego-no-brasil/

### painel-scripts/gerar_paginas.py — painel, correções, promessas com prazo e CSVs (16/12/2026)
- **Faz:** gera `painel-scripts.html` (última rodada de cada vigia dos logs
  reais, contador de acertos, estimativa de tokens evitados rotulada,
  sinais de hoje com botão "acordar a Muse" que copia o texto pronto —
  não há link direto garantido do site para a conversa), `correcoes.html`
  (de `esteira-automatica/correcoes.md`), `promessas.html` com coluna de
  prazo e alerta 30/60/90 dias, e `dados-csv/*.csv` (empresas,
  quem-investiu, promessas, estabelecimentos) a partir de `dados.json`.
- **Sozinho:** o cron `resumo-scripts-dia` (18:33) regenera e publica todo
  dia; havendo sinal pendente, o resumo vem com botão de um toque para o
  Matheus, e promessa vencendo em até 90 dias é citada no resumo.
- **Na mão:** `python3 ~/workspace/painel-scripts/gerar_paginas.py`, depois
  publicar os arquivos gerados no GitHub (put-file) e verificar ao vivo.
- **Prazos:** em `dados.json: arquivo_promessas.casos[].prazo`, só quando a
  promessa/fonte documenta; sem prazo confiável, `data` é null e o texto
  diz isso. Nunca inventar prazo.

---

## Fábrica de Scripts (16/12/2026, pedido do Matheus: "Tudo no git")

Repositório público separado, para ele ou qualquer pessoa criar script sem a Muse:
https://github.com/matheusfs92/fabrica-de-scripts
Página: https://matheusfs92.github.io/fabrica-de-scripts/

Tem modelos Python comentados (vigia de notícias, vigia de preço, resumo diário,
coletor de links, organizador de arquivos, imagem com texto, legenda automática),
trilha de aprendizado do zero em 10 lições e catálogo dos scripts deste projeto
apontando para cá. Cópia local: `~/workspace/fabrica-de-scripts/`.

---

## Economia de créditos — os 6 combinados (16/12/2026)

1. **Script primeiro, IA depois:** vigia filtra; só sinal novo relevante acorda a Muse. Sem novidade, silêncio.
2. **Resumo curto automático:** `contador-scripts/resumo_dia.py` monta; IA só exceção/pendência.
3. **Imagem, capa e legenda sempre na ferramenta do site** (`emprego-no-brasil-ferramenta.html`), nunca na mão sem motivo.
4. **Conferência automática antes de atualizar:** total, estados, duplicado, link e visual (lista 30px); divergiu, corrige antes.
5. **Respostas prontas** para caso repetido: página `economia-de-creditos.html` na Fábrica.
6. **Juntar pedidos** numa mensagem só (montador na mesma página).

Guia completo: `fabrica-de-scripts/economia-de-creditos.md`.
