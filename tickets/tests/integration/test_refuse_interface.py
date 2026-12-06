from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import criar_chamado, criar_local_e_tipo, criar_usuario


class RefusalInterfaceTests(TestCase):
    def test_status_muda_entre_abrir_o_modal_e_confirmar(self):
        coord = criar_usuario("coord-pa10", User.Role.COORDENADOR)
        tecnico = criar_usuario("tec-pa10", User.Role.TECNICO)
        aluno = criar_usuario("aluno-pa10")
        local, tipo = criar_local_e_tipo()
        chamado = criar_chamado(aluno, local, tipo, Ticket.Status.ATRIBUIDO, tecnico)
        detalhe = reverse("tickets:detail", args=[chamado.pk])

        self.client.force_login(coord)
        pagina = self.client.get(detalhe)
        self.assertContains(pagina, 'data-open-dialog="recusar-chamado"')

        campo = pagina.context["refuse_form"]["reason"]
        self.assertTrue(campo.field.required)
        self.assertContains(pagina, str(campo), html=True)

        # O técnico iniciou a ordem enquanto o coordenador estava com o modal aberto.
        Ticket.objects.filter(pk=chamado.pk).update(status=Ticket.Status.EM_ANDAMENTO)

        resposta = self.client.post(
            reverse("tickets:refuse", args=[chamado.pk]),
            {"reason": "Pedido fora do escopo."},
            follow=True,
        )

        self.assertRedirects(resposta, detalhe)
        self.assertContains(resposta, 'role="alert"')
        self.assertContains(
            resposta, "Só é possível recusar chamados abertos ou atribuídos."
        )
        self.assertNotContains(resposta, 'data-open-dialog="recusar-chamado"')

        chamado.refresh_from_db()
        self.assertEqual(chamado.status, Ticket.Status.EM_ANDAMENTO)
        self.assertEqual(chamado.refusal_reason, "")
        self.assertIsNone(chamado.refused_at)
