# PA17 — Integração das telas com o backend

Manter o frontend em templates Django, com autenticação por sessão e formulários POST com CSRF.

Validar um chamado com três sessões independentes. O solicitante abre e consulta o chamado, o coordenador o encontra na fila e atribui a ordem, o técnico inicia e conclui. Ao final, o solicitante vê a solução e o relatório do coordenador contabiliza a conclusão.

Reutilizar os testes específicos de cancelamento, recusa, filtros, login e autorização. Corrigir e testar o POST vazio na atribuição e na conclusão para que a tela exiba os erros obrigatórios e preserve o estado da ordem.
