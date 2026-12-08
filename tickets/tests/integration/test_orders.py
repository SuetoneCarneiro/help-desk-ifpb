from datetime import timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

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
Priority = Ticket.Priority
URL = reverse("tickets:orders")


class MinhasOrdensTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.maria)

    def ordem(
        self, status=Status.ATRIBUIDO, priority=Priority.MEDIA, horas=24, tecnico=None
    ):
        ticket = criar_chamado(
            self.ana, self.local, self.tipo, status, tecnico or self.maria
        )
        return ajustar_datas(
            ticket, priority=priority, due_at=timezone.now() + timedelta(hours=horas)
        )

    def test_tecnico_ve_so_as_proprias_pendentes_por_prioridade_e_prazo(self):
        media = self.ordem(Status.ATRIBUIDO, Priority.MEDIA, 48)
        urgente = self.ordem(Status.EM_ANDAMENTO, Priority.URGENTE, 4)
        media_antes = self.ordem(Status.EM_ANDAMENTO, Priority.MEDIA, 12)
        self.ordem(Status.CONCLUIDO, Priority.URGENTE, 1)
        do_joao = self.ordem(Status.ATRIBUIDO, Priority.URGENTE, 1, tecnico=self.joao)
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context["order_list"]), [urgente, media_antes, media]
        )
        self.assertNotContains(response, reverse("tickets:detail", args=[do_joao.pk]))

    def test_botao_de_iniciar_na_atribuida_e_link_de_concluir_na_em_andamento(self):
        atribuida = self.ordem(Status.ATRIBUIDO)
        em_andamento = self.ordem(Status.EM_ANDAMENTO)
        response = self.client.get(URL)
        self.assertContains(response, reverse("tickets:start", args=[atribuida.pk]))
        self.assertNotContains(
            response, reverse("tickets:start", args=[em_andamento.pk])
        )
        self.assertContains(
            response, reverse("tickets:complete", args=[em_andamento.pk])
        )
        self.assertNotContains(
            response, reverse("tickets:complete", args=[atribuida.pk])
        )

    def test_sem_ordens_avisa(self):
        self.assertContains(self.client.get(URL), "Você não tem ordens pendentes.")

    def test_numero_de_consultas_nao_cresce_com_as_ordens(self):
        def consultas():
            with CaptureQueriesContext(connection) as ctx:
                self.client.get(URL)
            return len(ctx)

        self.ordem()
        poucas = consultas()
        for _ in range(3):
            self.ordem(Status.EM_ANDAMENTO)
        self.assertEqual(consultas(), poucas)

    def test_coordenador_e_solicitante_recebem_403(self):
        for user in (self.coord, self.ana):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(URL).status_code, 403)

    def test_anonimo_vai_para_o_login(self):
        self.client.logout()
        response = self.client.get(URL)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={URL}")

    def test_menu_e_painel_do_tecnico(self):
        self.ordem(Status.ATRIBUIDO)
        self.ordem(Status.EM_ANDAMENTO)
        self.ordem(Status.EM_ANDAMENTO)
        self.ordem(Status.CONCLUIDO)
        self.ordem(Status.ATRIBUIDO, tecnico=self.joao)
        response = self.client.get(reverse("accounts:home"))
        self.assertContains(response, f'href="{URL}"', count=2)
        self.assertEqual(
            response.context["technician_summary"],
            {"assigned": 1, "in_progress": 2, "completed": 1},
        )

    def test_menu_dos_outros_papeis_nao_mostra_minhas_ordens(self):
        for user in (self.coord, self.ana):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(reverse("accounts:home"))
                self.assertNotContains(response, f'href="{URL}"')

    def test_painel_renderiza_links_das_proprias_pendencias_na_ordem_da_fila(self):
        tarde = self.ordem(horas=48)
        cedo = self.ordem(horas=4)
        urgente = self.ordem(priority=Priority.URGENTE, horas=72)
        concluida = self.ordem(Status.CONCLUIDO)
        alheia = self.ordem(tecnico=self.joao)

        response = self.client.get(reverse("accounts:home"))
        html = response.content.decode()

        def link(ticket):
            return f'href="{reverse("tickets:detail", args=[ticket.pk])}"'

        posicoes = [html.index(link(ticket)) for ticket in (urgente, cedo, tarde)]
        self.assertEqual(posicoes, sorted(posicoes))
        self.assertNotContains(response, link(alheia))
        self.assertNotContains(response, link(concluida))
        self.assertContains(response, urgente.get_priority_display())
        prazo = timezone.localtime(urgente.due_at).strftime("%d/%m/%Y %H:%M")
        self.assertContains(response, prazo)
