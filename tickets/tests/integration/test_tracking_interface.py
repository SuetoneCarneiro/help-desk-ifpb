from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario


class TicketTrackingInterfaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = criar_usuario("ana-pa05")
        cls.bia = criar_usuario("bia-pa05")
        cls.tech = criar_usuario("tecnico-pa05", User.Role.TECNICO)
        cls.location, cls.category = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.ana)

    def ticket(self, user, status):
        return criar_chamado(user, self.location, self.category, status, self.tech)

    def test_lista_exibe_indicador_e_link_para_cada_status(self):
        tickets = [self.ticket(self.ana, status) for status in Ticket.Status]
        foreign = self.ticket(self.bia, Ticket.Status.ABERTO)

        response = self.client.get(reverse("tickets:list"))
        self.assertEqual(response.status_code, 200)

        for ticket in tickets:
            with self.subTest(status=ticket.status):
                label = ticket.get_status_display()
                badge = (
                    f'<span class="status" data-status="{slugify(label)}">'
                    f"{label}</span>"
                )
                self.assertContains(response, badge, html=True)
                detail = reverse("tickets:detail", args=[ticket.pk])
                self.assertContains(response, f'href="{detail}"')

        foreign_url = reverse("tickets:detail", args=[foreign.pk])
        self.assertNotContains(response, f'href="{foreign_url}"')
        self.assertEqual(self.client.get(foreign_url).status_code, 404)

    def test_detalhe_apresenta_motivo_e_data_de_recusa_ou_cancelamento(self):
        cases = (
            (
                Ticket.Status.RECUSADO,
                "refusal_reason",
                "refused_at",
                "Equipamento particular fora do atendimento.",
            ),
            (
                Ticket.Status.CANCELADO,
                "cancellation_reason",
                "canceled_at",
                "O laboratório já resolveu o problema.",
            ),
        )
        for status, reason_field, date_field, reason in cases:
            with self.subTest(status=status):
                ticket = self.ticket(self.ana, status)
                when = timezone.now()
                Ticket.objects.filter(pk=ticket.pk).update(
                    **{reason_field: reason, date_field: when}
                )
                url = reverse("tickets:detail", args=[ticket.pk])

                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, reason)
                self.assertContains(
                    response, timezone.localtime(when).strftime("%d/%m/%Y %H:%M")
                )
                self.assertContains(response, f'href="{reverse("tickets:list")}"')

                self.client.force_login(self.bia)
                denied = self.client.get(url)
                self.assertEqual(denied.status_code, 404)
                self.assertNotContains(denied, reason, status_code=404)
                self.client.force_login(self.ana)
