from django.core.management.base import BaseCommand

from tickets import seed


class Command(BaseCommand):
    help = (
        "Carrega os dados iniciais de validação: contas dos três papéis, locais, "
        "tipos de equipamento e chamados com o cenário das três recusas. "
        "Pode rodar várias vezes sem duplicar nada."
    )

    def handle(self, *args, **options):
        result = seed.load()

        self.stdout.write(
            f"Contas: {result.users_created} criadas, "
            f"{len(seed.USERS) - result.users_created} já existiam "
            f"(senha das contas novas: {seed.PASSWORD})."
        )
        if result.tickets_created:
            self.stdout.write(f"Chamados: {result.tickets_created} criados.")
        else:
            self.stdout.write(
                "Chamados de demonstração já existiam; nada foi recriado."
            )

        for key, label in seed.SCENARIOS.items():
            if key in result.scenarios:
                self.stdout.write(f"  #{result.scenarios[key].pk} — {label}")
        self.stdout.write(self.style.SUCCESS("Dados iniciais prontos."))
