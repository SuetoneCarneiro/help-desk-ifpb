from django.contrib.auth import SESSION_KEY
from django.test import TestCase
from django.urls import reverse

from accounts.models import User


class LoginInterfaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "senha-local-de-teste"
        cls.users = [
            User.objects.create_user(
                username=role.value.lower(),
                password=cls.password,
                role=role,
            )
            for role in User.Role
        ]

    def test_credenciais_invalidas_exibem_alerta_e_preservam_usuario(self):
        user = self.users[0]
        response = self.client.post(
            reverse("accounts:login"),
            {"username": user.username, "password": "incorreta"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'role="alert"')
        erros = response.context["form"].non_field_errors()
        self.assertTrue(erros)
        self.assertContains(response, erros[0])
        self.assertContains(response, f'value="{user.username}"')
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_preserva_destino_de_uma_pagina_protegida(self):
        user = User.objects.get(role=User.Role.SOLICITANTE)
        destino = reverse("tickets:list")
        login = reverse("accounts:login")

        pagina = self.client.get(destino, follow=True)
        self.assertRedirects(pagina, f"{login}?next={destino}")
        self.assertContains(
            pagina,
            f'<input type="hidden" name="next" value="{destino}">',
            html=True,
        )

        response = self.client.post(
            login,
            {"username": user.username, "password": self.password, "next": destino},
        )
        self.assertRedirects(response, destino)

    def test_cada_papel_entra_no_painel_e_sai_da_sessao(self):
        login = reverse("accounts:login")
        painel = reverse("accounts:home")
        sair = reverse("accounts:logout")

        for user in self.users:
            with self.subTest(papel=user.role):
                response = self.client.post(
                    login,
                    {"username": user.username, "password": self.password},
                    follow=True,
                )
                self.assertRedirects(response, painel)
                self.assertEqual(int(self.client.session[SESSION_KEY]), user.pk)
                self.assertContains(response, user.get_role_display())
                self.assertContains(response, f'action="{sair}"')

                self.assertRedirects(self.client.post(sair), login)
                self.assertNotIn(SESSION_KEY, self.client.session)
                self.assertRedirects(
                    self.client.get(painel),
                    f"{login}?next={painel}",
                )
