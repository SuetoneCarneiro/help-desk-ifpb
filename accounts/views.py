from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import render

from tickets.models import Ticket
from tickets.services import default_productivity_period, productivity_report


@login_required
def home(request):
    """Exibe o painel do papel autenticado."""
    context = {}

    if request.user.is_solicitante:
        tickets = Ticket.objects.visible_to(request.user)
        context["summary"] = tickets.aggregate(
            total=Count("pk"),
            opened=Count("pk", filter=Q(status=Ticket.Status.ABERTO)),
            in_progress=Count("pk", filter=Q(status=Ticket.Status.EM_ANDAMENTO)),
            completed=Count("pk", filter=Q(status=Ticket.Status.CONCLUIDO)),
        )
        context["recent_tickets"] = tickets.select_related(
            "location", "category"
        ).order_by("-created_at", "-pk")[:5]

    if request.user.is_tecnico:
        orders = Ticket.objects.visible_to(request.user)
        context["order_list"] = orders.for_technician_queue().select_related(
            "location", "category"
        )
        context["technician_summary"] = orders.aggregate(
            assigned=Count("pk", filter=Q(status=Ticket.Status.ATRIBUIDO)),
            in_progress=Count("pk", filter=Q(status=Ticket.Status.EM_ANDAMENTO)),
            completed=Count("pk", filter=Q(status=Ticket.Status.CONCLUIDO)),
        )

    if request.user.is_coordenador:
        tickets = Ticket.objects.visible_to(request.user)
        context["coordinator_summary"] = tickets.aggregate(
            total=Count("pk"),
            opened=Count("pk", filter=Q(status=Ticket.Status.ABERTO)),
            assigned=Count("pk", filter=Q(status=Ticket.Status.ATRIBUIDO)),
            in_progress=Count("pk", filter=Q(status=Ticket.Status.EM_ANDAMENTO)),
            completed=Count("pk", filter=Q(status=Ticket.Status.CONCLUIDO)),
        )
        context["overdue_count"] = tickets.overdue().count()
        start, end = default_productivity_period()
        rows = productivity_report(user=request.user, start=start, end=end)
        context.update(
            period_start=start,
            period_end=end,
            productivity=rows,
            max_completed=max((row["completed"] for row in rows), default=0) or 1,
        )

    return render(request, "accounts/home.html", context)
