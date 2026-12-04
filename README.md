# help-desk-ifpb
Sistema de Help Desk para o IFPB - Campus João Pessoa

## Estado final do escopo

As dez histórias de usuário estão implementadas e foram revisadas pelo time (TEAM02). Nenhuma ficou pendente. Detalhes da revisão, critério por critério, em [`docs/revisao-team02-historias.md`](docs/revisao-team02-historias.md).

| História | Papel | Onde fica |
| --- | --- | --- |
| US1 abrir chamado | Solicitante | Novo chamado (`/chamados/novo/`) |
| US2 acompanhar os próprios chamados | Solicitante | Meus chamados (`/chamados/`) e detalhe |
| US3 cancelar chamado | Solicitante | Detalhe do chamado |
| US4 fila e atribuição, com a **Recusa 1** | Coordenador | Fila (`/fila/`) |
| US5 recusar chamado | Coordenador | Detalhe do chamado |
| US6 visão geral e atrasados | Coordenador | Todos os chamados (`/chamados/todos/`) |
| US7 produtividade por técnico | Coordenador | Relatório (`/relatorios/produtividade/`) |
| US8 ordens do técnico | Técnico | Minhas ordens (`/ordens/`) |
| US9 iniciar atendimento, com a **Recusa 2** | Técnico | Detalhe da ordem |
| US10 concluir atendimento, com a **Recusa 3** | Técnico | Concluir ordem |

As três recusas oficiais:

- **Recusa 1:** o coordenador não atribui um chamado a um técnico que já tem 5 ordens pendentes.
- **Recusa 2:** só o técnico designado inicia o atendimento; para os outros, a ordem não aparece (404).
- **Recusa 3:** a conclusão exige uma descrição do serviço com pelo menos 20 caracteres.

Cada papel só acessa as próprias telas: no papel errado, a resposta é 403; um chamado ou uma ordem que o usuário não pode ver responde 404; sem login, o sistema leva para a tela de entrada. Fora do escopo: o projeto não tem API, e o front-end é feito em templates Django.

## Como rodar com Docker

Pré-requisito: [Docker](https://docs.docker.com/get-docker/) com o Docker Compose.

```bash
docker compose up --build
```

| Serviço | Container | Porta | Endereço |
| --- | --- | --- | --- |
| Django | `helpdesk-ifpb-web` | 8000 | http://localhost:8000 |

- As migrations e os [dados iniciais de validação](#dados-iniciais-de-validação) rodam automaticamente na subida; não há nenhum passo manual.
- O banco é SQLite, gravado em `/app/data/helpdesk.sqlite3` no volume `helpdesk-ifpb-dados`. Ele sobrevive a `docker compose down`; para começar do zero, use `docker compose down -v`.
- Nenhuma variável de ambiente é obrigatória: o `docker-compose.yml` tem valores padrão. Para trocar algum, copie `.env.example` para `.env`.

## Dados iniciais de validação

O comando `seed` cria as contas de teste, os locais, os tipos de equipamento e 31 chamados em todos os status (abertos em várias faixas de espera, atribuídos, em andamento, atrasados, concluídos dentro e fora do prazo, cancelados e recusados). O Docker roda o comando sozinho na subida. Fora do Docker:

```bash
uv run manage.py migrate
uv run manage.py seed
```

O comando pode rodar quantas vezes quiser: contas que já existem não têm a senha nem o papel alterados, e os chamados só são criados se as contas de teste ainda não tiverem nenhum. No fim, ele lista o número de cada chamado usado nos roteiros abaixo. Para voltar ao estado inicial, apague o banco (`docker compose down -v` ou o arquivo `db.sqlite3`) e rode de novo.

### Contas de teste

Todas usam a senha **`helpdesk123`**. São contas só para demonstração, criadas no banco local.

| Usuário | Nome | Papel | Situação inicial |
| --- | --- | --- | --- |
| `coordenador` | Marta Albuquerque | Coordenador | Fila com 7 chamados abertos |
| `tecnico` | Bruno Lima | Técnico | 3 ordens (1 atribuída, 2 em andamento, 1 delas atrasada) |
| `tecnico.carla` | Carla Souza | Técnico | 3 ordens (1 delas atrasada) |
| `tecnico.diego` | Diego Rocha | Técnico | 5 ordens, **no limite** |
| `solicitante` | Ana Martins | Solicitante | 3 chamados ativos, **no limite** |
| `professor` | Helena Costa | Solicitante | 2 chamados ativos |
| `prof.marcos`, `aluno.rafael`, `aluna.julia`, `aluno.lucas`, `aluna.camila` | — | Solicitante | Dão volume às listas e aos relatórios |

### Roteiros de demonstração

- **Recusa 1 (US4):** entre como `coordenador`, abra na fila o chamado do projetor do Auditório e atribua ao Diego Rocha. A atribuição é recusada porque ele já tem 5 ordens.
- **Recusa 2 (US9):** entre como `tecnico` (Bruno). A ordem da impressora da coordenação é da Carla: ela não aparece em "Minhas ordens" dele, e abrir a ordem pelo endereço (`/chamados/<número>/`, com o número que o `seed` mostra) dá "página não encontrada", então não há botão de iniciar para ele. Para comparar, entre como `tecnico.carla` e inicie a mesma ordem, ou, como Bruno, inicie a ordem atribuída do teclado e mouse do Laboratório 1.
- **Recusa 3 (US10):** entre como `tecnico`, abra em "Minhas ordens" a ordem em andamento do computador que reinicia sozinho e conclua com "Resolvido.". A conclusão é recusada com a mensagem "Descreva o serviço realizado com pelo menos 20 caracteres (a descrição tem 10)." e a ordem continua em andamento. Com uma descrição de 20 caracteres ou mais, a ordem é concluída e sai da carga do Bruno.
- **Limite do solicitante (US1):** entre como `solicitante` e tente abrir um novo chamado. É recusado porque ela já tem 3 ativos.
- **Cancelamento (US3):** entre como `professor` e cancele o chamado aberto do computador lento da Sala 12 do Bloco B.

Cada roteiro também roda como teste em `tickets/tests/integration/test_seed_demo.py`.

## Configuração do ambiente de desenvolvimento

Passo a passo que **todo integrante** executa uma vez na própria máquina.
Ele configura o uv (dependências), o pre-commit (esteira de qualidade) e a assinatura de commits por SSH (selo Verified no GitHub).

### 1. Instalar o uv

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Linux / macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Depois da instalação, feche e abra de novo o editor (VS Code, Cursor, PyCharm) e todos os terminais.**
Os terminais do editor herdam o PATH de quando o editor foi aberto; sem reiniciar, os hooks falham com `Executable 'uv' not found`.

Conferir:

```bash
uv --version
```

### 2. Clonar o projeto e instalar as dependências

```bash
git clone https://github.com/SuetoneCarneiro/help-desk-ifpb.git
cd help-desk-ifpb
uv sync
```

Quem já tem o repositório clonado roda `git switch main`, `git pull` e `uv sync`.
O `uv sync` cria o `.venv` com as versões exatas do `uv.lock`; não é preciso criar venv nem usar `pip install`.

Conferir:

```bash
uv run manage.py check
uv run manage.py test
```

### 3. Instalar a esteira de pre-commit

```bash
uv run pre-commit install --install-hooks
```

A saída precisa mostrar as duas linhas abaixo:

```
pre-commit installed at .git/hooks/pre-commit
pre-commit installed at .git/hooks/commit-msg
```

Validar (a primeira execução demora alguns minutos, porque baixa os ambientes dos hooks):

```bash
uv run pre-commit run --all-files
```

Todos os hooks devem aparecer como `Passed`.

### 4. Configurar a assinatura de commits por SSH

#### 4.1 Verificar se já existe uma chave SSH

Windows (PowerShell): `Test-Path "$env:USERPROFILE\.ssh\id_ed25519.pub"`

Linux / macOS: `ls ~/.ssh/id_ed25519.pub`

Se não existir, crie uma com o e-mail da sua conta do GitHub (Enter para aceitar o caminho padrão; a senha é opcional):

```bash
ssh-keygen -t ed25519 -C "seu-email-do-github@exemplo.com"
```

#### 4.2 Configurar o git

Use o mesmo e-mail que está verificado na sua conta do GitHub.

Windows (PowerShell):

```powershell
git config --global user.name "SeuUsuarioGitHub"
git config --global user.email "seu-email-do-github@exemplo.com"
git config --global gpg.format ssh
git config --global user.signingkey "$env:USERPROFILE\.ssh\id_ed25519.pub"
git config --global commit.gpgsign true
git config --global tag.gpgsign true
```

Linux / macOS:

```bash
git config --global user.name "SeuUsuarioGitHub"
git config --global user.email "seu-email-do-github@exemplo.com"
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true
```

#### 4.3 Cadastrar a chave no GitHub como Signing Key

1. Copie a chave pública:
   - Windows: `Get-Content "$env:USERPROFILE\.ssh\id_ed25519.pub" | Set-Clipboard`
   - macOS: `pbcopy < ~/.ssh/id_ed25519.pub`
   - Linux: `cat ~/.ssh/id_ed25519.pub` e copie a saída
2. Abra [github.com/settings/ssh/new](https://github.com/settings/ssh/new).
3. Em **Key type**, escolha **Signing Key**, cole a chave e salve.

Mesmo que a chave já esteja cadastrada como *Authentication Key*, cadastre-a **de novo** como *Signing Key*: o GitHub trata as duas como tipos diferentes.

#### 4.4 Conferir o e-mail e ligar o vigilant mode

- Em [github.com/settings/emails](https://github.com/settings/emails), o e-mail do `git config` precisa estar na lista e verificado.
- Em [github.com/settings/ssh](https://github.com/settings/ssh), marque **Vigilant mode**.

#### 4.5 Opcional: não digitar a senha da chave a cada commit

Só é necessário se a chave tiver senha.

Windows: primeiro, num PowerShell **como administrador**:

```powershell
Get-Service ssh-agent | Set-Service -StartupType Automatic
Start-Service ssh-agent
```

Depois, num PowerShell normal:

```powershell
ssh-add "$env:USERPROFILE\.ssh\id_ed25519"
git config --global core.sshCommand "C:/Windows/System32/OpenSSH/ssh.exe"
git config --global gpg.ssh.program "C:/Windows/System32/OpenSSH/ssh-keygen.exe"
```

Linux / macOS:

```bash
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519
```

### 5. Padrões de trabalho do time

- **Branch pessoal:** `develop-<nome-sobrenome>`, por exemplo `develop-pedro-arthur` e `develop-suetone-carneiro`. O trabalho chega à `main` por pull request.
- **Mensagens de commit** no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/), no formato `tipo: descrição`. O hook recusa o commit fora do padrão. Tipos aceitos: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.

  ```
  feat: abre chamado com local, tipo e descrição
  fix: corrige limite de chamados em aberto
  test: cobre recusa de atribuição acima de 5 ordens
  ```

- **Dependências:** sempre com `uv add` / `uv remove` (ver [Dependências com uv](#dependências-com-uv)), com commit do `pyproject.toml` e do `uv.lock` juntos.
- **Depois de puxar alterações de colegas**, rode `uv sync` para atualizar o ambiente.

### 6. Verificação final

1. Faça um commit na sua branch: os hooks devem rodar e passar.
2. `git push -u origin <sua-branch>`.
3. Abra o commit no GitHub e confira o selo **Verified**.

### Problemas comuns

| Sintoma | Causa e solução |
| --- | --- |
| `Executable 'uv' not found` nos hooks | O terminal ou o editor foi aberto antes de instalar o uv. Reinicie o editor por completo. |
| `ruff format ... Failed - files were modified` | O ruff já corrigiu a formatação. Rode `git add -A` e repita o commit. |
| `Conventional Commit ... Failed` | Mensagem fora do padrão. Use `tipo: descrição`. |
| `cobertura de testes (relatório) ... Failed` | Cobertura abaixo de 95%. Escreva testes para as linhas listadas em `Missing`. |
| `migrations pendentes ... Failed` | Model alterado sem migration. Rode `uv run manage.py makemigrations` e inclua o arquivo no commit. |
| Commit aparece como **Unverified** no GitHub | A chave foi cadastrada como *Authentication* em vez de *Signing*, ou o e-mail do commit não está verificado na conta. |

## Dependências com uv

O projeto usa o [uv](https://docs.astral.sh/uv/) para gerenciar dependências e o ambiente virtual.
As dependências ficam declaradas no `pyproject.toml` e travadas no `uv.lock`; os dois arquivos são versionados.
Não existe `requirements.txt` mantido à mão.

Instalação do uv (Windows / Linux e macOS):

```bash
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Instalar as dependências (cria o `.venv` com as versões exatas do `uv.lock`):

```bash
uv sync
```

Rodar o projeto e os testes:

```bash
uv run manage.py runserver
uv run manage.py test
```

Adicionar ou remover dependências (atualiza `pyproject.toml` e `uv.lock` juntos):

```bash
uv add <pacote>
uv add --dev <pacote>
uv remove <pacote>
```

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

| Hook | O que verifica |
| --- | --- |
| `ruff-check` / `ruff-format` | Lint (com correção automática) e formatação |
| `uv-export-audit` + `pip-audit` | Vulnerabilidades nas dependências travadas |
| `conventional-pre-commit` | Mensagem no padrão Conventional Commits (estágio `commit-msg`) |
| `django-check` | `manage.py check` |
| `django-migrations` | Alteração de model sem migration (`makemigrations --check`) |
| `cobertura-testes` / `cobertura-relatorio` | Testes com `--shuffle` e cobertura mínima de 95% (`fail_under` no `pyproject.toml`) |

**Por que o pip-audit lê um arquivo exportado, e não o `pyproject.toml`:** o pip-audit não lê o `uv.lock`, e apontado para `.` ele audita as faixas de versão declaradas no `pyproject.toml`, não as versões que o `uv sync` realmente instala.
Por isso o hook `uv-export-audit` gera `requirements-audit.txt` a partir do `uv.lock` (`uv export --format requirements.txt`) e o `pip-audit` audita esse arquivo com `-r`.
O arquivo é gerado a cada execução e está no `.gitignore`; ele não é um `requirements.txt` mantido à mão.

**Por que a cobertura são dois hooks:** a especificação sugere `bash -c "... && ..."`, mas no Windows o `bash` do sistema costuma ser o do WSL, que roda fora do ambiente do uv.
Separar em `coverage run` e `coverage report` mantém o mesmo efeito em Windows, Linux e macOS.

## Pipeline (GitHub Actions)

O workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) roda a cada `push` (em qualquer branch) e a cada `pull_request`, com dois jobs:

| Job | O que faz |
| --- | --- |
| **Esteira, testes e cobertura** | Instala Python e uv, roda `uv sync --locked`, `pre-commit run --all-files`, os testes com `coverage run manage.py test --shuffle`, os testes de novo em ordem invertida (`--reverse`) e o `coverage report` (falha abaixo de 95%) |
| **Mensagens de commit** | Valida cada mensagem de commit recebida no push ou no PR com o hook `conventional-pre-commit` |

No passo do pre-commit, os hooks `cobertura-testes` e `cobertura-relatorio` são pulados (`SKIP`) porque o passo seguinte roda exatamente os mesmos comandos uma única vez e gera os relatórios publicados.

**Testes em ordem aleatória:** nenhum teste pode depender de outro ter rodado antes (auditoria em [`docs/plano-pl16-execucao-aleatoria.md`](docs/plano-pl16-execucao-aleatoria.md)). O `--shuffle` sorteia uma ordem nova a cada execução, e a rodada com `--reverse` garante que cada par de testes rode nas duas ordens. Se um teste falhar só em alguma ordem, procure no log a linha `Used shuffle seed: <número>` e repita a mesma ordem na sua máquina com `uv run manage.py test --shuffle <número>`.

**Senhas nos testes:** a suíte roda com um runner próprio ([`config/test_runner.py`](config/test_runner.py)) que troca o hasher de senha por um rápido (MD5) só durante os testes. Sem ele, cada usuário criado e cada login nos testes custam 1 milhão de iterações do PBKDF2, e a suíte leva minutos em vez de segundos. O sistema, o `seed` e o Docker continuam com o hasher padrão do Django; o teste `accounts/tests/unit/test_password_hasher.py` confere as duas coisas.

**Onde ver a cobertura:** na página da execução no GitHub (aba *Actions*), o *Summary* mostra a tabela de cobertura, e o artefato `cobertura` traz o relatório HTML (`htmlcov/`) e o `coverage.xml`.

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
5. Lista no *Summary* cada commit como aprovado ou recusado e faz o job falhar se ao menos uma mensagem estiver fora do padrão.

Ao fazer merge de PR com **Squash and merge**, o título do PR vira a mensagem do commit; ele também precisa seguir o padrão `tipo: descrição`.
