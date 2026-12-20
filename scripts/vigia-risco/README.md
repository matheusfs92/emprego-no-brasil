# Vigia de risco — Emprego no Brasil

Alerta de **empresa grande em risco antes da demissão** (item 5 autorizado
pelo Matheus em 16/12/2026). Procura sinais precoces — dívida alta,
recuperação judicial, atraso de salário, ação caindo forte (notícia) e
leilão de planta/fábrica — em empresas monitoradas (Vulcabras, Hospital
Pró-Matre Juazeiro/BA, Marcopolo, Bograntex/Boca Grande, Engenharia do
Corpo, AgroGalaxy, Grupo Dolly, TV Cultura, Grupo GT Caeté/MG e
Qintess São Paulo/SP e JP Serviços Integrados Rio de Janeiro/RJ desde 17/12/2026, BK Bank desde 18/12/2026 e Metalúrgica Olivo Siderópolis/SC desde 19/12/2026; Medabil já está na lista) e
em empresa grande genérica no Brasil.

**Sinal daqui entra como MONITORAMENTO para confirmação humana — nunca
direto na lista oficial**, nunca altera total/vagas, nunca posta nada.
Quem confirma a fonte é gente; quem autoriza é o Matheus.

Baseline do já conhecido (não acorda repetido): Vulcabras ação -55% em
12 meses; Pró-Matre atraso de 5 meses (atraso maior fura o baseline);
Medabil leilão/dívida/fechamento já tratados; Engenharia do Corpo RJ já
concedida; Marcopolo PDV/layoff sem número; AgroGalaxy RJ/dívida/pedidos
de falência rejeitados; Grupo Dolly RJ/falência/dívida; TV Cultura
demissão sem número; Grupo GT plano de RJ homologado em 15/12/2026
(~400 funcionários, sem demissão/fechamento; piora acorda); Qintess
RJ aceita (~1,5 mil funcionários, sem demissão/fechamento; piora
acorda); JP Serviços Integrados salário atrasado/processos da PMERJ
(sem demissão/fechamento/contrato rompido; piora acorda); BK Bank
liquidação extrajudicial de 17/12/2026 (demissão/fechamento/número
de funcionários acordam); Metalúrgica Olivo greve desde 26/11/2026,
salário atrasado desde setembro/2026, RJ desde junho/2025 e liminar
de 11/12/2026 com rescisão indireta (~400-450 funcionários, fontes
divergem; sem fechamento/demissão em massa; falência, fechamento,
demissão em massa/coletiva ou leilão acordam). Empresa já na lista oficial também não
acorda de novo (quem cobre é o vigia-empresas). Mesmo evento em vários
veículos acorda uma vez só (agrupamento por semelhança de manchete).

## Como rodar

```bash
python3 vigia_risco.py --test          # varre ao vivo, mostra classificação, sem gravar
python3 vigia_risco.py --test-offline  # testa filtros/baseline sem internet (51 casos)
python3 vigia_risco.py --simulacao     # prova que sinal novo acordaria (não grava)
python3 vigia_risco.py --dry-run       # modo hook sem gravar estado
python3 vigia_risco.py                 # modo hook (grava estado; 1ª vez só semeia)
```

Sozinho: hook `vigia-risco`, a cada 12h. Quando acorda, registra o sinal
na esteira (`esteira-automatica/esteira.py registrar-sinal --origem
vigia-risco`, dedupe por link/título). Estado em
`~/hooks/state/vigia-risco-state.json`, log em `vigia-risco.log` nesta
pasta. Fontes: RSS público do Google News (20 consultas dirigidas, sem
login; sem burlar bloqueio). Janela de 7 dias; silêncio sem sinal novo.

## Onde ajustar (topo do arquivo, comentado)

- `QUERIES`: consultas (acrescentar sempre no fim).
- `MONITORADAS`: empresas nomeadas e apelidos na manchete.
- `SINAIS` / `CONTEXT` / `EXCLUDE` / `FOREIGN`: termos de risco e ruído.
- `_baseline()` e `KNOWN_PATTERNS`: o já conhecido que não acorda.
  Ao tratar um caso novo, adicione ao baseline para não acordar de novo.
- `JANELA_DIAS` (7): janela de notícia que pode acordar.

Limites honestos: manchete genérica sem nome da empresa (ex.: "gigante da
construção fecha fábrica") pode ser caso já tratado com outro título —
a confirmação humana filtra. Portal fora do Google News ou post só em
rede social não aparece aqui; a varredura diária com IA continua em
paralelo. Preço de ação quem vigia é o `vigia-acoes`; fechamento/corte
anunciado é o `vigia-empresas`; demissão coletiva/RJ em geral é o
`radar-trabalhista`.

Guia completo: `~/workspace/LEIA-ME-SCRIPTS-EMPREGO.md` (GitHub: `scripts/README.md`).

Atualização 20/12/2026: São Jorge Atacado da Construção, Cia. da
Terra, Rainha das Noivas, Rancho Atacadista, Líder Atacadista, Capco
e VRS/DECO estão só em monitoramento por decisão do Matheus, fora das
71/14. Baseline já conhecido não acorda; gatilho novo acorda para
confirmação humana. Teste offline: 64/64.
