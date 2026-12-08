from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import (
    RECUSA_3,
    ajustar_datas,
    criar_chamado,
    criar_local_e_tipo,
    criar_usuario,
)

Role = User.Role
Status = Ticket.Status
DEZENOVE = "Fonte trocada e ok."  # 19 caracteres
VINTE = DEZENOVE + "!"  # 20 caracteres


class ConcluirAtendimentoTests(TestCase):
    """US10 — Recusa 3 pela tela: descrição curta volta com a mensagem."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.maria)

    def ordem(self, status=Status.EM_ANDAMENTO):
        ticket = criar_chamado(
            self.ana, self.local, self.tipo, Status.EM_ANDAMENTO, self.maria
        )
        return ajustar_datas(ticket, status=status)

    def url(self, ticket):
        return reverse("tickets:complete", args=[ticket.pk])

    def concluir(self, ticket, resolution, **kwargs):
        return self.client.post(self.url(ticket), {"resolution": resolution}, **kwargs)

    def assert_inalterada(self, ticket, status=Status.EM_ANDAMENTO):
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, status)
        self.assertIsNone(ticket.completed_at)
        self.assertEqual(ticket.resolution, "")

    def test_get_mostra_o_formulario(self):
        ticket = self.ordem()
        response = self.client.get(self.url(ticket))
        self.assertContains(response, f"Concluir ordem #{ticket.pk}")
        self.assertContains(response, "Pelo menos 20 caracteres.")

    def test_conclui_com_20_caracteres_e_volta_para_minhas_ordens(self):
        ticket = self.ordem()
        response = self.concluir(ticket, VINTE, follow=True)
        self.assertRedirects(response, reverse("tickets:orders"))
        self.assertContains(response, f"Ordem #{ticket.pk} concluída.")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.CONCLUIDO)
        self.assertIsNotNone(ticket.completed_at)
        self.assertEqual(ticket.resolution, VINTE)

    def test_recusa_3_com_19_caracteres_mantem_o_texto_e_nao_grava(self):
        ticket = self.ordem()
        response = self.concluir(ticket, DEZENOVE)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, RECUSA_3.format(n=19))
        self.assertContains(response, DEZENOVE)  # o texto digitado volta no campo
        self.assert_inalterada(ticket)

    def test_recusa_3_quebra_de_linha_enviada_pelo_navegador_conta_uma_vez(self):
        ticket = self.ordem()
        response = self.concluir(ticket, "Fonte trocada.\r\nTudo")
        self.assertContains(response, RECUSA_3.format(n=19))
        self.assert_inalterada(ticket)

    def test_descricao_em_mais_de_uma_linha_conclui_e_guarda_as_quebras(self):
        ticket = self.ordem()
        texto = "Fonte trocada.\nCabo de rede refeito."
        self.concluir(ticket, texto)
        ticket.refresh_from_db()
        self.assertEqual((ticket.status, ticket.resolution), (Status.CONCLUIDO, texto))

    def test_outro_tecnico_recebe_404_sem_gravar(self):
        ticket = self.ordem()
        self.client.force_login(self.joao)
        self.assertEqual(self.client.get(self.url(ticket)).status_code, 404)
        self.assertEqual(self.concluir(ticket, VINTE).status_code, 404)
        self.assertEqual(self.concluir(ticket, DEZENOVE).status_code, 404)
        self.assertNotContains(
            self.client.get(reverse("tickets:orders")), self.url(ticket)
        )
        self.assert_inalterada(ticket)

    def test_coordenador_e_solicitante_recebem_403_sem_gravar(self):
        ticket = self.ordem()
        for user in (self.coord, self.ana):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.concluir(ticket, VINTE).status_code, 403)
                self.assert_inalterada(ticket)

    def test_ordem_que_nao_esta_em_andamento(self):
        ticket = self.ordem(Status.ATRIBUIDO)
        response = self.client.get(self.url(ticket), follow=True)
        self.assertRedirects(response, reverse("tickets:detail", args=[ticket.pk]))
        self.assertContains(response, "Só é possível concluir ordens em andamento.")
        response = self.concluir(ticket, VINTE)
        self.assertContains(response, "Só é possível concluir ordens em andamento.")
        self.assert_inalterada(ticket, Status.ATRIBUIDO)

    def test_link_no_detalhe_so_para_o_designado_com_ordem_em_andamento(self):
        em_andamento = self.ordem()
        atribuida = self.ordem(Status.ATRIBUIDO)
        casos = (
            (self.maria, em_andamento, True),
            (self.maria, atribuida, False),
            (self.coord, em_andamento, False),
        )
        for user, ticket, aparece in casos:
            with self.subTest(user=user.username, status=ticket.status):
                self.client.force_login(user)
                html = self.client.get(
                    reverse("tickets:detail", args=[ticket.pk])
                ).content.decode()
                self.assertEqual(self.url(ticket) in html, aparece)

    def test_corrige_descricao_apos_alerta_e_confere_solucao_no_detalhe(self):
        ticket = self.ordem()
        resposta = self.concluir(ticket, DEZENOVE)
        mensagem = RECUSA_3.format(n=19)
        self.assertContains(
            resposta,
            f'<div class="alert alert-error" role="alert">{mensagem}</div>',
            html=True,
        )
        self.assertEqual(resposta.context["form"]["resolution"].value(), DEZENOVE)
        self.assert_inalterada(ticket)

        resposta = self.concluir(ticket, VINTE, follow=True)
        self.assertContains(resposta, f"Ordem #{ticket.pk} concluída.")
        self.assertNotContains(resposta, self.url(ticket))
        detalhe = self.client.get(reverse("tickets:detail", args=[ticket.pk]))
        self.assertContains(detalhe, Status.CONCLUIDO.label)
        self.assertContains(detalhe, VINTE)
