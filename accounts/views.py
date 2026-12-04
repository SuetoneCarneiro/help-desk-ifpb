from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import render

from tickets.models import Ticket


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
        context["technician_summary"] = Ticket.objects.visible_to(
            request.user
        ).aggregate(
            assigned=Count("pk", filter=Q(status=Ticket.Status.ATRIBUIDO)),
            in_progress=Count("pk", filter=Q(status=Ticket.Status.EM_ANDAMENTO)),
            completed=Count("pk", filter=Q(status=Ticket.Status.CONCLUIDO)),
        )

    if request.user.is_coordenador:
        context["overdue_count"] = (
            Ticket.objects.visible_to(request.user).overdue().count()
        )

    return render(request, "accounts/home.html", context)
