# Help Desk IFPB

Sistema de chamados de TI para o IFPB, Campus João Pessoa.

Alunos e professores abrem chamados quando um equipamento do campus apresenta problema (computador, projetor, impressora, rede). O coordenador de TI organiza a fila, define a prioridade e atribui cada chamado a um técnico, que o recebe como ordem de serviço, inicia o atendimento e o conclui descrevendo o que foi feito. O sistema controla o prazo de cada ordem, a carga de cada técnico e a produtividade da equipe.

Trabalho final da disciplina de Desenvolvimento Rápido de Aplicações (RAD), com apresentação em 09/12/2026.

- **Proposta aprovada:** [documento no Google Docs](https://docs.google.com/document/d/1MrsUvenCWt186NOjOLSFkEvZ1dTMOcXUTYIpMblInHs/edit?usp=sharing)
- **Quadro de tarefas:** [Trello](https://trello.com/b/BTALfjm8/projeto-rad-ifdesk). Cards `SU*` são do back-end, `PA*` do front-end, `PL*` de infraestrutura e testes, e `TEAM*` do time.

## Integrantes

| Nome                             | GitHub                                                 | Responsabilidade                                                  |
| -------------------------------- | ------------------------------------------------------ | ----------------------------------------------------------------- |
| Suetone Carneiro de Andrade Neto | [@SuetoneCarneiro](https://github.com/SuetoneCarneiro) | Back-end (regras de negócio, modelos, serviços)                   |
| Pedro Arthur de Holanda Nery     | [@Pedr04rthur](https://github.com/Pedr04rthur)         | Front-end (telas, usabilidade, acessibilidade)                    |
| Pedro Lucas Silva Batista        | [@pedrolucasi](https://github.com/pedrolucasi)         | Infraestrutura e testes (Docker, pipeline, dados iniciais, suíte) |

## Escopo

As dez histórias de usuário estão implementadas e foram revisadas pelo time (TEAM02). **Nenhuma história ficou sem implementar.** A revisão, critério por critério, está em [`docs/revisao-team02-historias.md`](docs/revisao-team02-historias.md); a integração de ponta a ponta entre telas, serviços e permissões está em [`docs/revisao-team01-integracao.md`](docs/revisao-team01-integracao.md) (TEAM01); e a validação final do ambiente para a entrega (clone novo, Docker do zero, testes, pipeline e assinaturas) está em [`docs/validacao-pl21-entrega.md`](docs/validacao-pl21-entrega.md).

| História                                      | Papel       | Onde fica                                | Na apresentação |
| --------------------------------------------- | ----------- | ---------------------------------------- | --------------- |
| US1 abrir chamado                             | Solicitante | Novo chamado (`/chamados/novo/`)         | ✅              |
| US2 acompanhar os próprios chamados           | Solicitante | Meus chamados (`/chamados/`) e detalhe   |                 |
| US3 cancelar chamado                          | Solicitante | Detalhe do chamado                       |                 |
| US4 fila e atribuição, com a **Recusa 1**     | Coordenador | Fila (`/fila/`)                          | ✅              |
| US5 recusar chamado                           | Coordenador | Detalhe do chamado                       |                 |
| US6 visão geral e atrasados                   | Coordenador | Todos os chamados (`/chamados/todos/`)   |                 |
| US7 produtividade por técnico                 | Coordenador | Relatório (`/relatorios/produtividade/`) | ✅              |
| US8 ordens do técnico                         | Técnico     | Minhas ordens (`/ordens/`)               |                 |
| US9 iniciar atendimento, com a **Recusa 2**   | Técnico     | Detalhe da ordem                         | ✅              |
| US10 concluir atendimento, com a **Recusa 3** | Técnico     | Concluir ordem                           | ✅              |

**As cinco histórias da apresentação são US1, US4, US7, US9 e US10.** Elas passam pelos três papéis e pelas três recusas oficiais. Os roteiros para demonstrá-las estão em [Roteiros de demonstração](#roteiros-de-demonstração).

Cada papel só acessa as próprias telas. No papel errado, a resposta é 403; um chamado ou uma ordem que o usuário não pode ver responde 404, para não revelar que existe; sem login, o sistema leva para a tela de entrada.

## Tecnologias

| Para quê                | Tecnologia                                                                                                            |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------- |
| Linguagem e framework   | Python 3.13 e Django 5.2                                                                                              |
| Telas                   | Templates do Django, com CSS e JavaScript próprios (sem framework de front-end)                                       |
| Banco de dados          | SQLite                                                                                                                |
| Dependências e ambiente | [uv](https://docs.astral.sh/uv/) (`pyproject.toml` e `uv.lock`)                                                       |
| Execução                | Docker e Docker Compose                                                                                               |
| Testes e cobertura      | Runner de testes do Django (`unittest`) e coverage.py                                                                 |
| Qualidade               | pre-commit com ruff (lint e formatação), pip-audit (vulnerabilidades) e conventional-pre-commit (mensagens de commit) |
| Integração contínua     | GitHub Actions                                                                                                        |

## Estrutura do projeto

```
help-desk-ifpb/
├── config/                 configurações do Django, URLs raiz e runner de testes
├── accounts/               usuário com papel (solicitante, coordenador, técnico), login e painel inicial
│   ├── permissions.py      exigência de papel nas views (403)
│   ├── static/helpdesk/    CSS e JavaScript das telas
│   └── tests/              unit/ e integration/
├── tickets/                chamados, locais e tipos de equipamento
│   ├── models.py           modelo Ticket, status, prazos e limites
│   ├── policies.py         quem pode fazer cada ação
│   ├── services.py         regras de negócio e transições de status, incluindo as três recusas
│   ├── forms.py, views.py, urls.py, templates/
│   ├── seed.py             dados iniciais de validação (comando `manage.py seed`)
│   └── tests/              unit/, integration/ e factories.py
├── templates/              layout base, componentes e página 403
├── docs/                   modelagem do banco, planos de cada card e revisão das histórias
├── .github/workflows/      pipeline (ci.yml)
├── Dockerfile, docker-compose.yml
├── pyproject.toml, uv.lock
├── PROMPTS.md              registro do uso de IA
└── CLAUDE.md               instruções do projeto para o assistente de IA
```

As regras de negócio ficam em `tickets/services.py`, e não nas views: cada serviço confere primeiro quem pode (`policies.py`, recusa com 403), depois a regra (recusa com mensagem na tela) e só então grava.

## Como rodar com Docker

Pré-requisito: [Docker](https://docs.docker.com/get-docker/) com o Docker Compose.

```bash
docker compose up --build
```

| Serviço | Container           | Porta | Endereço              |
| ------- | ------------------- | ----- | --------------------- |
| Django  | `helpdesk-ifpb-web` | 8000  | http://localhost:8000 |

- As migrations e os [dados iniciais de validação](#dados-iniciais-de-validação) rodam automaticamente na subida; não há nenhum passo manual.
- O banco é SQLite, gravado em `/app/data/helpdesk.sqlite3` no volume `helpdesk-ifpb-dados`. Ele sobrevive a `docker compose down`; para começar do zero, use `docker compose down -v`.
- Nenhuma variável de ambiente é obrigatória: o `docker-compose.yml` tem valores padrão. Para trocar algum, copie `.env.example` para `.env`.
- Depois de atualizar o código (`git pull`), suba de novo com `--build`: sem ele, o Docker reaproveita a imagem antiga.

### Sem Docker

Com o [uv](https://docs.astral.sh/uv/getting-started/installation/) instalado (ele baixa o Python 3.13 sozinho, se for preciso):

```bash
uv sync
uv run manage.py migrate
uv run manage.py seed
uv run manage.py runserver
```

O sistema fica em http://localhost:8000, com as mesmas contas de teste.

## Dados iniciais de validação

O comando `seed` cria as contas de teste, os locais, os tipos de equipamento e 31 chamados em todos os status (abertos em várias faixas de espera, atribuídos, em andamento, atrasados, concluídos dentro e fora do prazo, cancelados e recusados). O Docker roda o comando sozinho na subida. Fora do Docker:

```bash
uv run manage.py migrate
uv run manage.py seed
```

O comando pode rodar quantas vezes quiser: contas que já existem não têm a senha nem o papel alterados, e os chamados só são criados se as contas de teste ainda não tiverem nenhum. No fim, ele lista o número de cada chamado usado nos roteiros abaixo. Para voltar ao estado inicial, apague o banco (`docker compose down -v` ou o arquivo `db.sqlite3`) e rode de novo.

### Contas de teste

Todas usam a senha **`helpdesk123`**. São contas só para demonstração, criadas no banco local.

| Usuário                                                                     | Nome              | Papel       | Situação inicial                                         |
| --------------------------------------------------------------------------- | ----------------- | ----------- | -------------------------------------------------------- |
| `coordenador`                                                               | Marta Albuquerque | Coordenador | Fila com 7 chamados abertos                              |
| `tecnico`                                                                   | Bruno Lima        | Técnico     | 3 ordens (1 atribuída, 2 em andamento, 1 delas atrasada) |
| `tecnico.carla`                                                             | Carla Souza       | Técnico     | 3 ordens (1 delas atrasada)                              |
| `tecnico.diego`                                                             | Diego Rocha       | Técnico     | 5 ordens, **no limite**                                  |
| `solicitante`                                                               | Ana Martins       | Solicitante | 3 chamados ativos, **no limite**                         |
| `professor`                                                                 | Helena Costa      | Solicitante | 2 chamados ativos                                        |
| `prof.marcos`, `aluno.rafael`, `aluna.julia`, `aluno.lucas`, `aluna.camila` | —                 | Solicitante | Dão volume às listas e aos relatórios                    |

O painel de administração do Django (`/admin/`) não faz parte do sistema e nenhuma dessas contas entra nele.

### Token de acesso

Não se aplica. O sistema não tem API: tudo é feito pelas telas, com login por usuário e senha.

### Roteiros de demonstração

- **Recusa 1 (US4):** entre como `coordenador`, abra na fila o chamado do projetor do Auditório e atribua ao Diego Rocha. A atribuição é recusada porque ele já tem 5 ordens.
- **Recusa 2 (US9):** entre como `tecnico` (Bruno). A ordem da impressora da coordenação é da Carla: ela não aparece em "Minhas ordens" dele, e abrir a ordem pelo endereço (`/chamados/<número>/`, com o número que o `seed` mostra) dá "página não encontrada", então não há botão de iniciar para ele. Para comparar, entre como `tecnico.carla` e inicie a mesma ordem, ou, como Bruno, inicie a ordem atribuída do teclado e mouse do Laboratório 1.
- **Recusa 3 (US10):** entre como `tecnico`, abra em "Minhas ordens" a ordem em andamento do computador que reinicia sozinho e conclua com "Resolvido.". A conclusão é recusada com a mensagem "Descreva o serviço realizado com pelo menos 20 caracteres (a descrição tem 10)." e a ordem continua em andamento. Com uma descrição de 20 caracteres ou mais, a ordem é concluída e sai da carga do Bruno.
- **Limite do solicitante (US1):** entre como `solicitante` e tente abrir um novo chamado. É recusado porque ela já tem 3 ativos.
- **Cancelamento (US3):** entre como `professor` e cancele o chamado aberto do computador lento da Sala 12 do Bloco B.
- **Produtividade (US7):** entre como `coordenador` e abra "Produtividade" no menu. O relatório já vem com os últimos 30 dias: cada técnico tem 3 ordens concluídas, o tempo médio de atendimento e 67% dentro do prazo. Mude as datas para ver outro período; data inicial depois da final é recusada.

Os roteiros das recusas, do limite do solicitante e do cancelamento também rodam como teste em `tickets/tests/integration/test_seed_demo.py`.

## As três recusas oficiais

| Recusa       | História | Regra                                                                                                                         | Onde está implementada                                                                                           | Testes                                                                                                              |
| ------------ | -------- | ----------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **Recusa 1** | US4      | O coordenador não atribui um chamado a um técnico que já tem 5 ordens atribuídas ou em andamento.                             | `assign_ticket` em `tickets/services.py`, com o limite em `Ticket.MAX_LOAD_PER_TECHNICIAN` (`tickets/models.py`) | `AssignTicketTests` em `tickets/tests/unit/test_services.py`; `tickets/tests/integration/test_assign_ticket.py`     |
| **Recusa 2** | US9      | Só o técnico designado inicia o atendimento. Para outro técnico, a ordem não aparece na lista e o endereço dela responde 404. | `start_ticket` em `tickets/services.py`, com a regra em `can_start_ticket` (`tickets/policies.py`)               | `StartTicketTests` em `tickets/tests/unit/test_services.py`; `tickets/tests/integration/test_start_ticket.py`       |
| **Recusa 3** | US10     | A conclusão exige uma descrição do serviço com pelo menos 20 caracteres, contados sem os espaços das pontas.                  | `complete_ticket` em `tickets/services.py`, com o mínimo em `Ticket.MIN_RESOLUTION_LENGTH` (`tickets/models.py`) | `CompleteTicketTests` em `tickets/tests/unit/test_services.py`; `tickets/tests/integration/test_complete_ticket.py` |

As views só mostram a mensagem de recusa; a regra fica no serviço. Os três roteiros também rodam como teste em `tickets/tests/integration/test_seed_demo.py`.

## Testes e cobertura

**Cobertura atual: 100%** (309 testes; o mínimo exigido pela esteira e pelo pipeline é 95%).

Os testes usam o runner padrão do Django e um banco de teste próprio, criado e apagado a cada execução. Nenhum teste usa o banco do sistema. Unitários e de integração ficam separados em `tests/unit/` e `tests/integration/` dentro de cada app.

### Com Docker

Com o sistema rodando (`docker compose up --build`), em outro terminal:

```bash
docker compose exec web python manage.py test --shuffle
```

A imagem não instala as ferramentas de desenvolvimento, então o relatório de cobertura é gerado com o uv (abaixo).

### Com uv (testes e cobertura)

Pré-requisito: [uv](https://docs.astral.sh/uv/getting-started/installation/) instalado. Ele baixa o Python 3.13 sozinho, se for preciso.

```bash
uv sync
uv run manage.py test --shuffle
```

Cobertura:

```bash
uv run coverage run manage.py test --shuffle
uv run coverage report
uv run coverage html
```

O `coverage report` mostra a tabela no terminal e falha se a cobertura ficar abaixo de 95%. O `coverage html` gera o relatório navegável: abra `htmlcov/index.html` no navegador.

No GitHub, cada execução do pipeline também publica a cobertura (ver [Pipeline](#pipeline-github-actions)).

## Esteira de qualidade (pre-commit)

Os hooks ficam em `.pre-commit-config.yaml` e rodam automaticamente antes de cada commit.
**Todo integrante precisa instalá-los** depois do `uv sync`:

```bash
uv run pre-commit install --install-hooks
```

O arquivo define `default_install_hook_types: [pre-commit, commit-msg]`, então esse único comando instala também o hook que valida a mensagem do commit.

Para rodar todas as verificações manualmente:

```bash
uv run pre-commit run --all-files
```

| Hook                                       | O que verifica                                                                      |
| ------------------------------------------ | ----------------------------------------------------------------------------------- |
| `ruff-check` / `ruff-format`               | Lint (com correção automática) e formatação                                         |
| `uv-export-audit` + `pip-audit`            | Vulnerabilidades nas dependências travadas                                          |
| `conventional-pre-commit`                  | Mensagem no padrão Conventional Commits (estágio `commit-msg`)                      |
| `django-check`                             | `manage.py check`                                                                   |
| `django-migrations`                        | Alteração de model sem migration (`makemigrations --check`)                         |
| `cobertura-testes` / `cobertura-relatorio` | Testes com `--shuffle` e cobertura mínima de 95% (`fail_under` no `pyproject.toml`) |

**Por que o pip-audit lê um arquivo exportado, e não o `pyproject.toml`:** o pip-audit não lê o `uv.lock`, e apontado para `.` ele audita as faixas de versão declaradas no `pyproject.toml`, não as versões que o `uv sync` realmente instala.
Por isso o hook `uv-export-audit` gera `requirements-audit.txt` a partir do `uv.lock` (`uv export --format requirements.txt`) e o `pip-audit` audita esse arquivo com `-r`.
O arquivo é gerado a cada execução e está no `.gitignore`; ele não é um `requirements.txt` mantido à mão.

**Por que a cobertura são dois hooks:** a especificação sugere `bash -c "... && ..."`, mas no Windows o `bash` do sistema costuma ser o do WSL, que roda fora do ambiente do uv.
Separar em `coverage run` e `coverage report` mantém o mesmo efeito em Windows, Linux e macOS.

## Pipeline (GitHub Actions)

O workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) roda a cada `push` (em qualquer branch) e a cada `pull_request`, com dois jobs:

| Job                             | O que faz                                                                                                                                                                                                                         |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Esteira, testes e cobertura** | Instala Python e uv, roda `uv sync --locked`, `pre-commit run --all-files`, os testes com `coverage run manage.py test --shuffle`, os testes de novo em ordem invertida (`--reverse`) e o `coverage report` (falha abaixo de 95%) |
| **Mensagens de commit**         | Valida cada mensagem de commit recebida no push ou no PR com o hook `conventional-pre-commit`                                                                                                                                     |

No passo do pre-commit, os hooks `cobertura-testes` e `cobertura-relatorio` são pulados (`SKIP`) porque o passo seguinte roda exatamente os mesmos comandos uma única vez e gera os relatórios publicados.

**Testes em ordem aleatória:** nenhum teste pode depender de outro ter rodado antes (auditoria em [`docs/plano-pl16-execucao-aleatoria.md`](docs/plano-pl16-execucao-aleatoria.md)). O `--shuffle` sorteia uma ordem nova a cada execução, e a rodada com `--reverse` garante que cada par de testes rode nas duas ordens. Se um teste falhar só em alguma ordem, procure no log a linha `Used shuffle seed: <número>` e repita a mesma ordem na sua máquina com `uv run manage.py test --shuffle <número>`.

**Senhas nos testes:** a suíte roda com um runner próprio ([`config/test_runner.py`](config/test_runner.py)) que troca o hasher de senha por um rápido (MD5) só durante os testes. Sem ele, cada usuário criado e cada login nos testes custam 1 milhão de iterações do PBKDF2, e a suíte leva minutos em vez de segundos. O sistema, o `seed` e o Docker continuam com o hasher padrão do Django; o teste `accounts/tests/unit/test_password_hasher.py` confere as duas coisas.

**Onde ver a cobertura:** na página da execução no GitHub (aba _Actions_), o _Summary_ mostra a tabela de cobertura, e o artefato `cobertura` traz o relatório HTML (`htmlcov/`) e o `coverage.xml`.

### Como o pipeline valida as mensagens de commit

O `pre-commit run --all-files` não roda o hook do estágio `commit-msg`, porque no pipeline não existe mensagem sendo escrita.
Por isso o job **Mensagens de commit** faz a validação à parte:

1. Faz o checkout com o histórico completo (`fetch-depth: 0`).
2. Define o intervalo de commits recebidos:
   - em pull request: `base..head` do PR;
   - em push: `before..after` do evento;
   - em branch nova ou force push (quando o `before` não existe no histórico): `origin/main..after`, ou seja, tudo o que ainda não está na `main`.
3. Lista os commits do intervalo com `git log --no-merges --format=%H <intervalo>`. Os merge commits ficam de fora porque são gerados pelo próprio GitHub ("Merge pull request #N ...").
4. Para cada commit, grava a mensagem (`git log -1 --format=%B`) em um arquivo e o passa ao validador:
   `uv run pre-commit run conventional-pre-commit --hook-stage commit-msg --commit-msg-filename <arquivo>`.
5. Lista no _Summary_ cada commit como aprovado ou recusado e faz o job falhar se ao menos uma mensagem estiver fora do padrão.

Ao fazer merge de PR com **Squash and merge**, o título do PR vira a mensagem do commit; ele também precisa seguir o padrão `tipo: descrição`.

## Para quem desenvolve

O passo a passo para configurar o ambiente de desenvolvimento (uv, pre-commit, assinatura de commits por SSH e padrões do time) está em [`docs/contribuindo.md`](docs/contribuindo.md).
