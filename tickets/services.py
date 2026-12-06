"""Regras de negócio e transições de status dos chamados.

Cada serviço segue a mesma ordem:

1. **Quem** pode: ``ensure(can_...)`` das políticas → ``PermissionDenied`` (403).
2. **Quando** pode: regra de negócio → ``TicketRuleError``, com a mensagem que a
   tela mostra ao usuário.
3. Grava.

A view só chama o serviço e traduz a exceção. Assim a regra vale igual para
qualquer porta de entrada (tela, admin, shell ou API).
"""

import math
import unicodedata
from datetime import date, datetime, time, timedelta

from django.db import transaction
from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q
from django.utils import timezone

from accounts.models import User

from .models import Ticket
from .policies import (
    can_assign_ticket,
    can_cancel_ticket,
    can_complete_ticket,
    can_open_ticket,
    can_refuse_ticket,
    can_start_ticket,
    can_view_reports,
    ensure,
)


class TicketRuleError(Exception):
    """Uma regra de negócio recusou a operação. A mensagem vai para o usuário."""


def open_ticket(*, requester, location, category, description: str) -> Ticket:
    """US1: o solicitante abre um chamado, que nasce ``ABERTO``.

    Recusa sem local, sem tipo de equipamento ou sem descrição, e quando o
    solicitante já tem ``Ticket.MAX_ACTIVE_PER_REQUESTER`` chamados ativos.
    """
    ensure(can_open_ticket(requester), "Só solicitantes podem abrir chamados.")

    description = (description or "").strip()
    if location is None or category is None or not description:
        raise TicketRuleError(
            "Informe o local, o tipo de equipamento e a descrição do problema."
        )

    with transaction.atomic():
        # Trava o solicitante: dois envios ao mesmo tempo não passam juntos pela
        # contagem. No SQLite as escritas já são serializadas; no PostgreSQL é
        # esta trava que garante.
        User.objects.select_for_update().get(pk=requester.pk)
        active = Ticket.objects.filter(requester=requester).active().count()
        if active >= Ticket.MAX_ACTIVE_PER_REQUESTER:
            raise TicketRuleError(
                f"Você já tem {Ticket.MAX_ACTIVE_PER_REQUESTER} chamados ativos. "
                "Aguarde a conclusão de um deles ou cancele algum para abrir outro."
            )
        return Ticket.objects.create(
            requester=requester,
            location=location,
            category=category,
            description=description,
        )


def cancel_ticket(*, user, ticket: Ticket, reason: str) -> Ticket:
    """US3: o solicitante dono cancela um chamado aberto ou atribuído.

    O motivo é obrigatório (acréscimo ao card SU06). O chamado é relido com
    trava antes de conferir o status: se o técnico iniciou o atendimento depois
    de a tela carregar, o cancelamento é recusado.
    """
    ensure(can_cancel_ticket(user, ticket), "Só quem abriu o chamado pode cancelá-lo.")

    reason = (reason or "").strip()
    if not reason:
        raise TicketRuleError("Informe o motivo do cancelamento.")

    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if not ticket.is_cancellable:
            raise TicketRuleError(
                "Só é possível cancelar chamados abertos ou atribuídos. "
                f"Este está {ticket.get_status_display().lower()}."
            )
        ticket.status = Ticket.Status.CANCELADO
        ticket.canceled_at = timezone.now()
        ticket.cancellation_reason = reason
        ticket.save(
            update_fields=["status", "canceled_at", "cancellation_reason", "updated_at"]
        )
    return ticket


def assign_ticket(*, user, ticket: Ticket, technician, priority: int) -> Ticket:
    """US4: o coordenador atribui um chamado aberto a um técnico, com prioridade.

    O prazo sai da prioridade (``Ticket.deadline_for``). **Recusa 1**: o técnico
    que já tem ``Ticket.MAX_LOAD_PER_TECHNICIAN`` ordens atribuídas ou em
    andamento não recebe outra.
    """
    ensure(can_assign_ticket(user), "Só o coordenador atribui chamados.")

    if technician is None or not technician.is_tecnico or not technician.is_active:
        raise TicketRuleError("Escolha um técnico de TI ativo.")
    if priority not in Ticket.Priority.values:
        raise TicketRuleError("Escolha a prioridade do chamado.")

    with transaction.atomic():
        # Trava o técnico antes de contar a carga: duas atribuições ao mesmo
        # tempo não passam juntas pela contagem (mesma técnica da SU04). A ordem
        # das travas é sempre técnico e depois chamado.
        User.objects.select_for_update().get(pk=technician.pk)
        # Relê o chamado: ele pode ter sido cancelado ou atribuído depois de a
        # tela carregar.
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if not ticket.is_assignable:
            raise TicketRuleError(
                "Só chamados abertos podem ser atribuídos. "
                f"Este está {ticket.get_status_display().lower()}."
            )
        load = Ticket.objects.filter(technician=technician).technician_load().count()
        if load >= Ticket.MAX_LOAD_PER_TECHNICIAN:
            name = technician.get_full_name() or technician.username
            raise TicketRuleError(
                f"{name} já tem {Ticket.MAX_LOAD_PER_TECHNICIAN} ordens atribuídas "
                "ou em andamento. Escolha outro técnico ou aguarde a conclusão de "
                "uma delas."
            )

        now = timezone.now()
        ticket.technician = technician
        ticket.priority = priority
        ticket.status = Ticket.Status.ATRIBUIDO
        ticket.assigned_at = now
        ticket.due_at = Ticket.deadline_for(priority, now)
        ticket.save(
            update_fields=[
                "technician",
                "priority",
                "status",
                "assigned_at",
                "due_at",
                "updated_at",
            ]
        )
    return ticket


def refuse_ticket(*, user, ticket: Ticket, reason: str) -> Ticket:
    """US5: o coordenador recusa um chamado aberto ou atribuído, com motivo.

    O chamado é relido com trava antes de conferir o status: se o técnico iniciou
    o atendimento depois de a tela carregar, a recusa é rejeitada. Um chamado
    atribuído mantém técnico e prioridade como histórico e sai da carga do
    técnico, porque ``RECUSADO`` não está em ``TECHNICIAN_LOAD_STATUSES``.
    """
    ensure(can_refuse_ticket(user), "Só o coordenador recusa chamados.")

    reason = (reason or "").strip()
    if not reason:
        raise TicketRuleError("Informe o motivo da recusa.")

    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if not ticket.is_refusable:
            raise TicketRuleError(
                "Só é possível recusar chamados abertos ou atribuídos. "
                f"Este está {ticket.get_status_display().lower()}."
            )
        ticket.status = Ticket.Status.RECUSADO
        ticket.refused_at = timezone.now()
        ticket.refusal_reason = reason
        ticket.save(
            update_fields=["status", "refused_at", "refusal_reason", "updated_at"]
        )
    return ticket


def default_productivity_period() -> tuple[date, date]:
    end = timezone.localdate()
    return end - timedelta(days=30), end


def productivity_report(*, user, start: date, end: date) -> list[dict]:
    """US7: produtividade de cada técnico nas ordens concluídas no período.

    Entra a ordem ``CONCLUIDO`` cuja data de conclusão cai entre ``start`` e
    ``end``, as duas inclusive, no horário local. Para cada técnico:

    - ``completed``: quantas ordens concluiu;
    - ``avg_service_time``: média de conclusão − início (``None`` sem ordens);
    - ``on_time_percent``: % concluídas até o prazo, inteiro (``None`` sem ordens).

    Técnicos ativos aparecem mesmo sem ordens; um técnico desativado só aparece
    se concluiu ordens no período. Quem concluiu mais vem primeiro.
    """
    ensure(can_view_reports(user), "Só o coordenador vê o relatório de produtividade.")
    if start > end:
        raise TicketRuleError(
            "A data inicial precisa ser anterior ou igual à data final."
        )

    begin = timezone.make_aware(datetime.combine(start, time.min))
    finish = timezone.make_aware(datetime.combine(end + timedelta(days=1), time.min))
    in_period = Q(
        assigned_tickets__status=Ticket.Status.CONCLUIDO,
        assigned_tickets__completed_at__gte=begin,
        assigned_tickets__completed_at__lt=finish,
    )
    on_time = Q(assigned_tickets__completed_at__lte=F("assigned_tickets__due_at"))
    service_time = ExpressionWrapper(
        F("assigned_tickets__completed_at") - F("assigned_tickets__started_at"),
        output_field=DurationField(),
    )
    technicians = (
        User.objects.filter(role=User.Role.TECNICO)
        .annotate(
            completed=Count("assigned_tickets", filter=in_period),
            on_time=Count("assigned_tickets", filter=in_period & on_time),
            avg_service_time=Avg(service_time, filter=in_period),
        )
        .filter(Q(is_active=True) | Q(completed__gt=0))
        .order_by("-completed", "first_name", "username")
    )
    return [
        {
            "technician": technician,
            "completed": technician.completed,
            "avg_service_time": technician.avg_service_time,
            "on_time_percent": (
                # Arredonda meio para cima (66,7 → 67; 12,5 → 13).
                math.floor(technician.on_time * 100 / technician.completed + 0.5)
                if technician.completed
                else None
            ),
        }
        for technician in technicians
    ]


def start_ticket(*, user, ticket: Ticket) -> Ticket:
    """US9: o técnico designado inicia o atendimento de uma ordem atribuída.

    **Recusa 2**: só o técnico designado inicia (``can_start_ticket``). A ordem é
    relida com trava: se o coordenador a recusou depois de a tela carregar, o
    início é recusado.
    """
    ensure(
        can_start_ticket(user, ticket), "Só o técnico designado inicia o atendimento."
    )

    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if not ticket.is_startable:
            raise TicketRuleError(
                "Só é possível iniciar ordens atribuídas. "
                f"Esta está {ticket.get_status_display().lower()}."
            )
        ticket.status = Ticket.Status.EM_ANDAMENTO
        ticket.started_at = timezone.now()
        ticket.save(update_fields=["status", "started_at", "updated_at"])
    return ticket


def complete_ticket(*, user, ticket: Ticket, resolution: str) -> Ticket:
    """US10: o técnico designado conclui uma ordem em andamento.

    **Recusa 3**: a descrição do serviço precisa ter pelo menos
    ``Ticket.MIN_RESOLUTION_LENGTH`` caracteres, contados depois de tirar os
    espaços das pontas. A quebra de linha (``\\r\\n`` no envio do navegador) e a
    letra acentuada (mesmo decomposta, NFD) contam um caractere cada. A ordem sai
    da carga do técnico e entra no relatório de produtividade (US7).
    """
    ensure(can_complete_ticket(user, ticket), "Só o técnico designado conclui a ordem.")

    resolution = unicodedata.normalize("NFC", resolution or "")
    resolution = resolution.replace("\r\n", "\n").strip()
    if len(resolution) < Ticket.MIN_RESOLUTION_LENGTH:
        raise TicketRuleError(
            "Descreva o serviço realizado com pelo menos "
            f"{Ticket.MIN_RESOLUTION_LENGTH} caracteres "
            f"(a descrição tem {len(resolution)})."
        )

    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if not ticket.is_completable:
            raise TicketRuleError(
                "Só é possível concluir ordens em andamento. "
                f"Esta está {ticket.get_status_display().lower()}."
            )
        ticket.status = Ticket.Status.CONCLUIDO
        ticket.completed_at = timezone.now()
        ticket.resolution = resolution
        ticket.save(
            update_fields=["status", "completed_at", "resolution", "updated_at"]
        )
    return ticket
