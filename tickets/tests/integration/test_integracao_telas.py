from html.parser import HTMLParser

from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import (
    SENHA,
    criar_chamado,
    criar_local_e_tipo,
    criar_usuario,
)


class Formularios(HTMLParser):
    """Tokens dos formulários POST, indexados pela action renderizada."""

    def __init__(self):
        super().__init__()
        self.action = None
        self.tokens = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form" and attrs.get("method", "").lower() == "post":
            self.action = attrs.get("action")
        if (
            tag == "input"
            and self.action
            and attrs.get("name") == "csrfmiddlewaretoken"
        ):
            self.tokens[self.action] = attrs["value"]

    def handle_endtag(self, tag):
        if tag == "form":
            self.action = None


class IntegracaoTelasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.aluna = criar_usuario("aluna")
        cls.coord = criar_usuario("coord", User.Role.COORDENADOR)
        cls.tecnico = criar_usuario("tec", User.Role.TECNICO)
        cls.local, cls.tipo = criar_local_e_tipo()

    def enviar(self, client, pagina, destino, dados):
        self.assertEqual(pagina.status_code, 200)
        forms = Formularios()
        forms.feed(pagina.content.decode())
        self.assertIn(destino, forms.tokens)
        return client.post(
            destino, {**dados, "csrfmiddlewaretoken": forms.tokens[destino]}
        )

    def entrar(self, user):
        client = Client(enforce_csrf_checks=True)
        url = reverse("accounts:login")
        resposta = self.enviar(
            client,
            client.get(url),
            url,
            {"username": user.username, "password": SENHA},
        )
        self.assertRedirects(resposta, reverse("accounts:home"))
        return client

    def test_sessoes_distintas_acompanham_o_mesmo_chamado(self):
        aluna = self.entrar(self.aluna)
        coord = self.entrar(self.coord)
        tec = self.entrar(self.tecnico)

        abrir = reverse("tickets:create")
        resposta = self.enviar(
            aluna,
            aluna.get(abrir),
            abrir,
            {
                "location": self.local.pk,
                "category": self.tipo.pk,
                "description": "Sem rede.",
            },
        )
        chamado = Ticket.objects.get(requester=self.aluna)
        args = [chamado.pk]
        detalhe = reverse("tickets:detail", args=args)
        self.assertRedirects(resposta, detalhe)
        self.assertContains(aluna.get(reverse("tickets:list")), detalhe)

        atribuir = reverse("tickets:assign", args=args)
        fila = reverse("tickets:queue")
        self.assertContains(coord.get(fila), atribuir)
        resposta = self.enviar(
            coord,
            coord.get(atribuir),
            atribuir,
            {"technician": self.tecnico.pk, "priority": Ticket.Priority.ALTA},
        )
        self.assertRedirects(resposta, fila)

        ordens = reverse("tickets:orders")
        resposta = self.enviar(
            tec, tec.get(ordens), reverse("tickets:start", args=args), {"next": ordens}
        )
        self.assertRedirects(resposta, ordens)
        concluir = reverse("tickets:complete", args=args)
        self.assertContains(tec.get(ordens), concluir)

        solucao = "Cabo substituído e conexão testada."
        resposta = self.enviar(
            tec, tec.get(concluir), concluir, {"resolution": solucao}
        )
        self.assertRedirects(resposta, ordens)
        self.assertContains(aluna.get(detalhe), solucao)
        self.assertNotContains(tec.get(ordens), detalhe)

        relatorio = coord.get(reverse("tickets:productivity"))
        linha = relatorio.context["rows"][0]
        self.assertEqual((linha["technician"], linha["completed"]), (self.tecnico, 1))

    def test_post_vazio_mostra_erros_e_preserva_a_ordem(self):
        for rota, user, status, campos in (
            (
                "tickets:assign",
                self.coord,
                Ticket.Status.ABERTO,
                ("technician", "priority"),
            ),
            (
                "tickets:complete",
                self.tecnico,
                Ticket.Status.EM_ANDAMENTO,
                ("resolution",),
            ),
        ):
            with self.subTest(rota=rota):
                chamado = criar_chamado(
                    self.aluna, self.local, self.tipo, status, self.tecnico
                )
                self.client.force_login(user)
                resposta = self.client.post(reverse(rota, args=[chamado.pk]), {})
                form = resposta.context["form"]
                for campo in campos:
                    self.assertContains(resposta, form.errors[campo][0])
                chamado.refresh_from_db()
                self.assertEqual(chamado.status, status)
