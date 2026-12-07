from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import (
    RECUSA_1,
    criar_chamado,
    criar_local_e_tipo,
    criar_usuario,
)


class AssignmentInterfaceTests(TestCase):
    def test_recusa_preserva_escolhas_e_permite_tentar_com_outro_tecnico(self):
        coord = criar_usuario("coord-pa09", User.Role.COORDENADOR)
        cheio = criar_usuario("cheio", User.Role.TECNICO)
        livre = criar_usuario("livre", User.Role.TECNICO)
        aluno = criar_usuario("aluno-pa09")
        local, tipo = criar_local_e_tipo()

        for _ in range(5):
            criar_chamado(aluno, local, tipo, Ticket.Status.ATRIBUIDO, cheio)

        chamado = criar_chamado(aluno, local, tipo)
        url = reverse("tickets:assign", args=[chamado.pk])
        self.client.force_login(coord)

        dados = {"technician": cheio.pk, "priority": Ticket.Priority.URGENTE}
        resposta = self.client.post(url, dados)
        mensagem = RECUSA_1.format(nome=cheio.username)

        self.assertContains(
            resposta,
            f'<div class="alert alert-error" role="alert">{mensagem}</div>',
            html=True,
        )
        self.assertContains(
            resposta,
            f'<option value="{cheio.pk}" selected>cheio — 5 de 5 ordens (no limite)</option>',
            html=True,
        )
        self.assertContains(
            resposta, '<option value="4" selected>Urgente</option>', html=True
        )

        dados["technician"] = livre.pk
        resposta = self.client.post(url, dados, follow=True)

        self.assertRedirects(resposta, reverse("tickets:queue"))
        self.assertNotIn(chamado, resposta.context["ticket_list"])
        self.assertContains(resposta, "atribuído a livre (prioridade Urgente")

        chamado.refresh_from_db()
        self.assertEqual(chamado.technician, livre)
        self.assertEqual(chamado.priority, Ticket.Priority.URGENTE)
