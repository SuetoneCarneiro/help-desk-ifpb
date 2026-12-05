from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario


class OpenTicketInterfaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = criar_usuario("solicitante-pa04")
        cls.location, cls.category = criar_local_e_tipo()

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse("tickets:create")

    def test_envio_vazio_exibe_os_tres_erros_e_nao_cria_chamado(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 200)

        form = response.context["form"]
        self.assertEqual(set(form.errors), {"location", "category", "description"})
        for field in form:
            with self.subTest(field=field.name):
                self.assertContains(response, str(field.errors), html=True)
                self.assertContains(response, f'id="{field.auto_id}_error"')

        self.assertNotContains(response, 'name="requester"')
        self.assertFalse(Ticket.objects.exists())

    def test_recusa_mostra_alerta_e_preserva_preenchimento(self):
        for _ in range(3):
            criar_chamado(self.user, self.location, self.category)

        description = "O monitor liga, mas não exibe imagem."
        response = self.client.post(
            self.url,
            {
                "location": self.location.pk,
                "category": self.category.pk,
                "description": description,
            },
        )
        self.assertEqual(response.status_code, 200)

        form = response.context["form"]
        error = form.non_field_errors()[0]
        self.assertIn("3 chamados ativos", error)
        self.assertContains(
            response,
            f'<div class="alert alert-error" role="alert">{escape(error)}</div>',
            html=True,
        )
        for name in ("location", "category", "description"):
            with self.subTest(field=name):
                self.assertContains(response, str(form[name]), html=True)

        self.assertEqual(form["location"].value(), str(self.location.pk))
        self.assertEqual(form["category"].value(), str(self.category.pk))
        self.assertEqual(form["description"].value(), description)
        self.assertEqual(Ticket.objects.filter(requester=self.user).count(), 3)
