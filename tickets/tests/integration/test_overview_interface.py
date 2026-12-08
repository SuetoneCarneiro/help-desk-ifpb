from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from .test_overview import URL, ConsultaGeralBase, Status


class OverviewInterfaceTests(ConsultaGeralBase):
    def test_atrasos_do_campus_e_resultados_dos_filtros(self):
        alvo = self.chamado(Status.ATRIBUIDO, self.joao, prazo_em=-timedelta(hours=1))
        outro = self.chamado(Status.ATRIBUIDO, self.maria, prazo_em=-timedelta(hours=1))
        self.chamado(Status.EM_ANDAMENTO, self.joao)

        filtros = {"status": Status.ATRIBUIDO, "technician": self.joao.pk}
        response = self.client.get(URL, filtros)

        self.assertContains(response, "2 chamados atrasados")
        self.assertContains(response, "Resultado da consulta (1)")
        self.assertContains(response, 'data-status="atrasado"', count=1)
        self.assertContains(
            response, timezone.localtime(alvo.due_at).strftime("%d/%m/%Y %H:%M")
        )
        self.assertContains(response, reverse("tickets:detail", args=[alvo.pk]))
        self.assertNotContains(response, reverse("tickets:detail", args=[outro.pk]))

        filtros["status"] = Status.CONCLUIDO
        vazio = self.client.get(URL, filtros)
        self.assertContains(vazio, "Resultado da consulta (0)")
        self.assertContains(vazio, "Nenhum chamado encontrado.")
        self.assertContains(vazio, "2 chamados atrasados")
