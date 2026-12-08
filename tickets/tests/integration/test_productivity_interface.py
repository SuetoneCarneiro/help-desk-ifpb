from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from tickets.models import Ticket
from tickets.tests.factories import (
    ajustar_datas,
    criar_chamado,
    criar_local_e_tipo,
    criar_usuario,
)


class ProductivityInterfaceTests(TestCase):
    def test_periodo_sem_conclusoes_e_periodo_com_ordem_atrasada(self):
        coord = criar_usuario("coord-pa12", User.Role.COORDENADOR)
        tecnico = criar_usuario("tec-pa12", User.Role.TECNICO)
        criar_usuario("sem-ordens", User.Role.TECNICO)
        local, tipo = criar_local_e_tipo()
        ordem = criar_chamado(
            criar_usuario("aluno"), local, tipo, Ticket.Status.CONCLUIDO, tecnico
        )

        fim = timezone.now()
        ajustar_datas(
            ordem,
            started_at=fim - timedelta(hours=2),
            completed_at=fim,
            due_at=fim - timedelta(hours=1),
        )
        self.client.force_login(coord)
        url = reverse("tickets:productivity")
        hoje = timezone.localdate(fim)
        ontem = (hoje - timedelta(days=1)).isoformat()

        vazio = self.client.get(url, {"start": ontem, "end": ontem})
        self.assertContains(
            vazio, "Nenhuma ordem foi concluída no período selecionado."
        )
        self.assertNotContains(vazio, "<progress")

        dados = self.client.get(
            url, {"start": hoje.isoformat(), "end": hoje.isoformat()}
        )
        self.assertContains(
            dados,
            '<progress aria-hidden="true" max="1" value="1"></progress>',
            html=True,
        )
        self.assertContains(
            dados,
            '<progress aria-hidden="true" max="100" value="0"></progress>',
            html=True,
            count=1,
        )
        self.assertContains(dados, "Sem conclusões")
        self.assertContains(dados, "<td>2 h 0 min</td>", html=True)
        self.assertContains(dados, "<td>0%</td>", html=True)
