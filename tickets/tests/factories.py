"""Ajudantes para montar dados de teste dos chamados."""

from datetime import datetime

from django.utils import timezone

from accounts.models import User
from tickets.models import Category, Location, Ticket

SENHA = "senha-de-teste-123"

# Mensagem da Recusa 1 (US4). O limite fica escrito por extenso: ele vem da
# história, e não de Ticket.MAX_LOAD_PER_TECHNICIAN.
RECUSA_1 = (
    "{nome} já tem 5 ordens atribuídas ou em andamento. "
    "Escolha outro técnico ou aguarde a conclusão de uma delas."
)

# Mensagem da Recusa 2 (US9), no serviço. Pela tela, outro técnico recebe 404.
RECUSA_2 = "Só o técnico designado inicia o atendimento."

# Mensagem da Recusa 3 (US10). O mínimo fica por extenso, como na RECUSA_1.
RECUSA_3 = (
    "Descreva o serviço realizado com pelo menos 20 caracteres (a descrição tem {n})."
)

# Status que exigem técnico e prioridade (CheckConstraint do model).
EM_ATENDIMENTO = (
    Ticket.Status.ATRIBUIDO,
    Ticket.Status.EM_ANDAMENTO,
    Ticket.Status.CONCLUIDO,
)


def criar_usuario(username, role=User.Role.SOLICITANTE):
    return User.objects.create_user(username=username, password=SENHA, role=role)


def criar_local_e_tipo():
    return (
        Location.objects.create(name="Bloco A — Lab 1"),
        Category.objects.create(name="Computador"),
    )


def criar_chamado(
    requester, location, category, status=Ticket.Status.ABERTO, technician=None
):
    extra = {}
    if status in EM_ATENDIMENTO:
        extra = {"technician": technician, "priority": Ticket.Priority.MEDIA}
    return Ticket.objects.create(
        requester=requester,
        location=location,
        category=category,
        description="Computador não liga.",
        status=status,
        **extra,
    )


def local(ano, mes, dia, hora=0, minuto=0):
    """Data e hora no fuso do sistema (America/Sao_Paulo)."""
    return timezone.make_aware(datetime(ano, mes, dia, hora, minuto))


def ajustar_datas(ticket, **datas):
    """Grava carimbos de tempo direto no banco (``created_at`` é automático)."""
    Ticket.objects.filter(pk=ticket.pk).update(**datas)
    ticket.refresh_from_db()
    return ticket
