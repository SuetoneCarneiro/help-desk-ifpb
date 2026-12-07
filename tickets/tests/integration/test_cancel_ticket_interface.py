from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario


class CancelTicketInterfaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = criar_usuario("solicitante-pa06")
        cls.technician = criar_usuario("tecnico-pa06", User.Role.TECNICO)
        cls.location, cls.category = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.owner)
        self.ticket = criar_chamado(
            self.owner,
            self.location,
            self.category,
            Ticket.Status.ATRIBUIDO,
            self.technician,
        )
        self.detail_url = reverse("tickets:detail", args=[self.ticket.pk])
        self.cancel_url = reverse("tickets:cancel", args=[self.ticket.pk])

    def test_modal_contem_motivo_obrigatorio_confirmacao_e_opcao_de_fechar(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-open-dialog="cancelar-chamado"')

        # Isola o diálogo de cancelamento: o detalhe pode ter outros formulários.
        html = response.content.decode()
        dialog_id = 'id="cancelar-chamado"'
        self.assertIn(dialog_id, html)
        dialog = html.split(dialog_id, 1)[1].split("</dialog>", 1)[0]

        self.assertIn(f'action="{self.cancel_url}"', dialog)
        self.assertIn('method="post"', dialog)
        self.assertIn('name="csrfmiddlewaretoken"', dialog)
        self.assertIn("Motivo do cancelamento", dialog)
        field = response.context["cancel_form"]["reason"]
        self.assertTrue(field.field.required)
        self.assertInHTML(str(field), dialog)
        self.assertIn("Confirmar cancelamento", dialog)
        self.assertIn('method="dialog"', dialog)

    def test_confirmacao_atualiza_detalhe_e_lista_do_solicitante(self):
        reason = "O equipamento voltou a funcionar após a troca do cabo."
        detail = self.client.post(self.cancel_url, {"reason": reason}, follow=True)

        self.assertRedirects(detail, self.detail_url)
        self.assertContains(detail, f"Chamado #{self.ticket.pk} cancelado.")
        self.assertContains(detail, "Cancelado em")
        self.assertContains(detail, "Motivo do cancelamento")
        self.assertContains(detail, reason)
        self.assertNotContains(detail, 'data-open-dialog="cancelar-chamado"')

        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.CANCELADO)
        self.assertEqual(self.ticket.cancellation_reason, reason)
        self.assertIsNotNone(self.ticket.canceled_at)

        list_url = reverse("tickets:list")
        self.assertContains(detail, f'href="{list_url}"')
        listing = self.client.get(list_url)
        self.assertContains(listing, f'href="{self.detail_url}"')
        self.assertContains(listing, "Cancelado")
