from django.conf import global_settings
from django.contrib.auth.hashers import get_hasher
from django.test import SimpleTestCase

from config import settings as project_settings


class PasswordHasherTests(SimpleTestCase):
    def test_suite_usa_o_hasher_rapido(self):
        self.assertEqual(get_hasher().algorithm, "md5")

    def test_sistema_continua_com_o_hasher_padrao_do_django(self):
        self.assertFalse(hasattr(project_settings, "PASSWORD_HASHERS"))
        self.assertEqual(
            global_settings.PASSWORD_HASHERS[0],
            "django.contrib.auth.hashers.PBKDF2PasswordHasher",
        )
