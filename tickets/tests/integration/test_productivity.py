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
    local,
)

Role = User.Role
URL = reverse("tickets:productivity")


class ProdutividadeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.maria.first_name, cls.maria.last_name = "Maria", "Souza"
        cls.maria.save()
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.coord)

    def concluida(self, technician, fim, horas=10, no_prazo=True):
        ticket = criar_chamado(
            self.ana, self.local, self.tipo, Ticket.Status.CONCLUIDO, technician
        )
        prazo = fim + timedelta(hours=1 if no_prazo else -1)
        return ajustar_datas(
            ticket,
            started_at=fim - timedelta(hours=horas),
            completed_at=fim,
            due_at=prazo,
        )

    def test_sem_datas_mostra_os_ultimos_30_dias(self):
        agora = timezone.now()
        self.concluida(self.maria, agora - timedelta(days=10))
        self.concluida(self.maria, agora - timedelta(days=40))
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        hoje = timezone.localdate()
        form = response.context["form"]
        self.assertEqual(form.cleaned_data["start"], hoje - timedelta(days=30))
        self.assertEqual(form.cleaned_data["end"], hoje)
        maria = next(
            r for r in response.context["rows"] if r["technician"] == self.maria
        )
        self.assertEqual(maria["completed"], 1)
        self.assertContains(response, f'value="{hoje.isoformat()}"')

    def test_periodo_escolhido_com_indicadores_formatados(self):
        self.concluida(self.maria, local(2026, 11, 10, 12), horas=8)
        self.concluida(self.maria, local(2026, 11, 20, 12), horas=12, no_prazo=False)
        self.concluida(self.maria, local(2026, 12, 2, 12))  # fora do período
        response = self.client.get(URL, {"start": "2026-11-01", "end": "2026-11-30"})
        self.assertContains(response, "Maria Souza")
        self.assertContains(response, "<td>2</td>", html=True)
        self.assertContains(response, "10 h 0 min")  # (8 + 12) / 2
        self.assertContains(response, "50%")
        # João não concluiu nada: aparece com 0 e "—".
        joao = response.context["rows"][-1]
        self.assertEqual(
            (joao["technician"], joao["completed"], joao["on_time_percent"]),
            (self.joao, 0, None),
        )

    def test_datas_invertidas_ou_invalidas_mostram_erro_sem_tabela(self):
        casos = (
            {"start": "2026-11-30", "end": "2026-11-01"},
            {"start": "ontem", "end": "2026-11-01"},
        )
        for dados in casos:
            with self.subTest(dados=dados):
                response = self.client.get(URL, dados)
                self.assertEqual(response.status_code, 200)
                self.assertFalse(response.context["form"].is_valid())
                self.assertNotIn("rows", response.context)
                self.assertNotContains(response, "Ordens concluídas</th>")

    def test_numero_de_consultas_nao_cresce_com_tecnicos_e_ordens(self):
        def consultas():
            with CaptureQueriesContext(connection) as ctx:
                self.client.get(URL)
            return len(ctx)

        self.concluida(self.maria, timezone.now() - timedelta(days=1))
        poucas = consultas()
        for nome in ("t1", "t2", "t3"):
            tecnico = criar_usuario(nome, Role.TECNICO)
            self.concluida(tecnico, timezone.now() - timedelta(days=2))
        self.assertEqual(consultas(), poucas)

    def test_solicitante_e_tecnico_recebem_403(self):
        for user in (self.ana, self.maria):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(URL).status_code, 403)

    def test_anonimo_vai_para_o_login(self):
        self.client.logout()
        response = self.client.get(URL)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={URL}")
