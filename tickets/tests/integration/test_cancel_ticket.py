from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario

Role = User.Role
Status = Ticket.Status


class CancelarChamadoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.bia = criar_usuario("bia")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.tecnico = criar_usuario("tec", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.ana)

    def chamado(self, status=Status.ABERTO, requester=None):
        return criar_chamado(
            requester or self.ana, self.local, self.tipo, status, self.tecnico
        )

    def url(self, ticket):
        return reverse("tickets:cancel", args=[ticket.pk])

    def detalhe(self, ticket):
        return reverse("tickets:detail", args=[ticket.pk])

    def cancelar(self, ticket, reason="Não preciso mais.", **kwargs):
        return self.client.post(self.url(ticket), {"reason": reason}, **kwargs)

    def assert_inalterado(self, ticket, status):
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, status)
        self.assertIsNone(ticket.canceled_at)

    def test_dono_cancela_e_volta_ao_detalhe_com_confirmacao_e_motivo(self):
        ticket = self.chamado(Status.ATRIBUIDO)
        response = self.cancelar(ticket, follow=True)
        self.assertRedirects(response, self.detalhe(ticket))
        self.assertContains(response, f"Chamado #{ticket.pk} cancelado.")
        self.assertContains(response, "Não preciso mais.")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.CANCELADO)
        self.assertIsNotNone(ticket.canceled_at)

    def test_sem_motivo_volta_com_erro_e_nao_grava(self):
        ticket = self.chamado()
        response = self.cancelar(ticket, reason="  ", follow=True)
        self.assertRedirects(response, self.detalhe(ticket))
        self.assertContains(response, "Informe o motivo do cancelamento.")
        self.assert_inalterado(ticket, Status.ABERTO)

    def test_status_que_nao_permite_volta_com_erro_e_nao_grava(self):
        for status in (Status.EM_ANDAMENTO, Status.CONCLUIDO, Status.RECUSADO):
            with self.subTest(status=status):
                ticket = self.chamado(status)
                response = self.cancelar(ticket, follow=True)
                self.assertRedirects(response, self.detalhe(ticket))
                self.assertContains(response, "abertos ou atribuídos")
                self.assert_inalterado(ticket, status)

    def test_chamado_de_outro_solicitante_ou_inexistente_da_404(self):
        da_bia = self.chamado(requester=self.bia)
        self.assertEqual(self.cancelar(da_bia).status_code, 404)
        self.assert_inalterado(da_bia, Status.ABERTO)
        inexistente = self.client.post(
            reverse("tickets:cancel", args=[99999]), {"reason": "x"}
        )
        self.assertEqual(inexistente.status_code, 404)

    def test_coordenador_e_tecnico_recebem_403_e_nada_muda(self):
        ticket = self.chamado(Status.ATRIBUIDO)  # o técnico é o designado
        for user in (self.coord, self.tecnico):
            with self.subTest(papel=user.role):
                self.client.force_login(user)
                self.assertEqual(self.cancelar(ticket).status_code, 403)
                self.assert_inalterado(ticket, Status.ATRIBUIDO)

    def test_anonimo_vai_para_o_login_e_nada_muda(self):
        ticket = self.chamado()
        self.client.logout()
        url = self.url(ticket)
        response = self.cancelar(ticket)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")
        self.assert_inalterado(ticket, Status.ABERTO)

    def test_get_nao_cancela(self):
        ticket = self.chamado()
        self.assertEqual(self.client.get(self.url(ticket)).status_code, 405)
        self.assert_inalterado(ticket, Status.ABERTO)

    def test_botao_e_modal_so_para_o_dono_com_status_cancelavel(self):
        casos = (
            ("dono, aberto", self.ana, Status.ABERTO, True),
            ("dono, atribuído", self.ana, Status.ATRIBUIDO, True),
            ("dono, em andamento", self.ana, Status.EM_ANDAMENTO, False),
            ("coordenador, aberto", self.coord, Status.ABERTO, False),
            ("técnico designado, atribuído", self.tecnico, Status.ATRIBUIDO, False),
        )
        for caso, user, status, mostra in casos:
            with self.subTest(caso=caso):
                ticket = self.chamado(status)
                self.client.force_login(user)
                response = self.client.get(self.detalhe(ticket))
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertEqual('data-open-dialog="cancelar-chamado"' in html, mostra)
                self.assertEqual(f'action="{self.url(ticket)}"' in html, mostra)
                if mostra:
                    self.assertContains(response, f"Cancelar chamado #{ticket.pk}")
                    self.assertContains(response, 'name="reason"')

    def test_cancelar_libera_vaga_para_abrir_outro_chamado(self):
        ativos = [self.chamado() for _ in range(3)]
        dados = {
            "location": self.local.pk,
            "category": self.tipo.pk,
            "description": "Novo problema.",
        }
        recusado = self.client.post(reverse("tickets:create"), dados)
        self.assertContains(recusado, "Você já tem 3 chamados ativos.")
        self.cancelar(ativos[0])
        aceito = self.client.post(reverse("tickets:create"), dados)
        self.assertEqual(aceito.status_code, 302)
        self.assertEqual(self.ana.requested_tickets.active().count(), 3)
