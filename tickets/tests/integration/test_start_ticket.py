import re

from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import (
    ajustar_datas,
    criar_chamado,
    criar_local_e_tipo,
    criar_usuario,
)

Role = User.Role
Status = Ticket.Status


class IniciarAtendimentoTests(TestCase):
    """US9 — Recusa 2 pela tela: outro técnico recebe 404 e nada muda."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.maria)

    def ordem(self, status=Status.ATRIBUIDO):
        ticket = criar_chamado(
            self.ana, self.local, self.tipo, Status.ATRIBUIDO, self.maria
        )
        return ajustar_datas(ticket, status=status)

    def url(self, ticket):
        return reverse("tickets:start", args=[ticket.pk])

    def detalhe(self, ticket):
        return reverse("tickets:detail", args=[ticket.pk])

    def assert_inalterada(self, ticket, status=Status.ATRIBUIDO):
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, status)
        self.assertIsNone(ticket.started_at)

    def test_tecnico_designado_inicia_pela_lista_e_volta_para_ela(self):
        ticket = self.ordem()
        orders = reverse("tickets:orders")
        response = self.client.post(self.url(ticket), {"next": orders}, follow=True)
        self.assertRedirects(response, orders)
        self.assertContains(response, f"Atendimento da ordem #{ticket.pk} iniciado.")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.EM_ANDAMENTO)
        self.assertIsNotNone(ticket.started_at)

    def test_inicio_atualiza_a_linha_e_exibe_o_horario_gravado(self):
        from django.utils import timezone

        ticket = self.ordem()
        orders = reverse("tickets:orders")
        response = self.client.post(self.url(ticket), {"next": orders}, follow=True)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.EM_ANDAMENTO)
        horario = timezone.localtime(ticket.started_at).strftime("%d/%m/%Y %H:%M")
        self.assertContains(response, ticket.get_status_display())
        self.assertContains(response, horario)
        self.assertNotContains(response, self.url(ticket))
        self.assertContains(self.client.get(self.detalhe(ticket)), horario)

    def test_inicio_pelo_painel_mantem_horario_e_acoes_nas_duas_listas(self):
        from django.utils import timezone

        ticket = self.ordem()
        painel = reverse("accounts:home")
        self.assertContains(self.client.get(painel), self.url(ticket))
        response = self.client.post(self.url(ticket), {"next": painel}, follow=True)
        self.assertRedirects(response, painel)
        ticket.refresh_from_db()
        horario = timezone.localtime(ticket.started_at).strftime("%d/%m/%Y %H:%M")
        for pagina in (painel, reverse("tickets:orders")):
            with self.subTest(pagina=pagina):
                response = self.client.get(pagina)
                self.assertContains(response, horario)
                self.assertNotContains(response, self.url(ticket))
                self.assertContains(
                    response, reverse("tickets:complete", args=[ticket.pk])
                )

    def test_recusa_2_orienta_o_tecnico_sem_identificar_a_ordem(self):
        ticket = self.ordem()
        self.client.force_login(self.joao)
        for pk in (ticket.pk, ticket.pk + 1000):
            with self.subTest(pk=pk):
                response = self.client.post(reverse("tickets:start", args=[pk]))
                self.assertContains(
                    response, "Atendimento indisponível", status_code=404
                )
                self.assertContains(
                    response, reverse("tickets:orders"), status_code=404
                )
                self.assertNotContains(response, ticket.description, status_code=404)
        self.assert_inalterada(ticket)

    def test_sem_next_ou_com_endereco_externo_volta_ao_detalhe(self):
        for dados in ({}, {"next": "https://exemplo.com/"}):
            with self.subTest(dados=dados):
                ticket = self.ordem()
                response = self.client.post(self.url(ticket), dados)
                self.assertRedirects(response, self.detalhe(ticket))

    def test_recusa_2_outro_tecnico_recebe_404_e_a_ordem_nao_muda(self):
        ticket = self.ordem()
        self.client.force_login(self.joao)
        response = self.client.post(self.url(ticket))
        self.assertEqual(response.status_code, 404)
        self.assert_inalterada(ticket)

    def test_recusa_2_outro_tecnico_nao_ve_a_ordem_nem_o_botao_de_iniciar(self):
        ticket = self.ordem()
        orders = reverse("tickets:orders")
        self.client.force_login(self.joao)
        self.assertEqual(self.client.get(self.detalhe(ticket)).status_code, 404)
        response = self.client.get(orders)
        self.assertNotIn(ticket, response.context["order_list"])
        self.assertNotContains(response, self.url(ticket))

        self.client.force_login(self.maria)
        response = self.client.get(orders)
        self.assertIn(ticket, response.context["order_list"])
        self.assertContains(response, self.url(ticket))

    def test_coordenador_e_solicitante_recebem_403_sem_gravar(self):
        ticket = self.ordem()
        for user in (self.coord, self.ana):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.post(self.url(ticket)).status_code, 403)
                self.assert_inalterada(ticket)

    def test_ordem_que_nao_esta_atribuida_volta_com_erro(self):
        ticket = self.ordem(Status.CANCELADO)
        response = self.client.post(self.url(ticket), follow=True)
        self.assertRedirects(response, self.detalhe(ticket))
        self.assertContains(response, "Só é possível iniciar ordens atribuídas.")
        self.assert_inalterada(ticket, Status.CANCELADO)

    def test_anonimo_vai_para_o_login_e_get_da_405(self):
        ticket = self.ordem()
        self.assertEqual(self.client.get(self.url(ticket)).status_code, 405)
        self.client.logout()
        response = self.client.post(self.url(ticket))
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.url(ticket)}"
        )
        self.assert_inalterada(ticket)

    def test_botao_no_detalhe_so_para_o_designado_com_ordem_atribuida(self):
        atribuida = self.ordem()
        em_andamento = self.ordem(Status.EM_ANDAMENTO)
        casos = (
            (self.maria, atribuida, True),
            (self.maria, em_andamento, False),
            (self.coord, atribuida, False),
        )
        for user, ticket, aparece in casos:
            with self.subTest(user=user.username, status=ticket.status):
                self.client.force_login(user)
                html = self.client.get(self.detalhe(ticket)).content.decode()
                self.assertEqual(self.url(ticket) in html, aparece)


class IniciarComCsrfTests(TestCase):
    """O test Client não confere CSRF por padrão; aqui confere, como o navegador.

    Regressão: o partial do botão era incluído com ``only`` e perdia o
    ``csrf_token``, e o clique dava 403.
    """

    def test_botao_da_lista_e_do_detalhe_envia_o_token(self):
        ana = criar_usuario("ana")
        maria = criar_usuario("maria", Role.TECNICO)
        local, tipo = criar_local_e_tipo()
        client = Client(enforce_csrf_checks=True)
        client.force_login(maria)
        for pagina in ("tickets:orders", "tickets:detail"):
            with self.subTest(pagina=pagina):
                ticket = criar_chamado(ana, local, tipo, Status.ATRIBUIDO, maria)
                args = [ticket.pk] if pagina == "tickets:detail" else []
                html = client.get(reverse(pagina, args=args)).content.decode()
                form = re.search(
                    rf'action="{reverse("tickets:start", args=[ticket.pk])}".*?</form>',
                    html,
                    re.DOTALL,
                ).group(0)
                token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', form)
                self.assertIsNotNone(token, "o form de iniciar está sem csrf_token")
                response = client.post(
                    reverse("tickets:start", args=[ticket.pk]),
                    {"csrfmiddlewaretoken": token.group(1)},
                )
                self.assertEqual(response.status_code, 302)
                ticket.refresh_from_db()
                self.assertEqual(ticket.status, Status.EM_ANDAMENTO)
