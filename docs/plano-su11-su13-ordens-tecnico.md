# Plano — SU11 a SU13: ordens do técnico (US8), início (US9, Recusa 2) e conclusão (US10, Recusa 3)

> Gerado com apoio de IA (Claude Code) em 03/12/2026 para os cards [SU11](https://trello.com/c/Oto15zcE), [SU12](https://trello.com/c/nqwKjdf2) e [SU13](https://trello.com/c/cMlf31O9). Decisões em aberto respondidas pelo Suetone em 03/12 (seção "Decisões do Suetone"); plano revisado e implementado.
> Depende de: SU01 (`started_at`, `completed_at`, `resolution`), SU03 (`can_start_ticket`, `can_complete_ticket`, `visible_to` do técnico), SU06/SU08 (padrão de transição com releitura) e PL17 (`seed` com os cenários "iniciar", "recusa_2" e "recusa_3"). Todos estão na `main`.
> Pares: **PA13** (painel do técnico), **PA14** (início) e **PA15** (conclusão), do Pedro Arthur; **PL13** (testes da Recusa 2) e **PL14** (testes da Recusa 3), do Pedro Lucas.
> São os últimos cards do back-end e contêm **duas das três recusas oficiais**.

## Estado do repositório (03/12)

- `main` com o PR #20 (SU09 e SU10) e o #21 (PL16: hasher de senha rápido nos testes). 235 testes passando.
- Nada bloqueia: as políticas `can_start_ticket` e `can_complete_ticket` já existem e são testadas desde a SU03, e o `visible_to` do técnico já devolve só as ordens dele.
- Matriz da PL11 (`docs/plano-pl11-testes.md`) já descreve o mínimo esperado para a Recusa 2 e a Recusa 3, e reserva `test_start_ticket.py` e `test_complete_ticket.py`.

## Escopo do PR

**Um PR com os três cards** (decidido em 03/12). A lista do técnico (SU11) é onde ficam os botões de iniciar (SU12) e concluir (SU13), e os três mexem nos mesmos arquivos (`services.py`, `views.py`, `urls.py`, detalhe, menu). Faltam 6 dias para a apresentação, e o Pedro Arthur precisa das três telas para o PA13, o PA14 e o PA15.

## Decisões do Suetone (03/12)

| Pergunta | Decisão | Consequência no código |
| --- | --- | --- |
| Como dividir em PRs? | **Um PR com os três cards** | uma branch (`feat/su11-su13-ordens-tecnico`); os arquivos compartilhados não geram conflito |
| Onde o técnico descreve o serviço para concluir? | **Página própria** | `ticket_complete` com GET e POST, `TicketCompleteForm`; na Recusa 3 o form volta com o erro e o texto digitado |
| Iniciar precisa de confirmação? | **Botão direto** | form POST de um botão, na lista e no detalhe, sem modal |

---

## SU11 — Ordens pendentes do técnico (US8)

| Critério | Como fica |
| --- | --- |
| Lista das ordens do técnico autenticado | `GET /ordens/` (`tickets:orders`), só para o técnico, a partir de `visible_to(user)` (que já filtra pelo técnico) |
| Só `ATRIBUIDO` e `EM_ANDAMENTO` | `TicketQuerySet.technician_load()` (o mesmo conjunto da Recusa 1) |
| Colunas: número, descrição, local, equipamento, prioridade, prazo, status | tabela com `select_related`; atrasada marcada por `components/status.html` |
| Ordenar pela prioridade e depois pelo prazo | `TicketQuerySet.for_technician_queue()`: `order_by("-priority", "due_at", "pk")` (urgente primeiro; dentro da mesma prioridade, o prazo mais próximo) |
| Ordens de outros técnicos não aparecem | garantido pelo `visible_to`; teste com dois técnicos |

Decisões já tomadas:

| Decisão | Motivo |
| --- | --- |
| **Sem paginação** | Pela Recusa 1, um técnico tem no máximo 5 ordens pendentes. |
| Concluídas **não** entram na lista | O card pede as pendentes. O técnico continua abrindo o detalhe das concluídas (o `visible_to` permite). |
| **Painel do técnico** com três números: atribuídas, em andamento e concluídas | É o que o PA13 pede ("indicadores"); sai de uma consulta só com `Count` filtrado, como o painel do solicitante (PA03). |
| Menu do técnico: "Minhas ordens" | Hoje o técnico não tem nenhum link além do painel. |

## SU12 — Início do atendimento (US9, **Recusa 2**)

```python
def start_ticket(*, user, ticket) -> Ticket:
    ensure(
        can_start_ticket(user, ticket), "Só o técnico designado inicia o atendimento."
    )
    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if not ticket.is_startable:  # só ATRIBUIDO
            raise TicketRuleError("Só é possível iniciar ordens atribuídas.")
        ticket.status = Ticket.Status.EM_ANDAMENTO
        ticket.started_at = timezone.now()
        ticket.save(update_fields=["status", "started_at", "updated_at"])
    return ticket
```

| Ponto | Como fica |
| --- | --- |
| **Recusa 2** no serviço | `ensure(can_start_ticket)`: outro técnico, coordenador ou solicitante → `PermissionDenied` |
| **Recusa 2** pela tela | `POST /chamados/<id>/iniciar/` (`tickets:start`). Outro técnico → **404**, porque a busca é por `visible_to` e ele não enxerga a ordem (regra do `CLAUDE.md`); coordenador e solicitante → 403 (`role_required`) |
| Releitura com trava | o coordenador pode ter recusado a ordem enquanto a tela do técnico estava aberta |
| `Ticket.is_startable` | mesma ideia de `is_cancellable`, `is_assignable` e `is_refusable` |
| Sucesso | volta para a página de origem (lista ou detalhe) com "Atendimento da ordem #N iniciado." |
| Confirmação antes de iniciar | **botão direto**, sem modal: não há campo para preencher e só muda o status (decidido em 03/12) |

## SU13 — Conclusão (US10, **Recusa 3**)

```python
def complete_ticket(*, user, ticket, resolution: str) -> Ticket:
    ensure(can_complete_ticket(user, ticket), "Só o técnico designado conclui a ordem.")
    resolution = (resolution or "").strip()
    if len(resolution) < Ticket.MIN_RESOLUTION_LENGTH:  # 20
        raise TicketRuleError(
            "Descreva o serviço realizado com pelo menos 20 caracteres."
        )
    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if not ticket.is_completable:  # só EM_ANDAMENTO
            raise TicketRuleError("Só é possível concluir ordens em andamento.")
        ticket.status = Ticket.Status.CONCLUIDO
        ticket.completed_at = timezone.now()
        ticket.resolution = resolution
        ticket.save(update_fields=[...])
    return ticket
```

| Ponto | Como fica |
| --- | --- |
| **Recusa 3** | menos de 20 caracteres → `TicketRuleError`; o banco não muda e a ordem continua `EM_ANDAMENTO` |
| Como conta os 20 caracteres | **depois de tirar os espaços das pontas** (`strip`), como o motivo da SU06/SU08. Assim "20 espaços" não passa, e os espaços entre as palavras contam |
| `Ticket.MIN_RESOLUTION_LENGTH = 20` | o número num lugar só, como `MAX_LOAD_PER_TECHNICIAN` |
| Só `EM_ANDAMENTO`; `Ticket.is_completable` | o card pede "somente de ordens em andamento" |
| Outro técnico → 404; coordenador e solicitante → 403 | mesma regra da SU12 |
| Tela de conclusão | **página própria** `GET`/`POST /chamados/<id>/concluir/` (`tickets:complete`), como a atribuição (SU07): na Recusa 3 a página volta com o erro e **mantém o texto digitado** (decidido em 03/12) |
| Efeito | a ordem sai da carga do técnico (libera vaga na Recusa 1) e entra no relatório de produtividade (SU10) |

## Comportamento esperado

| Situação | Resposta | Banco |
| --- | --- | --- |
| Técnico abre "Minhas ordens" | 200, só as dele em atribuído/em andamento, por prioridade e prazo | — |
| Coordenador ou solicitante abre "Minhas ordens" | 403 | — |
| Técnico designado inicia ordem atribuída | volta com a confirmação | `EM_ANDAMENTO` e `started_at` |
| **Outro técnico tenta iniciar (Recusa 2)** | **404** | inalterado (`ATRIBUIDO`, sem `started_at`) |
| Coordenador ou solicitante tenta iniciar | 403 | inalterado |
| Iniciar ordem que não está atribuída | mensagem de erro | inalterado |
| Técnico designado conclui com 20 caracteres ou mais | volta com a confirmação | `CONCLUIDO`, `completed_at` e `resolution` |
| **Descrição com 19 caracteres ou só espaços (Recusa 3)** | mensagem "pelo menos 20 caracteres" | inalterado (`EM_ANDAMENTO`, sem `completed_at`) |
| Outro técnico tenta concluir | 404 | inalterado |
| Concluir ordem que não está em andamento | mensagem de erro | inalterado |
| Ordem mudou depois de a tela carregar (ex.: recusada) | recusa (o serviço relê a ordem) | inalterado |
| `GET` em iniciar | 405 | — |

## Arquivos

```
tickets/models.py          MIN_RESOLUTION_LENGTH, is_startable, is_completable, TicketQuerySet.for_technician_queue()
tickets/services.py        start_ticket, complete_ticket
tickets/forms.py           TicketCompleteForm (campo resolution, com o mínimo de 20 para a validação visual)
tickets/views.py           TechnicianOrderListView, ticket_start, ticket_complete; can_start e can_complete no detalhe
tickets/urls.py            ordens/, chamados/<pk>/iniciar/, chamados/<pk>/concluir/
tickets/templates/tickets/order_list.html, ticket_complete.html (+ botões no detalhe)
templates/components/navigation.html, accounts/views.py, accounts/templates/accounts/home.html
tickets/tests/unit/        test_services (StartTicketTests, CompleteTicketTests), test_models, test_forms
tickets/tests/integration/ test_orders.py, test_start_ticket.py, test_complete_ticket.py
docs/plano-pl11-testes.md  linhas da US8, US9 e US10
```

Sem migration: os campos existem desde o SU01.

## Testes (o mínimo da PL11, mais as bordas)

- **SU11**: só as ordens do técnico; só atribuídas e em andamento; ordem por prioridade e prazo (empate de prioridade decidido pelo prazo); 403 para coordenador e solicitante; número de consultas fixo; painel com os três números.
- **SU12 (Recusa 2)**:
  - serviço: o designado inicia (status e `started_at`); **outro técnico** → `PermissionDenied` e nada gravado; coordenador e solicitante → `PermissionDenied`; os 5 status que não são `ATRIBUIDO` → recusa; instância velha (recusada no banco depois de carregada);
  - integração: o designado inicia (redirect + banco); **outro técnico → 404** e o status continua `ATRIBUIDO`, sem `started_at`; coordenador e solicitante → 403; anônimo → login; `GET` → 405.
- **SU13 (Recusa 3)**:
  - serviço: **exatamente 20** caracteres conclui; **19** recusa; só espaços recusa; 19 + espaços nas pontas recusa; status que não é `EM_ANDAMENTO` → recusa; outro técnico → `PermissionDenied`; instância velha; concluir tira a ordem da carga do técnico;
  - integração: conclusão válida grava `resolution` e `completed_at`; descrição curta volta com a mensagem, mantém o texto digitado e a ordem continua `EM_ANDAMENTO`; outro técnico → 404; coordenador e solicitante → 403.
- Fluxo completo de ponta a ponta: abrir (US1) → atribuir (US4) → iniciar (US9) → concluir (US10) → aparece no relatório (US7).

## Pontos de atenção

- **Como demonstrar a Recusa 2.** Pela regra do sistema, o outro técnico **não enxerga** a ordem: ela não aparece na lista dele e a URL direta dá 404. Na apresentação, a recusa fica mais clara pelos testes (`uv run manage.py test tickets.tests.integration.test_start_ticket`) e pelo cenário "recusa_2" do `seed`. Com `DEBUG=True` (padrão do compose), o 404 é a página de depuração do Django.
- **PL13 e PL14 (Pedro Lucas)** — decidido em 03/12: este PR entra com os **testes mínimos** das duas recusas (o mínimo da matriz da PL11, mais as bordas de 19 e 20 caracteres). Motivos: o `CLAUDE.md` exige teste das recusas no mesmo PR, e a cobertura de 95% é do projeto inteiro, então ela **não** acusaria a falta dos testes de recusa (só as poucas linhas que recusam ficariam sem teste, e a cobertura ficaria perto de 99%). Os cards PL13 e PL14 ficam com a revisão e os complementos, como foi com o PL12.
- **Contratos para o front**:
  - PA13: `order_list` (no máximo 5, já ordenada) e, no painel, `technician_summary` com `assigned`, `in_progress` e `completed`;
  - PA14: form `POST` para `tickets:start` com `csrf_token` (sem campos), exibido quando `can_start`;
  - PA15: form `POST` para `tickets:complete` com `csrf_token` e o campo `resolution`; `form.non_field_errors` traz a Recusa 3 e o campo volta com o texto digitado. **Mudança na implementação:** o campo **não** tem `minlength="20"` no HTML. Com ele, o navegador barra o envio antes do servidor, e a Recusa 3 não apareceria na demonstração (além de "20 espaços" passar no navegador). A validação visual do PA15 pode ser um contador de caracteres que avisa sem bloquear.
- **Fora do escopo**: pausar ou reabrir uma ordem, devolver a ordem ao coordenador e histórico de ordens concluídas na lista do técnico.

## O que mudou na implementação

- **Bug achado no navegador (CSRF):** o botão "Iniciar atendimento" era incluído com `{% include ... only %}`, que descarta o `csrf_token` do contexto, e o clique dava 403. O test Client do Django não confere CSRF por padrão, por isso os testes não pegaram. Corrigido (sem `only`) e coberto por `IniciarComCsrfTests`, que usa `Client(enforce_csrf_checks=True)` e falha se o bug voltar.
- **Sem `minlength` no campo de conclusão** (ver "Contratos para o front").
