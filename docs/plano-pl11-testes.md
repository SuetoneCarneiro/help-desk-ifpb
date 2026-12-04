# PL11 — Estrutura dos testes unitários e de integração (US1–US10)

> Plano gerado com apoio de IA (Cursor) em 28/11/2026, a partir do card PL11 do Trello, da seção 8 da especificação e da suíte existente.
> Responsável: Pedro Lucas. Situação da suíte nesta data: 148 testes, 100% de cobertura, `--shuffle` passando.

## 1. Decisão: organização por app, não uma pasta `tests/` única

O card sugere uma árvore `tests/unit/` + `tests/integration/` na raiz. O projeto já nasceu com a mesma separação, **dentro de cada app**, e essa convenção está no `CLAUDE.md`:

```
accounts/tests/
├── unit/           SimpleTestCase/TestCase: model, função, permissão
└── integration/    test Client: URL → view → model → banco
tickets/tests/
├── factories.py    criação de usuários, locais, tipos e chamados para os testes
├── unit/
└── integration/
```

| Por que manter | |
| --- | --- |
| Atende à seção 8 | A especificação aceita "tests/unit/ e tests/integration/, ou nomes de arquivo que deixem claro qual é qual". A separação está visível nas pastas. |
| Teste perto do código | Cada app é testado junto do que ele contém; o runner do Django descobre `*/tests/` sozinho. |
| Sem conflito com o trabalho em andamento | Mover 13 arquivos agora quebraria as branches abertas dos colegas e o histórico (`git blame`) dos testes. |

O que o card chama de arquivo vira **o lugar onde aquele tipo de teste mora** (seção 3).

## 2. Exigências e como a suíte cumpre

| Exigência (card PL11 / seção 8) | Como está |
| --- | --- |
| Unitários e de integração separados | Pastas `unit/` e `integration/` em `accounts` e `tickets` |
| Runner padrão do Django, sem pytest | `uv run manage.py test --shuffle`; nenhum import de pytest |
| `TestCase` / `SimpleTestCase` conforme necessário | `SimpleTestCase` quando não há banco (políticas, prazos, `is_*`, form de cancelamento); `TestCase` quando há (serviços, querysets, constraints, integração) |
| `APITestCase` | **Não se aplica hoje**: o front-end é em templates Django e não há DRF. Se uma API for criada, as três recusas precisam ser testadas também por ela (seção 8, "pelas duas portas") |
| Banco isolado | O runner cria um banco de teste próprio (SQLite em memória) e o descarta no fim; nenhum teste lê `db.sqlite3` nem o volume do Docker. Os dados vêm de `tickets/tests/factories.py` e dos `setUp` |
| Nenhum teste desabilitado | Nenhum `skip`, `skipIf`, `skipUnless` ou `expectedFailure` na suíte |
| Autorização confere resposta **e** banco | Os testes de 403/404/login conferem o status HTTP e que nada foi gravado (`..._e_nada_e_gravado`, `..._sem_gravar`) |

## 3. Onde fica cada tipo de teste (nomes do card → arquivos)

| Card | Arquivo(s) no projeto | O que testa |
| --- | --- | --- |
| `unit/test_models.py` | `accounts/tests/unit/test_models.py`, `tickets/tests/unit/test_models.py` | papéis, `__str__`, padrões, constraints do banco, querysets (`active`, `technician_load`, `overdue`, `queue`), prazos e `is_*` |
| `unit/test_validations.py` | `tickets/tests/unit/test_forms.py` | campos obrigatórios e valores aceitos dos formulários (abertura, cancelamento, filtros da fila, atribuição) |
| `unit/test_business_rules.py` | `tickets/tests/unit/test_services.py`, `tickets/tests/unit/test_policies.py`, `accounts/tests/unit/test_permissions.py` | "quando pode" (serviços e recusas) e "quem pode" (matriz papel × operação, `visible_to`, `role_required`) |
| `integration/test_auth.py` | `accounts/tests/integration/test_auth.py`, `accounts/tests/integration/test_frontend_layout.py` | login, logout, painel por papel, rota restrita (login/403/200) |
| `integration/test_tickets.py` | `tickets/tests/integration/test_open_ticket.py`, `test_consulta.py`, `test_cancel_ticket.py` | abrir, listar e detalhar, cancelar |
| `integration/test_assignment.py` | `tickets/tests/integration/test_queue.py`, `test_assign_ticket.py` | fila com filtros e atribuição (Recusa 1) |
| `integration/test_refusal.py` | `tickets/tests/integration/test_refuse_ticket.py` | recusa de chamado pelo coordenador (US5) |
| `integration/test_service_orders.py` | `tickets/tests/integration/test_orders.py`, `test_start_ticket.py`, `test_complete_ticket.py` e `test_fluxo_completo.py` | ordens do técnico, iniciar (Recusa 2), concluir (Recusa 3) e o fluxo de ponta a ponta |
| `integration/test_reports.py` | `tickets/tests/integration/test_overview.py` e `test_productivity.py` | visão geral com atrasados (US6) e produtividade (US7) |

Os nomes dos arquivos novos seguem o padrão já usado (`test_<ação>_ticket.py`).

## 4. Matriz US1–US10

Legenda: ✅ existe · 🟡 parcial (só uma camada) · ❌ falta (a funcionalidade ainda não existe).
"Caminho feliz" = a ação dá certo; "recusa" = o critério de aceitação que o sistema não pode deixar acontecer.

| História | Unitário | Integração | Caminho feliz | Recusa | Card que implementa |
| --- | --- | --- | --- | --- | --- |
| **US1** abrir chamado | ✅ | ✅ | ✅ | ✅ falta local/descrição; 4º ativo | SU04 |
| **US2** acompanhar os próprios | ✅ | ✅ | ✅ | ✅ chamado alheio = 404 | SU05 |
| **US3** cancelar | ✅ | ✅ | ✅ | ✅ status não permite; sem motivo | SU06 |
| **US4** fila e atribuição — **Recusa 1** | ✅ | ✅ | ✅ | ✅ técnico com 5 ordens | SU07 (revisão: PL12) |
| **US5** recusar chamado | ✅ | ✅ | ✅ | ✅ motivo vazio; status não permite | SU08 |
| **US6** visão geral e atrasados | ✅ | ✅ | ✅ | ✅ solicitante/técnico = 403; concluído fora do prazo não é atrasado | SU09 |
| **US7** produtividade por técnico | ✅ | ✅ | ✅ | ✅ solicitante/técnico = 403; datas invertidas | SU10 |
| **US8** ordens do técnico | ✅ | ✅ | ✅ | ✅ ordens de outro técnico não aparecem; coordenador/solicitante = 403 | SU11 |
| **US9** iniciar — **Recusa 2** | ✅ | ✅ | ✅ | ✅ ordem de outro técnico; mensagem completa; recusa antes do status | SU12 (revisão: PL13) |
| **US10** concluir — **Recusa 3** | ✅ | ✅ | ✅ | ✅ descrição < 20 caracteres; mensagem com a contagem; acentos e quebras de linha | SU13 (revisão: PL14) |

### Onde está cada teste que já existe

**US1 — abrir chamado**
- Unitário: `test_services.OpenTicketTests` — `test_abre_chamado_aberto_do_solicitante_com_data`, `test_recusa_o_quarto_chamado_ativo_sem_gravar`, `test_recusa_sem_local_tipo_ou_descricao_sem_gravar`, `test_chamados_encerrados_nao_contam_no_limite`; `test_forms.TicketOpenFormTests`.
- Integração: `test_open_ticket` — `test_envio_valido_cria_chamado_e_mostra_o_detalhe_com_confirmacao`, `test_sem_local_ou_descricao_mostra_erro_e_nao_grava`, `test_quarto_chamado_ativo_e_recusado_com_mensagem_e_nao_grava`, `test_coordenador_e_tecnico_recebem_403_e_nada_e_gravado`.

**US2 — acompanhar os próprios chamados**
- Unitário: `test_policies.VisibleToTests` (cada papel vê exatamente o seu conjunto; lista e detalhe concordam).
- Integração: `test_consulta` — `test_solicitante_ve_so_os_proprios_do_mais_novo_ao_mais_antigo`, `test_quem_pode_ver_recebe_200_e_os_outros_404`, `test_chamado_inexistente_e_alheio_tem_a_mesma_resposta`.

**US3 — cancelar**
- Unitário: `test_services.CancelTicketTests` — `test_cancela_aberto_e_atribuido_com_data_e_motivo`, `test_recusa_status_que_nao_permitem_cancelar_sem_gravar`, `test_recusa_sem_motivo_sem_gravar`; `test_models.TicketIsCancellableTests`; `test_forms.TicketCancelFormTests`.
- Integração: `test_cancel_ticket` — `test_dono_cancela_e_volta_ao_detalhe_com_confirmacao_e_motivo`, `test_status_que_nao_permite_volta_com_erro_e_nao_grava`, `test_chamado_de_outro_solicitante_ou_inexistente_da_404`.

**US4 — fila e atribuição (Recusa 1)**
- Unitário: `test_services.AssignTicketTests` — `test_atribui_com_tecnico_prioridade_data_e_prazo_pela_prioridade`, **`test_recusa_1_tecnico_com_5_ordens_atribuidas_ou_em_andamento`**, `test_tecnico_com_4_ordens_ainda_recebe_a_quinta`, `test_concluidos_cancelados_e_recusados_nao_contam_na_carga`; `test_models.TicketQueueTests`; `test_forms.TicketQueueFilterFormTests` e `TicketAssignFormTests`.
- Integração: `test_queue` (filtros, ordem, paginação, 403); `test_assign_ticket` — `test_coordenador_atribui_e_volta_para_a_fila`, **`test_recusa_1_tecnico_com_5_ordens_mostra_a_mensagem_e_nao_grava`**.

**US5 — recusar chamado**
- Unitário: `test_services.RefuseTicketTests` — `test_recusa_aberto_e_atribuido_com_data_e_motivo`, `test_recusa_sem_motivo_sem_gravar`, `test_rejeita_status_que_nao_permitem_recusar_sem_gravar`, `test_quem_nao_e_coordenador_recebe_acesso_negado_sem_gravar`, `test_instancia_velha_e_reconferida_no_banco`; `test_models.TicketIsRefusableTests`; `test_forms.TicketRefuseFormTests`.
- Integração: `test_refuse_ticket` — `test_coordenador_recusa_e_volta_ao_detalhe_com_confirmacao_e_motivo`, `test_sem_motivo_volta_com_erro_e_nao_grava`, `test_status_que_nao_permite_volta_com_erro_e_nao_grava`, `test_solicitante_e_tecnico_recebem_403_sem_gravar`, `test_solicitante_ve_data_e_motivo_no_detalhe_do_proprio_chamado`.

**US8 — ordens do técnico**
- Unitário: `test_models.ForTechnicianQueueTests.test_so_pendentes_por_prioridade_e_depois_prazo`.
- Integração: `test_orders` — `test_tecnico_ve_so_as_proprias_pendentes_por_prioridade_e_prazo`, `test_coordenador_e_solicitante_recebem_403`, `test_menu_e_painel_do_tecnico`.

**US9 — iniciar (Recusa 2)** — testes mínimos da SU12; revisão e complemento no PL13
- Política: `test_policies.PoliticasPorChamadoTests` (`can_start_ticket` libera só o técnico designado).
- Unitário: `test_services.StartTicketTests` — `test_tecnico_designado_inicia_com_data`, **`test_recusa_2_outro_tecnico_nao_inicia_e_nada_e_gravado`** (mensagem completa, `RECUSA_2` em `factories.py`), **`test_recusa_2_vem_antes_do_status_e_nao_revela_a_situacao_da_ordem`** (PL13), `test_coordenador_e_solicitante_nao_iniciam`, `test_so_ordem_atribuida_pode_ser_iniciada`, `test_instancia_velha_e_reconferida_no_banco`; `test_models.TicketIsStartableAndCompletableTests`.
- Integração: `test_start_ticket` — `test_tecnico_designado_inicia_pela_lista_e_volta_para_ela`, **`test_recusa_2_outro_tecnico_recebe_404_e_a_ordem_nao_muda`**, **`test_recusa_2_outro_tecnico_nao_ve_a_ordem_nem_o_botao_de_iniciar`** (PL13), `test_coordenador_e_solicitante_recebem_403_sem_gravar`; `IniciarComCsrfTests` (o botão envia o token CSRF).
- Roteiro do seed: `test_seed_demo` — `test_recusa_2_bruno_tenta_iniciar_a_ordem_da_carla`, `test_bruno_inicia_a_propria_ordem_do_roteiro` (PL13).
- Conferido quebrando a regra de propósito: liberar qualquer técnico (7 falhas) e conferir o status antes da permissão (3 falhas).

**US10 — concluir (Recusa 3)** — testes mínimos da SU13; revisão e complemento no PL14
- Política: `test_policies.PoliticasPorChamadoTests` (`can_complete_ticket` libera só o técnico designado).
- Unitário: `test_services.CompleteTicketTests` — `test_exatamente_20_caracteres_conclui_com_data_e_descricao`, **`test_recusa_3_descricao_curta_nao_conclui_e_nada_e_gravado`** (19, 19 com espaços nas pontas, só espaços, vazia, nula; mensagem completa com a contagem, `RECUSA_3` em `factories.py`), `test_acentos_contam_como_caractere_e_nao_como_byte`, `test_quebra_de_linha_conta_um_caractere_e_fica_na_descricao`, `test_quebra_de_linha_do_navegador_conta_um_caractere`, `test_acento_decomposto_conta_um_caractere`, `test_permissao_vem_antes_da_descricao` (PL14), `test_outro_tecnico_coordenador_e_solicitante_nao_concluem`, `test_so_ordem_em_andamento_pode_ser_concluida`; `test_forms.TicketCompleteFormTests`.
- Integração: `test_complete_ticket` — `test_conclui_com_20_caracteres_e_volta_para_minhas_ordens`, **`test_recusa_3_com_19_caracteres_mantem_o_texto_e_nao_grava`**, **`test_recusa_3_quebra_de_linha_enviada_pelo_navegador_conta_uma_vez`** e `test_descricao_em_mais_de_uma_linha_conclui_e_guarda_as_quebras` (PL14), `test_outro_tecnico_recebe_404_sem_gravar`; `test_fluxo_completo` (US1 → US4 → US9 → US10 → US7).
- Roteiro do seed: `test_seed_demo.test_recusa_3_bruno_conclui_com_descricao_curta_e_depois_completa` (PL14).
- Correção feita no PL14: o `<textarea>` envia a quebra de linha como `\r\n`, e o texto colado pode vir com o acento decomposto (NFD); os dois contavam 2 caracteres e deixavam passar descrições com 19. O `complete_ticket` agora normaliza o texto (NFC e `\n`) antes de contar.
- Conferido quebrando a regra de propósito: exigir 21 (9 falhas), não tirar os espaços das pontas (4), contar bytes (1) e conferir a descrição antes da permissão (3).

**Política dos outros papéis**
- `test_policies.PoliticasPorPapelTests`: `can_refuse_ticket`, `can_view_all_tickets` e `can_view_reports` liberam só o coordenador.

**US6 — visão geral e atrasados**
- Unitário: `test_models.TicketQuerySetTests.test_overdue_traz_so_ordens_em_atendimento_com_prazo_vencido`, `TicketIsOverdueTests`; `test_forms.TicketOverviewFilterFormTests`.
- Integração: `test_consulta.DetalheTests.test_indica_atraso`; `test_overview` — `test_coordenador_ve_todos_os_chamados_do_mais_novo_ao_mais_antigo`, `test_atrasados_sao_so_as_ordens_em_atendimento_com_prazo_vencido`, `test_filtros_combinados`, `test_solicitante_e_tecnico_recebem_403`.

**US7 — produtividade por técnico**
- Unitário: `test_services.ProductivityReportTests` — `test_indicadores_de_cada_tecnico_conferidos_a_mao`, `test_bordas_do_periodo_inicio_e_fim_inclusive`, `test_usa_o_horario_local_para_o_dia_final`, `test_so_ordens_concluidas_contam`, `test_solicitante_e_tecnico_recebem_acesso_negado`; `test_forms.ProductivityReportFormTests`; `test_templatetags.DurationFilterTests`.
- Integração: `test_productivity` — `test_sem_datas_mostra_os_ultimos_30_dias`, `test_periodo_escolhido_com_indicadores_formatados`, `test_datas_invertidas_ou_invalidas_mostram_erro_sem_tabela`, `test_solicitante_e_tecnico_recebem_403`.

**Transversal — autenticação e papéis**
- `accounts/tests/unit/test_permissions.py` e `accounts/tests/integration/test_auth.py`.

**Transversal — autorização e integridade (PL15)**
- `tickets/tests/integration/test_autorizacao.py` — `MatrizDeAutorizacaoTests`: as 16 combinações de rota e método × 6 atores (anônimo, dono, outro solicitante, coordenador, técnico designado, outro técnico). Cada caso confere a resposta (login com `?next=`, 200, 302, 403 ou 404) e compara o banco de chamados antes e depois: nenhuma tentativa negada grava nada, e o ator autorizado grava (controle de que o cenário está certo).
- `test_toda_rota_do_sistema_esta_na_matriz`: rota nova sem linha na matriz quebra o teste. Ficam fora só `accounts:login` e `accounts:logout`, públicas de propósito.
- `test_admin_do_django_nao_abre_para_nenhum_papel`: nenhum dos papéis é `is_staff`.
- Não há API (as telas usam templates Django); as rotas da matriz são as únicas portas de entrada.
- Conferido quebrando a proteção de propósito: detalhe sem login (1 falha), atribuição para qualquer papel (7), iniciar sem `visible_to` (1) e "Minhas ordens" para solicitante (2). Liberar o relatório de produtividade para o técnico só na view continua barrado pelo serviço (`ensure(can_view_reports)`), como manda a regra de conferir nas duas camadas.

## 5. Checklist para os testes que faltam

Cada card que implementar uma história ainda aberta entra com os testes no mesmo PR (`CLAUDE.md`). Para as recusas oficiais, o mínimo é:

| Recusa | Unitário (`test_services.py`) | Integração (`test_<ação>_ticket.py`) |
| --- | --- | --- |
| **Recusa 2** (US9) | técnico designado inicia; outro técnico recebe `PermissionDenied` e nada é gravado; status que não permite iniciar | técnico designado inicia (redirect + status `EM_ANDAMENTO` no banco); outro técnico recebe **404** (não enxerga a ordem) e o status não muda; solicitante/coordenador recebem 403 |
| **Recusa 3** (US10) | conclui com 20 caracteres; recusa com 19 e com só espaços, sem gravar | conclusão válida grava `resolution` e `completed_at`; descrição curta volta com a mensagem e o status continua `EM_ANDAMENTO` |

E, para qualquer história:

- [ ] caminho feliz e caminho recusado, nas duas camadas;
- [ ] teste de autorização confere a resposta **e** o banco;
- [ ] chamado que o usuário não enxerga → 404; papel que não pode → 403;
- [ ] dados criados no próprio teste (`factories.py` / `setUp`), nunca do banco de desenvolvimento;
- [ ] nada de `skip` / `expectedFailure`;
- [ ] passa com `--shuffle` e mantém a cobertura ≥ 95%.

Os testes da Recusa 2 e da Recusa 3 foram revisados e complementados pelo Pedro Lucas no PL13 e no PL14 (mesmo papel do PL12 para a Recusa 1).
