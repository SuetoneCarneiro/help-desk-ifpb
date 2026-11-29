from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import (
    RECUSA_1,
    criar_chamado,
    criar_local_e_tipo,
    criar_usuario,
)

Role = User.Role
Status = Ticket.Status


class AtribuirChamadoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.coord)

    def chamado(self, status=Status.ABERTO, technician=None):
        return criar_chamado(
            self.ana, self.local, self.tipo, status, technician or self.joao
        )

    def url(self, ticket):
        return reverse("tickets:assign", args=[ticket.pk])

    def atribuir(self, ticket, technician=None, priority="3", **kwargs):
        dados = {"technician": (technician or self.maria).pk, "priority": priority}
        return self.client.post(self.url(ticket), dados, **kwargs)

    def assert_inalterado(self, ticket):
        campos = ("status", "technician_id", "priority", "assigned_at", "due_at")
        antes = [getattr(ticket, campo) for campo in campos]
        ticket.refresh_from_db()
        self.assertEqual([getattr(ticket, campo) for campo in campos], antes)

    def test_get_mostra_o_chamado_e_os_tecnicos_com_a_carga(self):
        self.chamado(Status.EM_ANDAMENTO, self.maria)
        ticket = self.chamado()
        response = self.client.get(self.url(ticket))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f"Atribuir chamado #{ticket.pk}")
        self.assertContains(response, "maria — 1 de 5 ordens")
        self.assertContains(response, "joao — 0 de 5 ordens")

    def test_coordenador_atribui_e_volta_para_a_fila(self):
        ticket = self.chamado()
        response = self.atribuir(ticket, follow=True)
        self.assertRedirects(response, reverse("tickets:queue"))
        self.assertContains(
            response, f"Chamado #{ticket.pk} atribuído a maria (prioridade Alta, prazo"
        )
        self.assertNotIn(ticket, response.context["ticket_list"])
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.ATRIBUIDO)
        self.assertEqual(ticket.technician, self.maria)
        self.assertEqual(ticket.priority, Ticket.Priority.ALTA)
        self.assertIsNotNone(ticket.assigned_at)
        self.assertIsNotNone(ticket.due_at)

    def test_recusa_1_tecnico_com_5_ordens_mostra_a_mensagem_e_nao_grava(self):
        for status in (*[Status.ATRIBUIDO] * 2, *[Status.EM_ANDAMENTO] * 3):
            self.chamado(status, self.maria)
        ticket = self.chamado()
        response = self.client.get(self.url(ticket))
        self.assertContains(response, "maria — 5 de 5 ordens (no limite)")
        response = self.atribuir(ticket)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, RECUSA_1.format(nome="maria"))
        self.assert_inalterado(ticket)
        self.assertIsNone(ticket.assigned_at)
        self.assertIsNone(ticket.due_at)
        self.assertEqual(self.maria.assigned_tickets.technician_load().count(), 5)

    def test_tecnico_com_4_ordens_recebe_a_quinta_pela_tela_e_a_sexta_e_recusada(self):
        for status in (*[Status.ATRIBUIDO] * 2, *[Status.EM_ANDAMENTO] * 2):
            self.chamado(status, self.maria)
        quinto, sexto = self.chamado(), self.chamado()
        self.assertContains(self.client.get(self.url(quinto)), "maria — 4 de 5 ordens")

        response = self.atribuir(quinto, follow=True)
        self.assertRedirects(response, reverse("tickets:queue"))
        quinto.refresh_from_db()
        self.assertEqual(quinto.status, Status.ATRIBUIDO)
        self.assertEqual(quinto.technician, self.maria)
        self.assertEqual(self.maria.assigned_tickets.technician_load().count(), 5)

        self.assertContains(
            self.client.get(self.url(sexto)), "maria — 5 de 5 ordens (no limite)"
        )
        response = self.atribuir(sexto)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, RECUSA_1.format(nome="maria"))
        self.assert_inalterado(sexto)
        self.assertEqual(self.maria.assigned_tickets.technician_load().count(), 5)

    def test_chamado_que_nao_esta_aberto(self):
        for status in (Status.ATRIBUIDO, Status.CANCELADO):
            with self.subTest(status=status):
                ticket = self.chamado(status)
                response = self.client.get(self.url(ticket), follow=True)
                self.assertRedirects(
                    response, reverse("tickets:detail", args=[ticket.pk])
                )
                self.assertContains(response, "Só chamados abertos")
                response = self.atribuir(ticket)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Só chamados abertos")
                self.assert_inalterado(ticket)

    def test_usuario_que_nao_e_tecnico_e_erro_de_campo(self):
        ticket = self.chamado()
        response = self.atribuir(ticket, technician=self.ana)
        self.assertEqual(response.status_code, 200)
        self.assertIn("technician", response.context["form"].errors)
        self.assert_inalterado(ticket)

    def test_solicitante_e_tecnico_recebem_403_sem_gravar(self):
        ticket = self.chamado()
        for user in (self.ana, self.maria):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.url(ticket)).status_code, 403)
                self.assertEqual(self.atribuir(ticket).status_code, 403)
                self.assert_inalterado(ticket)

    def test_anonimo_vai_para_o_login_sem_gravar(self):
        ticket = self.chamado()
        self.client.logout()
        response = self.atribuir(ticket)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.url(ticket)}"
        )
        self.assert_inalterado(ticket)

    def test_chamado_inexistente_da_404(self):
        response = self.client.get(reverse("tickets:assign", args=[999]))
        self.assertEqual(response.status_code, 404)

    def test_outros_metodos_dao_405(self):
        ticket = self.chamado()
        self.assertEqual(self.client.put(self.url(ticket)).status_code, 405)

    def test_botao_atribuir_no_detalhe_so_para_coordenador_com_chamado_aberto(self):
        aberto = self.chamado()
        atribuido = self.chamado(Status.ATRIBUIDO, self.maria)
        casos = (
            (self.coord, aberto, True),
            (self.coord, atribuido, False),
            (self.ana, aberto, False),
        )
        for user, ticket, aparece in casos:
            with self.subTest(user=user.username, status=ticket.status):
                self.client.force_login(user)
                response = self.client.get(reverse("tickets:detail", args=[ticket.pk]))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.url(ticket) in response.content.decode(), aparece)
