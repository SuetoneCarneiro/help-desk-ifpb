# TEAM02 — Revisão das dez histórias de usuário (US1–US10)

> Revisão feita com apoio de IA (Cursor) em 03/12/2026, a partir do card TEAM02 do Trello e da especificação.
> Responsável pelo registro: Pedro Lucas. A conferência visual no navegador fica para a revisão coletiva do time (seção 5).

## 1. Resultado

**As dez histórias estão implementadas e os critérios de aceitação foram validados. Nenhuma história ficou pendente.**

| História | Papel | Tela | Card |
| --- | --- | --- | --- |
| **US1** abrir chamado | Solicitante | Novo chamado | SU04 |
| **US2** acompanhar os próprios chamados | Solicitante | Meus chamados e detalhe | SU05 |
| **US3** cancelar chamado | Solicitante | Detalhe do chamado | SU06 |
| **US4** fila e atribuição — **Recusa 1** | Coordenador | Fila | SU07 (testes: PL12) |
| **US5** recusar chamado | Coordenador | Detalhe do chamado | SU08 |
| **US6** visão geral e atrasados | Coordenador | Todos os chamados | SU09 |
| **US7** produtividade por técnico | Coordenador | Relatório de produtividade | SU10 |
| **US8** ordens do técnico | Técnico | Minhas ordens | SU11 |
| **US9** iniciar atendimento — **Recusa 2** | Técnico | Detalhe da ordem | SU12 (testes: PL13) |
| **US10** concluir atendimento — **Recusa 3** | Técnico | Concluir ordem | SU13 (testes: PL14) |

## 2. Como foi conferido

Duas conferências independentes:

1. **Roteiro de aceite pela tela.** Um banco novo, as migrations e o comando `seed`; depois, cada critério foi exercitado com o cliente de testes do Django, entrando com as contas do README (senha `helpdesk123`) e enviando os formulários como o navegador envia. Resultado: **35 de 35 itens conferidos** (seção 3). O roteiro foi um script temporário e não faz parte do repositório; os mesmos critérios estão cobertos de forma permanente pela suíte (item 2).
2. **Suíte automatizada.** Cada história tem testes unitários e de integração, caminho feliz e recusa, mapeados em [`plano-pl11-testes.md`](plano-pl11-testes.md) (seção 4, "Matriz US1–US10"). As restrições de acesso estão na matriz de autorização da PL15 (`tickets/tests/integration/test_autorizacao.py`), e os roteiros do README rodam como teste em `tickets/tests/integration/test_seed_demo.py`. A suíte roda em ordem aleatória (`--shuffle`) e invertida (`--reverse`) no pipeline, com cobertura mínima de 95%.

## 3. Critérios de aceitação conferidos

| História | Critério | Resultado |
| --- | --- | --- |
| US1 | chamado sem local é recusado e nada é gravado | ✅ |
| US1 | chamado sem descrição é recusado e nada é gravado | ✅ |
| US1 | o 4º chamado ativo é recusado com a mensagem | ✅ |
| US1 | chamado válido é aberto com local, tipo e descrição | ✅ |
| US2 | a lista mostra só os chamados do próprio solicitante | ✅ |
| US2 | chamado de outra pessoa pelo endereço dá 404 | ✅ |
| US2 | o próprio chamado mostra o status | ✅ |
| US3 | chamado aberto é cancelado com motivo | ✅ |
| US3 | chamado em andamento não pode ser cancelado | ✅ |
| US4 | a fila mostra só chamados abertos, o mais antigo primeiro | ✅ |
| US4 | filtros por tipo, por local e por tempo de espera | ✅ |
| US4 | **Recusa 1:** técnico com 5 ordens não recebe a 6ª | ✅ |
| US4 | atribuição válida define técnico, prioridade e prazo | ✅ |
| US5 | recusa sem motivo é rejeitada | ✅ |
| US5 | chamado em andamento não pode ser recusado | ✅ |
| US5 | chamado aberto é recusado e o solicitante vê o motivo | ✅ |
| US6 | lista todos os chamados do campus | ✅ |
| US6 | mostra status, técnico e prazo | ✅ |
| US6 | destaca os atrasados | ✅ |
| US7 | uma linha por técnico | ✅ |
| US7 | concluídas, tempo médio e percentual no prazo | ✅ |
| US8 | só as ordens pendentes do técnico, por prioridade e depois prazo | ✅ |
| US9 | **Recusa 2:** ordem de outro técnico não é iniciada (404) | ✅ |
| US9 | o técnico designado inicia | ✅ |
| US10 | **Recusa 3:** descrição com menos de 20 caracteres é recusada | ✅ |
| US10 | descrição válida conclui e registra o que foi feito | ✅ |

O roteiro tem 28 itens das histórias (na tabela, os três filtros da fila estão numa linha só) e 7 itens das restrições por papel (seção 4).

## 4. Restrições de acesso por papel

| Tentativa | Resposta | Resultado |
| --- | --- | --- |
| Coordenador inicia ou conclui uma ordem | 403 | ✅ |
| Solicitante atribui, recusa ou conclui | 403 | ✅ |
| Técnico atribui ou recusa | 403 | ✅ |
| Técnico abre a ordem de outro técnico | 404 | ✅ |
| Solicitante abre o chamado de outra pessoa | 404 | ✅ |
| Usuário não autenticado em rota protegida | redireciona para o login | ✅ |

Em todos os casos negados, o banco não muda (conferido pela matriz da PL15). O 404 é usado quando o usuário não pode nem saber que o chamado existe; o 403, quando a pessoa está no papel errado para a tela.

## 5. Pendências e observações

- **Histórias não implementadas:** nenhuma.
- **API:** o projeto não tem API (o front-end é em templates Django). As permissões foram conferidas pelas rotas das telas; se uma API for criada, as três recusas precisam ser testadas também por ela.
- **Estado da `main`:** a correção da Recusa 3 (quebra de linha enviada pelo navegador e acento decomposto contavam a mais) e os testes das PL13, PL14 e PL15 só chegam à `main` com o merge dos PRs dessas tasks. Esta revisão foi feita com eles aplicados.
- **Conferência visual:** o roteiro valida o comportamento, não a aparência. Sugestão para a revisão coletiva, no Docker (`docker compose down -v` e `docker compose up --build`): seguir os roteiros de demonstração do README com cada papel e conferir mensagens, botões e destaque dos atrasados.
