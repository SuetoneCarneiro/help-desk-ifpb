from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods
from django.views.generic import DetailView, ListView, TemplateView

from accounts.models import User
from accounts.permissions import RoleRequiredMixin, role_required

from . import services
from .forms import (
    ProductivityReportForm,
    TicketAssignForm,
    TicketCancelForm,
    TicketCompleteForm,
    TicketOpenForm,
    TicketOverviewFilterForm,
    TicketQueueFilterForm,
    TicketRefuseForm,
)
from .models import Ticket
from .policies import (
    can_assign_ticket,
    can_cancel_ticket,
    can_complete_ticket,
    can_refuse_ticket,
    can_start_ticket,
)


@require_http_methods(["GET", "POST"])
@role_required(User.Role.SOLICITANTE)
def ticket_create(request):
    """US1: formulário de abertura. A regra fica em ``services.open_ticket``."""
    form = TicketOpenForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            ticket = services.open_ticket(requester=request.user, **form.cleaned_data)
        except services.TicketRuleError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Chamado #{ticket.pk} aberto.")
            return redirect("tickets:detail", pk=ticket.pk)
    return render(request, "tickets/ticket_form.html", {"form": form})


class VisibleTicketsMixin:
    """Toda consulta de chamado parte do que o usuário enxerga (SU03)."""

    def get_queryset(self):
        return Ticket.objects.visible_to(self.request.user).select_related(
            "location", "category", "technician", "requester"
        )


class MyTicketListView(RoleRequiredMixin, VisibleTicketsMixin, ListView):
    """US2: "Meus chamados" do solicitante, do mais novo para o mais antigo.

    A consulta geral do coordenador é a SU09 e as ordens do técnico, a SU11.
    """

    allowed_roles = (User.Role.SOLICITANTE,)
    paginate_by = 20


class TicketDetailView(LoginRequiredMixin, VisibleTicketsMixin, DetailView):
    """Detalhe de um chamado, para qualquer papel.

    Chamado fora do ``visible_to`` do usuário dá 404: não revela que ele existe.
    """

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ticket = self.object
        # O botão só aparece quando o serviço aceitaria; quem garante é o serviço.
        context["can_cancel"] = (
            can_cancel_ticket(self.request.user, ticket) and ticket.is_cancellable
        )
        if context["can_cancel"]:
            context["cancel_form"] = TicketCancelForm()
        context["can_assign"] = (
            can_assign_ticket(self.request.user) and ticket.is_assignable
        )
        context["can_refuse"] = (
            can_refuse_ticket(self.request.user) and ticket.is_refusable
        )
        if context["can_refuse"]:
            context["refuse_form"] = TicketRefuseForm()
        context["can_start"] = (
            can_start_ticket(self.request.user, ticket) and ticket.is_startable
        )
        context["can_complete"] = (
            can_complete_ticket(self.request.user, ticket) and ticket.is_completable
        )
        return context


@require_http_methods(["POST"])
@role_required(User.Role.SOLICITANTE)
def ticket_cancel(request, pk):
    """US3: cancela o chamado. Regra em ``services.cancel_ticket``.

    Outro papel → 403 (``role_required``); chamado que o usuário não enxerga
    → 404 (``visible_to``); regra recusou → volta ao detalhe com a mensagem.
    """
    ticket = get_object_or_404(Ticket.objects.visible_to(request.user), pk=pk)
    try:
        services.cancel_ticket(
            user=request.user, ticket=ticket, reason=request.POST.get("reason", "")
        )
    except services.TicketRuleError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Chamado #{ticket.pk} cancelado.")
    return redirect("tickets:detail", pk=ticket.pk)


class TicketQueueView(RoleRequiredMixin, VisibleTicketsMixin, ListView):
    """US4: fila do coordenador, com os chamados abertos e os filtros.

    Os filtros chegam por GET (``?category=2&waiting=3d``) e a paginação os mantém.
    """

    allowed_roles = (User.Role.COORDENADOR,)
    paginate_by = 20
    template_name = "tickets/ticket_queue.html"

    def get_queryset(self):
        self.filter_form = TicketQueueFilterForm(self.request.GET)
        return self.filter_form.apply(super().get_queryset().queue())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        return context


@require_http_methods(["GET", "POST"])
@role_required(User.Role.COORDENADOR)
def ticket_assign(request, pk):
    """US4: atribui técnico e prioridade. Regra em ``services.assign_ticket``.

    Outro papel → 403 (``role_required``); chamado inexistente → 404; regra
    recusou (Recusa 1, status) → a página volta com a mensagem no form.
    """
    ticket = get_object_or_404(
        Ticket.objects.visible_to(request.user).select_related(
            "requester", "location", "category"
        ),
        pk=pk,
    )
    if request.method == "GET" and not ticket.is_assignable:
        messages.error(request, "Só chamados abertos podem ser atribuídos.")
        return redirect("tickets:detail", pk=ticket.pk)

    form = TicketAssignForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            ticket = services.assign_ticket(
                user=request.user, ticket=ticket, **form.cleaned_data
            )
        except services.TicketRuleError as error:
            form.add_error(None, str(error))
        else:
            name = ticket.technician.get_full_name() or ticket.technician.username
            due = date_format(timezone.localtime(ticket.due_at), "d/m/Y H:i")
            messages.success(
                request,
                f"Chamado #{ticket.pk} atribuído a {name} "
                f"(prioridade {ticket.get_priority_display()}, prazo {due}).",
            )
            return redirect("tickets:queue")
    return render(
        request, "tickets/ticket_assign.html", {"ticket": ticket, "form": form}
    )


@require_http_methods(["POST"])
@role_required(User.Role.COORDENADOR)
def ticket_refuse(request, pk):
    """US5: recusa o chamado com motivo. Regra em ``services.refuse_ticket``.

    Outro papel → 403 (``role_required``); chamado inexistente → 404; regra
    recusou (status, motivo vazio) → volta ao detalhe com a mensagem.
    """
    ticket = get_object_or_404(Ticket.objects.visible_to(request.user), pk=pk)
    try:
        services.refuse_ticket(
            user=request.user, ticket=ticket, reason=request.POST.get("reason", "")
        )
    except services.TicketRuleError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Chamado #{ticket.pk} recusado.")
    return redirect("tickets:detail", pk=ticket.pk)


class TicketOverviewView(RoleRequiredMixin, VisibleTicketsMixin, ListView):
    """US6: todos os chamados do campus, com atrasos e filtros (só coordenador).

    Atrasado é a regra do model (``TicketQuerySet.overdue``): atribuído ou em
    andamento com o prazo vencido.
    """

    allowed_roles = (User.Role.COORDENADOR,)
    paginate_by = 20
    template_name = "tickets/ticket_overview.html"

    def get_queryset(self):
        self.filter_form = TicketOverviewFilterForm(self.request.GET)
        queryset = super().get_queryset().order_by("-created_at", "-pk")
        return self.filter_form.apply(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        context["overdue_count"] = (
            Ticket.objects.visible_to(self.request.user).overdue().count()
        )
        return context


class ProductivityReportView(RoleRequiredMixin, TemplateView):
    """US7: produtividade por técnico. Cálculo em ``services.productivity_report``.

    Sem datas na URL, mostra os últimos 30 dias.
    """

    allowed_roles = (User.Role.COORDENADOR,)
    template_name = "tickets/productivity_report.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        data = self.request.GET
        if not data:
            start, end = services.default_productivity_period()
            data = {"start": start.isoformat(), "end": end.isoformat()}
        form = ProductivityReportForm(data)
        context["form"] = form
        if form.is_valid():  # o form já barra data inicial depois da final
            context["rows"] = services.productivity_report(
                user=self.request.user, **form.cleaned_data
            )
        return context


class TechnicianOrderListView(RoleRequiredMixin, VisibleTicketsMixin, ListView):
    """US8: ordens pendentes do técnico, por prioridade e prazo.

    Sem paginação: pela Recusa 1, um técnico tem no máximo 5 ordens pendentes.
    """

    allowed_roles = (User.Role.TECNICO,)
    template_name = "tickets/order_list.html"
    context_object_name = "order_list"

    def get_queryset(self):
        return super().get_queryset().for_technician_queue()


def _redirect_back(request, ticket):
    """Volta para a página de onde veio o botão (lista ou detalhe), se for daqui."""
    next_url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect("tickets:detail", pk=ticket.pk)


@require_http_methods(["POST"])
@role_required(User.Role.TECNICO)
def ticket_start(request, pk):
    """US9: inicia o atendimento. Regra em ``services.start_ticket``.

    **Recusa 2** pela tela: a ordem de outro técnico não está no ``visible_to``
    dele → 404 (não revela que ela existe). Outro papel → 403.
    """
    ticket = Ticket.objects.visible_to(request.user).filter(pk=pk).first()
    if ticket is None:
        return render(request, "tickets/start_unavailable.html", status=404)
    try:
        services.start_ticket(user=request.user, ticket=ticket)
    except services.TicketRuleError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Atendimento da ordem #{ticket.pk} iniciado.")
    return _redirect_back(request, ticket)


@require_http_methods(["GET", "POST"])
@role_required(User.Role.TECNICO)
def ticket_complete(request, pk):
    """US10: conclui a ordem com a descrição do serviço. Regra em
    ``services.complete_ticket``.

    **Recusa 3**: descrição com menos de 20 caracteres → a página volta com a
    mensagem e com o texto digitado. Ordem de outro técnico → 404; outro papel → 403.
    """
    ticket = get_object_or_404(
        Ticket.objects.visible_to(request.user).select_related(
            "requester", "location", "category"
        ),
        pk=pk,
    )
    if request.method == "GET" and not ticket.is_completable:
        messages.error(request, "Só é possível concluir ordens em andamento.")
        return redirect("tickets:detail", pk=ticket.pk)

    form = TicketCompleteForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            services.complete_ticket(
                user=request.user, ticket=ticket, **form.cleaned_data
            )
        except services.TicketRuleError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Ordem #{ticket.pk} concluída.")
            return redirect("tickets:orders")
    return render(
        request, "tickets/ticket_complete.html", {"ticket": ticket, "form": form}
    )
