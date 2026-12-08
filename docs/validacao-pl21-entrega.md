# PL21 — Validação final da infraestrutura e preparação para entrega (US1–US10)

> Validação feita com apoio de IA (Cursor) em 08/12/2026, a partir do card PL21 do Trello. Responsável: Pedro Lucas.
> Versão validada: `main` em `3d3a63f` (merge do PR #39). A documentação foi conferida na branch do PR #40 (PL18), que ainda não estava na `main` nesta data.

## 1. Resultado

**Todos os critérios de conclusão foram cumpridos.**

| Critério de conclusão | Resultado |
| --- | --- |
| O sistema sobe em ambiente limpo | ✅ |
| Todas as funcionalidades principais estão disponíveis | ✅ 35 de 35 itens do roteiro de aceite |
| Os testes passam | ✅ 309 testes, em ordem normal, aleatória e invertida |
| A cobertura está acima de 95% | ✅ 100% |
| O pipeline está verde | ✅ |
| Os commits dos três integrantes possuem assinatura Verified | ✅ 136 de 136 na `main` |

Ambiente: Windows 11, Docker 28.5.1, Docker Compose 2.40, uv 0.13.9, Git 2.49.

## 2. Ambiente limpo

1. Clone novo a partir do GitHub, numa pasta temporária:

   ```bash
   git clone https://github.com/SuetoneCarneiro/help-desk-ifpb.git
   ```

2. Remoção de tudo o que o projeto tinha no Docker local: container `helpdesk-ifpb-web`, volume `helpdesk-ifpb-dados` (`docker compose down -v`) e imagem `helpdesk-ifpb`. A imagem base `ghcr.io/astral-sh/uv:python3.13-trixie-slim` não estava na máquina.
3. Build sem cache, baixando a imagem base do registro público, e subida:

   ```bash
   docker compose build --no-cache --pull
   docker compose up -d
   ```

O projeto não depende de nenhuma imagem previamente construída: o `docker-compose.yml` constrói a imagem a partir do `Dockerfile`, que parte de uma imagem pública e instala as dependências pelo `uv.lock` (`uv sync --locked`).

## 3. Serviços e dados iniciais

| Serviço | Container | Porta | Situação |
| --- | --- | --- | --- |
| Django | `helpdesk-ifpb-web` | 8000 | `running` |

Log da subida: todas as migrations aplicadas num banco vazio, o comando `seed` executado sozinho ("Dados iniciais prontos.") e a lista dos chamados dos roteiros (Recusa 1, Recusa 2, Recusa 3, início pela US9 e cancelamento pela US3).

## 4. Login dos três papéis e telas principais

Feito pelo servidor rodando no container, com o formulário de login (CSRF incluído) e a senha `helpdesk123`.

| Conta | Login | Telas do papel | Tela de outro papel |
| --- | --- | --- | --- |
| `solicitante` | ✅ | painel, Meus chamados e Novo chamado: 200 | Fila: 403 |
| `coordenador` | ✅ | painel, Fila, Todos os chamados e Produtividade: 200 | Minhas ordens: 403 |
| `tecnico` | ✅ | painel e Minhas ordens: 200 | Todos os chamados: 403 |
| sem login | — | — | Fila: redireciona para `/entrar/?next=/fila/` |

## 5. Funcionalidades principais

O roteiro de aceite da TEAM02 ([`revisao-team02-historias.md`](revisao-team02-historias.md)) rodou dentro do container novo, com um banco temporário, sem alterar os dados da demonstração: **35 de 35 itens**, com os 28 critérios das dez histórias, as três recusas oficiais e as 7 restrições por papel.

Na primeira execução, o item "mostra status, técnico e prazo" (US6) falhou por causa do roteiro: ele procurava `<th>Status</th>`, e a PA11 passou a usar `<th scope="col">` por acessibilidade. As colunas estavam na tela; a conferência foi corrigida e o item passou.

## 6. Testes, cobertura e pre-commit

No clone novo, com `uv sync --locked`:

| Comando | Resultado |
| --- | --- |
| `uv run manage.py test` | 309 testes, OK |
| `uv run manage.py test --shuffle` | 309 testes, OK |
| `uv run manage.py test --reverse` | 309 testes, OK |
| `uv run coverage run manage.py test --shuffle` e `uv run coverage report` | 100% (734 linhas, mínimo 95%) |
| `uv run pre-commit run --all-files` | todos os hooks `Passed` |
| `docker compose exec web python manage.py test --shuffle` | 309 testes, OK |

## 7. Pipeline no GitHub

- Últimos cinco pushes na `main` (merges dos PRs #35 a #39): `success`.
- PR #40 (PL18): os dois jobs, "Esteira, testes e cobertura" e "Mensagens de commit (Conventional Commits)", passando.

## 8. Commits assinados

Consulta à API do GitHub (`repos/SuetoneCarneiro/help-desk-ifpb/commits?sha=main`), campo `verification` de cada commit:

| Integrante | Commits | Merges | Verified |
| --- | --- | --- | --- |
| Pedro Arthur (`Pedr04rthur`) | 35 | 3 | 38 de 38 |
| Suetone (`SuetoneCarneiro`) | 25 | 36 | 61 de 61 |
| Pedro Lucas (`pedrolucasi`) | 23 | 14 | 37 de 37 |
| **Total** | | | **136 de 136** |

Os dois commits do PR #40 também estão Verified.

## 9. Documentação

O README do PR #40 contém os itens exigidos pela PL18: nome e objetivo, integrantes, tecnologias, estrutura, Docker e porta, dados iniciais, testes, cobertura e percentual, contas dos três papéis, token (não se aplica, sem API), as três recusas e onde estão implementadas, validação das mensagens de commit, link da proposta, histórias não implementadas (nenhuma) e as cinco histórias da apresentação. Os links internos apontam para arquivos que existem. Os comandos com uv e com Docker foram conferidos neste card.

## 10. Pendências

- Merge do PR #40 (PL18) para o README completo chegar à `main`.
