# Plano — SU07: fila de chamados, filtros e atribuição de técnicos (US4)

> Gerado com apoio de IA (Claude Code) em 28/11/2026 para o card [SU07](https://trello.com/c/asSvAcFH). Revisado por Suetone e implementado como planejado.
> Depende de: SU01 (`priority`, `due_at`, `Ticket.deadline_for`, `TECHNICIAN_LOAD_STATUSES`), SU03 (`can_assign_ticket`), SU04 e SU06 (padrão dos serviços) e PA01 (layout e componentes). Todos estão na `main`.
> Pares: **PA08** (tela da fila e filtros) e **PA09** (interface de atribuição), do Pedro Arthur. **PL12** (testes da Recusa 1), do Pedro Lucas.
> Esta é a **Recusa oficial 1**: atribuição recusada quando o técnico já tem 5 ordens atribuídas ou em andamento.

## O que o card pede

| Critério | Como fica |
| --- | --- |
| Consulta de chamados disponíveis para atribuição | fila do coordenador: chamados `ABERTO`, **do mais antigo para o mais novo** |
| Filtros por tipo de equipamento, local e tempo de espera | form GET `TicketQueueFilterForm` (tipo, local, "esperando há mais de…") |
| Selecionar técnico e definir prioridade | form `TicketAssignForm` (técnico ativo + prioridade 1 a 4) |
| Registrar técnico, data de atribuição e prazo | `technician`, `assigned_at = agora`, `due_at = Ticket.deadline_for(prioridade, agora)` |
| Status vira `ATRIBUIDO` | no serviço `assign_ticket` |
| Recusar se o técnico já tem 5 ordens atribuídas ou em andamento | `TicketRuleError` no serviço (**Recusa 1**) |

## Decisões para revisar

| Decisão | Motivo |
| --- | --- |
| **A fila mostra só `ABERTO`** | "Disponíveis para atribuição" são os que ainda não têm técnico. A visão de todos os chamados (com atrasados) é a SU09, e misturar as duas invadiria aquele card. |
| **Ordem: o mais antigo primeiro** | Fila de atendimento: quem espera há mais tempo aparece no topo. A coluna "Tempo de espera" usa o filtro `timesince` do Django ("2 dias, 3 horas"). |
| **Tempo de espera em faixas**: qualquer, mais de 24 horas, mais de 3 dias, mais de 7 dias | É o filtro mais fácil de usar num `<select>` e de testar. Faixas fixas também evitam campo livre ("quantas horas?") com valor inválido. |
| **Prazo calculado**, não digitado | O card aceita "definir ou calcular". O SU01 já definiu a tabela de SLA (urgente 4 h, alta 24 h, média 72 h, baixa 120 h), então o coordenador escolhe só a prioridade e o prazo sai dela. |
| **Atribuição numa página própria** (`/chamados/<id>/atribuir/`), não num modal | O form tem dois campos e pode voltar com erro de campo. Uma página GET + POST mostra o erro no lugar certo e funciona sem JavaScript, como a abertura da SU04. O **PA09** pode transformar em modal mantendo o contrato (POST com `technician` e `priority`). |
| **Técnicos no limite continuam na lista**, com a carga ao lado do nome ("Maria — 5 de 5 ordens") | Se o técnico lotado sumisse da lista, a Recusa 1 nunca poderia ser mostrada pela tela na apresentação. Com a carga visível, o coordenador já vê quem está livre, e o PA09 recebe o dado que o card dele pede ("caso disponibilizado pelo backend"). |
| **Só técnicos ativos** (`role = TECNICO` e `is_active`) | Técnico desligado não pode receber ordem. O form limita a lista e o serviço confere de novo. |
| **Sem reatribuição** (trocar o técnico de um chamado já `ATRIBUIDO`) | O card não pede. Exigiria decidir o que acontece com o prazo e com a carga dos dois técnicos. Fica registrado como possível melhoria. |

## O serviço

```python
def assign_ticket(*, user, ticket, technician, priority) -> Ticket:
    ensure(can_assign_ticket(user), "Só o coordenador atribui chamados.")  # QUEM → 403
    if technician is None or not technician.is_tecnico or not technician.is_active:
        raise TicketRuleError("Escolha um técnico de TI ativo.")
    if priority not in Ticket.Priority.values:
        raise TicketRuleError("Escolha a prioridade do chamado.")
    with transaction.atomic():
        User.objects.select_for_update().get(pk=technician.pk)  # trava a carga dele
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)  # relê o chamado
        if not ticket.is_assignable:  # QUANDO: só aberto
            raise TicketRuleError("Só chamados abertos podem ser atribuídos.")
        load = Ticket.objects.filter(technician=technician).technician_load().count()
        if load >= Ticket.MAX_LOAD_PER_TECHNICIAN:  # QUANDO: Recusa 1
            raise TicketRuleError(
                f"{nome} já tem 5 ordens atribuídas ou em andamento. ..."
            )
        now = timezone.now()
        ticket.technician, ticket.priority = technician, priority
        ticket.status = Ticket.Status.ATRIBUIDO
        ticket.assigned_at = now
        ticket.due_at = Ticket.deadline_for(priority, now)
        ticket.save(update_fields=[...])
    return ticket
```

| Detalhe | Motivo |
| --- | --- |
| `Ticket.MAX_LOAD_PER_TECHNICIAN = 5` (constante nova no model) | Mesmo padrão do `MAX_ACTIVE_PER_REQUESTER` da SU04: o número aparece num lugar só e os testes usam a constante. |
| `Ticket.is_assignable` (propriedade nova) | A mesma pergunta ("este status permite atribuir?") serve ao serviço, ao botão do detalhe e à página de atribuição. Igual ao `is_cancellable` da SU06. |
| **Trava o técnico** antes de contar | Dois coordenadores atribuindo ao mesmo técnico com 4 ordens, ao mesmo tempo: sem a trava, os dois contariam 4 e ele ficaria com 6. Mesma técnica do limite de 3 da SU04. |
| **Relê o chamado travado** | O chamado pode ter sido cancelado (SU06) ou atribuído por outro coordenador depois de a tela carregar. A ordem das travas (técnico, depois chamado) é sempre a mesma, o que evita *deadlock*. |
| Ordem das conferências: status do chamado, depois a carga | Se o chamado já não está aberto, a mensagem certa é essa, e não a do limite. |
| Conta só `ATRIBUIDO` e `EM_ANDAMENTO` (`technician_load()`, do SU01) | Concluídos, cancelados e recusados não pesam na carga. |

### Explicação simples

> **Atribuir é uma transição de status: o serviço confere quem pede (o coordenador) e quando pode (o chamado está aberto e o técnico tem menos de 5 ordens), e só então grava técnico, prioridade, data e prazo.**
> A lista mostra a carga de cada técnico para ajudar a escolher, mas quem garante o limite é o serviço. Mesmo que alguém mande a requisição na mão, a regra vale.

## A tela

| Peça | Como fica |
| --- | --- |
| Fila | `GET /fila/` (`tickets:queue`), `TicketQueueView(RoleRequiredMixin, ListView)` só para o coordenador, 20 por página |
| Colunas | número, solicitante, local, tipo, aberto em, tempo de espera, status, link "Atribuir" |
| Filtros | form GET com `category`, `location` e `waiting` (ex.: `/fila/?category=2&waiting=3d`). Valor inválido → mostra o erro do form e a fila sem aquele filtro |
| Paginação | os links mantêm os filtros, com a tag `{% querystring %}` do Django 5.2 |
| Atribuição | `GET`/`POST /chamados/<id>/atribuir/` (`tickets:assign`), `role_required(COORDENADOR)` → busca em `visible_to` → `services.assign_ticket` |
| Sucesso | volta para a fila com "Chamado #N atribuído a Maria (prioridade Alta, prazo 29/11 14:00)." |
| Regra recusou (limite, status) | a página de atribuição volta com a mensagem no topo do form; nada muda no banco |
| Chamado que já não está aberto (GET) | volta ao detalhe com a mensagem |
| Detalhe do chamado | botão "Atribuir técnico" só para o coordenador com chamado aberto (`can_assign`) |
| Navegação | link "Fila de chamados" no menu e um atalho no painel do coordenador |

O back-end entrega a versão mínima, com os componentes da PA01. O **PA08** cuida do visual da fila e o **PA09** do form de atribuição.

## Comportamento esperado

| Situação | Resposta | Banco |
| --- | --- | --- |
| Coordenador abre a fila | 200, só chamados `ABERTO`, o mais antigo primeiro | — |
| Fila com filtro de tipo, local, espera ou combinação | 200, só os que atendem a todos | — |
| Solicitante ou técnico abre a fila | 403 | — |
| Anônimo | 302 para o login | — |
| Coordenador atribui a técnico com menos de 5 ordens | 302 para a fila + mensagem | `ATRIBUIDO`, técnico, prioridade, `assigned_at` e `due_at` |
| Técnico com exatamente 5 ordens (atribuídas + em andamento) — **Recusa 1** | 200 com a mensagem do limite | inalterado |
| Técnico com 5 ordens, mas parte concluída ou cancelada | atribui normalmente | atualizado |
| Chamado já atribuído, em andamento, concluído, cancelado ou recusado | recusa com mensagem | inalterado |
| Escolha de um usuário que não é técnico, ou de técnico inativo | erro no campo (form) | inalterado |
| Solicitante ou técnico tenta atribuir | 403 | inalterado |
| Chamado inexistente | 404 | — |
| Chamado cancelado depois de a página carregar | recusa (o serviço relê o chamado) | inalterado |

## Arquivos

```
tickets/models.py          MAX_LOAD_PER_TECHNICIAN, is_assignable, TicketQuerySet.queue()
tickets/services.py        assign_ticket
tickets/forms.py           TicketQueueFilterForm (com .apply(queryset)), TicketAssignForm
tickets/views.py           TicketQueueView, ticket_assign; can_assign no TicketDetailView
tickets/urls.py            fila/, chamados/<pk>/atribuir/
tickets/templates/tickets/ticket_queue.html, ticket_assign.html; botão em ticket_detail.html
templates/components/navigation.html, accounts/templates/accounts/home.html   link do coordenador
tickets/tests/unit/        test_services (AssignTicketTests), test_forms, test_models
tickets/tests/integration/ test_queue.py, test_assign_ticket.py
```

Sem migration: todos os campos já existem desde o SU01.

## Testes

- **Serviço** (`test_services.py`):
  - atribui: status, técnico, prioridade, `assigned_at` e `due_at` igual a `assigned_at` + SLA, **para cada uma das 4 prioridades**;
  - **Recusa 1**: técnico com 5 ordens (mistura de atribuídas e em andamento) → recusa; com 4 → atribui;
  - concluídos, cancelados e recusados não contam na carga; a carga de outro técnico não conta;
  - recusa os 5 status que não são `ABERTO`;
  - usuário que não é técnico, técnico inativo e prioridade inválida → recusa;
  - solicitante e técnico → `PermissionDenied`;
  - **instância velha**: o chamado foi cancelado no banco depois de carregado → recusa.
  - Em toda recusa, o banco fica inalterado (status, técnico e prioridade do chamado).
- **Model**: `is_assignable` para os 6 status; `queue()` só com abertos, do mais antigo ao mais novo.
- **Form**: filtros (cada um, combinados, valor inválido); a lista de técnicos tem só técnicos ativos e mostra a carga.
- **Integração** (`test_queue.py` e `test_assign_ticket.py`): cada linha da tabela acima, conferindo a resposta **e** o banco; a paginação mantém os filtros; o número de consultas da fila não cresce com o número de chamados (`assertNumQueries`).
- **Tempo de espera nos testes**: `created_at` é `auto_now_add`, então os testes ajustam a data com `Ticket.objects.filter(pk=...).update(created_at=...)`.

## Pontos de atenção

- **PL12 (Pedro Lucas)** pede os testes da Recusa 1. Este PR já entra com eles, porque o `CLAUDE.md` exige teste no mesmo PR. O PL12 pode revisar esses testes e completar o que faltar (por exemplo, a mensagem exata e o cenário de concorrência).
- **Arquivos da PA01**: o link no menu (`navigation.html`) e o atalho no painel (`home.html`) são mudanças pequenas em arquivos do Pedro Arthur. Avisar no PR.
- **Contrato para o PA08**: contexto `ticket_list`/`page_obj`, `filter_form`; cada chamado com `requester`, `location`, `category` e `created_at` já carregados (`select_related`).
- **Contrato para o PA09**: POST para `{% url 'tickets:assign' ticket.pk %}` com `{% csrf_token %}`, `technician` (id) e `priority` (1 a 4); o rótulo de cada técnico já traz a carga.
- **Fora do escopo**: reatribuição, recusa do chamado (SU08), consulta geral e atrasados (SU09).
