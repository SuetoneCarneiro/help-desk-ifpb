from django.test.runner import DiscoverRunner
from django.test.utils import override_settings


class FastPasswordHasherRunner(DiscoverRunner):
    """Runner da suíte: troca o hasher de senha só enquanto os testes rodam.

    O PBKDF2 padrão faz 1 milhão de iterações a cada ``create_user`` e a cada
    login, e isso domina o tempo da suíte. O MD5 é inseguro para senha de
    verdade, por isso fica restrito aos testes e nunca entra no ``settings.py``.
    """

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        self._fast_hasher = override_settings(
            PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
        )
        self._fast_hasher.enable()

    def teardown_test_environment(self, **kwargs):
        self._fast_hasher.disable()
        super().teardown_test_environment(**kwargs)
