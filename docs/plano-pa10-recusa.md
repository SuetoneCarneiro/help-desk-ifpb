# PA10 — Interface de recusa (US5)

Reutilizar o botão condicionado a can_refuse e o modal da SU08 no detalhe.
Explicar a consequência da recusa e pedir o motivo obrigatório antes do POST.
Manter a confirmação, o status, a data e a justificativa no detalhe.
Validar com o Django Client o caso em que a ordem muda de status após abrir
o modal, incluindo a mensagem ao coordenador e o estado final no banco.
