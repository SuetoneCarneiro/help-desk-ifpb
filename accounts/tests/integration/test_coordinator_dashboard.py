from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario


class CoordinatorDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.coord = criar_usuario("coord-pa07", User.Role.COORDENADOR)
        cls.tech = criar_usuario("tec-pa07", User.Role.TECNICO)
        cls.owner = criar_usuario("aluno-pa07")
        cls.other = criar_usuario("prof-pa07")
        cls.location, cls.category = criar_local_e_tipo()

    def test_indicadores_e_grafico(self):
        now = timezone.now()
        for status in Ticket.Status:
            ticket = criar_chamado(
                self.owner, self.location, self.category, status, self.tech
            )
            if status == Ticket.Status.CONCLUIDO:
                Ticket.objects.filter(pk=ticket.pk).update(completed_at=now)
            elif status == Ticket.Status.ATRIBUIDO:
                Ticket.objects.filter(pk=ticket.pk).update(
                    due_at=now - timedelta(hours=1)
                )

        older = criar_chamado(
            self.other, self.location, self.category, Ticket.Status.CONCLUIDO, self.tech
        )
        Ticket.objects.filter(pk=older.pk).update(completed_at=now - timedelta(days=40))
        self.client.force_login(self.coord)
        response = self.client.get(reverse("accounts:home"))

        self.assertEqual(
            response.context["coordinator_summary"],
            {"total": 7, "opened": 1, "assigned": 1, "in_progress": 1, "completed": 2},
        )
        self.assertEqual(response.context["overdue_count"], 1)
        self.assertEqual(response.context["productivity"][0]["completed"], 1)
        self.assertContains(
            response, "<div><dt>Concluídos</dt><dd>2</dd></div>", html=True
        )
        self.assertContains(
            response,
            '<progress aria-hidden="true" value="1" max="1"></progress>',
            html=True,
        )

    def test_painel_vazio(self):
        self.client.force_login(self.coord)
        response = self.client.get(reverse("accounts:home"))
        self.assertEqual(response.context["coordinator_summary"]["total"], 0)
        self.assertContains(
            response,
            '<progress aria-hidden="true" value="0" max="1"></progress>',
            html=True,
        )

    def test_acesso_por_papel(self):
        for user in (self.owner, self.tech):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                response = self.client.get(reverse("accounts:home"))
                self.assertNotIn("coordinator_summary", response.context)
                self.assertNotContains(response, "Chamados do campus")

                for route in (
                    "tickets:queue",
                    "tickets:overview",
                    "tickets:productivity",
                ):
                    self.assertNotContains(response, reverse(route))
                    self.assertEqual(self.client.get(reverse(route)).status_code, 403)
