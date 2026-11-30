# Plano — SU08: recusa de chamados com justificativa (US5)

> Gerado com apoio de IA (Claude Code) em 30/11/2026 para o card [SU08](https://trello.com/c/be1H88oq). Revisado por Suetone e implementado como planejado.
> Depende de: SU01 (`refusal_reason`, `refused_at`), SU03 (`can_refuse_ticket`), SU05 (detalhe, que já mostra o motivo), SU06 (padrão de transição com motivo e modal) e SU07 (botões do coordenador no detalhe). Todos estão na `main`.
> Par no front-end: **PA10** (Pedro Arthur), interface de recusa com modal no detalhe do chamado.
> Testes: a matriz da PL11 (`docs/plano-pl11-testes.md`) já reserva `tickets/tests/integration/test_refuse_ticket.py` para esta história.

## Estado do repositório (30/11)

Desde a SU07 entraram na `main`: PL12 (#13, reforço da Recusa 1), PL11 (#12, matriz de testes), PL17 (#15, comando `seed`, que o Dockerfile agora roda), PA02 (#16, tela de login), PL16 (#17, CI também roda a suíte em ordem invertida) e PA03 (#18, painel do solicitante). A suíte tem 178 testes, todos passando com `--shuffle`. Nada disso bloqueia a SU08.

Pontos que afetam este card:

- **CI com `--reverse`**: os testes novos precisam passar em ordem aleatória **e** invertida.
- **Seed**: já cria dois chamados `RECUSADO` (com `refused_at` e `refusal_reason`), sem técnico. Isso continua válido depois da SU08.
- **Matriz da PL11**: a linha da US5 está toda em ❌. Este PR atualiza essa linha e a lista de testes da US5.

## O que o card pede

| Critério | Como fica |
| --- | --- |
| Só o coordenador recusa | `ensure(can_refuse_ticket(user))` no serviço (SU03) → 403 |
| Motivo obrigatório | vazio ou só espaços → `TicketRuleError` |
| Só se `ABERTO` ou `ATRIBUIDO` | `Ticket.is_refusable`, conferido no serviço |
| Status vira `RECUSADO`, com data e motivo | `status = RECUSADO`, `refused_at = agora`, `refusal_reason = motivo` |
| O solicitante consulta o motivo | o detalhe já mostra "Recusado em" e "Motivo da recusa" desde a SU05; o PR acrescenta o teste pelo lado do solicitante |

## Decisões para revisar

| Decisão | Motivo |
| --- | --- |
| **Mesmo desenho da SU06** (serviço com motivo, rota só POST, modal da PA01 no detalhe) | A recusa é o "cancelamento do coordenador": muda o status para uma saída, com motivo obrigatório e só a partir de aberto ou atribuído. Repetir o padrão deixa o código previsível para o time e para o PA10. |
| **Constante própria `REFUSABLE_STATUSES`** (aberto, atribuído), em vez de reaproveitar `CANCELLABLE_STATUSES` | Hoje os dois conjuntos são iguais, mas são regras de histórias diferentes (US3 e US5). Com constantes separadas, mudar uma regra não muda a outra sem querer. `docs/modelagem-banco.md` e `CLAUDE.md` são atualizados. |
| **Recusar um `ATRIBUIDO` mantém técnico, prioridade e prazo** | Preserva o histórico, como no cancelamento (SU06). O chamado sai da carga do técnico sozinho, porque `RECUSADO` não está em `TECHNICIAN_LOAD_STATUSES` (libera vaga na Recusa 1), e também libera a vaga do solicitante na US1. |
| **Botão só no detalhe**, não na fila | O PA10 pede o botão "na visualização do chamado". O coordenador lê a descrição antes de recusar; a fila já leva ao detalhe. |
| **Depois de recusar, volta ao detalhe** (e não à fila) | O PA10 pede "atualizar o status" e "exibir o motivo registrado na visualização do chamado". O detalhe mostra as duas coisas, com a mensagem "Chamado #N recusado." |
| **Sem migration** | `refusal_reason` e `refused_at` existem desde o SU01. |

## O serviço

```python
def refuse_ticket(*, user, ticket, reason: str) -> Ticket:
    ensure(can_refuse_ticket(user), "Só o coordenador recusa chamados.")  # QUEM → 403
    reason = (reason or "").strip()
    if not reason:  # QUANDO: motivo obrigatório
        raise TicketRuleError("Informe o motivo da recusa.")
    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)  # relê
        if not ticket.is_refusable:  # QUANDO: aberto ou atribuído
            raise TicketRuleError(
                "Só é possível recusar chamados abertos ou atribuídos."
            )
        ticket.status = Ticket.Status.RECUSADO
        ticket.refused_at = timezone.now()
        ticket.refusal_reason = reason
        ticket.save(update_fields=[...])
    return ticket
```

| Detalhe | Motivo |
| --- | --- |
| **Relê o chamado travado** antes de conferir o status | O técnico pode ter iniciado o atendimento (ou o solicitante cancelado) depois de a tela carregar. A conferência precisa ver o status atual do banco. |
| `Ticket.is_refusable` | A mesma pergunta serve ao serviço e ao botão do detalhe. Igual a `is_cancellable` e `is_assignable`. |
| Sem trava no técnico | A recusa não conta carga de ninguém; só tira uma ordem. Basta a trava no chamado. |
| `update_fields` | Grava só o que a transição muda. |

### Explicação simples

> **Recusar é uma transição de status: o serviço confere quem pede (o coordenador) e quando pode (chamado aberto ou atribuído, com motivo), e só então muda o status, anota a data e guarda o motivo, que o solicitante vê no detalhe.**

## A tela

| Peça | Como fica |
| --- | --- |
| Rota | `POST /chamados/<id>/recusar/` (`tickets:refuse`), só POST (GET → 405) |
| View | `role_required(COORDENADOR)` (403 para os outros papéis) → busca em `visible_to(user)` (404 se não existe) → `services.refuse_ticket` |
| Sucesso | volta ao detalhe com "Chamado #N recusado." |
| Regra recusou (status ou motivo vazio) | volta ao detalhe com a mensagem de erro; nada muda no banco |
| Botão no detalhe | "Recusar chamado", só se `can_refuse` (coordenador **e** `is_refusable`), ao lado de "Atribuir técnico" |
| Confirmação | o botão abre o `components/modal.html` da PA01 (`data-open-dialog="recusar-chamado"`); o corpo é `tickets/partials/refuse_form.html`, com o form POST, `{% csrf_token %}` e o campo `reason` |
| Detalhe de um recusado | já mostra "Recusado em" e "Motivo da recusa" (SU05) |

O back-end entrega a versão mínima com os componentes da PA01. O **PA10** cuida do visual e da validação visual do motivo.

## Comportamento esperado

| Situação | Resposta | Banco |
| --- | --- | --- |
| Coordenador recusa `ABERTO` ou `ATRIBUIDO`, com motivo | 302 para o detalhe + "Chamado #N recusado." | `RECUSADO`, `refused_at` e motivo preenchidos |
| Coordenador sem motivo (vazio ou só espaços) | 302 para o detalhe + "Informe o motivo da recusa." | inalterado |
| Coordenador tenta recusar `EM_ANDAMENTO`, `CONCLUIDO`, `CANCELADO` ou `RECUSADO` | 302 para o detalhe + mensagem de erro | inalterado |
| Solicitante ou técnico | 403 | inalterado |
| Chamado inexistente | 404 | — |
| Anônimo | 302 para o login | inalterado |
| `GET /chamados/<id>/recusar/` | 405 | inalterado |
| Chamado mudou para `EM_ANDAMENTO` depois de a tela carregar | recusa (o serviço relê o chamado) | inalterado |
| Solicitante abre o detalhe do próprio chamado recusado | 200, com a data e o motivo | — |

## Arquivos

```
tickets/models.py          REFUSABLE_STATUSES, is_refusable
tickets/services.py        refuse_ticket
tickets/forms.py           TicketRefuseForm (campo reason, para desenhar o modal)
tickets/views.py           ticket_refuse; can_refuse e refuse_form no TicketDetailView
tickets/urls.py            chamados/<pk>/recusar/
tickets/templates/tickets/partials/refuse_form.html; botão e modal em ticket_detail.html
tickets/tests/unit/        test_services (RefuseTicketTests), test_models, test_forms
tickets/tests/integration/test_refuse_ticket.py
docs/modelagem-banco.md, CLAUDE.md, docs/plano-pl11-testes.md   constante nova e linha da US5
```

## Testes

- **Serviço** (`test_services.py`):
  - recusa `ABERTO` e `ATRIBUIDO` (status, `refused_at`, motivo sem os espaços das pontas);
  - recusar um `ATRIBUIDO` mantém técnico e prioridade e tira a ordem da carga do técnico;
  - recusa sem motivo e com motivo só de espaços;
  - recusa os outros 4 status (inclusive recusar duas vezes);
  - solicitante e técnico → `PermissionDenied`;
  - **instância velha**: o chamado foi iniciado no banco depois de carregado → recusa.
  - Em toda recusa, o banco fica inalterado.
- **Model**: `is_refusable` para os 6 status.
- **Form**: motivo obrigatório.
- **Integração** (`test_refuse_ticket.py`):
  - cada linha da tabela acima, conferindo a resposta **e** o banco;
  - o botão e o modal aparecem só para o coordenador com status recusável;
  - o solicitante vê o motivo no detalhe do próprio chamado;
  - recusar libera a vaga do solicitante (US1) e a do técnico (Recusa 1).

## Pontos de atenção

- **Detalhe do coordenador com dois modais possíveis** no futuro (recusar agora; outros cards podem trazer mais). Cada modal tem `modal_id` próprio (`recusar-chamado`), então não há conflito com o `cancelar-chamado` do solicitante.
- **Sem JavaScript** o botão não abre o modal, como na SU06. Dependência já aceita para o `app.js` da PA01.
- **Contrato para o PA10**: botão com `data-open-dialog="recusar-chamado"`, exibido quando `can_refuse`; form POST para `{% url 'tickets:refuse' ticket.pk %}` com `{% csrf_token %}` e o campo `reason`; contexto `refuse_form`.
- **Fora do escopo**: desfazer uma recusa (reabrir o chamado) e avisar o solicitante por e-mail.
