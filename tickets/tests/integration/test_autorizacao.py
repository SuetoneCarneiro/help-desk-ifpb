"""PL15 — matriz de autorização: cada rota × cada ator, com a resposta e o banco.

Cada caso roda numa transação desfeita no fim, com um chamado novo no status em
que a operação seria permitida. Assim a recusa só pode vir da autorização, e um
caso não deixa dados para o próximo. Não há API: as rotas das telas são as
únicas portas de entrada.
"""

from contextlib import contextmanager

from django.db import transaction
from django.test import TestCase
from django.urls import reverse

from accounts import urls as accounts_urls
from accounts.models import User
from tickets import urls as tickets_urls
from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario

Role = User.Role
Status = Ticket.Status

ANONIMO = "anônimo"
DONO = "dono"
OUTRO_SOLICITANTE = "outro solicitante"
COORDENADOR = "coordenador"
TECNICO = "técnico designado"
OUTRO_TECNICO = "outro técnico"
ATORES = (ANONIMO, DONO, OUTRO_SOLICITANTE, COORDENADOR, TECNICO, OUTRO_TECNICO)

LOGIN = "login"  # anônimo é mandado para o login com ?next=


def esperado(anonimo, dono, outro_solicitante, coordenador, tecnico, outro_tecnico):
    return dict(
        zip(
            ATORES,
            (anonimo, dono, outro_solicitante, coordenador, tecnico, outro_tecnico),
            strict=True,
        )
    )


def dados_atribuir(caso):
    return {"technician": caso.tecnico.pk, "priority": Ticket.Priority.ALTA}


# (rota, método, status do chamado ou None, dados do POST, resposta por ator)
MATRIZ = (
    ("accounts:home", "get", None, None, esperado(LOGIN, 200, 200, 200, 200, 200)),
    ("tickets:list", "get", None, None, esperado(LOGIN, 200, 200, 403, 403, 403)),
    ("tickets:create", "get", None, None, esperado(LOGIN, 200, 200, 403, 403, 403)),
    (
        "tickets:create",
        "post",
        None,
        lambda caso: {
            "location": caso.local.pk,
            "category": caso.tipo.pk,
            "description": "O monitor está piscando.",
        },
        esperado(LOGIN, 302, 302, 403, 403, 403),
    ),
    (
        "tickets:detail",
        "get",
        Status.ATRIBUIDO,
        None,
        esperado(LOGIN, 200, 404, 200, 200, 404),
    ),
    (
        "tickets:cancel",
        "post",
        Status.ABERTO,
        lambda caso: {"reason": "Já resolveram por aqui."},
        esperado(LOGIN, 302, 404, 403, 403, 403),
    ),
    ("tickets:queue", "get", None, None, esperado(LOGIN, 403, 403, 200, 403, 403)),
    (
        "tickets:assign",
        "get",
        Status.ABERTO,
        None,
        esperado(LOGIN, 403, 403, 200, 403, 403),
    ),
    (
        "tickets:assign",
        "post",
        Status.ABERTO,
        dados_atribuir,
        esperado(LOGIN, 403, 403, 302, 403, 403),
    ),
    (
        "tickets:refuse",
        "post",
        Status.ABERTO,
        lambda caso: {"reason": "Equipamento fora do patrimônio."},
        esperado(LOGIN, 403, 403, 302, 403, 403),
    ),
    ("tickets:overview", "get", None, None, esperado(LOGIN, 403, 403, 200, 403, 403)),
    (
        "tickets:productivity",
        "get",
        None,
        None,
        esperado(LOGIN, 403, 403, 200, 403, 403),
    ),
    ("tickets:orders", "get", None, None, esperado(LOGIN, 403, 403, 403, 200, 200)),
    (
        "tickets:start",
        "post",
        Status.ATRIBUIDO,
        lambda caso: {},
        esperado(LOGIN, 403, 403, 403, 302, 404),
    ),
    (
        "tickets:complete",
        "get",
        Status.EM_ANDAMENTO,
        None,
        esperado(LOGIN, 403, 403, 403, 200, 404),
    ),
    (
        "tickets:complete",
        "post",
        Status.EM_ANDAMENTO,
        lambda caso: {"resolution": "Troquei a fonte e testei o computador."},
        esperado(LOGIN, 403, 403, 403, 302, 404),
    ),
)

# Rotas abertas de propósito: sem elas ninguém entra nem sai.
PUBLICAS = {"accounts:login", "accounts:logout"}


@contextmanager
def desfeito_no_fim():
    with transaction.atomic():
        yield
        transaction.set_rollback(True)


def foto_do_banco():
    return list(Ticket.objects.order_by("pk").values())


class MatrizDeAutorizacaoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.atores = {
            DONO: criar_usuario("dono"),
            OUTRO_SOLICITANTE: criar_usuario("outra"),
            COORDENADOR: criar_usuario("coord", Role.COORDENADOR),
            TECNICO: criar_usuario("tec", Role.TECNICO),
            OUTRO_TECNICO: criar_usuario("tec2", Role.TECNICO),
        }
        cls.tecnico = cls.atores[TECNICO]
        cls.local, cls.tipo = criar_local_e_tipo()
        # Chamados de outras pessoas, para as listas e a carga não estarem vazias.
        criar_chamado(cls.atores[OUTRO_SOLICITANTE], cls.local, cls.tipo)
        criar_chamado(
            cls.atores[OUTRO_SOLICITANTE],
            cls.local,
            cls.tipo,
            Status.ATRIBUIDO,
            cls.atores[OUTRO_TECNICO],
        )

    def entrar(self, ator):
        self.client.logout()
        if ator != ANONIMO:
            self.client.force_login(self.atores[ator])

    def url(self, rota, ticket):
        return reverse(rota, args=[ticket.pk] if ticket else [])

    def tentar(self, rota, metodo, status, dados, ator):
        ticket = None
        if status is not None:
            ticket = criar_chamado(
                self.atores[DONO], self.local, self.tipo, status, self.tecnico
            )
        url = self.url(rota, ticket)
        self.entrar(ator)
        antes = foto_do_banco()
        if metodo == "get":
            response = self.client.get(url)
        else:
            response = self.client.post(url, dados(self))
        return url, response, antes, foto_do_banco()

    def test_cada_rota_responde_o_esperado_para_cada_ator(self):
        for rota, metodo, status, dados, respostas in MATRIZ:
            for ator, codigo in respostas.items():
                with (
                    self.subTest(rota=rota, metodo=metodo, ator=ator),
                    desfeito_no_fim(),
                ):
                    url, response, antes, depois = self.tentar(
                        rota, metodo, status, dados, ator
                    )
                    login = reverse("accounts:login")
                    if codigo == LOGIN:
                        self.assertRedirects(
                            response,
                            f"{login}?next={url}",
                            fetch_redirect_response=False,
                        )
                    else:
                        self.assertEqual(response.status_code, codigo)
                    if codigo == 302:
                        self.assertFalse(response.url.startswith(login))

                    autorizado_a_gravar = metodo == "post" and codigo == 302
                    if autorizado_a_gravar:
                        self.assertNotEqual(depois, antes, "o autorizado não gravou")
                    else:
                        self.assertEqual(depois, antes, "tentativa alterou o banco")

    def test_toda_rota_do_sistema_esta_na_matriz(self):
        """Rota nova sem linha na matriz quebra este teste."""
        rotas = {
            f"{modulo.app_name}:{padrao.name}"
            for modulo in (accounts_urls, tickets_urls)
            for padrao in modulo.urlpatterns
        }
        na_matriz = {rota for rota, *_ in MATRIZ}
        self.assertEqual(rotas - PUBLICAS, na_matriz)

    def test_admin_do_django_nao_abre_para_nenhum_papel(self):
        admin = reverse("admin:index")
        for ator in ATORES:
            with self.subTest(ator=ator):
                self.entrar(ator)
                response = self.client.get(admin)
                self.assertRedirects(
                    response,
                    f"{reverse('admin:login')}?next={admin}",
                    fetch_redirect_response=False,
                )
