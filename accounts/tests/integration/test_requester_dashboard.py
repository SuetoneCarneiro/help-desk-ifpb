from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario


class RequesterDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana-painel")
        cls.bia = criar_usuario("bia-painel")
        cls.technician = criar_usuario("tecnico-painel", User.Role.TECNICO)
        cls.location, cls.category = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.ana)
        self.url = reverse("accounts:home")

    def ticket(self, requester, status=Ticket.Status.ABERTO):
        return criar_chamado(
            requester, self.location, self.category, status, self.technician
        )

    def test_indicadores_contam_status_exatos_apenas_da_solicitante(self):
        for status in Ticket.Status:
            self.ticket(self.ana, status)
        self.ticket(self.ana, Ticket.Status.ABERTO)
        alheio = self.ticket(self.bia, Ticket.Status.EM_ANDAMENTO)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["summary"],
            {"total": 7, "opened": 2, "in_progress": 1, "completed": 1},
        )
        for label, count in (
            ("Total de chamados", 7),
            ("Abertos", 2),
            ("Em andamento", 1),
            ("Concluídos", 1),
        ):
            self.assertContains(
                response, f"<div><dt>{label}</dt><dd>{count}</dd></div>", html=True
            )
        self.assertNotContains(
            response, f'href="{reverse("tickets:detail", args=[alheio.pk])}"'
        )

    def test_recentes_respeitam_data_limite_e_links_de_acompanhamento(self):
        tickets = [self.ticket(self.ana) for _ in range(6)]
        # O maior id recebe a data mais antiga para testar ordenação por data.
        Ticket.objects.filter(pk=tickets[-1].pk).update(
            created_at=timezone.now() - timedelta(days=3)
        )
        esperados = list(reversed(tickets[:-1]))

        response = self.client.get(self.url)

        self.assertEqual(list(response.context["recent_tickets"]), esperados)
        for ticket in esperados:
            self.assertContains(
                response, f'href="{reverse("tickets:detail", args=[ticket.pk])}"'
            )
        self.assertNotContains(
            response, f'href="{reverse("tickets:detail", args=[tickets[-1].pk])}"'
        )
        for route in ("tickets:create", "tickets:list"):
            self.assertContains(response, f'href="{reverse(route)}"')

    def test_estado_vazio_mesmo_quando_outra_pessoa_tem_chamados(self):
        self.ticket(self.bia)

        response = self.client.get(self.url)

        self.assertEqual(
            response.context["summary"],
            {"total": 0, "opened": 0, "in_progress": 0, "completed": 0},
        )
        self.assertContains(response, "Você ainda não abriu nenhum chamado.")
        self.assertFalse(response.context["recent_tickets"])

    def test_outros_papeis_continuam_com_o_proprio_painel(self):
        coordinator = criar_usuario("coord-painel", User.Role.COORDENADOR)
        for user in (coordinator, self.technician):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                response = self.client.get(self.url)

                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, "Resumo dos meus chamados")
                self.assertNotIn("summary", response.context)
