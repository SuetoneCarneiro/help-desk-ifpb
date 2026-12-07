from django.urls import reverse

from .test_queue import URL, FilaBase


class QueueInterfaceTests(FilaBase):
    def test_filtro_mostra_total_e_link_para_detalhe_do_resultado(self):
        alvo = self.chamado(self.sala, self.projetor, dias=5)
        outro = self.chamado(self.sala, self.projetor, dias=1)

        response = self.client.get(
            URL,
            {
                "category": self.projetor.pk,
                "location": self.sala.pk,
                "waiting": "3d",
            },
        )

        self.assertContains(response, "Resultado da fila (1)")
        detalhe = reverse("tickets:detail", args=[alvo.pk])
        self.assertContains(response, f'href="{detalhe}"')
        self.assertNotContains(response, reverse("tickets:detail", args=[outro.pk]))
        self.assertEqual(self.client.get(detalhe).context["ticket"], alvo)
        self.assertContains(self.client.get(URL), "Resultado da fila (2)")
