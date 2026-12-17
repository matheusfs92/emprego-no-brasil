# Esteira automática — Emprego no Brasil

"Script prepara tudo, você só confirma" (Matheus, 16/12/2026).

Quando um vigia (empresas, regionais, radar trabalhista, ações,
recontratação, investimentos) sinaliza caso potencialmente novo, a esteira
prepara o **pacote completo em rascunho**: entrada para dados.json/empresas.md
sem tocar no oficial, imagens 4 partes + resumo, legenda Facebook + X (≤280),
vídeo curto, fonte arquivada, checklist de confirmação e roteiro de aplicação.

**Limites:** a esteira não altera a lista oficial, não sincroniza site e não
posta em rede social. Confirmar a fonte/julgamento (verdade, caso novo vs
reciclado, lista vs monitoramento vs promessa, número de vagas) continua com
a Muse (ou com você, sem ela), e postar continua exigindo autorização do
Matheus. Vagas nunca estimadas; Brasil só; estabelecimento pequeno em
contagem separada; fonte obrigatória.

## Como rodar (com ou sem a Muse)

Pré-requisitos: Python 3, Pillow, ffmpeg (vídeo) e os scripts do projeto
(`gerador-imagens/`, `legenda-automatica/`, `video-curto-diario/`,
`arquivo-fontes/`) na mesma árvore `workspace/`, com
`site-emprego/dados.json` oficial.

```bash
# 1) vigia sinalizou -> registrar o sinal bruto (dedupe automático)
python3 esteira.py registrar-sinal --origem vigia-empresas < saida-do-vigia.json

# 2) confirmar a fonte na matéria e preparar o pacote
python3 esteira.py preparar \
  --empresa "Empresa X" --cidade-uf "Cidade/UF" \
  --categoria "Cortando vagas / demitindo" --vagas 120 \
  --fonte "https://link-da-materia" --data 2026-12-16 \
  --quem script-vigia --detalhe "o que a fonte diz"

# vagas não informadas: --vagas "não informado"
# fora da lista: --tipo-caso monitoramento|promessa|investimento|estabelecimento
# teste com caso já conhecido, sem tocar no oficial: --simulacao-conhecido
```

O pacote sai em `rascunhos/<data>-<empresa>/`. Leia
`checklist-confirmacao.md`, confirme cada item e, **só com autorização do
Matheus**, siga `roteiro-aplicacao.md` (aplicar no dados.json, sincronizar
sites, verificar ao vivo com cache-bust, postar, denylist do espelho,
contador de acertos).

## Errou? Corrige no mesmo dia

Todo erro do script (falso positivo, reciclado, categoria errada) vira regra
nova testada e registrada em `correcoes.md`. É assim que a esteira melhora.

Dados: Emprego no Brasil, de Matheus Farias (@matheusfs1992) —
https://matheusfs92.github.io/emprego-no-brasil/

## Testes (rode depois de qualquer mudança)

```bash
python3 testes.py            # 36 testes de regressão, sem internet
python3 testes.py --com-rede # inclui a parte com rede (pulável)
```

Erro de script vira regra nova + teste aqui + registro em `correcoes.md`,
no mesmo dia. Guia completo do projeto (todos os scripts, hooks e crons):
`~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).
