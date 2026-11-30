"""Os roteiros de demonstração do README, feitos pela tela sobre os dados do seed."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets import seed
from tickets.models import Ticket
from tickets.tests.factories import RECUSA_1

Status = Ticket.Status


class DemonstracaoComSeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cenarios = seed.load().scenarios

    def entrar(self, username):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": username, "password": seed.PASSWORD},
        )
        self.assertRedirects(response, reverse("accounts:home"))

    def test_contas_do_readme_entram_pelo_login(self):
        for username, *_ in seed.USERS:
            with self.subTest(username=username):
                self.entrar(username)
                self.client.logout()

    def test_recusa_1_coordenador_atribui_ao_tecnico_no_limite(self):
        ticket = self.cenarios["recusa_1"]
        diego = User.objects.get(username="tecnico.diego")
        self.entrar("coordenador")
        url = reverse("tickets:assign", args=[ticket.pk])
        self.assertContains(
            self.client.get(url), "Diego Rocha — 5 de 5 ordens (no limite)"
        )
        response = self.client.post(url, {"technician": diego.pk, "priority": "3"})
        self.assertContains(response, RECUSA_1.format(nome="Diego Rocha"))
        ticket.refresh_from_db()
        self.assertEqual((ticket.status, ticket.technician), (Status.ABERTO, None))

    def test_recusa_2_tecnico_nao_enxerga_a_ordem_de_outro_tecnico(self):
        self.entrar("tecnico")
        alheia = self.cenarios["recusa_2"]
        propria = self.cenarios["iniciar"]
        detalhe = "tickets:detail"
        self.assertEqual(
            self.client.get(reverse(detalhe, args=[alheia.pk])).status_code, 404
        )
        self.assertEqual(
            self.client.get(reverse(detalhe, args=[propria.pk])).status_code, 200
        )

    def test_solicitante_no_limite_nao_abre_o_quarto_chamado(self):
        ticket = self.cenarios["recusa_1"]
        antes = Ticket.objects.count()
        self.entrar("solicitante")
        response = self.client.post(
            reverse("tickets:create"),
            {
                "location": ticket.location_id,
                "category": ticket.category_id,
                "description": "O mouse do laboratório parou de funcionar.",
            },
        )
        self.assertContains(response, "Você já tem 3 chamados ativos")
        self.assertEqual(Ticket.objects.count(), antes)

    def test_fila_do_coordenador_mostra_os_chamados_abertos(self):
        self.entrar("coordenador")
        response = self.client.get(reverse("tickets:queue"))
        abertos = Ticket.objects.filter(status=Status.ABERTO).count()
        self.assertEqual(len(response.context["ticket_list"]), abertos)

    def test_professor_cancela_o_chamado_do_roteiro(self):
        ticket = self.cenarios["cancelar"]
        self.entrar("professor")
        self.client.post(
            reverse("tickets:cancel", args=[ticket.pk]),
            {"reason": "O computador voltou a funcionar."},
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.CANCELADO)
