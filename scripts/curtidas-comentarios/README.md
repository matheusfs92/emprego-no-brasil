# Curtidas e comentários coletados por script

Coletor **somente leitura** (autorizado por Matheus em 15/12/2026) que separa o
que dá para coletar por script do que exige leitura logada no navegador.
Nunca curte, responde, reposta ou comenta. Em HTTP 429 de qualquer conector,
para todas as chamadas e registra.

## Uso

```sh
python3 coletor.py --comentarios   # comentários novos nos posts dele
python3 coletor.py --curtidas      # curtidas que ele deu (ver limites)
python3 coletor.py                 # ambos
python3 coletor.py --dry-run       # não grava estado.json
```

Saída: JSON no stdout — `{wake, novos[], nao_verificado[], log[]}` — e um
`resumo.txt` legível (autor, rede, texto, link, data) ao lado do script.
`wake` é `true` só quando há comentário novo de verdade.

## O que o script verifica de verdade

- **Comentários no Facebook**: timeline do perfil (posts próprios dos últimos
  ~3 dias) + `post comments read` (inclui respostas a comentários), via
  conector oficial `facebook-cli`.
- **Comentários no Instagram**: posts recentes + `fetch-post-comments`, via
  conector oficial `instagram-cli`.
- **YouTube**: RSS público do canal lista os vídeos recentes. Comentários sem
  API/login **não** são lidos (sem raspagem não oficial): vão para
  `nao_verificado` com a lista de vídeos para o agente conferir no navegador.
- **X (respostas/menções)**: `nao_verificado` — exige leitura logada e o X
  retorna 403/cooldown para leitura automatizada. Nada é inventado.
- **Curtidas que ele deu** (aba de Curtidas do X / registro de atividades do
  Facebook): sem conector, então o script registra `nao_verificado` + a última
  base conhecida do registro em Markdown, para o agente fazer a leitura logada
  e deduplicar. Nenhuma curtida é inventada.

## Dedupe e estado

- `estado.json` (local, **não publicado**) guarda os IDs de comentários já
  vistos; `--dry-run` não grava.
- Itens já presentes no registro `comentarios.md` também são ignorados, então
  a primeira carga não acorda por comentário já reportado.
- Comentários do próprio Matheus nos posts dele não acordam.

## Configuração

`config.json` ao lado do script (**não publicado** — contém os IDs das contas)
ou variáveis de ambiente `CC_FB_PROFILE_ID`, `CC_IG_ACCOUNT_ID`,
`CC_YT_CHANNEL_ID`, `CC_COMENTARIOS_MD`, `CC_CURTIDAS_MD`. Só stdlib do Python.

## Integração

- Cron diário de curtidas (~10:11): roda `coletor.py --curtidas` primeiro e
  depois faz a leitura logada das curtidas; relatório curto se nada novo,
  completo se houver.
- Cron diário de comentários (~19:51): roda `coletor.py --comentarios` e só
  entrega se houver comentário novo; navegador só como fallback para X/YouTube
  não verificados.
- Hook de comentários a cada 6h (se o ambiente do hook tiver acesso aos
  conectores): poll com `--dry-run`, acorda só com comentário novo.
