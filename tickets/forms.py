from datetime import datetime, timedelta
from types import MappingProxyType

from django import forms
from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import User

from .models import Category, Location, Ticket


class TicketOpenForm(forms.ModelForm):
    """US1: só o que o solicitante informa.

    Solicitante, status e datas não aparecem aqui: o serviço define a partir
    do usuário logado, e nada que venha no POST consegue trocá-los.
    """

    class Meta:
        model = Ticket
        fields = ("location", "category", "description")


class TicketCancelForm(forms.Form):
    """US3: confirmação do cancelamento, com o motivo (acréscimo ao card SU06)."""

    reason = forms.CharField(
        label="Motivo do cancelamento",
        widget=forms.Textarea(attrs={"rows": 3}),
    )


class TicketRefuseForm(forms.Form):
    """US5: confirmação da recusa, com o motivo que o solicitante vai ler."""

    reason = forms.CharField(
        label="Motivo da recusa",
        widget=forms.Textarea(attrs={"rows": 3}),
    )


class TicketCompleteForm(forms.Form):
    """US10: descrição do serviço realizado.

    O mínimo de 20 caracteres (Recusa 3) é regra do serviço, não do form: assim
    a mensagem é a mesma por qualquer porta de entrada.
    """

    resolution = forms.CharField(
        label="Descrição do serviço realizado",
        help_text=f"Pelo menos {Ticket.MIN_RESOLUTION_LENGTH} caracteres.",
        widget=forms.Textarea(attrs={"rows": 4}),
    )


class CategoryLocationFilterForm(forms.Form):
    """Filtros por tipo de equipamento e local, comuns à fila e à consulta geral.

    Todos os filtros são opcionais e chegam por GET. Um valor inválido vira erro
    do form e aquele filtro é ignorado; os outros continuam valendo.
    """

    category = forms.ModelChoiceField(
        Category.objects.all(),
        label="Tipo de equipamento",
        required=False,
        empty_label="Todos",
    )
    location = forms.ModelChoiceField(
        Location.objects.all(), label="Local", required=False, empty_label="Todos"
    )

    def apply(self, queryset, now: datetime | None = None):
        """Aplica ao queryset os filtros que passaram na validação."""
        self.is_valid()
        data = self.cleaned_data
        if data.get("category"):
            queryset = queryset.filter(category=data["category"])
        if data.get("location"):
            queryset = queryset.filter(location=data["location"])
        return queryset


class TicketQueueFilterForm(CategoryLocationFilterForm):
    """US4: filtros da fila do coordenador, mais o tempo de espera."""

    WAITING_CHOICES = (
        ("", "Qualquer"),
        ("24h", "Mais de 24 horas"),
        ("3d", "Mais de 3 dias"),
        ("7d", "Mais de 7 dias"),
    )
    WAITING_PERIODS = MappingProxyType(
        {
            "24h": timedelta(hours=24),
            "3d": timedelta(days=3),
            "7d": timedelta(days=7),
        }
    )

    waiting = forms.ChoiceField(
        label="Tempo de espera", choices=WAITING_CHOICES, required=False
    )

    def apply(self, queryset, now: datetime | None = None):
        queryset = super().apply(queryset, now)
        if waiting := self.cleaned_data.get("waiting"):
            limit = (now or timezone.now()) - self.WAITING_PERIODS[waiting]
            queryset = queryset.filter(created_at__lte=limit)
        return queryset


class TicketOverviewFilterForm(CategoryLocationFilterForm):
    """US6: filtros da consulta geral do coordenador.

    Além de tipo e local: status, técnico responsável (com "sem técnico") e
    só atrasados (a regra de atraso é a do model, ``TicketQuerySet.overdue``).
    """

    NO_TECHNICIAN = "sem"

    status = forms.ChoiceField(
        label="Status",
        choices=(("", "Todos"), *Ticket.Status.choices),
        required=False,
    )
    technician = forms.ChoiceField(label="Técnico responsável", required=False)
    overdue = forms.BooleanField(label="Só atrasados", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Todos os técnicos, inclusive desativados: o histórico continua filtrável.
        technicians = User.objects.filter(role=User.Role.TECNICO).order_by(
            "first_name", "username"
        )
        self.fields["technician"].choices = (
            ("", "Todos"),
            (self.NO_TECHNICIAN, "Sem técnico"),
            *((str(t.pk), t.get_full_name() or t.username) for t in technicians),
        )

    def apply(self, queryset, now: datetime | None = None):
        queryset = super().apply(queryset, now)
        data = self.cleaned_data
        if data.get("status"):
            queryset = queryset.filter(status=data["status"])
        if technician := data.get("technician"):
            if technician == self.NO_TECHNICIAN:
                queryset = queryset.filter(technician__isnull=True)
            else:
                queryset = queryset.filter(technician_id=int(technician))
        if data.get("overdue"):
            queryset = queryset.overdue(now)
        return queryset


class ProductivityReportForm(forms.Form):
    """US7: período do relatório de produtividade (datas inclusive)."""

    start = forms.DateField(
        label="Data inicial",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    end = forms.DateField(
        label="Data final",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start"), cleaned.get("end")
        if start and end and start > end:
            raise forms.ValidationError(
                "A data inicial precisa ser anterior ou igual à data final."
            )
        return cleaned


def technicians_with_load():
    """Técnicos ativos, cada um com ``load``: quantas ordens conta na Recusa 1."""
    return (
        User.objects.filter(role=User.Role.TECNICO, is_active=True)
        .annotate(
            load=Count(
                "assigned_tickets",
                filter=Q(assigned_tickets__status__in=Ticket.TECHNICIAN_LOAD_STATUSES),
            )
        )
        .order_by("first_name", "username")
    )


class TechnicianChoiceField(forms.ModelChoiceField):
    """Mostra a carga ao lado do nome, para o coordenador ver quem está livre."""

    def label_from_instance(self, obj):
        name = obj.get_full_name() or obj.username
        label = f"{name} — {obj.load} de {Ticket.MAX_LOAD_PER_TECHNICIAN} ordens"
        if obj.load >= Ticket.MAX_LOAD_PER_TECHNICIAN:
            label += " (no limite)"
        return label


class TicketAssignForm(forms.Form):
    """US4: técnico responsável e prioridade. O prazo sai da prioridade.

    O técnico no limite continua na lista (com a carga no rótulo): quem recusa
    é o serviço, e a recusa precisa poder ser vista pela tela.
    """

    technician = TechnicianChoiceField(
        queryset=User.objects.none(), label="Técnico responsável"
    )
    priority = forms.TypedChoiceField(
        label="Prioridade",
        choices=(("", "---------"), *Ticket.Priority.choices),
        coerce=int,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["technician"].queryset = technicians_with_load()
