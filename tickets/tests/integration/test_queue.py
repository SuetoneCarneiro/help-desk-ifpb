from datetime import timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from tickets.models import Category, Location, Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario

Role = User.Role
Status = Ticket.Status
URL = reverse("tickets:queue")


class FilaBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.ana.first_name, cls.ana.last_name = "Ana", "Lima"
        cls.ana.save()
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.tecnico = criar_usuario("tec", Role.TECNICO)
        cls.lab, cls.pc = criar_local_e_tipo()
        cls.sala = Location.objects.create(name="Bloco B — Sala 3")
        cls.projetor = Category.objects.create(name="Projetor")

    def setUp(self):
        self.client.force_login(self.coord)

    def chamado(self, location=None, category=None, status=Status.ABERTO, dias=0):
        ticket = criar_chamado(
            self.ana, location or self.lab, category or self.pc, status, self.tecnico
        )
        if dias:
            Ticket.objects.filter(pk=ticket.pk).update(
                created_at=timezone.now() - timedelta(days=dias)
            )
        return ticket


class FilaTests(FilaBase):
    def test_coordenador_ve_so_abertos_do_mais_antigo_para_o_mais_novo(self):
        novo = self.chamado()
        antigo = self.chamado(dias=4)
        fora = [
            self.chamado(status=s) for s in Ticket.Status.values if s != Status.ABERTO
        ]
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["ticket_list"]), [antigo, novo])
        self.assertContains(response, "Ana Lima")
        self.assertContains(response, "4\xa0dias")  # timesince usa espaço fixo
        self.assertContains(response, reverse("tickets:assign", args=[antigo.pk]))
        for ticket in fora:
            self.assertNotContains(
                response, reverse("tickets:detail", args=[ticket.pk])
            )

    def test_filtros_por_get_combinados(self):
        alvo = self.chamado(self.sala, self.projetor, dias=5)
        self.chamado(self.sala, self.projetor, dias=1)
        self.chamado(self.lab, self.projetor, dias=5)
        self.chamado(self.sala, self.pc, dias=5)
        response = self.client.get(
            URL,
            {
                "location": self.sala.pk,
                "category": self.projetor.pk,
                "waiting": "3d",
            },
        )
        self.assertEqual(list(response.context["ticket_list"]), [alvo])
        # O form volta preenchido com o que foi filtrado.
        self.assertContains(response, f'<option value="{self.sala.pk}" selected>')

    def test_filtro_invalido_mostra_erro_e_a_fila_sem_ele(self):
        ticket = self.chamado()
        response = self.client.get(URL, {"category": 999})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["filter_form"].errors)
        self.assertEqual(list(response.context["ticket_list"]), [ticket])

    def test_fila_vazia_com_filtro_avisa(self):
        self.chamado()
        response = self.client.get(URL, {"waiting": "7d"})
        self.assertContains(response, "com esses filtros")

    def test_paginacao_mantem_os_filtros(self):
        for _ in range(21):
            self.chamado(category=self.projetor)
        self.chamado(category=self.pc)
        response = self.client.get(URL, {"category": self.projetor.pk})
        self.assertEqual(len(response.context["ticket_list"]), 20)
        self.assertContains(response, f"?category={self.projetor.pk}&amp;page=2")
        pagina_2 = self.client.get(URL, {"category": self.projetor.pk, "page": 2})
        self.assertEqual(len(pagina_2.context["ticket_list"]), 1)

    def test_numero_de_consultas_nao_cresce_com_a_fila(self):
        def consultas():
            with CaptureQueriesContext(connection) as ctx:
                self.client.get(URL)
            return len(ctx)

        self.chamado()
        poucas = consultas()
        for _ in range(5):
            self.chamado(self.sala, self.projetor)
        self.assertEqual(consultas(), poucas)

    def test_menu_e_painel_do_coordenador_levam_para_a_fila(self):
        response = self.client.get(reverse("accounts:home"))
        self.assertContains(response, f'href="{URL}"', count=2)


class FilaAcessoTests(FilaBase):
    def test_solicitante_e_tecnico_recebem_403(self):
        for user in (self.ana, self.tecnico):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(URL).status_code, 403)

    def test_anonimo_vai_para_o_login(self):
        self.client.logout()
        response = self.client.get(URL)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={URL}")

    def test_menu_dos_outros_papeis_nao_mostra_a_fila(self):
        for user in (self.ana, self.tecnico):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(reverse("accounts:home"))
                self.assertNotContains(response, f'href="{URL}"')
