# Registro de prompts

Prompts usados com assistentes de IA que produziram algo que ficou no sistema (regra de negócio, modelo de dados, configuração da esteira, testes). Exigência da seção 13 da especificação.

Formato de cada entrada:

```
## AAAA-MM-DD — <integrante> — <objetivo>

Prompt:
> texto do prompt

Resultado: aceito como veio | aceito com ajustes — <quais> | descartado — <por quê>
```

---

## 2026-11-24 — Suetone — plano de desenvolvimento e organização do uso de IA

Ferramenta: Claude Code.

Prompt:

> Analise os arquivos [especificação do trabalho e proposta entregue] e faça um plano para desenvolvimento do projeto. Verifique as partes que falam sobre o uso de IA para que possamos organizar isso também. [...] verificar se há alguma task de infraestrutura que precisa ser feita antes de iniciar o backend.

Resultado: <!-- preencher: aceito como veio / aceito com ajustes / descartado --> plano em `docs/plano-desenvolvimento-backend.md`; cards PL04–PL08 movidos para Concluído no Trello.

## 2026-11-24 — Suetone — modelagem do banco (SU01)

Ferramenta: Claude Code.

Prompt:

> [Front-end decidido: templates Django.] Modelar o banco conforme o card SU01 do Trello: usuário com papel, chamado/ordem de serviço, categorias, local, status, prioridade, técnico, motivo da recusa, descrição da solução, datas de abertura/atribuição/início/conclusão e prazo.

Resultado: <!-- preencher: aceito como veio / aceito com ajustes / descartado --> apps `accounts` e `tickets`, migrations, admin, testes unitários e `docs/modelagem-banco.md`.

## 2026-11-24 — Suetone — autenticação e identificação dos papéis (SU02)

Ferramenta: Claude Code.

Prompt:

> Prepare para a task SU02. É possível fazer ou há algum bloqueio? [...] pode implementar a SU02

Resultado: aceito como veio
plano em `docs/plano-su02-autenticacao.md`; login/logout por sessão, painel por papel, `accounts/permissions.py` (`role_required`, `RoleRequiredMixin`), página 403 e testes unitários e de integração.

## 2026-11-24 — Suetone — controle de acesso por papel (SU03)

Ferramenta: Claude Code.

Prompt:

> Preparar para SU03. [...] Qual seriam as vantagens e desvantagens de fazer da maneira que você propôs? [...] pode implementar a SU03. Deixe no plano uma explicação simples para essa decisão

Resultado: aceito com ajustes
`tickets/policies.py` (funções `can_*` e `ensure`), `Ticket.objects.visible_to(user)`, testes da matriz papel × operação e plano com a explicação da decisão em `docs/plano-su03-permissoes.md`; convenção registrada no `CLAUDE.md`.

## 2026-11-25 — Suetone — abertura de chamados (SU04)

Ferramenta: Claude Code.

Prompt:

> Prepare para a SU04 [...] revisei. implemente [...] Só me explica resumidamente outra vez essa escola por serviços.py
> Esse arquivo centraliza as permissões("quem pode"), certo?

Resultado: aceito como veio
primeiro `tickets/services.py` (`TicketRuleError`, `open_ticket` com o limite de 3 chamados ativos), formulário, view e template de abertura, mensagens no `base.html`, testes unitários e de integração, e plano em `docs/plano-su04-abertura.md`; padrão dos serviços registrado no `CLAUDE.md`.

## 2026-11-27 — Suetone — consulta e acompanhamento dos próprios chamados (SU05)

Ferramenta: Claude Code.

Prompt:

> prepare para SU05 [...] Sim, implementar

Resultado: aceito como veio
lista "Meus chamados" (`MyTicketListView`) e detalhe (`TicketDetailView`) a partir do `visible_to`, com 404 para chamado alheio, paginação, `select_related`, templates mínimos, redirecionamento da abertura para o detalhe, testes de integração e plano em `docs/plano-su05-consulta.md`.

## 2026-11-28 — Pedro Arthur de Holanda Nery — Estrutura visual da PA01

Prompt (resumo):

> Criar a base do frontend com templates Django, identidade visual verde,
> navegação por papel, menu responsivo e componentes reutilizáveis.
> Fornecer os comandos via cat para aplicar no repositório.

Resultado: aceito com ajustes. O painel preservou o destaque do papel do
usuário, o indicador de atraso manteve o texto esperado pela suíte e as
URLs de integração passaram a incluir os destinos do menu. Conferi no
navegador o painel do solicitante, o menu móvel, o formulário de abertura
e a listagem vazia. Os 87 testes passaram com --shuffle, a cobertura do
Python ficou em 100% e a esteira local passou.

## 2026-11-28 — Suetone — cancelamento de chamados com motivo (SU06)

Ferramenta: Claude Code.

Prompt:

> O front foi iniciado. Verifique o estado atual do repositório. Vamos trabalhar no cancelamento de chamados agora (SU06). Sugira o plano [...] 404 para um chamado de outro solicitante, outro técnico ou inexistente e 403 para papel que não permite a ação. O card no trello não pede motivo do cancelamento. Adicione isso

Resultado: aceito com ajustes
serviço `cancel_ticket` (dono, status aberto/atribuído, motivo obrigatório, releitura com trava), campo `cancellation_reason` e migration `0002`, `Ticket.is_cancellable`, rota POST de cancelamento com modal da PA01 no detalhe, testes, plano em `docs/plano-su06-cancelamento.md`; regra 404/403 registrada no `CLAUDE.md` e na convenção da SU03.

## 2026-11-28 — Suetone — fila, filtros e atribuição de técnicos (SU07)

Ferramenta: Claude Code.

Prompt:

> Prepare para SU07 - fila de chamados, filtros e atribuição de técnicos [...] Implemente a SU07 com base no plano [...] Todo a task PL12 foi abrangida nessa implementação?

Resultado: aceito como veio
serviço `assign_ticket` (coordenador, chamado aberto, técnico ativo, **Recusa 1** com trava no técnico e releitura do chamado, prazo pela prioridade), `Ticket.queue()`, `Ticket.is_assignable` e `MAX_LOAD_PER_TECHNICIAN`, fila do coordenador com filtros por tipo, local e tempo de espera, página de atribuição com a carga de cada técnico, link no menu e no painel, testes e plano em `docs/plano-su07-fila-atribuicao.md`.

## 2026-11-28 — Pedro Lucas — estrutura dos testes unitários e de integração (PL11)

Ferramenta: Cursor.

Prompt:

> [Task] PL11 — Estruturação dos testes unitários e de integração (US1–US10) [...] O que você recomenda implementar primeiro? [Decisão: manter a organização por app e implementar só a matriz US1–US10.]

Resultado: aceito com ajustes — mantive a organização por app em vez da pasta `tests/` única do card e implementei só a matriz; o hook contra testes desabilitados, o teste do banco isolado e a seção de testes no README, também sugeridos, ficaram de fora por decisão minha.
auditoria da suíte (148 testes, separação `unit/`/`integration/` por app, nenhum teste desabilitado, banco de teste em memória) e `docs/plano-pl11-testes.md` com a correspondência card → arquivos, a matriz US1–US10 (caminho feliz e recusa, por camada) e o checklist dos testes das Recusas 2 e 3.

## 2026-11-28 — Pedro Lucas — testes da Recusa 1, limite de ordens por técnico (PL12)

Ferramenta: Cursor.

Prompt:

> [Task] PL12 — Testes da recusa de limite de ordens por técnico (US4) [...] Suetone deixou umas recomendações [integração no limite com 4 ordens pela tela; conferir `assigned_at` e `due_at` vazios na recusa pela tela; conferir a mensagem completa; concorrência opcional]

Resultado: aceito como veio — cobre os três pontos pedidos pelo Suetone; a concorrência, que ele marcou como opcional, ficou de fora.
teste de integração do limite exato (4 ordens recebe a 5ª pela tela, a 6ª é recusada); `assert_inalterado` da integração passa a conferir `assigned_at` e `due_at`; mensagem completa da recusa conferida no serviço e na tela (`RECUSA_1` em `tickets/tests/factories.py`) e caso com o nome completo do técnico. Concorrência ficou de fora (no SQLite as escritas já são serializadas). Testes conferidos quebrando a regra de propósito (`>=` → `>` e limite 5 → 6).

## 2026-11-28 — Pedro Lucas — dados iniciais de validação (PL17)

Ferramenta: Cursor.

Prompt:

> [Task] PL17 — Criação dos dados iniciais de validação (US1–US10) [...] uma conta por papel, chamados em status diferentes, dados para listagens, buscas, filtros e relatórios, cenário das três recusas oficiais, carga automática pelo Compose ou por comando documentado, usuário e senha das contas de teste no README.

Resultado: aceito como veio — as Recusas 2 e 3 têm os dados prontos, mas a demonstração pela tela depende da US9 e da US10.
comando `seed` (`tickets/seed.py` e `tickets/management/commands/seed.py`), idempotente, com 11 contas (senha `helpdesk123`), 7 locais, 6 tipos e 31 chamados em todos os status; cenários da Recusa 1 (Diego com 5 ordens), da Recusa 2 (ordem da Carla) e da Recusa 3 (ordem em andamento do Bruno); seed rodando na subida do Docker; seção "Dados iniciais de validação" no README com as contas e os roteiros; testes unitários dos dados e de integração dos roteiros pela tela.

## 2026-11-30 — Pedro Arthur de Holanda Nery — Dashboard do solicitante (PA03)

## 2026-11-29 — Pedro Lucas — validação da suíte com execução aleatória (PL16)

Ferramenta: Cursor.

Prompt:

> [Task] PL16 — Validação da suíte com execução aleatória (US1–US10) [...] executar a suíte com `--shuffle`, identificar testes dependentes da ordem, corrigir compartilhamento indevido de dados, garantir que cada teste prepare seus próprios dados. Critérios: a suíte passa normalmente, passa com `--shuffle` e nenhum teste depende da execução anterior.

Resultado: aceito como veio — a suíte já era independente da ordem; a entrega é a rodada invertida na CI e a documentação.
suíte de 171 testes rodada na ordem normal, invertida, com três sementes de `--shuffle` e com cada teste sozinho, sempre passando; revisão do código dos testes sem nenhum compartilhamento indevido de dados, então nada precisou ser corrigido; passo "Testes em ordem invertida" na CI; como reproduzir uma semente no README; auditoria e regras para os testes da US5–US10 em `docs/plano-pl16-execucao-aleatoria.md`.

## 2026-11-29 — Pedro Arthur de Holanda Nery — Tela de autenticação (PA02)

Ferramenta: ChatGPT.

Prompt (resumo):

> Criar o painel inicial do solicitante com indicadores dos próprios chamados,
> lista de recentes e atalhos para abertura e acompanhamento, preservando a
> privacidade entre solicitantes.

Resultado: aceito. Validei o funcionamento do painel. Os indicadores e os
cinco chamados mais recentes usam a consulta visible_to do usuário autenticado.
Os testes de integração cobrem os totais por status, o isolamento entre
solicitantes, a ordenação dos recentes, os links e o estado vazio.

> Desenvolver a tela de login com usuário e senha para solicitantes,
> coordenadores e técnicos, integrar à autenticação do Django, exibir erros
> de credenciais e garantir acesso ao painel por papel e encerramento da sessão.

Resultado: aceito e validado no navegador. A tela reutiliza os componentes
de campo e alerta da PA01. Os três novos testes de integração verificam
a mensagem de credenciais inválidas, o retorno à página protegida pelo
campo next e o fluxo de login, painel e logout dos três papéis.
A suíte passou com 174 testes em ordem embaralhada, cobertura de 100%
do Python medido e todos os hooks locais aprovados.

## 2026-11-30 — Suetone — recusa de chamados com justificativa (SU08)

Ferramenta: Claude Code.

Prompt:

> Atualizei o repositório com os novos PRs do time. Verifique e organize o plano para a SU08 (recusa de chamados com justificativa) [...] Tudo certo. Implemente

Resultado: aceito como veio -
serviço `refuse_ticket` (coordenador, status aberto/atribuído, motivo obrigatório, releitura com trava), `Ticket.REFUSABLE_STATUSES` e `is_refusable`, rota POST de recusa com modal da PA01 no detalhe, testes unitários e de integração (`test_refuse_ticket.py`), plano em `docs/plano-su08-recusa.md`; constante registrada no `CLAUDE.md` e na modelagem, e linha da US5 atualizada na matriz da PL11.

## 2026-12-01 — Suetone — consulta geral com atrasos e produtividade por técnico (SU09 e SU10)

Ferramenta: Claude Code.

Prompt:

> Queria implementar as tasks SU09 e SU10 no próximo PR. Analise a viabilidade disso [...] Planeje a SU09 e SU10 e me pergunte sobre as decisões que precisam ser tomadas no plano [...] Plano revisado. Implemente

Resultado: aceito como veio -
consulta geral do coordenador com atrasos e filtros (status, técnico, só atrasados, local e tipo), relatório de produtividade por técnico (`services.productivity_report`: concluídas no período pela data de conclusão, tempo médio, % no prazo; últimos 30 dias por padrão), filtro de template `duration`, links no menu e no painel do coordenador, testes e plano em `docs/plano-su09-su10-consulta-produtividade.md`; matriz da PL11 atualizada para US6 e US7.

## 2026-12-02 — Pedro Lucas — hasher de senha rápido nos testes

Ferramenta: Cursor.

Prompt:

> Analise o estado atual do projeto e verifique o que é viável implementar agora após o merge que fiz dos meninos na main. [Escolha: suíte mais rápida com hasher de senha rápido só nos testes.]

Resultado: aceito como veio — o hasher rápido vale só para a suíte; o sistema, o seed e o Docker continuam com o PBKDF2 padrão.
runner `config/test_runner.py` (`TEST_RUNNER` no `settings.py`) que usa o `MD5PasswordHasher` só durante os testes; suíte de 233 testes caiu de 377 s para cerca de 9 s, passando com `--shuffle` e `--reverse` e com 100% de cobertura; teste que confere o hasher rápido na suíte e o PBKDF2 padrão no sistema (conferido removendo o runner de propósito); nota no README.

## 2026-12-03 — Suetone — ordens do técnico, início e conclusão do atendimento (SU11, SU12 e SU13)

Ferramenta: Claude Code.

Prompt:

> Prepare para as últimas tasks: SU11 até SU13 [...] Se deixarmos os testes das recusas para Pedro Lucas implementar, poderemos ter problemas com o requisito de cobertura de testes que temos na pipeline? [...] Implemente com os testes mínimos das recusas. Documente isso no texto do PR e como comentário nos cards da PL13 e PL14. Implemente o plano da SU11 até a SU13

Resultado: aceito como veio -
lista "Minhas ordens" por prioridade e prazo (`for_technician_queue`), serviços `start_ticket` (**Recusa 2**) e `complete_ticket` (**Recusa 3**, 20 caracteres depois do `strip`) com releitura com trava, botão de iniciar e página de conclusão, painel do técnico com os números, testes mínimos das recusas (complemento: PL13 e PL14), teste do fluxo completo e teste com CSRF ligado (bug do `include ... only` achado no navegador), plano em `docs/plano-su11-su13-ordens-tecnico.md`; matriz da PL11 atualizada para US8, US9 e US10.

## 2026-12-03 — Pedro Lucas — revisão e complemento dos testes das Recusas 2 e 3 (PL13 e PL14)

Ferramenta: Cursor.

Prompt:

> Verifique o estado do projeto para implementarmos as próximas tasks [...] Testes mínimos da Recusa 2 já entram com a SU12 [...] Proposta de complemento para o PL13: conferir a mensagem completa da recusa no serviço; iniciar pelo detalhe de uma ordem de outro técnico [...] um teste com o cenário recusa_2 do seed [...] Proposta de complemento para o PL14: conferir a mensagem completa; descrição com quebras de linha e com acentos; um teste com o cenário recusa_3 do seed; revisar os nomes e a organização dos testes. [Decisões: corrigir no serviço a contagem de quebras de linha e acentos decompostos; uma branch com vários commits.]

Resultado: aceito com ajustes — além dos testes, corrigi no serviço a contagem de quebras de linha e acentos decompostos na Recusa 3, que deixava passar 19 caracteres.
PL13: `RECUSA_2` em `factories.py` com a mensagem completa conferida para os três papéis, recusa antes da conferência de status, ordem de outro técnico fora do detalhe e de "Minhas ordens", roteiro `recusa_2` do seed. PL14: `RECUSA_3` com a contagem, acentos (caracteres, não bytes), quebras de linha, permissão antes da descrição, roteiro `recusa_3` do seed; correção no `complete_ticket` para contar `\r\n` e acento decomposto como um caractere, com testes que falhavam antes. Testes conferidos quebrando a regra de propósito. README sem o aviso de que a demonstração dependia da US9 e da US10, roteiros das Recusas 2 e 3 completos; matriz da PL11 atualizada.

## 2026-12-03 — Pedro Lucas — testes de autorização e integridade dos dados (PL15)

Ferramenta: Cursor.

Prompt:

> [Task] PL15 — Testes de autorização e integridade dos dados (US2, US10) [...] solicitante acessando chamado de outro solicitante; solicitante tentando acessar funcionalidades de coordenador; coordenador tentando iniciar ou concluir ordens; técnico acessando ordem de outro técnico; usuários não autenticados acessando rotas protegidas; verificar as respostas HTTP e o estado do banco após as tentativas; caso exista API, testar as permissões também por ela.

Resultado: aceito como veio — o projeto não tem API, então as permissões foram testadas pelas rotas das telas; o relatório liberado só na view continuou barrado pelo serviço, como esperado.
`tickets/tests/integration/test_autorizacao.py`: matriz com as 16 combinações de rota e método × 6 atores, cada caso numa transação desfeita, conferindo a resposta HTTP e o banco de chamados antes e depois (o autorizado grava, os negados não); teste que quebra se uma rota nova ficar fora da matriz; admin do Django fechado para todos os papéis. Sem API no projeto. Conferido quebrando a proteção de propósito em quatro views; a quinta (relatório liberado só na view) continuou barrada pelo serviço. Seção da PL15 na matriz da PL11.

## 2026-12-03 — Pedro Lucas — revisão das dez histórias de usuário (TEAM02)

Ferramenta: Cursor.

Prompt:

> [Task] TEAM02 — Revisão das dez histórias de usuário (US1–US10) [...] Revisar US1 até US10. Conferir as funcionalidades de cada papel. Conferir os critérios de aceitação. Verificar se as restrições de acesso estão funcionando. Registrar histórias que eventualmente não tenham sido implementadas. Atualizar o README com o estado final do escopo.

Resultado: aceito como veio — as dez histórias foram conferidas pela tela com o seed (35 de 35 itens) e nenhuma ficou pendente; falta só a conferência visual no navegador com o time.
Roteiro de aceite num banco novo com o `seed`, entrando pela tela com as contas do README: 35 de 35 itens conferidos (28 critérios das histórias e 7 restrições por papel). Nenhuma história pendente. Registro em `docs/revisao-team02-historias.md` e seção "Estado final do escopo" no README. O roteiro foi um script temporário, fora do repositório; os critérios já estão cobertos pela suíte (matriz da PL11, matriz de autorização da PL15 e `test_seed_demo.py`).

## 2026-12-05 — Pedro Arthur de Holanda Nery — Formulário de abertura de chamados (PA04)

Ferramenta: ChatGPT.

Prompt (resumo):

> Criar a tela de abertura com local, tipo de equipamento e descrição,
> identificar o solicitante pela sessão e exibir a confirmação ou a recusa
> por limite de três chamados ativos.

Resultado: aceito. Validei a abertura pelo formulário. A tela reutiliza os
campos e alertas da PA01 e mantém o preenchimento quando o serviço recusa
o quarto chamado ativo. A view passou a validar também o POST vazio.
Os testes de integração cobrem os erros visíveis dos três campos e a
preservação dos dados após a recusa.

## 2026-12-06 — Pedro Arthur de Holanda Nery — Interface de recusa de chamados (PA10)

## 2026-12-06 — Pedro Arthur de Holanda Nery — Atribuição e prioridade (PA09)

## 2026-12-06 — Pedro Arthur de Holanda Nery — Fila de chamados e filtros (PA08)

## 2026-12-06 — Pedro Arthur de Holanda Nery — Dashboard do coordenador de TI (PA07)

## 2026-12-06 — Pedro Arthur de Holanda Nery — Interface de cancelamento (PA06)

## 2026-12-06 — Pedro Arthur de Holanda Nery — Acompanhamento de chamados (PA05)

Ferramenta: ChatGPT.

Prompt (resumo):

> Desenvolver a interface para o coordenador recusar chamados permitidos,
> exigindo justificativa no modal e exibindo o resultado no detalhe.

Resultado: aceito. Confirmei no navegador que fechar o modal preserva o
status e que o campo vazio impede o envio. Com a justificativa preenchida,
o detalhe mostrou a confirmação, o status Recusado, a data e o motivo.
Também entrei como solicitante e conferi a justificativa no próprio chamado.

> Desenvolver a interface para o coordenador escolher o técnico e a prioridade,
> visualizar a carga de cada técnico e receber a mensagem de recusa quando
> tentar atribuir uma sexta ordem ativa.

Resultado: aceito. Validei a Recusa 1 no navegador. A tela exibiu a mensagem
do serviço e preservou a prioridade escolhida. Ao selecionar outro técnico
com capacidade disponível, a atribuição foi confirmada e o chamado saiu da
fila de abertos. Os 12 testes de atribuição e a esteira local passaram.

> Desenvolver a tela da fila do coordenador com os chamados disponíveis,
> filtros por equipamento, local e tempo de espera e acesso ao detalhe.

Resultado: aceito. Conferi no navegador a fila inicial, a combinação dos
filtros, a abertura do detalhe pelo número do chamado e o retorno à fila
completa ao limpar os filtros. Os 11 testes da fila passaram, assim como
a esteira local, incluindo auditoria de dependências e cobertura.

> Criar o painel exclusivo do coordenador com indicadores dos chamados,
> atalhos para a fila e o relatório de produtividade e um gráfico por técnico.

Resultado: aceito. Conferi no navegador os seis indicadores, o acesso à fila
e a lista filtrada pelo indicador de atrasados. Comparei o gráfico de ordens
concluídas por técnico com o relatório no mesmo período. Os três testes do
dashboard passaram, incluindo a restrição de acesso por papel. A esteira
local passou com filelock 4.3.0.

> Aprimorar o modal de cancelamento de chamados da US3, preservando o POST
> com CSRF e o motivo obrigatório. Exibir o resultado no detalhe e conferir
> o status atualizado em Meus chamados.

Resultado: aceito. Confirmei no navegador que fechar o modal preserva o
status e que o campo de motivo exige preenchimento. Após confirmar, vi
a data e o motivo no detalhe e o status Cancelado na listagem. A suíte
passou com 291 testes e 100% de cobertura do Python medido. A atualização
do filelock para 4.3.0 resolveu o alerta do pip-audit nesta branch.

> Desenvolver a listagem e o detalhe dos chamados do solicitante, exibindo
> status, prioridade, técnico responsável e informações de recusa ou
> cancelamento, com acesso restrito aos próprios chamados.

Resultado: aceito. Validei a listagem e o acompanhamento pelo detalhe.
A tela reutiliza o componente de status e a consulta visible_to do backend.
Os testes de integração cobrem os seis status, os links para o detalhe,
os motivos de recusa e cancelamento e o retorno 404 quando outro
solicitante tenta acessar o chamado pelo endereço.

## 2026-12-07 — Pedro Arthur de Holanda Nery — integração das telas com o backend (PA17)

## 2026-12-07 — Pedro Arthur de Holanda Nery — responsividade, feedback e acessibilidade (PA16)

Ferramenta: ChatGPT.

Prompt (resumo):

> Validar a integração das telas Django com o backend, incluindo autenticação, operações sobre chamados, mensagens de validação e os fluxos dos três papéis.

Resultado: aceito com ajustes na atribuição e na conclusão para exibir os erros de campos obrigatórios quando o POST chega vazio. Validei o fluxo de um chamado da abertura até o relatório. O teste usa três sessões independentes e envia os formulários com os tokens CSRF obtidos nas páginas.

> Ajustar as telas para celular, tablet e desktop, padronizar mensagens e estados vazios, conferir os rótulos dos campos e evitar envios duplicados durante uma requisição.

Resultado: aceito. Conferi o layout em diferentes larguras, a navegação por teclado e as mensagens dos formulários. Na conclusão do atendimento, o segundo envio foi bloqueado durante a requisição e consegui corrigir a descrição após a Recusa 3.

## 2026-12-07 — Pedro Arthur de Holanda Nery — conclusão do atendimento (PA15)

Ferramenta: ChatGPT.

Prompt (resumo):

> Criar a interface para o técnico descrever a solução e concluir uma ordem em andamento, com orientação de pelo menos 20 caracteres, mensagem de recusa e confirmação da conclusão.

Resultado: aceito. Testei a Recusa 3 no navegador. Com 19 caracteres, o sistema exibiu a recusa e preservou o texto. Ao acrescentar o 20º caractere e enviar novamente, recebi a confirmação. Conferi o status Concluído e a solução registrada no detalhe da ordem.

## 2026-12-07 — Pedro Arthur de Holanda Nery — dashboard do técnico (PA13)

Ferramenta: ChatGPT.

Prompt (resumo):

> Criar o painel do técnico com indicadores de ordens atribuídas, em andamento e concluídas. Exibir as próprias ordens pendentes com prioridade, prazo e acesso ao detalhe, seguindo a ordenação do backend.

Resultado: aceito. Conferi os indicadores no navegador, comparei a sequência das pendências com a página Minhas ordens e validei o acesso ao detalhe. O teste de integração também verifica que ordens de outro técnico e ordens concluídas ficam fora da tabela de pendências.

## 2026-12-07 — Pedro Arthur de Holanda Nery — relatório de produtividade (PA12)

Ferramenta: ChatGPT.

Prompt (resumo):

> Criar a tela de produtividade do coordenador com filtros de data inicial e final, gráficos comparativos, tabela por técnico e mensagem quando não houver dados no período. Usar os indicadores calculados pelo backend.

Resultado: aceito. Validei no navegador a seleção do período, a correspondência entre gráficos e tabela, a mensagem para período sem conclusões e o erro para datas invertidas.

## 2026-12-07 — Pedro Arthur de Holanda Nery — Visão geral de chamados e atrasos (PA11)

Ferramenta: ChatGPT.

Prompt (resumo):

> Desenvolver a visão geral dos chamados do campus para o coordenador,
> com responsáveis, prazos, destaque de atrasos e filtros por status e técnico.

Resultado: aceito. Conferi os dados da tabela com o detalhe do chamado,
o destaque dos prazos vencidos, a combinação dos filtros e a consulta
por “Sem técnico”. O teste de integração verifica que a contagem de
atrasados do campus permanece correta quando o filtro retorna um chamado
ou nenhum resultado.

## 2026-12-07 — Pedro Arthur de Holanda Nery — início do atendimento (PA14)

Ferramenta: ChatGPT.

Prompt (resumo):

> Permitir que o técnico inicie uma ordem atribuída a ele, veja o novo status e o horário de início e receba uma mensagem quando a operação for recusada.

Resultado: aceito. Validei o fluxo de início de atendimento. O teste da Recusa 2 confere que outro técnico recebe a página “Atendimento indisponível” com HTTP 404 e que a ordem permanece atribuída, sem horário de início.

## 2026-12-08 — Pedro Lucas — documentação técnica do projeto (PL18)

Ferramenta: Cursor.

Prompt:
> [Task] PL18 — Documentação técnica do projeto (US1–US10) [...] Criar o README.md com todas as informações necessárias para que o professor consiga instalar, executar, testar e validar o sistema. [...] nome e objetivo, integrantes, tecnologias, estrutura, docker compose up, portas, dados iniciais, testes, cobertura, contas de teste dos três papéis, token (se houver API), as três recusas e onde estão implementadas, validação das mensagens de commit no pipeline, percentual de cobertura, link da proposta, histórias não implementadas, as cinco histórias da apresentação. [Decisões: README voltado ao professor, com o guia do time em `docs/contribuindo.md`; histórias da apresentação: US1, US4, US7, US9 e US10.]

Resultado: aceito com ajustes — preenchi os nomes completos e o link da proposta; Docker conferido num banco vazio (seed automático, login dos três papéis, 309 testes no container).
README reorganizado para o professor: objetivo, link da proposta, integrantes, escopo com as dez histórias e as cinco da apresentação, tecnologias, estrutura do projeto, execução com e sem Docker, contas de teste, token (não se aplica, sem API), roteiro novo da US7, tabela das três recusas com o serviço, a política, a constante e os testes de cada uma, testes e cobertura com e sem Docker (100%, 309 testes). Guia de configuração do time movido sem alterações para `docs/contribuindo.md`. Comandos com uv conferidos num clone novo.

## 2026-12-08 — Pedro Lucas — validação final da infraestrutura e preparação para entrega (PL21)

Ferramenta: Cursor.

Prompt:
> Valide os critérios de aceite dessa task implementados no projeto: [Task] PL21 — Validação final da infraestrutura e preparação para entrega (US1–US10) [...] Clonar o repositório em uma pasta nova. Garantir que não existem imagens Docker previamente necessárias. Executar docker compose up. [...] Testar login dos três papéis. Executar a suíte de testes [...] com --shuffle. Conferir a cobertura superior a 95%. Executar o pre-commit. Conferir o pipeline no GitHub. Conferir os commits assinados. Conferir a documentação. [Decisão: pode remover o container, o volume e as imagens do Help Desk para subir do zero.]

Resultado: aceito com ajustes — um item do roteiro de aceite (colunas da US6) falhou porque o roteiro estava desatualizado em relação à tela da PA11; corrigi a conferência e os 35 itens passaram.
Clone novo do GitHub, Docker sem container, volume nem imagem do projeto, build sem cache: migrations e seed automáticos, login dos três papéis, roteiro de aceite com 35 de 35 itens no container. 309 testes em ordem normal, `--shuffle` e `--reverse`, cobertura de 100%, pre-commit passando, pipeline verde e 136 de 136 commits da `main` com assinatura Verified. Registro em `docs/validacao-pl21-entrega.md`.

## 2026-12-08 — Pedro Lucas — integração completa dos módulos (TEAM01)

Ferramenta: Cursor.

Prompt:
> Só como refinamento, caso precise implementar alguma coisa, analise a seguinte task e faça a validação/implementação: [Task] TEAM01 — Integração completa dos módulos (US1–US10) [...] Integrar as telas aos endpoints. Verificar o fluxo de autenticação. Validar as permissões dos três papéis. Conferir os fluxos de abertura e atendimento. Validar as três recusas oficiais. Corrigir problemas encontrados. Criar Pull Requests. Realizar revisão de código entre os integrantes.

Resultado: aceito como veio — nenhuma correção de código; a PA17 e a suíte já cobriam a integração de ponta a ponta.
Nenhuma alteração de código: a PA17 (PR #39) e a suíte já cobriam a integração. Conferidos o fluxo com três sessões e CSRF (`test_integracao_telas`), o fluxo US1→US4→US9→US10→US7 (`test_fluxo_completo`), a matriz de autorização (PL15), os roteiros do seed e os painéis com dados reais. Registro em `docs/revisao-team01-integracao.md`.

## 2026-12-09 — Pedro Arthur de Holanda Nery — ajustes visuais e de carregamento

Ferramenta: ChatGPT.

Prompt (resumo):
> Compactar o botão Iniciar atendimento, manter o número da ordem em uma linha e ajustar as animações de envio e abertura das telas. Preservar a sidebar durante o carregamento e permitir saída imediata.

Resultado: aceito com ajustes após testar no navegador. A tabela do técnico mantém o número inteiro e o botão compacto. Nos formulários, “IFPB João Pessoa” aparece em verde por três segundos. Na abertura das telas, três barras aparecem por dois segundos na área de conteúdo. O botão Sair envia o logout imediatamente.
