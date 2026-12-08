# TEAM01 — Integração completa dos módulos (US1–US10)

> Validação feita com apoio de IA (Cursor) em 08/12/2026, a partir do card TEAM01 do Trello.
> Responsável pelo registro: Pedro Lucas. Versão conferida: `main` em `3d3a63f` (merge da PA17, PR #39).

## 1. Resultado

**Não foi preciso alterar código.** Backend, frontend e infraestrutura já estavam integrados de ponta a ponta. As dez histórias usam as views e os serviços reais; nenhuma funcionalidade principal ficou desconectada.

| Critério de conclusão | Resultado |
| --- | --- |
| As dez histórias estão implementadas | ✅ (revisão TEAM02) |
| As interfaces utilizam os dados reais | ✅ painéis e listas partem de `Ticket.objects.visible_to` e dos serviços |
| Não existem funcionalidades principais desconectadas | ✅ |
| Os Pull Requests foram revisados | ✅ PRs das histórias e da PA17 mergeados na `main` |

## 2. O que o card pedia e onde já estava

| Detalhe técnico | Como o projeto atende |
| --- | --- |
| Integrar as telas aos endpoints | Templates Django POST/GET nas rotas de `tickets/urls.py` e `accounts/urls.py`. A PA17 (PR #39) validou o percurso com CSRF ligado e três sessões distintas (`tickets/tests/integration/test_integracao_telas.py`). |
| Verificar o fluxo de autenticação | Login e logout por sessão; rota protegida leva ao login com `?next=`; painel por papel em `accounts/views.py`. Cobertura em `accounts/tests/integration/test_auth.py` e na matriz da PL15. |
| Validar as permissões dos três papéis | `tickets/policies.py` + `role_required` / `RoleRequiredMixin`. Matriz em `tickets/tests/integration/test_autorizacao.py` (PL15): 16 rotas × 6 atores, conferindo HTTP e banco. |
| Conferir os fluxos de abertura e atendimento | Fluxo completo US1 → US4 → US9 → US10 → US7 em `test_fluxo_completo.py` e no teste de três sessões da PA17. Cancelamento (US3) e recusa (US5) com testes próprios de integração. |
| Validar as três recusas oficiais | Recusa 1: `assign_ticket`; Recusa 2: `start_ticket` + `can_start_ticket`; Recusa 3: `complete_ticket`. Suíte + roteiros do `seed` (`test_seed_demo.py`). |
| Corrigir problemas encontrados | Nenhum problema de integração encontrado nesta revisão. A PA17 já corrigiu o POST vazio na atribuição e na conclusão. |
| Criar PRs e revisão entre integrantes | Cada card SU/PA/PL entrou por PR mergeado. Este card gera só o registro documental (sem mudança de comportamento). |

## 3. Conferências desta revisão

- `uv run manage.py test tickets.tests.integration.test_integracao_telas tickets.tests.integration.test_fluxo_completo tickets.tests.integration.test_autorizacao tickets.tests.integration.test_seed_demo --shuffle` — 14 testes, OK.
- Os mesmos testes de integração de telas e fluxo completo, dentro do container Docker — OK.
- Painéis (`accounts/views.py`): totais e listas vêm do banco (`visible_to`, `aggregate`, `productivity_report`). Não há números fixos nem dados de exemplo nas telas.
- Busca por stubs (`TODO`, `FIXME`, `NotImplemented`, mock de tela): nada que indique funcionalidade principal desconectada.

## 4. Relação com os outros cards do time

| Card | Papel nesta integração |
| --- | --- |
| SU01–SU13 e PA01–PA17 | Implementação e ligação tela ↔ serviço |
| PL15 | Matriz de autorização e integridade |
| TEAM02 | Revisão das dez histórias e critérios de aceitação |
| PL18 / PL21 | Documentação e validação do ambiente de entrega |

## 5. Pendência de processo

A revisão de código entre os integrantes deste registro (PR deste documento) fica para o Pedro Arthur e o Suetone no GitHub, como nos demais cards.
