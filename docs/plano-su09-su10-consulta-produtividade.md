# Plano — SU09 e SU10: consulta geral com atrasos (US6) e produtividade por técnico (US7)

> Gerado com apoio de IA (Claude Code) em 01/12/2026 para os cards [SU09](https://trello.com/c/IL6OiwaI) e [SU10](https://trello.com/c/vvn5HR8S). Decisões em aberto respondidas pelo Suetone em 01/12 (seção "Decisões do Suetone"); plano revisado e implementado como planejado.
> Depende de: SU01 (`due_at`, carimbos de tempo, `overdue()` e `is_overdue`), SU03 (`can_view_all_tickets`, `can_view_reports`), SU07 (padrão de filtros por GET com paginação) e PL17 (`seed` com ordens concluídas e atrasadas). Todos estão na `main`.
> Pares no front-end: **PA11** (visão geral e atrasos), **PA12** (relatório de produtividade) e parte do **PA07** (painel do coordenador), do Pedro Arthur.

## Por que juntos

As duas são telas **só de leitura** do coordenador: não há transição de status, trava nem migration. Mexem nos mesmos arquivos (`views.py`, `urls.py`, `forms.py`, menu e painel do coordenador), então dois PRs paralelos entrariam em conflito. Um PR só destrava PA11, PA12 e PA07 de uma vez.

Para a revisão ficar leve: **um commit `feat` por card** (SU09 e SU10) e este plano dividido em duas partes.

## Decisões do Suetone (01/12)

| Pergunta | Decisão | Consequência no código |
| --- | --- | --- |
| Qual data decide se a ordem entra no período (SU10)? | **Data de conclusão** | `completed_at` entre `start 00:00` e `end+1 00:00`, em horário local |
| O que mostrar sem datas (SU10)? | **Últimos 30 dias** | o form nasce com `start = hoje − 30` e `end = hoje`; a página já abre com a tabela |
| Técnico sem ordens no período (SU10)? | **Aparece com 0 e "—"** | a lista parte dos técnicos ativos; um técnico desativado só aparece se concluiu ordens no período (para não sumir com o histórico dele) |
| Filtros da consulta geral (SU09)? | **Status, técnico, só atrasados, local e tipo** | `TicketOverviewFilterForm` com os cinco; técnico inclui a opção "sem técnico"; local e tipo seguem o mesmo padrão da fila (SU07) |

---

## Parte 1 — SU09: consulta geral e atrasos (US6)

### O que o card pede

| Critério | Como fica |
| --- | --- |
| Visão de todos os chamados do campus | `GET /chamados/todos/` (`tickets:overview`), a partir de `Ticket.objects.visible_to(coordenador)` |
| Colunas: número, solicitante, local, tipo, status, técnico, prioridade, prazo | tabela com `select_related` (número de consultas fixo) |
| Identificar atrasados | etiqueta "(atrasado)" do `components/status.html`, que já usa `Ticket.is_overdue` |
| Atrasado = prazo vencido e ainda não concluído nem encerrado | já é a regra do model: `overdue()` só considera `ATRIBUIDO` e `EM_ANDAMENTO` com `due_at` no passado. Aberto não tem prazo; concluído, cancelado e recusado estão encerrados |
| Filtros | form GET `TicketOverviewFilterForm`: status, técnico responsável (com "sem técnico"), só atrasados, local e tipo |
| Só o coordenador | `RoleRequiredMixin` (403 para os outros papéis) |

### Decisões já tomadas

| Decisão | Motivo |
| --- | --- |
| **Ordem: do mais novo para o mais antigo** | Mesma ordem de "Meus chamados" (SU05). A urgência fica com o filtro "só atrasados" e com o contador de atrasados no topo. |
| **Contador "N chamados atrasados"** no topo da página, com link para o filtro | O coordenador vê o problema sem rolar a tabela. O mesmo número serve ao card de atrasados do painel (PA07). |
| 20 por página, com os filtros mantidos na paginação (`{% querystring %}`) | Mesmo padrão da fila (SU07). |
| A fila (SU07) continua separada | A fila é o trabalho do dia ("o que falta atribuir"); a consulta geral é o acompanhamento ("como está tudo"). |

### Comportamento esperado

| Situação | Resposta |
| --- | --- |
| Coordenador abre a consulta | 200, todos os chamados, do mais novo ao mais antigo, com técnico, prioridade e prazo |
| Ordem atribuída ou em andamento com prazo vencido | aparece com "(atrasado)" e entra no contador |
| Ordem concluída depois do prazo, aberta, cancelada ou recusada | **não** aparece como atrasada |
| Filtros (cada um e combinados) | só os chamados que atendem a todos; filtro inválido vira erro e é ignorado |
| Solicitante ou técnico | 403 |
| Anônimo | 302 para o login |

---

## Parte 2 — SU10: produtividade por técnico (US7)

### O que o card pede

| Critério | Como fica |
| --- | --- |
| Período com data inicial e final | form GET `ProductivityReportForm` (`start`, `end`), com `start ≤ end` |
| Ordens concluídas por técnico | `Count` das ordens `CONCLUIDO` do técnico no período |
| Tempo médio de atendimento | média de `completed_at − started_at` (o card pede início e conclusão) |
| Percentual no prazo | concluídas com `completed_at ≤ due_at`, dividido pelas concluídas, arredondado para inteiro |
| Agrupado por técnico | uma consulta só, com `values("technician")` + `annotate` (testado no SQLite com os dados do `seed`) |
| Só o coordenador | view com `RoleRequiredMixin` **e** `ensure(can_view_reports)` no cálculo |
| Nada fora do período | entra a ordem cuja **data de conclusão** (`completed_at`) cai no período |

### Onde fica o cálculo

```python
# tickets/services.py
def productivity_report(*, user, start: date, end: date) -> list[dict]:
    ensure(can_view_reports(user), "Só o coordenador vê o relatório de produtividade.")
    # período em horário local: de start 00:00 até end+1 00:00 (o dia final inteiro)
    ...
    # por técnico: completed, avg_service_time (timedelta ou None), on_time_percent (int ou None)
```

| Detalhe | Motivo |
| --- | --- |
| **Em `services.py`**, com `ensure` | "No prazo" e "tempo de atendimento" são definições de regra de negócio, e o relatório precisa valer igual por qualquer porta de entrada (`CLAUDE.md`). |
| Período em horário local (`America/Sao_Paulo`) | Quem escolhe "30/11" espera o dia 30/11 do relógio do campus, não o do UTC. |
| Data final **inclusive** | "De 01/11 a 30/11" precisa incluir o que foi concluído às 17 h do dia 30. |
| Ordem concluída sem `started_at` (não acontece pelo fluxo normal) | conta como concluída, mas fica fora da média de tempo (a média ignora valores nulos) |
| Ordem concluída sem `due_at` (idem) | conta como fora do prazo |
| Tempo médio exibido como "2 d 14 h" ou "8 h 30 min" | filtro de template `duration` em `tickets/templatetags/ticket_extras.py`, testado à parte |

### Comportamento esperado

| Situação | Resposta |
| --- | --- |
| Coordenador abre sem escolher período | relatório dos **últimos 30 dias** (de hoje − 30 até hoje), com o form já preenchido |
| Período válido | 200, uma linha por técnico, com concluídas, tempo médio e % no prazo |
| Ordem concluída antes do início ou depois do fim do período | não entra em nenhum número |
| Técnico ativo sem ordens concluídas no período | aparece com 0 concluídas e "—" no tempo médio e no percentual |
| Data inicial depois da final, ou data inválida | 200 com o erro no form e sem tabela |
| Solicitante ou técnico | 403 |
| Anônimo | 302 para o login |

---

## Tela e navegação (as duas partes)

| Peça | Como fica |
| --- | --- |
| Rotas | `chamados/todos/` (`tickets:overview`) e `relatorios/produtividade/` (`tickets:productivity`) |
| Menu do coordenador | "Fila de chamados", **"Todos os chamados"** e **"Produtividade"** |
| Painel do coordenador | atalhos para as três telas e o número de atrasados (a parte do PA07 que depende do back-end) |
| Templates | `ticket_overview.html` e `productivity_report.html`, versão mínima com os componentes da PA01; o PA11 e o PA12 cuidam do visual e dos gráficos |

## Arquivos

```
tickets/forms.py           TicketOverviewFilterForm (.apply), ProductivityReportForm
tickets/services.py        productivity_report
tickets/views.py           TicketOverviewView, ProductivityReportView
tickets/urls.py            chamados/todos/, relatorios/produtividade/
tickets/templatetags/ticket_extras.py   filtro duration
tickets/templates/tickets/ticket_overview.html, productivity_report.html
templates/components/navigation.html, accounts/templates/accounts/home.html, accounts/views.py
tickets/tests/unit/        test_services (ProductivityReportTests), test_forms, test_templatetags
tickets/tests/integration/ test_overview.py, test_productivity.py
docs/plano-pl11-testes.md  linhas da US6 e da US7
```

Sem migration.

## Testes

- **SU09**
  - Form: cada filtro, combinados, valor inválido.
  - Integração: todos os chamados na ordem; atrasado identificado (atribuído e em andamento vencidos) e **não** identificado (concluído depois do prazo, aberto, cancelado, recusado, em andamento no prazo); contador; filtros; paginação com filtros; número de consultas fixo; 403 e login.
- **SU10**
  - Serviço, com datas controladas (`update()` nos carimbos):
    - contagem, tempo médio e percentual de cada técnico, conferidos com contas feitas à mão;
    - ordem concluída **no primeiro e no último dia** entra; **um minuto antes** do início e **no dia seguinte** ao fim não entra;
    - só `CONCLUIDO` conta (em andamento, cancelado e recusado com datas no período ficam fora);
    - concluída exatamente no prazo conta como no prazo;
    - solicitante e técnico → `PermissionDenied`.
  - Form: datas obrigatórias, `start ≤ end`.
  - Filtro `duration`: minutos, horas, dias, `None`.
  - Integração: relatório com período; período vazio; datas invertidas; 403 e login; número de consultas fixo.

## Pontos de atenção

- **Dados para a demonstração**: o `seed` já tem 3 concluídas por técnico (2 no prazo) e uma ordem atrasada para Bruno e para Carla. As duas telas aparecem preenchidas sem cadastro manual.
- **Contratos para o front**:
  - PA11: `filter_form`, `ticket_list`, `page_obj`, `is_paginated`, `overdue_count`; `ticket.is_overdue` em cada linha.
  - PA12: `form` (`start`, `end`) e `rows`, cada uma com `technician`, `completed`, `avg_service_time` (timedelta ou `None`) e `on_time_percent` (inteiro ou `None`). Os gráficos podem usar esses números direto.
- **Depois deste PR**, restam SU11, SU12 (**Recusa 2**) e SU13 (**Recusa 3**). Elas seguem o padrão da SU06/SU08 e devem vir logo em seguida.
