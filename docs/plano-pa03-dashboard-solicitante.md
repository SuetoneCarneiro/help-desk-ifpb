# PA03 — Dashboard do solicitante

Responsável: Pedro Arthur de Holanda Nery.

## Objetivo

Permitir que o solicitante veja um resumo dos próprios chamados e acesse
a abertura, a listagem e o detalhe de cada solicitação.

## Decisões

- Manter accounts:home como entrada do painel autenticado.
- Consultar Ticket.objects.visible_to(request.user) para o solicitante.
- Calcular total, abertos, em andamento e concluídos em uma agregação.
- Contar cada indicador pelo status exato. O total considera todos os status.
- Mostrar os cinco chamados mais recentes por data de abertura, com
  desempate pelo identificador.
- Reutilizar a navegação, os botões, a tabela e o indicador de status da PA01.
- Usar o detalhe existente para acompanhamento e cancelamento permitido.
- Preservar o painel do coordenador e o painel do técnico.

## Validação

Testar indicadores com todos os status, isolamento entre solicitantes,
ordenação e limite dos recentes, estado vazio e links de navegação.
