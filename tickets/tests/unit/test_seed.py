from collections import Counter
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from tickets import seed
from tickets.forms import TicketQueueFilterForm
from tickets.models import Ticket
from tickets.tests.factories import criar_usuario

Role = User.Role
Status = Ticket.Status


class SeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.result = seed.load()

    def usuario(self, username):
        return User.objects.get(username=username)

    def test_cria_as_contas_do_readme_com_papel_e_senha(self):
        for username, role in (
            ("solicitante", Role.SOLICITANTE),
            ("coordenador", Role.COORDENADOR),
            ("tecnico", Role.TECNICO),
        ):
            with self.subTest(username=username):
                user = self.usuario(username)
                self.assertEqual(user.role, role)
                self.assertTrue(user.check_password(seed.PASSWORD))
                self.assertTrue(user.is_active)
        self.assertEqual(self.result.users_created, len(seed.USERS))

    def test_ha_chamados_em_todos_os_status(self):
        por_status = Counter(Ticket.objects.values_list("status", flat=True))
        self.assertEqual(set(por_status), set(Status.values))
        self.assertEqual(self.result.tickets_created, len(seed.TICKETS))

    def test_respeita_os_limites_do_sistema(self):
        ativos = Counter(
            Ticket.objects.active().values_list("requester__username", flat=True)
        )
        self.assertLessEqual(max(ativos.values()), Ticket.MAX_ACTIVE_PER_REQUESTER)
        carga = Counter(
            Ticket.objects.technician_load().values_list(
                "technician__username", flat=True
            )
        )
        self.assertLessEqual(max(carga.values()), Ticket.MAX_LOAD_PER_TECHNICIAN)

    def test_cada_status_tem_os_campos_que_o_fluxo_preenche(self):
        for ticket in Ticket.objects.all():
            with self.subTest(ticket=ticket.description, status=ticket.status):
                if ticket.status in (
                    Status.ATRIBUIDO,
                    Status.EM_ANDAMENTO,
                    Status.CONCLUIDO,
                ):
                    self.assertIsNotNone(ticket.assigned_at)
                    self.assertEqual(
                        ticket.due_at,
                        Ticket.deadline_for(ticket.priority, ticket.assigned_at),
                    )
                if ticket.status in (Status.EM_ANDAMENTO, Status.CONCLUIDO):
                    self.assertIsNotNone(ticket.started_at)
                if ticket.status == Status.CONCLUIDO:
                    self.assertIsNotNone(ticket.completed_at)
                    self.assertGreaterEqual(len(ticket.resolution), 20)
                if ticket.status == Status.CANCELADO:
                    self.assertIsNotNone(ticket.canceled_at)
                    self.assertTrue(ticket.cancellation_reason)
                if ticket.status == Status.RECUSADO:
                    self.assertIsNotNone(ticket.refused_at)
                    self.assertTrue(ticket.refusal_reason)

    def test_os_tempos_seguem_a_ordem_do_fluxo(self):
        agora = timezone.now()
        for ticket in Ticket.objects.all():
            tempos = [
                t
                for t in (
                    ticket.created_at,
                    ticket.assigned_at,
                    ticket.started_at,
                    ticket.completed_at or ticket.canceled_at or ticket.refused_at,
                )
                if t is not None
            ]
            with self.subTest(ticket=ticket.description):
                self.assertEqual(tempos, sorted(tempos))
                self.assertLessEqual(tempos[-1], agora)

    def test_cenario_da_recusa_1_tecnico_no_limite_e_chamado_aberto(self):
        diego = self.usuario("tecnico.diego")
        self.assertEqual(diego.assigned_tickets.technician_load().count(), 5)
        self.assertEqual(self.result.scenarios["recusa_1"].status, Status.ABERTO)

    def test_cenario_da_recusa_2_ordem_atribuida_a_outro_tecnico(self):
        ordem = self.result.scenarios["recusa_2"]
        self.assertEqual(ordem.status, Status.ATRIBUIDO)
        self.assertEqual(ordem.technician, self.usuario("tecnico.carla"))
        self.assertIsNone(ordem.started_at)
        propria = self.result.scenarios["iniciar"]
        self.assertEqual(propria.status, Status.ATRIBUIDO)
        self.assertEqual(propria.technician, self.usuario("tecnico"))

    def test_cenario_da_recusa_3_ordem_em_andamento_do_tecnico(self):
        ordem = self.result.scenarios["recusa_3"]
        self.assertEqual(ordem.status, Status.EM_ANDAMENTO)
        self.assertEqual(ordem.technician, self.usuario("tecnico"))
        self.assertEqual(ordem.resolution, "")

    def test_solicitante_do_readme_esta_no_limite_de_chamados_ativos(self):
        ativos = Ticket.objects.filter(requester__username="solicitante").active()
        self.assertEqual(ativos.count(), Ticket.MAX_ACTIVE_PER_REQUESTER)
        self.assertEqual(self.result.scenarios["cancelar"].status, Status.ABERTO)

    def test_fila_tem_chamados_em_cada_faixa_de_espera(self):
        fila = Ticket.objects.queue()
        agora = timezone.now()
        limites = TicketQueueFilterForm.WAITING_PERIODS.values()
        faixas = [fila.filter(created_at__gt=agora - min(limites))]
        faixas += [fila.filter(created_at__lte=agora - limite) for limite in limites]
        for faixa in faixas:
            self.assertTrue(faixa.exists())
        self.assertGreater(len({t.location_id for t in fila}), 1)
        self.assertGreater(len({t.category_id for t in fila}), 1)

    def test_relatorios_tem_atrasados_e_concluidos_dentro_e_fora_do_prazo(self):
        self.assertTrue(Ticket.objects.overdue().exists())
        concluidos = Ticket.objects.filter(status=Status.CONCLUIDO)
        no_prazo = [t.completed_at <= t.due_at for t in concluidos]
        self.assertIn(True, no_prazo)
        self.assertIn(False, no_prazo)
        tecnicos = User.objects.filter(role=Role.TECNICO)
        for tecnico in tecnicos:
            with self.subTest(tecnico=tecnico.username):
                self.assertTrue(concluidos.filter(technician=tecnico).exists())

    def test_rodar_de_novo_nao_duplica_nada(self):
        antes = (User.objects.count(), Ticket.objects.count())
        de_novo = seed.load()
        self.assertEqual((User.objects.count(), Ticket.objects.count()), antes)
        self.assertEqual((de_novo.users_created, de_novo.tickets_created), (0, 0))
        self.assertEqual(
            {k: t.pk for k, t in de_novo.scenarios.items()},
            {k: t.pk for k, t in self.result.scenarios.items()},
        )


class SeedComContaExistenteTests(TestCase):
    def test_conta_que_ja_existe_mantem_papel_e_senha(self):
        conta = criar_usuario("coordenador", Role.SOLICITANTE)
        senha = conta.password
        seed.load()
        conta.refresh_from_db()
        self.assertEqual((conta.role, conta.password), (Role.SOLICITANTE, senha))


class SeedCommandTests(TestCase):
    def rodar(self):
        saida = StringIO()
        call_command("seed", stdout=saida)
        return saida.getvalue()

    def test_primeira_execucao_cria_e_lista_os_cenarios(self):
        saida = self.rodar()
        self.assertIn(f"Contas: {len(seed.USERS)} criadas, 0 já existiam", saida)
        self.assertIn(f"Chamados: {len(seed.TICKETS)} criados.", saida)
        for key, label in seed.SCENARIOS.items():
            pk = Ticket.objects.get(
                description=next(
                    t.description for t in seed.TICKETS if t.scenario == key
                )
            ).pk
            self.assertIn(f"#{pk} — {label}", saida)

    def test_segunda_execucao_avisa_que_nada_foi_recriado(self):
        self.rodar()
        saida = self.rodar()
        self.assertIn(f"Contas: 0 criadas, {len(seed.USERS)} já existiam", saida)
        self.assertIn("Chamados de demonstração já existiam", saida)
