from datetime import timedelta

from django.test import SimpleTestCase

from tickets.templatetags.ticket_extras import duration


class DurationFilterTests(SimpleTestCase):
    def test_formata_minutos_horas_e_dias(self):
        casos = {
            None: "—",
            timedelta(0): "0 min",
            timedelta(minutes=45, seconds=59): "45 min",
            timedelta(hours=8): "8 h 0 min",
            timedelta(hours=10, minutes=30): "10 h 30 min",
            timedelta(days=2, hours=14, minutes=20): "2 d 14 h",
            timedelta(days=1): "1 d 0 h",
        }
        for valor, esperado in casos.items():
            with self.subTest(valor=valor):
                self.assertEqual(duration(valor), esperado)
