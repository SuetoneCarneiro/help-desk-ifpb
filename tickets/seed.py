"""Dados iniciais de validação (PL17).

Contas dos três papéis, locais, tipos de equipamento e chamados em todos os
status, com o cenário das três recusas oficiais pronto para demonstrar.
``load`` pode rodar várias vezes: contas, locais e tipos existentes são
reaproveitados, e os chamados só são criados se os solicitantes de
demonstração ainda não tiverem nenhum.

O cenário respeita as regras do sistema: nenhum solicitante passa de
``Ticket.MAX_ACTIVE_PER_REQUESTER`` chamados ativos e nenhum técnico passa de
``Ticket.MAX_LOAD_PER_TECHNICIAN`` ordens.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone

from accounts.models import User

from .models import Category, Location, Ticket

PASSWORD = "helpdesk123"

Role = User.Role
Status = Ticket.Status
Priority = Ticket.Priority

USERS = (
    ("coordenador", "Marta", "Albuquerque", Role.COORDENADOR),
    ("tecnico", "Bruno", "Lima", Role.TECNICO),
    ("tecnico.carla", "Carla", "Souza", Role.TECNICO),
    ("tecnico.diego", "Diego", "Rocha", Role.TECNICO),
    ("solicitante", "Ana", "Martins", Role.SOLICITANTE),
    ("professor", "Helena", "Costa", Role.SOLICITANTE),
    ("prof.marcos", "Marcos", "Vieira", Role.SOLICITANTE),
    ("aluno.rafael", "Rafael", "Andrade", Role.SOLICITANTE),
    ("aluna.julia", "Júlia", "Ferreira", Role.SOLICITANTE),
    ("aluno.lucas", "Lucas", "Pereira", Role.SOLICITANTE),
    ("aluna.camila", "Camila", "Nunes", Role.SOLICITANTE),
)

LOCATIONS = (
    "Auditório",
    "Biblioteca",
    "Bloco A — Laboratório 1",
    "Bloco A — Laboratório 2",
    "Bloco B — Sala 12",
    "Coordenação de Informática",
    "Sala dos Professores",
)

CATEGORIES = (
    "Computador",
    "Impressora",
    "Monitor",
    "Projetor",
    "Rede e internet",
    "Software",
)

SCENARIOS = {
    "recusa_1": "Recusa 1 (US4): coordenador atribui este chamado ao Diego Rocha",
    "recusa_2": "Recusa 2 (US9): Bruno tenta iniciar esta ordem, que é da Carla",
    "recusa_3": "Recusa 3 (US10): Bruno conclui esta ordem com descrição curta",
    "iniciar": "US9: Bruno inicia esta ordem, que é dele",
    "cancelar": "US3: Helena cancela este chamado",
}


@dataclass(frozen=True)
class SeedTicket:
    """Um chamado de demonstração. Os tempos são horas antes da carga."""

    requester: str
    location: str
    category: str
    description: str
    status: str
    created: float
    technician: str | None = None
    priority: int | None = None
    assigned: float | None = None
    started: float | None = None
    finished: float | None = None
    note: str = ""
    scenario: str | None = None


TICKETS = (
    # Fila do coordenador: abertos com espera de horas a mais de 7 dias.
    SeedTicket(
        "solicitante",
        "Bloco A — Laboratório 1",
        "Computador",
        "O computador da bancada 3 não liga.",
        Status.ABERTO,
        created=2,
    ),
    SeedTicket(
        "aluno.rafael",
        "Biblioteca",
        "Rede e internet",
        "O Wi-Fi da biblioteca cai a cada poucos minutos.",
        Status.ABERTO,
        created=30,
    ),
    SeedTicket(
        "prof.marcos",
        "Auditório",
        "Projetor",
        "O projetor do auditório não mostra imagem pelo HDMI.",
        Status.ABERTO,
        created=80,
        scenario="recusa_1",
    ),
    SeedTicket(
        "aluna.julia",
        "Bloco A — Laboratório 2",
        "Software",
        "O Python não está instalado nas máquinas do laboratório.",
        Status.ABERTO,
        created=200,
    ),
    SeedTicket(
        "aluno.lucas",
        "Bloco B — Sala 12",
        "Monitor",
        "O monitor da mesa do professor está piscando.",
        Status.ABERTO,
        created=5,
    ),
    SeedTicket(
        "aluna.camila",
        "Sala dos Professores",
        "Impressora",
        "A impressora não puxa o papel da bandeja.",
        Status.ABERTO,
        created=100,
    ),
    SeedTicket(
        "professor",
        "Bloco B — Sala 12",
        "Computador",
        "O computador da sala 12 está muito lento para abrir os slides.",
        Status.ABERTO,
        created=1,
        scenario="cancelar",
    ),
    # Bruno (tecnico): 3 ordens, uma delas atrasada.
    SeedTicket(
        "prof.marcos",
        "Bloco A — Laboratório 1",
        "Computador",
        "O teclado e o mouse do computador do professor não respondem.",
        Status.ATRIBUIDO,
        created=6,
        technician="tecnico",
        priority=Priority.MEDIA,
        assigned=4,
        scenario="iniciar",
    ),
    SeedTicket(
        "solicitante",
        "Bloco A — Laboratório 2",
        "Computador",
        "O computador reinicia sozinho durante as aulas.",
        Status.EM_ANDAMENTO,
        created=20,
        technician="tecnico",
        priority=Priority.ALTA,
        assigned=18,
        started=10,
        scenario="recusa_3",
    ),
    SeedTicket(
        "aluno.rafael",
        "Biblioteca",
        "Computador",
        "O computador de consulta do acervo trava ao abrir o catálogo.",
        Status.EM_ANDAMENTO,
        created=30,
        technician="tecnico",
        priority=Priority.URGENTE,
        assigned=28,
        started=26,
    ),
    # Carla: 3 ordens, uma delas atrasada.
    SeedTicket(
        "solicitante",
        "Coordenação de Informática",
        "Impressora",
        "A impressora da coordenação está imprimindo borrado.",
        Status.ATRIBUIDO,
        created=10,
        technician="tecnico.carla",
        priority=Priority.BAIXA,
        assigned=8,
        scenario="recusa_2",
    ),
    SeedTicket(
        "aluna.julia",
        "Auditório",
        "Rede e internet",
        "O ponto de rede do auditório está sem sinal.",
        Status.ATRIBUIDO,
        created=50,
        technician="tecnico.carla",
        priority=Priority.ALTA,
        assigned=40,
    ),
    SeedTicket(
        "prof.marcos",
        "Sala dos Professores",
        "Software",
        "O pacote Office está pedindo ativação.",
        Status.EM_ANDAMENTO,
        created=30,
        technician="tecnico.carla",
        priority=Priority.MEDIA,
        assigned=26,
        started=20,
    ),
    # Diego: 5 ordens atribuídas ou em andamento, o limite da Recusa 1.
    SeedTicket(
        "aluno.lucas",
        "Bloco A — Laboratório 1",
        "Monitor",
        "Dois monitores do laboratório estão sem sinal de vídeo.",
        Status.ATRIBUIDO,
        created=12,
        technician="tecnico.diego",
        priority=Priority.MEDIA,
        assigned=10,
    ),
    SeedTicket(
        "aluna.camila",
        "Bloco A — Laboratório 2",
        "Computador",
        "O computador 12 do laboratório está sem som.",
        Status.ATRIBUIDO,
        created=15,
        technician="tecnico.diego",
        priority=Priority.BAIXA,
        assigned=12,
    ),
    SeedTicket(
        "professor",
        "Bloco B — Sala 12",
        "Projetor",
        "O controle remoto do projetor não funciona.",
        Status.ATRIBUIDO,
        created=9,
        technician="tecnico.diego",
        priority=Priority.ALTA,
        assigned=7,
    ),
    SeedTicket(
        "aluna.julia",
        "Biblioteca",
        "Rede e internet",
        "A rede cabeada das mesas de estudo está fora do ar.",
        Status.EM_ANDAMENTO,
        created=8,
        technician="tecnico.diego",
        priority=Priority.URGENTE,
        assigned=7,
        started=6,
    ),
    SeedTicket(
        "aluno.rafael",
        "Bloco A — Laboratório 2",
        "Software",
        "O antivírus bloqueia o programa usado na aula de redes.",
        Status.EM_ANDAMENTO,
        created=40,
        technician="tecnico.diego",
        priority=Priority.MEDIA,
        assigned=36,
        started=30,
    ),
    # Concluídos, dentro e fora do prazo, para os relatórios de produtividade.
    SeedTicket(
        "solicitante",
        "Bloco A — Laboratório 1",
        "Computador",
        "O computador da bancada 1 está sem acesso à internet.",
        Status.CONCLUIDO,
        created=240,
        technician="tecnico",
        priority=Priority.ALTA,
        assigned=238,
        started=236,
        finished=230,
        note="Cabo de rede trocado e IP renovado; acesso normalizado.",
    ),
    SeedTicket(
        "professor",
        "Auditório",
        "Projetor",
        "A lâmpada do projetor do auditório queimou.",
        Status.CONCLUIDO,
        created=300,
        technician="tecnico",
        priority=Priority.URGENTE,
        assigned=299,
        started=298,
        finished=290,
        note="Lâmpada substituída e projetor testado com o notebook do evento.",
    ),
    SeedTicket(
        "aluna.julia",
        "Biblioteca",
        "Impressora",
        "A impressora da biblioteca mostra erro de papel atolado.",
        Status.CONCLUIDO,
        created=400,
        technician="tecnico",
        priority=Priority.MEDIA,
        assigned=390,
        started=380,
        finished=370,
        note="Papel atolado removido e rolete de tração limpo.",
    ),
    SeedTicket(
        "aluno.lucas",
        "Bloco A — Laboratório 2",
        "Software",
        "O compilador C não está instalado no laboratório.",
        Status.CONCLUIDO,
        created=500,
        technician="tecnico.carla",
        priority=Priority.BAIXA,
        assigned=480,
        started=470,
        finished=300,
        note="GCC instalado em todas as máquinas pela imagem padrão do laboratório.",
    ),
    SeedTicket(
        "prof.marcos",
        "Sala dos Professores",
        "Computador",
        "O computador da sala dos professores não reconhece pendrive.",
        Status.CONCLUIDO,
        created=150,
        technician="tecnico.carla",
        priority=Priority.ALTA,
        assigned=148,
        started=147,
        finished=140,
        note="Driver USB reinstalado e porta frontal reativada na BIOS.",
    ),
    SeedTicket(
        "aluna.camila",
        "Coordenação de Informática",
        "Rede e internet",
        "O telefone IP da coordenação está sem linha.",
        Status.CONCLUIDO,
        created=200,
        technician="tecnico.carla",
        priority=Priority.MEDIA,
        assigned=198,
        started=190,
        finished=180,
        note="Porta do switch reconfigurada na VLAN de voz.",
    ),
    SeedTicket(
        "aluno.rafael",
        "Bloco A — Laboratório 1",
        "Monitor",
        "O monitor da bancada 5 está com listras.",
        Status.CONCLUIDO,
        created=350,
        technician="tecnico.diego",
        priority=Priority.ALTA,
        assigned=349,
        started=340,
        finished=300,
        note="Cabo HDMI substituído; monitor sem listras.",
    ),
    SeedTicket(
        "solicitante",
        "Bloco B — Sala 12",
        "Projetor",
        "O projetor da sala 12 desliga sozinho.",
        Status.CONCLUIDO,
        created=120,
        technician="tecnico.diego",
        priority=Priority.MEDIA,
        assigned=118,
        started=117,
        finished=110,
        note="Filtro de ar limpo; o projetor parou de superaquecer.",
    ),
    SeedTicket(
        "professor",
        "Bloco A — Laboratório 2",
        "Computador",
        "O computador do professor não liga depois da queda de energia.",
        Status.CONCLUIDO,
        created=60,
        technician="tecnico.diego",
        priority=Priority.URGENTE,
        assigned=59,
        started=58,
        finished=57,
        note="Fonte substituída e computador testado com o sistema da aula.",
    ),
    # Saídas antecipadas: cancelados pelo solicitante e recusados pelo coordenador.
    SeedTicket(
        "aluna.julia",
        "Bloco A — Laboratório 1",
        "Computador",
        "O computador da bancada 7 está travando.",
        Status.CANCELADO,
        created=90,
        finished=85,
        note="O problema foi resolvido depois de reiniciar o computador.",
    ),
    SeedTicket(
        "aluno.lucas",
        "Biblioteca",
        "Rede e internet",
        "Sem acesso ao portal acadêmico pela rede da biblioteca.",
        Status.CANCELADO,
        created=70,
        technician="tecnico",
        priority=Priority.MEDIA,
        assigned=68,
        finished=60,
        note="O portal voltou a funcionar; não preciso mais do atendimento.",
    ),
    SeedTicket(
        "aluno.rafael",
        "Bloco B — Sala 12",
        "Software",
        "Instalar um jogo no computador do laboratório.",
        Status.RECUSADO,
        created=100,
        finished=96,
        note="A instalação de jogos não é atendida pela TI do campus.",
    ),
    SeedTicket(
        "aluna.camila",
        "Auditório",
        "Computador",
        "Consertar o meu notebook pessoal.",
        Status.RECUSADO,
        created=45,
        finished=40,
        note="Equipamentos pessoais não são atendidos pelo Help Desk.",
    ),
)

FINISH_FIELDS = {
    Status.CONCLUIDO: ("completed_at", "resolution"),
    Status.CANCELADO: ("canceled_at", "cancellation_reason"),
    Status.RECUSADO: ("refused_at", "refusal_reason"),
}


@dataclass
class SeedResult:
    users_created: int
    tickets_created: int
    scenarios: dict[str, Ticket]


@transaction.atomic
def load(now: datetime | None = None) -> SeedResult:
    """Carrega os dados de demonstração e devolve o que foi criado."""
    now = now or timezone.now()

    users, users_created = {}, 0
    for username, first_name, last_name, role in USERS:
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"first_name": first_name, "last_name": last_name, "role": role},
        )
        if created:
            user.set_password(PASSWORD)
            user.save(update_fields=["password"])
            users_created += 1
        users[username] = user

    locations = {
        name: Location.objects.get_or_create(name=name)[0] for name in LOCATIONS
    }
    categories = {
        name: Category.objects.get_or_create(name=name)[0] for name in CATEGORIES
    }

    requesters = [u for u, *_, role in USERS if role == Role.SOLICITANTE]
    tickets_created = 0
    if not Ticket.objects.filter(requester__username__in=requesters).exists():
        for spec in sorted(TICKETS, key=lambda spec: -spec.created):
            _create_ticket(spec, users, locations, categories, now)
            tickets_created += 1

    scenarios = {}
    for spec in TICKETS:
        if spec.scenario:
            ticket = Ticket.objects.filter(
                requester__username=spec.requester, description=spec.description
            ).first()
            if ticket:
                scenarios[spec.scenario] = ticket
    return SeedResult(users_created, tickets_created, scenarios)


def _create_ticket(spec, users, locations, categories, now):
    def ago(hours):
        return None if hours is None else now - timedelta(hours=hours)

    ticket = Ticket.objects.create(
        requester=users[spec.requester],
        technician=users.get(spec.technician),
        location=locations[spec.location],
        category=categories[spec.category],
        description=spec.description,
        status=spec.status,
        priority=spec.priority,
    )
    assigned_at = ago(spec.assigned)
    # created_at é auto_now_add: o tempo da demonstração entra depois da criação.
    fields = {
        "created_at": ago(spec.created),
        "assigned_at": assigned_at,
        "due_at": assigned_at and Ticket.deadline_for(spec.priority, assigned_at),
        "started_at": ago(spec.started),
    }
    if spec.status in FINISH_FIELDS:
        date_field, note_field = FINISH_FIELDS[spec.status]
        fields[date_field] = ago(spec.finished)
        fields[note_field] = spec.note
    Ticket.objects.filter(pk=ticket.pk).update(**fields)
