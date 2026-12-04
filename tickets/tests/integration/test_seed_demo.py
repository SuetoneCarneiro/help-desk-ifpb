"""Os roteiros de demonstração do README, feitos pela tela sobre os dados do seed."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets import seed
from tickets.models import Ticket
from tickets.tests.factories import RECUSA_1, RECUSA_3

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

    def test_recusa_2_bruno_tenta_iniciar_a_ordem_da_carla(self):
        ordem = self.cenarios["recusa_2"]
        iniciar = reverse("tickets:start", args=[ordem.pk])
        self.entrar("tecnico")
        detalhe = self.client.get(reverse("tickets:detail", args=[ordem.pk]))
        self.assertEqual(detalhe.status_code, 404)
        self.assertNotIn(
            ordem, self.client.get(reverse("tickets:orders")).context["order_list"]
        )
        self.assertEqual(self.client.post(iniciar).status_code, 404)
        ordem.refresh_from_db()
        self.assertEqual((ordem.status, ordem.started_at), (Status.ATRIBUIDO, None))

        self.client.logout()
        self.entrar("tecnico.carla")
        self.client.post(iniciar)
        ordem.refresh_from_db()
        self.assertEqual(ordem.status, Status.EM_ANDAMENTO)

    def test_bruno_inicia_a_propria_ordem_do_roteiro(self):
        ordem = self.cenarios["iniciar"]
        self.entrar("tecnico")
        self.client.post(reverse("tickets:start", args=[ordem.pk]))
        ordem.refresh_from_db()
        self.assertEqual(ordem.status, Status.EM_ANDAMENTO)
        self.assertIsNotNone(ordem.started_at)

    def test_recusa_3_bruno_conclui_com_descricao_curta_e_depois_completa(self):
        ordem = self.cenarios["recusa_3"]
        bruno = User.objects.get(username="tecnico")
        carga = bruno.assigned_tickets.technician_load().count()
        concluir = reverse("tickets:complete", args=[ordem.pk])
        self.entrar("tecnico")

        response = self.client.post(concluir, {"resolution": "Resolvido."})
        self.assertContains(response, RECUSA_3.format(n=10))
        ordem.refresh_from_db()
        self.assertEqual((ordem.status, ordem.resolution), (Status.EM_ANDAMENTO, ""))

        descricao = "Troquei a fonte do computador e testei."
        self.client.post(concluir, {"resolution": descricao})
        ordem.refresh_from_db()
        self.assertEqual(
            (ordem.status, ordem.resolution), (Status.CONCLUIDO, descricao)
        )
        self.assertEqual(bruno.assigned_tickets.technician_load().count(), carga - 1)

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
