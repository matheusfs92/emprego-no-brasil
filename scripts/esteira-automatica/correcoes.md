# Correções da esteira — loop de aprendizado

Regra (16/12/2026, Matheus: "a gente vai atualizando conforme a necessidade
se caso ele estiver fazendo alguma coisa errada"):

**Todo erro de script** — falso positivo, notícia reciclada, categoria errada,
caso que era monitoramento/p promessa e não lista, duplicado — vira
**regra/filtro novo testado no mesmo dia**, registrado aqui com data e caso.
Nada de só descartar o sinal e seguir: o erro tem que deixar o script melhor.

Formato de cada registro:
`- AAAA-MM-DD | caso | erro | correção aplicada (arquivo/filtro) | teste`

## Registros

- 2026-12-16 | Polícia Militar (vigia regionais) | falso positivo de investimento: "PM" casou com padrão de investimento | filtro de investimento regional passou a exigir contexto de empresa/obra/emprego e excluir polícia/segurança | teste ao vivo no mesmo dia, sinal real MRV Canoas mantido
- 2026-12-15 | Grupo Mateus | manchete reciclada de redução de 6.673 já listada, parecia caso novo | dedupe por empresa+cidade contra dados.json + conferência de data da matéria antes de apresentar; esteira barra duplicado empresa+cidade | validação `DUPLICADO` da esteira testada com Ecopaper em 16/12
- 2026-12-16 | Michigan tratores (Novo Hamburgo/RS) | investimento anunciado com produção só em 2027 e números divergentes; não é "quem investiu" ainda | tipo_caso `promessa` separado de `investimento` e de `empresa`; consultas RS/Vale do Sinos adicionadas ao vigia-investimentos | vigia testado e publicado no GitHub em 16/12
- 2026-12-16 | Hospital Pró-Matre (Juazeiro/BA) | salário atrasado e demitidos sem número, sem fechamento confirmado; não entra na lista | tipo_caso `monitoramento`: fora do total, vigia acompanha, entra só com demissão em massa/fechamento confirmado | monitoramento adicionado ao vigia e testado em 16/12
- 2026-12-15 | R2 Injetados / Nomad / Grupo COT | vigia não pegou os 3 (portal regional fora do Google News, termos novos) | consultas e contexto novos no vigia no mesmo dia; varredura diária com IA segue em paralelo | vigia retestado; limite registrado: portal pequeno fora do índice segue fora do alcance
- 2026-12-16 | Vulcabras | queda de ação (-55% em 12 meses) sem demissão/fechamento; script não avisava | vigia-acoes 1x/dia com limiar de queda + notícia; monitoramento, não lista | teste com dado real em 16/12 (VULC3 R$ 8,88)
