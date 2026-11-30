from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario

Role = User.Role
Status = Ticket.Status


class RecusarChamadoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.tecnico = criar_usuario("tec", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.coord)

    def chamado(self, status=Status.ABERTO):
        return criar_chamado(self.ana, self.local, self.tipo, status, self.tecnico)

    def url(self, ticket):
        return reverse("tickets:refuse", args=[ticket.pk])

    def detalhe(self, ticket):
        return reverse("tickets:detail", args=[ticket.pk])

    def recusar(self, ticket, reason="Equipamento pessoal.", **kwargs):
        return self.client.post(self.url(ticket), {"reason": reason}, **kwargs)

    def assert_inalterado(self, ticket, status):
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, status)
        self.assertIsNone(ticket.refused_at)
        self.assertEqual(ticket.refusal_reason, "")

    def test_coordenador_recusa_e_volta_ao_detalhe_com_confirmacao_e_motivo(self):
        for status in Ticket.REFUSABLE_STATUSES:
            with self.subTest(status=status):
                ticket = self.chamado(status)
                response = self.recusar(ticket, follow=True)
                self.assertRedirects(response, self.detalhe(ticket))
                self.assertContains(response, f"Chamado #{ticket.pk} recusado.")
                self.assertContains(response, "Motivo da recusa")
                self.assertContains(response, "Equipamento pessoal.")
                ticket.refresh_from_db()
                self.assertEqual(ticket.status, Status.RECUSADO)
                self.assertIsNotNone(ticket.refused_at)
                self.assertEqual(ticket.refusal_reason, "Equipamento pessoal.")

    def test_sem_motivo_volta_com_erro_e_nao_grava(self):
        ticket = self.chamado()
        response = self.recusar(ticket, reason="  ", follow=True)
        self.assertRedirects(response, self.detalhe(ticket))
        self.assertContains(response, "Informe o motivo da recusa.")
        self.assert_inalterado(ticket, Status.ABERTO)

    def test_status_que_nao_permite_volta_com_erro_e_nao_grava(self):
        for status in (Status.EM_ANDAMENTO, Status.CONCLUIDO, Status.CANCELADO):
            with self.subTest(status=status):
                ticket = self.chamado(status)
                response = self.recusar(ticket, follow=True)
                self.assertRedirects(response, self.detalhe(ticket))
                self.assertContains(
                    response, "Só é possível recusar chamados abertos ou atribuídos."
                )
                self.assert_inalterado(ticket, status)

    def test_solicitante_e_tecnico_recebem_403_sem_gravar(self):
        ticket = self.chamado(Status.ATRIBUIDO)
        for user in (self.ana, self.tecnico):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.recusar(ticket).status_code, 403)
                self.assert_inalterado(ticket, Status.ATRIBUIDO)

    def test_chamado_inexistente_da_404(self):
        response = self.client.post(
            reverse("tickets:refuse", args=[999]), {"reason": "Indevido."}
        )
        self.assertEqual(response.status_code, 404)

    def test_anonimo_vai_para_o_login_sem_gravar(self):
        ticket = self.chamado()
        self.client.logout()
        response = self.recusar(ticket)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.url(ticket)}"
        )
        self.assert_inalterado(ticket, Status.ABERTO)

    def test_get_da_405(self):
        ticket = self.chamado()
        self.assertEqual(self.client.get(self.url(ticket)).status_code, 405)
        self.assert_inalterado(ticket, Status.ABERTO)

    def test_botao_e_modal_so_para_coordenador_com_status_recusavel(self):
        aberto = self.chamado()
        em_andamento = self.chamado(Status.EM_ANDAMENTO)
        casos = (
            (self.coord, aberto, True),
            (self.coord, em_andamento, False),
            (self.ana, aberto, False),
            (self.tecnico, em_andamento, False),
        )
        for user, ticket, aparece in casos:
            with self.subTest(user=user.username, status=ticket.status):
                self.client.force_login(user)
                response = self.client.get(self.detalhe(ticket))
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertEqual('data-open-dialog="recusar-chamado"' in html, aparece)
                self.assertEqual(self.url(ticket) in html, aparece)

    def test_solicitante_ve_data_e_motivo_no_detalhe_do_proprio_chamado(self):
        ticket = self.chamado()
        self.recusar(ticket, reason="Instalação de jogos não é atendida.")
        self.client.force_login(self.ana)
        response = self.client.get(self.detalhe(ticket))
        self.assertContains(response, "Recusado em")
        self.assertContains(response, "Instalação de jogos não é atendida.")
        lista = self.client.get(reverse("tickets:list"))
        self.assertContains(lista, "Recusado")

    def test_recusar_libera_vaga_do_solicitante_e_do_tecnico(self):
        ativos = [self.chamado(Status.ATRIBUIDO) for _ in range(3)]
        self.recusar(ativos[0])
        self.assertEqual(self.tecnico.assigned_tickets.technician_load().count(), 2)
        self.client.force_login(self.ana)
        response = self.client.post(
            reverse("tickets:create"),
            {
                "location": self.local.pk,
                "category": self.tipo.pk,
                "description": "Outro problema.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Ticket.objects.filter(requester=self.ana).active().count(), 3)
