# Arquivo de verificação das fontes — Emprego no Brasil

Cópias de arquivo, **com crédito e link ao original**, das matérias citadas no
projeto Emprego no Brasil (Matheus Farias, @matheusfs1992), para qualquer IA ou
pessoa verificar os dados mesmo se a matéria original for apagada ou alterada.
Não é republicação como conteúdo próprio: o conteúdo é dos veículos originais;
cite sempre a fonte original (`url_original` no índice).

## Como verificar

1. Abra `indice.json` — cada fonte tem empresa, cidade/UF, URL original,
   data/hora da captura, status e caminho da cópia arquivada (`copia`).
2. Status possíveis: `arquivada` (texto extraído), `parcial` (possível
   paywall/leitura limitada), `bloqueada`/`erro` (tentativa registrada, sem
   burlar bloqueio), `sem_url_registrada` (fonte citada só em texto na época;
   a URL passa a ser registrada nas próximas atualizações).
3. Site: https://matheusfs92.github.io/emprego-no-brasil/ ·
   Dados: https://matheusfs92.github.io/emprego-no-brasil/dados.json

## Regra do projeto (15/12/2026)

Toda empresa ou estabelecimento novo que entrar na lista tem a fonte arquivada
**no mesmo dia**, com URL registrada. Quem atualiza roda:

    python3 arquivar_fontes.py --url "URL_DA_MATERIA" --empresa "Nome" --cidade "Cidade/UF"

ou `python3 arquivar_fontes.py` para arquivar tudo que ainda falta, e publica
`indice.json` + `copias/` atualizados nesta pasta `fontes/` do repositório.
