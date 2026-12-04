import unicodedata
from datetime import UTC, date, timedelta

from django.core.exceptions import PermissionDenied
from django.test import TestCase

from accounts.models import User
from tickets import services
from tickets.models import Ticket
from tickets.tests.factories import (
    RECUSA_1,
    RECUSA_2,
    RECUSA_3,
    ajustar_datas,
    criar_chamado,
    criar_local_e_tipo,
    criar_usuario,
    local,
)

Role = User.Role
Status = Ticket.Status


class OpenTicketTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.bia = criar_usuario("bia")
        cls.tecnico = criar_usuario("tec", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def abrir(self, requester=None, **dados):
        dados = {
            "location": self.local,
            "category": self.tipo,
            "description": "  Projetor não liga.  ",
            **dados,
        }
        return services.open_ticket(requester=requester or self.ana, **dados)

    def com_ativos(self, quantidade, requester=None, status=Status.ABERTO):
        for _ in range(quantidade):
            criar_chamado(
                requester or self.ana, self.local, self.tipo, status, self.tecnico
            )

    def test_abre_chamado_aberto_do_solicitante_com_data(self):
        ticket = self.abrir()
        ticket.refresh_from_db()
        self.assertEqual(ticket.requester, self.ana)
        self.assertEqual(ticket.status, Status.ABERTO)
        self.assertEqual(ticket.description, "Projetor não liga.")
        self.assertIsNotNone(ticket.created_at)
        self.assertIsNone(ticket.technician)

    def test_abre_com_dois_ativos(self):
        self.com_ativos(2)
        self.abrir()
        self.assertEqual(self.ana.requested_tickets.active().count(), 3)

    def test_recusa_o_quarto_chamado_ativo_sem_gravar(self):
        for status in Ticket.ACTIVE_STATUSES:
            with self.subTest(status=status):
                Ticket.objects.all().delete()
                self.com_ativos(2)
                self.com_ativos(1, status=status)
                with self.assertRaisesMessage(
                    services.TicketRuleError, "3 chamados ativos"
                ):
                    self.abrir()
                self.assertEqual(Ticket.objects.count(), 3)

    def test_chamados_encerrados_nao_contam_no_limite(self):
        for status in (Status.CONCLUIDO, Status.CANCELADO, Status.RECUSADO):
            self.com_ativos(1, status=status)
        self.com_ativos(2)
        self.abrir()
        self.assertEqual(Ticket.objects.filter(requester=self.ana).count(), 6)

    def test_chamados_de_outro_solicitante_nao_contam(self):
        self.com_ativos(3, requester=self.bia)
        self.abrir()
        self.assertEqual(self.ana.requested_tickets.count(), 1)

    def test_recusa_sem_local_tipo_ou_descricao_sem_gravar(self):
        faltando = {
            "sem local": {"location": None},
            "sem tipo": {"category": None},
            "descrição vazia": {"description": ""},
            "descrição só com espaços": {"description": "   \n "},
        }
        for caso, dados in faltando.items():
            with self.subTest(caso=caso):
                with self.assertRaises(services.TicketRuleError):
                    self.abrir(**dados)
                self.assertFalse(Ticket.objects.exists())

    def test_quem_nao_e_solicitante_recebe_acesso_negado_sem_gravar(self):
        for papel in (Role.COORDENADOR, Role.TECNICO):
            with self.subTest(papel=papel):
                user = criar_usuario(f"u-{papel.lower()}", papel)
                with self.assertRaises(PermissionDenied):
                    self.abrir(requester=user)
                self.assertFalse(Ticket.objects.exists())


class CancelTicketTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.bia = criar_usuario("bia")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.tecnico = criar_usuario("tec", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def chamado(self, status=Status.ABERTO):
        return criar_chamado(self.ana, self.local, self.tipo, status, self.tecnico)

    def cancelar(self, ticket, user=None, reason="  Resolvi sozinho.  "):
        return services.cancel_ticket(
            user=user or self.ana, ticket=ticket, reason=reason
        )

    def assert_inalterado(self, ticket):
        antes = ticket.status
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, antes)
        self.assertIsNone(ticket.canceled_at)
        self.assertEqual(ticket.cancellation_reason, "")

    def test_cancela_aberto_e_atribuido_com_data_e_motivo(self):
        for status in Ticket.CANCELLABLE_STATUSES:
            with self.subTest(status=status):
                ticket = self.chamado(status)
                self.cancelar(ticket)
                ticket.refresh_from_db()
                self.assertEqual(ticket.status, Status.CANCELADO)
                self.assertIsNotNone(ticket.canceled_at)
                self.assertEqual(ticket.cancellation_reason, "Resolvi sozinho.")

    def test_atribuido_cancelado_guarda_o_tecnico_e_sai_da_carga_dele(self):
        ticket = self.chamado(Status.ATRIBUIDO)
        self.assertEqual(self.tecnico.assigned_tickets.technician_load().count(), 1)
        self.cancelar(ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.technician, self.tecnico)
        self.assertEqual(self.tecnico.assigned_tickets.technician_load().count(), 0)

    def test_recusa_sem_motivo_sem_gravar(self):
        for motivo in ("", "   \n "):
            with self.subTest(motivo=repr(motivo)):
                ticket = self.chamado()
                with self.assertRaisesMessage(services.TicketRuleError, "motivo"):
                    self.cancelar(ticket, reason=motivo)
                self.assert_inalterado(ticket)

    def test_recusa_status_que_nao_permitem_cancelar_sem_gravar(self):
        for status in (Status.EM_ANDAMENTO, Status.CONCLUIDO, Status.RECUSADO):
            with self.subTest(status=status):
                ticket = self.chamado(status)
                with self.assertRaisesMessage(
                    services.TicketRuleError, "abertos ou atribuídos"
                ):
                    self.cancelar(ticket)
                self.assert_inalterado(ticket)

    def test_recusa_cancelar_de_novo(self):
        ticket = self.chamado()
        self.cancelar(ticket)
        with self.assertRaises(services.TicketRuleError):
            self.cancelar(ticket, reason="Outro motivo.")
        ticket.refresh_from_db()
        self.assertEqual(ticket.cancellation_reason, "Resolvi sozinho.")

    def test_quem_nao_e_o_dono_recebe_acesso_negado_sem_gravar(self):
        for user in (self.bia, self.coord, self.tecnico):
            with self.subTest(user=user.username):
                ticket = self.chamado()
                with self.assertRaises(PermissionDenied):
                    self.cancelar(ticket, user=user)
                self.assert_inalterado(ticket)

    def test_instancia_velha_e_reconferida_no_banco(self):
        """A tela carregou o chamado aberto; o técnico iniciou antes do envio."""
        ticket = self.chamado(Status.ATRIBUIDO)
        Ticket.objects.filter(pk=ticket.pk).update(status=Status.EM_ANDAMENTO)
        self.assertEqual(
            ticket.status, Status.ATRIBUIDO
        )  # a instância ainda está velha
        with self.assertRaises(services.TicketRuleError):
            self.cancelar(ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.EM_ANDAMENTO)
        self.assertIsNone(ticket.canceled_at)


class AssignTicketTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def chamado(self, status=Status.ABERTO, technician=None):
        return criar_chamado(
            self.ana, self.local, self.tipo, status, technician or self.joao
        )

    def dar_carga(self, technician, *statuses):
        for status in statuses:
            self.chamado(status, technician)

    def atribuir(self, ticket, user=None, technician=None, priority=None):
        return services.assign_ticket(
            user=user or self.coord,
            ticket=ticket,
            technician=technician or self.maria,
            priority=Ticket.Priority.ALTA if priority is None else priority,
        )

    def assert_inalterado(self, ticket):
        antes = (ticket.status, ticket.technician_id, ticket.priority)
        ticket.refresh_from_db()
        self.assertEqual((ticket.status, ticket.technician_id, ticket.priority), antes)
        self.assertIsNone(ticket.assigned_at)
        self.assertIsNone(ticket.due_at)

    def test_atribui_com_tecnico_prioridade_data_e_prazo_pela_prioridade(self):
        for priority, horas in ((4, 4), (3, 24), (2, 72), (1, 120)):
            with self.subTest(priority=priority):
                ticket = self.chamado()
                self.atribuir(ticket, priority=priority)
                ticket.refresh_from_db()
                self.assertEqual(ticket.status, Status.ATRIBUIDO)
                self.assertEqual(ticket.technician, self.maria)
                self.assertEqual(ticket.priority, priority)
                self.assertIsNotNone(ticket.assigned_at)
                self.assertEqual(
                    ticket.due_at, ticket.assigned_at + timedelta(hours=horas)
                )

    def test_recusa_1_tecnico_com_5_ordens_atribuidas_ou_em_andamento(self):
        self.dar_carga(self.maria, *[Status.ATRIBUIDO] * 3, *[Status.EM_ANDAMENTO] * 2)
        ticket = self.chamado()
        with self.assertRaises(services.TicketRuleError) as recusa:
            self.atribuir(ticket)
        self.assertEqual(str(recusa.exception), RECUSA_1.format(nome="maria"))
        self.assert_inalterado(ticket)
        self.assertEqual(self.maria.assigned_tickets.technician_load().count(), 5)

    def test_recusa_1_usa_o_nome_completo_do_tecnico_quando_existe(self):
        carla = criar_usuario("carla", Role.TECNICO)
        carla.first_name, carla.last_name = "Carla", "Souza"
        carla.save()
        self.dar_carga(carla, *[Status.EM_ANDAMENTO] * 5)
        with self.assertRaises(services.TicketRuleError) as recusa:
            self.atribuir(self.chamado(), technician=carla)
        self.assertEqual(str(recusa.exception), RECUSA_1.format(nome="Carla Souza"))

    def test_tecnico_com_4_ordens_ainda_recebe_a_quinta(self):
        self.dar_carga(self.maria, *[Status.EM_ANDAMENTO] * 4)
        ticket = self.chamado()
        self.atribuir(ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.technician, self.maria)
        self.assertEqual(self.maria.assigned_tickets.technician_load().count(), 5)

    def test_concluidos_cancelados_e_recusados_nao_contam_na_carga(self):
        self.dar_carga(self.maria, *[Status.ATRIBUIDO] * 4, *[Status.CONCLUIDO] * 3)
        for status in (Status.CANCELADO, Status.RECUSADO):
            t = self.chamado(Status.ATRIBUIDO, self.maria)
            Ticket.objects.filter(pk=t.pk).update(status=status)
        ticket = self.chamado()
        self.atribuir(ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.ATRIBUIDO)

    def test_a_carga_de_outro_tecnico_nao_conta(self):
        self.dar_carga(self.joao, *[Status.ATRIBUIDO] * 5)
        ticket = self.chamado()
        self.atribuir(ticket, technician=self.maria)
        ticket.refresh_from_db()
        self.assertEqual(ticket.technician, self.maria)

    def test_recusa_chamado_que_nao_esta_aberto(self):
        for status in Ticket.Status.values:
            if status == Status.ABERTO:
                continue
            with self.subTest(status=status):
                ticket = self.chamado(status)
                with self.assertRaisesMessage(
                    services.TicketRuleError, "Só chamados abertos"
                ):
                    self.atribuir(ticket)
                antes = (ticket.status, ticket.technician_id, ticket.priority)
                ticket.refresh_from_db()
                self.assertEqual(
                    (ticket.status, ticket.technician_id, ticket.priority), antes
                )

    def test_recusa_quem_nao_e_tecnico_ativo(self):
        inativo = criar_usuario("inativo", Role.TECNICO)
        inativo.is_active = False
        inativo.save()
        for user in (self.ana, self.coord, inativo):
            with self.subTest(technician=user.username):
                ticket = self.chamado()
                with self.assertRaisesMessage(
                    services.TicketRuleError, "técnico de TI ativo"
                ):
                    self.atribuir(ticket, technician=user)
                self.assert_inalterado(ticket)

    def test_recusa_prioridade_invalida(self):
        for priority in (0, 5, "ALTA"):
            with self.subTest(priority=priority):
                ticket = self.chamado()
                with self.assertRaisesMessage(services.TicketRuleError, "prioridade"):
                    self.atribuir(ticket, priority=priority)
                self.assert_inalterado(ticket)

    def test_quem_nao_e_coordenador_recebe_acesso_negado_sem_gravar(self):
        for user in (self.ana, self.maria):
            with self.subTest(user=user.username):
                ticket = self.chamado()
                with self.assertRaises(PermissionDenied):
                    self.atribuir(ticket, user=user)
                self.assert_inalterado(ticket)

    def test_instancia_velha_e_reconferida_no_banco(self):
        """A tela carregou o chamado aberto; o solicitante cancelou antes do envio."""
        ticket = self.chamado()
        Ticket.objects.filter(pk=ticket.pk).update(status=Status.CANCELADO)
        self.assertEqual(ticket.status, Status.ABERTO)  # a instância está velha
        with self.assertRaises(services.TicketRuleError):
            self.atribuir(ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.CANCELADO)
        self.assertIsNone(ticket.technician)


class RefuseTicketTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.tecnico = criar_usuario("tec", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def chamado(self, status=Status.ABERTO):
        return criar_chamado(self.ana, self.local, self.tipo, status, self.tecnico)

    def recusar(self, ticket, user=None, reason="  Equipamento pessoal.  "):
        return services.refuse_ticket(
            user=user or self.coord, ticket=ticket, reason=reason
        )

    def assert_inalterado(self, ticket):
        antes = ticket.status
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, antes)
        self.assertIsNone(ticket.refused_at)
        self.assertEqual(ticket.refusal_reason, "")

    def test_recusa_aberto_e_atribuido_com_data_e_motivo(self):
        for status in Ticket.REFUSABLE_STATUSES:
            with self.subTest(status=status):
                ticket = self.chamado(status)
                self.recusar(ticket)
                ticket.refresh_from_db()
                self.assertEqual(ticket.status, Status.RECUSADO)
                self.assertIsNotNone(ticket.refused_at)
                self.assertEqual(ticket.refusal_reason, "Equipamento pessoal.")

    def test_atribuido_recusado_guarda_o_tecnico_e_sai_da_carga_dele(self):
        ticket = self.chamado(Status.ATRIBUIDO)
        self.assertEqual(self.tecnico.assigned_tickets.technician_load().count(), 1)
        self.recusar(ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.technician, self.tecnico)
        self.assertEqual(ticket.priority, Ticket.Priority.MEDIA)
        self.assertEqual(self.tecnico.assigned_tickets.technician_load().count(), 0)

    def test_recusa_sem_motivo_sem_gravar(self):
        for motivo in ("", "   \n ", None):
            with self.subTest(motivo=repr(motivo)):
                ticket = self.chamado()
                with self.assertRaisesMessage(
                    services.TicketRuleError, "Informe o motivo da recusa."
                ):
                    self.recusar(ticket, reason=motivo)
                self.assert_inalterado(ticket)

    def test_rejeita_status_que_nao_permitem_recusar_sem_gravar(self):
        for status in (Status.EM_ANDAMENTO, Status.CONCLUIDO, Status.CANCELADO):
            with self.subTest(status=status):
                ticket = self.chamado(status)
                with self.assertRaisesMessage(
                    services.TicketRuleError, "abertos ou atribuídos"
                ):
                    self.recusar(ticket)
                self.assert_inalterado(ticket)

    def test_rejeita_recusar_de_novo(self):
        ticket = self.chamado()
        self.recusar(ticket)
        with self.assertRaisesMessage(services.TicketRuleError, "Este está recusado."):
            self.recusar(ticket, reason="Outro motivo.")
        ticket.refresh_from_db()
        self.assertEqual(ticket.refusal_reason, "Equipamento pessoal.")

    def test_quem_nao_e_coordenador_recebe_acesso_negado_sem_gravar(self):
        for user in (self.ana, self.tecnico):
            with self.subTest(user=user.username):
                ticket = self.chamado()
                with self.assertRaises(PermissionDenied):
                    self.recusar(ticket, user=user)
                self.assert_inalterado(ticket)

    def test_instancia_velha_e_reconferida_no_banco(self):
        """A tela carregou o chamado atribuído; o técnico iniciou antes do envio."""
        ticket = self.chamado(Status.ATRIBUIDO)
        Ticket.objects.filter(pk=ticket.pk).update(status=Status.EM_ANDAMENTO)
        self.assertEqual(ticket.status, Status.ATRIBUIDO)  # a instância está velha
        with self.assertRaises(services.TicketRuleError):
            self.recusar(ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.EM_ANDAMENTO)
        self.assertIsNone(ticket.refused_at)


class ProductivityReportTests(TestCase):
    """US7: período de 01/11 a 30/11/2026, datas no horário de Brasília."""

    INICIO, FIM = date(2026, 11, 1), date(2026, 11, 30)

    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.pedro = criar_usuario("pedro", Role.TECNICO)  # nenhuma ordem
        cls.local, cls.tipo = criar_local_e_tipo()

        # Maria: 3 no período. 4 h no prazo, 24 h atrasada, 2 h exatamente no prazo.
        cls.concluida(
            cls.maria,
            local(2026, 11, 10, 8),
            local(2026, 11, 10, 12),
            local(2026, 11, 10, 13),
        )
        cls.concluida(
            cls.maria,
            local(2026, 11, 11, 8),
            local(2026, 11, 12, 8),
            local(2026, 11, 11, 20),
        )
        cls.concluida(
            cls.maria,
            local(2026, 11, 20, 8),
            local(2026, 11, 20, 10),
            local(2026, 11, 20, 10),
        )

        # João: as bordas do período. Entram 01/11 00:00 e 30/11 23:59.
        for fim in (local(2026, 11, 1), local(2026, 11, 30, 23, 59)):
            cls.concluida(cls.joao, fim - timedelta(hours=1), fim, fim)
        # Ficam fora 31/10 23:59 e 01/12 00:00.
        for fim in (local(2026, 10, 31, 23, 59), local(2026, 12, 1)):
            cls.concluida(cls.joao, fim - timedelta(hours=1), fim, fim)

    @classmethod
    def concluida(cls, technician, inicio, fim, prazo, status=Status.CONCLUIDO):
        ticket = criar_chamado(cls.ana, cls.local, cls.tipo, status, technician)
        return ajustar_datas(ticket, started_at=inicio, completed_at=fim, due_at=prazo)

    def relatorio(self, user=None, start=INICIO, end=FIM):
        rows = services.productivity_report(
            user=user or self.coord, start=start, end=end
        )
        return {row["technician"].username: row for row in rows}

    def test_indicadores_de_cada_tecnico_conferidos_a_mao(self):
        maria = self.relatorio()["maria"]
        self.assertEqual(maria["completed"], 3)
        self.assertEqual(maria["avg_service_time"], timedelta(hours=10))  # (4+24+2)/3
        self.assertEqual(maria["on_time_percent"], 67)  # 2 de 3, arredondado

    def test_bordas_do_periodo_inicio_e_fim_inclusive(self):
        joao = self.relatorio()["joao"]
        self.assertEqual(joao["completed"], 2)
        self.assertEqual(joao["on_time_percent"], 100)

    def test_usa_o_horario_local_para_o_dia_final(self):
        # 01/12 01:30 em UTC é 30/11 22:30 em Brasília: entra no período.
        utc = local(2026, 11, 30, 22, 30).astimezone(UTC)
        self.concluida(self.pedro, utc - timedelta(hours=1), utc, utc)
        self.assertEqual(self.relatorio()["pedro"]["completed"], 1)

    def test_so_ordens_concluidas_contam(self):
        for status in (Status.EM_ANDAMENTO, Status.CANCELADO, Status.RECUSADO):
            self.concluida(
                self.pedro,
                local(2026, 11, 5, 8),
                local(2026, 11, 5, 9),
                local(2026, 11, 6),
            )
            Ticket.objects.filter(technician=self.pedro).update(status=status)
            with self.subTest(status=status):
                self.assertEqual(self.relatorio()["pedro"]["completed"], 0)

    def test_tecnico_ativo_sem_ordens_aparece_com_zero_e_sem_indicadores(self):
        pedro = self.relatorio()["pedro"]
        self.assertEqual(
            (pedro["completed"], pedro["avg_service_time"], pedro["on_time_percent"]),
            (0, None, None),
        )

    def test_tecnico_desativado_so_aparece_se_concluiu_no_periodo(self):
        User.objects.filter(pk__in=[self.maria.pk, self.pedro.pk]).update(
            is_active=False
        )
        relatorio = self.relatorio()
        self.assertIn("maria", relatorio)
        self.assertNotIn("pedro", relatorio)

    def test_quem_concluiu_mais_vem_primeiro_e_so_tecnicos_aparecem(self):
        rows = services.productivity_report(
            user=self.coord, start=self.INICIO, end=self.FIM
        )
        self.assertEqual(
            [row["technician"].username for row in rows], ["maria", "joao", "pedro"]
        )

    def test_periodo_sem_ordens(self):
        relatorio = self.relatorio(start=date(2025, 1, 1), end=date(2025, 1, 31))
        self.assertEqual({row["completed"] for row in relatorio.values()}, {0})

    def test_data_inicial_depois_da_final_e_recusada(self):
        with self.assertRaisesMessage(services.TicketRuleError, "data inicial"):
            self.relatorio(start=self.FIM, end=self.INICIO)

    def test_solicitante_e_tecnico_recebem_acesso_negado(self):
        for user in (self.ana, self.maria):
            with self.subTest(user=user.username), self.assertRaises(PermissionDenied):
                self.relatorio(user=user)


class StartTicketTests(TestCase):
    """US9 — Recusa 2: só o técnico designado inicia o atendimento."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def ordem(self, status=Status.ATRIBUIDO):
        """Ordem da Maria. Cancelada mantém o técnico, como no fluxo real."""
        ticket = criar_chamado(
            self.ana, self.local, self.tipo, Status.ATRIBUIDO, self.maria
        )
        return ajustar_datas(ticket, status=status)

    def assert_inalterada(self, ticket):
        antes = ticket.status
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, antes)
        self.assertIsNone(ticket.started_at)

    def test_tecnico_designado_inicia_com_data(self):
        ticket = self.ordem()
        services.start_ticket(user=self.maria, ticket=ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.EM_ANDAMENTO)
        self.assertIsNotNone(ticket.started_at)

    def test_recusa_2_outro_tecnico_nao_inicia_e_nada_e_gravado(self):
        ticket = self.ordem()
        with self.assertRaisesMessage(PermissionDenied, RECUSA_2):
            services.start_ticket(user=self.joao, ticket=ticket)
        self.assert_inalterada(ticket)

    def test_recusa_2_vem_antes_do_status_e_nao_revela_a_situacao_da_ordem(self):
        for status in (Status.EM_ANDAMENTO, Status.CONCLUIDO, Status.CANCELADO):
            with self.subTest(status=status):
                ticket = self.ordem(status)
                with self.assertRaisesMessage(PermissionDenied, RECUSA_2):
                    services.start_ticket(user=self.joao, ticket=ticket)
                self.assert_inalterada(ticket)

    def test_coordenador_e_solicitante_nao_iniciam(self):
        for user in (self.coord, self.ana):
            with self.subTest(user=user.username):
                ticket = self.ordem()
                with self.assertRaisesMessage(PermissionDenied, RECUSA_2):
                    services.start_ticket(user=user, ticket=ticket)
                self.assert_inalterada(ticket)

    def test_so_ordem_atribuida_pode_ser_iniciada(self):
        for status in (Status.EM_ANDAMENTO, Status.CONCLUIDO, Status.CANCELADO):
            with self.subTest(status=status):
                ticket = self.ordem(status)
                with self.assertRaisesMessage(
                    services.TicketRuleError, "Só é possível iniciar ordens atribuídas"
                ):
                    services.start_ticket(user=self.maria, ticket=ticket)
                self.assert_inalterada(ticket)

    def test_instancia_velha_e_reconferida_no_banco(self):
        """A tela carregou a ordem atribuída; o coordenador recusou antes do envio."""
        ticket = self.ordem()
        Ticket.objects.filter(pk=ticket.pk).update(status=Status.RECUSADO)
        with self.assertRaises(services.TicketRuleError):
            services.start_ticket(user=self.maria, ticket=ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.RECUSADO)
        self.assertIsNone(ticket.started_at)


class CompleteTicketTests(TestCase):
    """US10 — Recusa 3: descrição do serviço com pelo menos 20 caracteres."""

    VINTE = "Troquei a fonte, ok."  # exatamente 20 caracteres

    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.coord = criar_usuario("coord", Role.COORDENADOR)
        cls.maria = criar_usuario("maria", Role.TECNICO)
        cls.joao = criar_usuario("joao", Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def ordem(self, status=Status.EM_ANDAMENTO):
        """Ordem da Maria. Cancelada mantém o técnico, como no fluxo real."""
        ticket = criar_chamado(
            self.ana, self.local, self.tipo, Status.EM_ANDAMENTO, self.maria
        )
        return ajustar_datas(ticket, status=status)

    def concluir(self, ticket, resolution=None, user=None):
        return services.complete_ticket(
            user=user or self.maria,
            ticket=ticket,
            resolution=self.VINTE if resolution is None else resolution,
        )

    def assert_inalterada(self, ticket):
        antes = ticket.status
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, antes)
        self.assertIsNone(ticket.completed_at)
        self.assertEqual(ticket.resolution, "")

    def test_exatamente_20_caracteres_conclui_com_data_e_descricao(self):
        self.assertEqual(len(self.VINTE), Ticket.MIN_RESOLUTION_LENGTH)
        ticket = self.ordem()
        self.concluir(ticket, resolution=f"  {self.VINTE}  ")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.CONCLUIDO)
        self.assertIsNotNone(ticket.completed_at)
        self.assertEqual(ticket.resolution, self.VINTE)

    def test_recusa_3_descricao_curta_nao_conclui_e_nada_e_gravado(self):
        casos = {
            "19 caracteres": (self.VINTE[:19], 19),
            "19 com espaços nas pontas": (f"   {self.VINTE[:19]}   ", 19),
            "só espaços": (" " * 25, 0),
            "vazia": ("", 0),
            "nula": (None, 0),
        }
        for caso, (texto, tamanho) in casos.items():
            with self.subTest(caso=caso):
                ticket = self.ordem()
                with self.assertRaisesMessage(
                    services.TicketRuleError, RECUSA_3.format(n=tamanho)
                ):
                    services.complete_ticket(
                        user=self.maria, ticket=ticket, resolution=texto
                    )
                self.assert_inalterada(ticket)

    def test_acentos_contam_como_caractere_e_nao_como_byte(self):
        vinte = "Configuração refeita"
        dezenove = "Configuração feita."
        self.assertEqual((len(vinte), len(vinte.encode())), (20, 22))
        self.assertEqual((len(dezenove), len(dezenove.encode())), (19, 21))

        curta = self.ordem()
        with self.assertRaisesMessage(services.TicketRuleError, RECUSA_3.format(n=19)):
            self.concluir(curta, resolution=dezenove)
        self.assert_inalterada(curta)

        ticket = self.ordem()
        self.concluir(ticket, resolution=vinte)
        ticket.refresh_from_db()
        self.assertEqual((ticket.status, ticket.resolution), (Status.CONCLUIDO, vinte))

    def test_quebra_de_linha_conta_um_caractere_e_fica_na_descricao(self):
        vinte = "Troquei a fonte.\nOk!"
        curta = self.ordem()
        with self.assertRaisesMessage(services.TicketRuleError, RECUSA_3.format(n=19)):
            self.concluir(curta, resolution=vinte[:-1])
        self.assert_inalterada(curta)

        ticket = self.ordem()
        self.concluir(ticket, resolution=f"\n{vinte}\n")
        ticket.refresh_from_db()
        self.assertEqual((ticket.status, ticket.resolution), (Status.CONCLUIDO, vinte))

    def test_quebra_de_linha_do_navegador_conta_um_caractere(self):
        """O ``<textarea>`` envia cada quebra como ``\\r\\n``."""
        curta = self.ordem()
        with self.assertRaisesMessage(services.TicketRuleError, RECUSA_3.format(n=19)):
            self.concluir(curta, resolution="Troquei a fonte.\r\nOk")
        self.assert_inalterada(curta)

        ticket = self.ordem()
        self.concluir(ticket, resolution="Troquei a fonte.\r\nOk!")
        ticket.refresh_from_db()
        self.assertEqual(ticket.resolution, "Troquei a fonte.\nOk!")

    def test_acento_decomposto_conta_um_caractere(self):
        """Texto colado pode vir com a letra e o acento separados (NFD)."""
        dezenove = unicodedata.normalize("NFD", "Configuração feita.")
        self.assertEqual(len(dezenove), 21)
        curta = self.ordem()
        with self.assertRaisesMessage(services.TicketRuleError, RECUSA_3.format(n=19)):
            self.concluir(curta, resolution=dezenove)
        self.assert_inalterada(curta)

        ticket = self.ordem()
        self.concluir(
            ticket, resolution=unicodedata.normalize("NFD", "Configuração refeita")
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.resolution, "Configuração refeita")

    def test_outro_tecnico_coordenador_e_solicitante_nao_concluem(self):
        for user in (self.joao, self.coord, self.ana):
            with self.subTest(user=user.username):
                ticket = self.ordem()
                with self.assertRaises(PermissionDenied):
                    self.concluir(ticket, user=user)
                self.assert_inalterada(ticket)

    def test_permissao_vem_antes_da_descricao(self):
        """Quem não pode concluir não recebe a dica do tamanho mínimo."""
        for user in (self.joao, self.coord, self.ana):
            with self.subTest(user=user.username):
                ticket = self.ordem()
                with self.assertRaises(PermissionDenied):
                    self.concluir(ticket, resolution="curta", user=user)
                self.assert_inalterada(ticket)

    def test_so_ordem_em_andamento_pode_ser_concluida(self):
        for status in (Status.ATRIBUIDO, Status.CONCLUIDO, Status.CANCELADO):
            with self.subTest(status=status):
                ticket = self.ordem(status)
                with self.assertRaisesMessage(
                    services.TicketRuleError,
                    "Só é possível concluir ordens em andamento",
                ):
                    self.concluir(ticket)
                ticket.refresh_from_db()
                self.assertEqual(ticket.status, status)
                self.assertIsNone(ticket.completed_at)

    def test_concluir_tira_a_ordem_da_carga_do_tecnico(self):
        ticket = self.ordem()
        self.assertEqual(self.maria.assigned_tickets.technician_load().count(), 1)
        self.concluir(ticket)
        self.assertEqual(self.maria.assigned_tickets.technician_load().count(), 0)

    def test_instancia_velha_e_reconferida_no_banco(self):
        ticket = self.ordem()
        Ticket.objects.filter(pk=ticket.pk).update(status=Status.CANCELADO)
        with self.assertRaises(services.TicketRuleError):
            self.concluir(ticket)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Status.CANCELADO)
        self.assertEqual(ticket.resolution, "")
