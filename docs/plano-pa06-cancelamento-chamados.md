# PA06 — Interface de cancelamento de chamados (US3)

Responsável: Pedro Arthur de Holanda Nery.

- Usar a ação do detalhe condicionada a can_cancel.
- Reutilizar o modal da PA01 com o identificador cancelar-chamado.
- Explicar a consequência do cancelamento antes da confirmação.
- Renderizar o campo obrigatório reason de TicketCancelForm.
- Enviar POST com CSRF para tickets:cancel.
- Exibir a resposta do serviço pelo sistema de mensagens no detalhe.
- Conferir data e motivo no detalhe e status atualizado em Meus chamados.
- Testar a integração do modal com o detalhe e o percurso até a listagem.
