# Plano — SU06: cancelamento de chamados (US3)

> Gerado com apoio de IA (Claude Code) em 28/11/2026 para o card [SU06](https://trello.com/c/T9klf5gj). Revisado por Suetone: regra 404/403 aprovada e motivo do cancelamento acrescentado.
> Depende de: SU03 (`can_cancel_ticket`), SU04 (padrão dos serviços), SU05 (detalhe) e PA01 (layout, `components/modal.html`), todos na `main`.
> Par no front-end: **PA06** (Pedro Arthur), interface de cancelamento com modal de confirmação.

## O que o card pede (e o que foi acrescentado)

| Critério | Como fica |
| --- | --- |
| Só o solicitante dono cancela | `ensure(can_cancel_ticket(user, ticket))` no serviço (SU03) |
| Só se `ABERTO` ou `ATRIBUIDO` | `Ticket.is_cancellable` (usa `CANCELLABLE_STATUSES`), conferido no serviço |
| Status vira `CANCELADO` e a data é registrada | `status = CANCELADO`, `canceled_at = agora` |
| Recusa se em andamento ou concluído | `TicketRuleError` com a mensagem |
| Recusa se não for o dono | 404 para chamado que não enxerga; 403 para papel que não cancela |
| **Acrescentado: motivo do cancelamento** | campo novo `Ticket.cancellation_reason`, **obrigatório** ao cancelar; aparece no detalhe |

## Motivo do cancelamento (acréscimo ao card)

O card não pede o motivo; ele foi acrescentado por decisão do grupo.

| Decisão | Motivo |
| --- | --- |
| Campo `cancellation_reason = TextField("motivo do cancelamento", blank=True)` | Mesmo formato do `refusal_reason` (US5). `blank=True` no banco porque os chamados que não foram cancelados não têm motivo. A obrigatoriedade fica na **regra**, não na coluna. |
| Obrigatório ao cancelar (vazio ou só espaços → recusa) | Sem obrigatoriedade, o campo ficaria quase sempre vazio e não serviria para nada. Com ele, o coordenador entende por que a fila diminuiu, e o motivo entra no histórico do chamado. |
| A regra fica no serviço, e o form também marca o campo como obrigatório | O form dá o aviso na tela; o serviço garante para qualquer porta de entrada (mesmo padrão da descrição na SU04). |
| Migration `0002` com `AddField` | Coluna nova com valor padrão `""`. Os bancos existentes migram sem perder dados e **sem** precisar de `docker compose down -v`. |

## O serviço

```python
def cancel_ticket(*, user, ticket, reason: str) -> Ticket:
    ensure(can_cancel_ticket(user, ticket))  # QUEM: só o dono → 403
    reason = (reason or "").strip()
    if not reason:  # QUANDO: motivo obrigatório
        raise TicketRuleError("Informe o motivo do cancelamento.")
    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if not ticket.is_cancellable:  # QUANDO: aberto ou atribuído
            raise TicketRuleError(
                "Só é possível cancelar chamados abertos ou atribuídos."
            )
        ticket.status = Ticket.Status.CANCELADO
        ticket.canceled_at = timezone.now()
        ticket.cancellation_reason = reason
        ticket.save(update_fields=[...])
    return ticket
```

| Detalhe | Motivo |
| --- | --- |
| **Relê o chamado travado** (`select_for_update`) antes de conferir o status | O chamado que a tela carregou pode estar velho. Se o técnico iniciou o atendimento um segundo antes, a conferência precisa ver `EM_ANDAMENTO` e recusar. |
| `Ticket.is_cancellable` (propriedade nova no model) | A mesma pergunta ("este status permite cancelar?") vale para o serviço e para o template decidir se mostra o botão. Uma fonte só. |
| Mantém técnico e prioridade de um chamado `ATRIBUIDO` cancelado | Preserva o histórico. O chamado sai da carga do técnico sozinho, porque `CANCELADO` não está em `TECHNICIAN_LOAD_STATUSES` (US4). |
| Libera vaga no limite da US1 | `CANCELADO` não está em `ACTIVE_STATUSES`, então o solicitante pode abrir outro chamado. Um teste confere. |
| `update_fields` | Grava só o que mudou e deixa explícito o que a transição altera. |

### Explicação simples

> **Cancelar é uma transição de status: o serviço confere quem pede (o dono) e quando pede (aberto ou atribuído, com motivo), e só então muda o status, anota a data e guarda o motivo.**
> A tela só esconde o botão quando o cancelamento não é possível, mas quem garante é o serviço. Mesmo que alguém mande a requisição na mão, a regra vale.

## A tela

| Peça | Como fica |
| --- | --- |
| Rota | `POST /chamados/<id>/cancelar/` (`tickets:cancel`), só POST (GET → 405) |
| View | `role_required(SOLICITANTE)` (403 para os outros papéis) → busca em `visible_to(user)` (404 se não enxerga) → `services.cancel_ticket` |
| Sucesso | volta ao detalhe com "Chamado #N cancelado." |
| Regra recusou (status ou motivo vazio) | volta ao detalhe com a mensagem de erro; nada muda no banco |
| Botão no detalhe | só aparece se `can_cancel` (contexto do `TicketDetailView` = dono **e** `is_cancellable`) |
| Confirmação | o botão abre o `components/modal.html` da PA01 (`data-open-dialog`); o modal contém o form POST com `{% csrf_token %}` e o campo do motivo |
| Detalhe de um cancelado | mostra "Cancelado em" e "Motivo do cancelamento" |

O back-end entrega a versão mínima, funcionando com os componentes da PA01. O **PA06** cuida do visual e dos textos do modal.

## Regra de resposta (decidida em 28/11, vale para todo o sistema)

A convenção da SU03 dizia "cancelar o de outra pessoa → 403". Na SU05 adotamos **404 para chamado que o usuário não enxerga**, para não revelar que ele existe. Se o cancelamento respondesse 403 para o chamado alheio, bastaria mandar `POST /chamados/7/cancelar/` para descobrir que o #7 existe, desfazendo a proteção da SU05.

| Situação | Resposta |
| --- | --- |
| Chamado que o usuário **não enxerga**: de outro solicitante, de outro técnico ou inexistente | **404** |
| Papel que **não permite a ação** (ex.: técnico ou coordenador tentando cancelar) | **403** |
| Pode, mas a regra de negócio recusa (status, motivo vazio) | mensagem de erro e volta ao detalhe |

A tabela de convenção em `docs/plano-su03-permissoes.md` e o `CLAUDE.md` são atualizados neste PR.

## Comportamento esperado

| Situação | Resposta | Banco |
| --- | --- | --- |
| Dono cancela chamado `ABERTO` ou `ATRIBUIDO`, com motivo | 302 para o detalhe + "Chamado #N cancelado." | `CANCELADO`, `canceled_at` e motivo preenchidos |
| Dono sem motivo (vazio ou só espaços) | 302 para o detalhe + "Informe o motivo do cancelamento." | inalterado |
| Dono tenta cancelar `EM_ANDAMENTO`, `CONCLUIDO`, `CANCELADO` ou `RECUSADO` | 302 para o detalhe + mensagem de erro | inalterado |
| Outro solicitante, ou chamado inexistente | 404 | inalterado |
| Coordenador ou técnico | 403 | inalterado |
| Anônimo | 302 para o login | inalterado |
| `GET /chamados/<id>/cancelar/` | 405 | inalterado |
| Chamado mudou para `EM_ANDAMENTO` depois de a tela carregar | recusa (o serviço relê o chamado) | inalterado |

## Testes

- **Serviço** (`test_services.py`):
  - cancela `ABERTO` e `ATRIBUIDO` (status, `canceled_at`, motivo sem os espaços das pontas, técnico preservado, sai da carga do técnico);
  - recusa sem motivo e com motivo só de espaços;
  - recusa os outros 4 status;
  - não dono, coordenador e técnico → `PermissionDenied`;
  - **instância velha**: o chamado foi iniciado no banco depois de carregado → recusa.
  - Em toda recusa, o banco fica inalterado.
- **Model**: `is_cancellable` para os 6 status.
- **Form**: motivo obrigatório.
- **Integração** (`test_cancel_ticket.py`):
  - cada linha da tabela acima, conferindo a resposta **e** o banco;
  - o botão e o modal aparecem só para o dono com status cancelável;
  - o motivo aparece no detalhe de um cancelado;
  - depois de cancelar um de 3 ativos, o solicitante consegue abrir outro (US1).

## Pontos de atenção

- **Sem JavaScript** o botão que abre o modal não faz nada. O `app.js` da PA01 já é necessário para o menu no celular, então a dependência é aceitável. Fica registrada para o PA06.
- **Cards do Trello**: o motivo do cancelamento foi acrescentado em 28/11 às descrições da SU06 e da PA06 (seção "Acréscimo"), com o contrato do modal para o Pedro Arthur.
- **Observação sobre o PR #9**: o título ("Feat/pa01 estrutura visual") não segue `tipo: descrição`. Passou porque o merge foi um *merge commit*; com *Squash and merge*, o título vira a mensagem do commit e o CI recusaria.
