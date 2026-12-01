from datetime import timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from tickets.models import Category, Location, Ticket
from tickets.tests.factories import (
    ajustar_datas,
    criar_chamado,
    criar_local_e_tipo,
    criar_usuario,
)

Role = User.Role
Status = Ticket.Status
URL = reverse("tickets:overview")


class ConsultaGeralBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.bia = criar_usuario("bia")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.lab, cls.pc = criar_local_e_tipo()
        cls.sala = Location.objects.create(name="Bloco B — Sala 3")
        cls.projetor = Category.objects.create(name="Projetor")

    def setUp(self):
        self.client.force_login(self.coord)

    def chamado(self, status=Status.ABERTO, technician=None, prazo_em=None, **kw):
        ticket = criar_chamado(
            kw.get("requester", self.ana),
            kw.get("location", self.lab),
            kw.get("category", self.pc),
            status,
            technician or self.maria,
        )
        if prazo_em is not None:
            ajustar_datas(ticket, due_at=timezone.now() + prazo_em)
        return ticket


class ConsultaGeralTests(ConsultaGeralBase):
    def test_coordenador_ve_todos_os_chamados_do_mais_novo_ao_mais_antigo(self):
        chamados = [self.chamado(status) for status in Status.values]
        chamados.append(self.chamado(requester=self.bia))
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["ticket_list"]), chamados[::-1])
        self.assertContains(response, "maria")  # técnico
        self.assertContains(response, "Média")  # prioridade

    def test_atrasados_sao_so_as_ordens_em_atendimento_com_prazo_vencido(self):
        vencido = -timedelta(hours=1)
        atrasados = {
            self.chamado(Status.ATRIBUIDO, prazo_em=vencido),
            self.chamado(Status.EM_ANDAMENTO, prazo_em=vencido),
        }
        nao_atrasados = [
            self.chamado(Status.EM_ANDAMENTO, prazo_em=timedelta(hours=1)),
            self.chamado(Status.CONCLUIDO, prazo_em=vencido),
            self.chamado(Status.ABERTO),
            self.chamado(Status.CANCELADO),
        ]
        response = self.client.get(URL)
        self.assertEqual(response.context["overdue_count"], 2)
        self.assertContains(response, "(atrasado)", count=2)
        self.assertContains(response, "2 chamados atrasados")
        for ticket in nao_atrasados:
            self.assertFalse(ticket.is_overdue())
        so_atrasados = self.client.get(URL, {"overdue": "on"})
        self.assertEqual(set(so_atrasados.context["ticket_list"]), atrasados)

    def test_filtros_combinados(self):
        alvo = self.chamado(
            Status.ATRIBUIDO, self.joao, location=self.sala, category=self.projetor
        )
        self.chamado(
            Status.ATRIBUIDO, self.maria, location=self.sala, category=self.projetor
        )
        self.chamado(
            Status.EM_ANDAMENTO, self.joao, location=self.sala, category=self.projetor
        )
        self.chamado(
            Status.ATRIBUIDO, self.joao, location=self.lab, category=self.projetor
        )
        response = self.client.get(
            URL,
            {
                "status": Status.ATRIBUIDO,
                "technician": self.joao.pk,
                "location": self.sala.pk,
                "category": self.projetor.pk,
            },
        )
        self.assertEqual(list(response.context["ticket_list"]), [alvo])

    def test_sem_tecnico_traz_abertos_e_recusados_antes_da_atribuicao(self):
        aberto = self.chamado()
        recusado = self.chamado(Status.RECUSADO)
        self.chamado(Status.ATRIBUIDO)
        response = self.client.get(URL, {"technician": "sem"})
        self.assertEqual(set(response.context["ticket_list"]), {aberto, recusado})

    def test_filtro_invalido_mostra_erro_e_a_lista_sem_ele(self):
        self.chamado()
        response = self.client.get(URL, {"technician": 999})
        self.assertEqual(response.status_code, 200)
        self.assertIn("technician", response.context["filter_form"].errors)
        self.assertEqual(len(response.context["ticket_list"]), 1)

    def test_paginacao_mantem_os_filtros(self):
        for _ in range(21):
            self.chamado(Status.ATRIBUIDO)
        self.chamado()
        response = self.client.get(URL, {"status": Status.ATRIBUIDO})
        self.assertEqual(len(response.context["ticket_list"]), 20)
        self.assertContains(response, "?status=ATRIBUIDO&amp;page=2")

    def test_numero_de_consultas_nao_cresce_com_a_lista(self):
        def consultas():
            with CaptureQueriesContext(connection) as ctx:
                self.client.get(URL)
            return len(ctx)

        self.chamado(Status.ATRIBUIDO)
        poucas = consultas()
        for status in (Status.ABERTO, Status.EM_ANDAMENTO, Status.CONCLUIDO):
            self.chamado(status, self.joao, requester=self.bia, location=self.sala)
        self.assertEqual(consultas(), poucas)


class ConsultaGeralAcessoTests(ConsultaGeralBase):
    def test_solicitante_e_tecnico_recebem_403(self):
        for user in (self.ana, self.maria):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(URL).status_code, 403)

    def test_anonimo_vai_para_o_login(self):
        self.client.logout()
        response = self.client.get(URL)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={URL}")

    def test_menu_e_painel_do_coordenador(self):
        self.chamado(Status.ATRIBUIDO, prazo_em=-timedelta(hours=1))
        response = self.client.get(reverse("accounts:home"))
        self.assertContains(response, f'href="{URL}"', count=2)
        self.assertContains(
            response, f'href="{reverse("tickets:productivity")}"', count=2
        )
        self.assertContains(response, "1 chamado atrasado")
        self.assertContains(response, f"{URL}?overdue=on")

    def test_menu_dos_outros_papeis_nao_mostra_as_telas_do_coordenador(self):
        for user in (self.ana, self.maria):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(reverse("accounts:home"))
                self.assertNotContains(response, f'href="{URL}"')
                self.assertNotContains(
                    response, f'href="{reverse("tickets:productivity")}"'
                )
