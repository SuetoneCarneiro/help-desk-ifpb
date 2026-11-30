# PL16 — Validação da suíte com execução aleatória (US1–US10)

> Auditoria feita com apoio de IA (Cursor) em 29/11/2026, a partir do card PL16 do Trello.
> Responsável: Pedro Lucas. Situação da suíte nesta data: 171 testes (US1–US4, permissões, login e dados iniciais da PL17), 100% de cobertura.

## 1. Resultado

Nenhum teste depende da ordem de execução nem de dados criados por outro teste. Não houve nada a corrigir.

| Execução | Comando | Resultado |
| --- | --- | --- |
| Ordem normal | `uv run manage.py test` | 171 OK |
| Ordem invertida | `uv run manage.py test --reverse` | 171 OK |
| Aleatória, semente fixa | `uv run manage.py test --shuffle 1` | 171 OK |
| Aleatória, semente fixa | `uv run manage.py test --shuffle 20261209` | 171 OK |
| Aleatória, semente sorteada | `uv run manage.py test --shuffle` (sorteou `5641654344`) | 171 OK |
| Cada teste sozinho | os 171 rodados um a um, cada um só com o `setUpTestData` da própria classe | 171 OK |

A última linha é a prova mais forte do critério "nenhum teste depende da execução anterior": um teste que só passasse porque outro rodou antes falharia sozinho. O `--shuffle` sozinho pode não sortear a ordem que revela o problema; a ordem invertida, somada à normal, garante que cada par de testes rodou nas duas ordens.

## 2. O que foi verificado no código

| Risco | Situação na suíte |
| --- | --- |
| Dados de um teste vazando para outro | Todos os testes que usam banco são `TestCase`: cada teste roda numa transação desfeita no fim. Não há `TransactionTestCase` nem `LiveServerTestCase`. |
| Objetos de `setUpTestData` alterados por um teste | O Django entrega uma cópia por teste; alterar `self.chamado` num teste não afeta o próximo. As alterações em `setUpTestData` (ex.: `cls.ana.save()` em `test_queue.py`) acontecem antes de qualquer teste. |
| Estado no nível do módulo | Só constantes (URLs, mensagens, senha de teste) e os usuários **não salvos** de `tickets/tests/unit/test_policies.py`, que os testes só leem (papel e id). |
| Configuração global alterada | Nenhum teste muda `settings`, cache ou faz `mock.patch` sem desfazer. |
| Id fixo | Os ids "inexistentes" (`999`, `99999`) não dependem de quantos registros outros testes criaram: o banco é desfeito a cada teste. |
| Horário | As datas dos testes da fila ficam longe dos limites dos filtros (24h, 3 dias, 7 dias), e os prazos são comparados com folga de minutos ou horas. |
| Banco de teste | SQLite em memória, criado do zero a cada execução (verificado na PL11). |

## 3. O que passa a valer na esteira

| Onde | O que roda |
| --- | --- |
| pre-commit (`cobertura-testes`) | `coverage run manage.py test --shuffle`, com uma semente nova a cada commit |
| CI, passo "Testes Django com cobertura" | o mesmo, com outra semente a cada push |
| CI, passo "Testes em ordem invertida" | `manage.py test --reverse` (novo na PL16) |

Se uma execução aleatória falhar, a semente aparece no log como `Used shuffle seed: <número>`. Para reproduzir exatamente a mesma ordem: `uv run manage.py test --shuffle <número>`.

## 4. Regras para os testes da US5–US10

- Preparar os dados no próprio teste ou no `setUpTestData` da classe, com as funções de `tickets/tests/factories.py`. Nunca contar com um chamado criado por outro teste.
- Não criar registros no banco no nível do módulo nem em `setUpClass`.
- Objeto no nível do módulo só se for constante ou instância não salva usada só para leitura.
- Para datas, usar `timezone.now()` com folga em relação ao limite testado, ou gravar a data explícita (`.update(created_at=...)`).
- Rodar `uv run manage.py test --shuffle` e `uv run manage.py test --reverse` antes de abrir o PR.
