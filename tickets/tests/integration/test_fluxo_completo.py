from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import criar_local_e_tipo, criar_usuario

Role = User.Role


class FluxoCompletoTests(TestCase):
    """Abrir (US1) → atribuir (US4) → iniciar (US9) → concluir (US10) → relatório (US7)."""

    def test_chamado_do_inicio_ao_fim_pelas_telas(self):
        ana = criar_usuario("ana")
        coord = criar_usuario("coord", Role.COORDENADOR)
        maria = criar_usuario("maria", Role.TECNICO)
        local, tipo = criar_local_e_tipo()

        self.client.force_login(ana)
        self.client.post(
            reverse("tickets:create"),
            {"location": local.pk, "category": tipo.pk, "description": "PC não liga."},
        )
        ticket = Ticket.objects.get()

        self.client.force_login(coord)
        self.client.post(
            reverse("tickets:assign", args=[ticket.pk]),
            {"technician": maria.pk, "priority": Ticket.Priority.ALTA},
        )

        self.client.force_login(maria)
        self.client.post(reverse("tickets:start", args=[ticket.pk]))
        self.client.post(
            reverse("tickets:complete", args=[ticket.pk]),
            {"resolution": "Fonte substituída e computador testado."},
        )

        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.CONCLUIDO)
        for campo in ("assigned_at", "started_at", "completed_at", "due_at"):
            self.assertIsNotNone(getattr(ticket, campo), campo)

        self.client.force_login(ana)
        detalhe = self.client.get(reverse("tickets:detail", args=[ticket.pk]))
        self.assertContains(detalhe, "Fonte substituída e computador testado.")

        self.client.force_login(coord)
        hoje = timezone.localdate().isoformat()
        relatorio = self.client.get(
            reverse("tickets:productivity"), {"start": hoje, "end": hoje}
        )
        linha = relatorio.context["rows"][0]
        self.assertEqual((linha["technician"], linha["completed"]), (maria, 1))
        self.assertEqual(linha["on_time_percent"], 100)
