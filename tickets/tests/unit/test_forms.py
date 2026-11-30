from datetime import timedelta

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from accounts.models import User
from tickets.forms import (
    TicketAssignForm,
    TicketCancelForm,
    TicketOpenForm,
    TicketQueueFilterForm,
    TicketRefuseForm,
)
from tickets.models import Category, Location, Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario


class TicketOpenFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.local, cls.tipo = criar_local_e_tipo()

    def test_expoe_so_local_tipo_e_descricao(self):
        self.assertEqual(
            list(TicketOpenForm().fields), ["location", "category", "description"]
        )

    def test_valido_com_os_tres_campos(self):
        form = TicketOpenForm(
            {
                "location": self.local.pk,
                "category": self.tipo.pk,
                "description": "Sem rede.",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_os_tres_campos_sao_obrigatorios(self):
        form = TicketOpenForm({"description": "   "})
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {"location", "category", "description"})

    def test_local_inexistente_e_recusado(self):
        form = TicketOpenForm(
            {"location": 999, "category": self.tipo.pk, "description": "Sem rede."}
        )
        self.assertIn("location", form.errors)


class TicketCancelFormTests(SimpleTestCase):
    def test_motivo_e_obrigatorio(self):
        for motivo in ("", "   "):
            with self.subTest(motivo=repr(motivo)):
                self.assertIn("reason", TicketCancelForm({"reason": motivo}).errors)

    def test_valido_com_motivo(self):
        self.assertTrue(TicketCancelForm({"reason": "Já resolveram."}).is_valid())


class TicketRefuseFormTests(SimpleTestCase):
    def test_motivo_e_obrigatorio(self):
        for motivo in ("", "   "):
            with self.subTest(motivo=repr(motivo)):
                self.assertIn("reason", TicketRefuseForm({"reason": motivo}).errors)

    def test_valido_com_motivo_e_rotulo_da_recusa(self):
        form = TicketRefuseForm({"reason": "Equipamento pessoal."})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.fields["reason"].label, "Motivo da recusa")


class TicketQueueFilterFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        cls.lab, cls.pc = criar_local_e_tipo()
        cls.sala = Location.objects.create(name="Bloco B — Sala 3")
        cls.projetor = Category.objects.create(name="Projetor")
        agora = timezone.now()
        cls.lab_pc_novo = criar_chamado(cls.ana, cls.lab, cls.pc)
        cls.lab_projetor_2d = criar_chamado(cls.ana, cls.lab, cls.projetor)
        cls.sala_pc_5d = criar_chamado(cls.ana, cls.sala, cls.pc)
        cls.sala_projetor_10d = criar_chamado(cls.ana, cls.sala, cls.projetor)
        for ticket, dias in (
            (cls.lab_projetor_2d, 2),
            (cls.sala_pc_5d, 5),
            (cls.sala_projetor_10d, 10),
        ):
            Ticket.objects.filter(pk=ticket.pk).update(
                created_at=agora - timedelta(days=dias)
            )

    def filtrar(self, **dados):
        return set(TicketQueueFilterForm(dados).apply(Ticket.objects.all()))

    def test_sem_filtro_devolve_tudo(self):
        self.assertEqual(len(self.filtrar()), 4)

    def test_filtra_por_tipo_e_por_local(self):
        self.assertEqual(
            self.filtrar(category=self.projetor.pk),
            {self.lab_projetor_2d, self.sala_projetor_10d},
        )
        self.assertEqual(
            self.filtrar(location=self.sala.pk),
            {self.sala_pc_5d, self.sala_projetor_10d},
        )

    def test_filtra_por_tempo_de_espera(self):
        casos = {
            "24h": {self.lab_projetor_2d, self.sala_pc_5d, self.sala_projetor_10d},
            "3d": {self.sala_pc_5d, self.sala_projetor_10d},
            "7d": {self.sala_projetor_10d},
        }
        for waiting, esperado in casos.items():
            with self.subTest(waiting=waiting):
                self.assertEqual(self.filtrar(waiting=waiting), esperado)

    def test_combina_os_filtros(self):
        self.assertEqual(
            self.filtrar(location=self.sala.pk, category=self.pc.pk, waiting="3d"),
            {self.sala_pc_5d},
        )

    def test_valor_invalido_vira_erro_e_so_aquele_filtro_e_ignorado(self):
        form = TicketQueueFilterForm({"category": 999, "location": self.lab.pk})
        resultado = set(form.apply(Ticket.objects.all()))
        self.assertIn("category", form.errors)
        self.assertEqual(resultado, {self.lab_pc_novo, self.lab_projetor_2d})

    def test_tempo_de_espera_desconhecido_e_recusado(self):
        form = TicketQueueFilterForm({"waiting": "1ano"})
        self.assertEqual(len(set(form.apply(Ticket.objects.all()))), 4)
        self.assertIn("waiting", form.errors)


class TicketAssignFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana")
        criar_usuario("coord", User.Role.COORDENADOR)
        cls.maria = criar_usuario("maria", User.Role.TECNICO)
        cls.maria.first_name, cls.maria.last_name = "Maria", "Souza"
        cls.maria.save()
        cls.joao = criar_usuario("joao", User.Role.TECNICO)
        inativo = criar_usuario("inativo", User.Role.TECNICO)
        inativo.is_active = False
        inativo.save()
        local, tipo = criar_local_e_tipo()
        for status in (Ticket.Status.ATRIBUIDO, Ticket.Status.EM_ANDAMENTO):
            criar_chamado(cls.ana, local, tipo, status, cls.maria)
        criar_chamado(cls.ana, local, tipo, Ticket.Status.CONCLUIDO, cls.maria)
        for _ in range(Ticket.MAX_LOAD_PER_TECHNICIAN):
            criar_chamado(cls.ana, local, tipo, Ticket.Status.ATRIBUIDO, cls.joao)

    def test_lista_so_tecnicos_ativos_com_a_carga_no_rotulo(self):
        choices = [
            label
            for value, label in TicketAssignForm().fields["technician"].choices
            if value
        ]
        self.assertEqual(
            choices,
            ["joao — 5 de 5 ordens (no limite)", "Maria Souza — 2 de 5 ordens"],
        )

    def test_valido_com_tecnico_e_prioridade(self):
        form = TicketAssignForm({"technician": self.maria.pk, "priority": "4"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["technician"], self.maria)
        self.assertEqual(form.cleaned_data["priority"], Ticket.Priority.URGENTE)

    def test_recusa_quem_nao_e_tecnico_ativo_e_prioridade_fora_da_lista(self):
        form = TicketAssignForm({"technician": self.ana.pk, "priority": "9"})
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {"technician", "priority"})

    def test_os_dois_campos_sao_obrigatorios(self):
        form = TicketAssignForm({})
        self.assertEqual(set(form.errors), {"technician", "priority"})
