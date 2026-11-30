# PA02 — Tela de autenticação

Responsável: Pedro Arthur de Holanda Nery.

## Implementação

- Construir a tela pública de login sobre o layout da PA01.
- Usar os componentes compartilhados de campo e alerta.
- Enviar username, password, next e o token CSRF para accounts:login.
- Exibir erros de campo e a mensagem de credenciais inválidas do Django.
- Usar accounts:home como destino padrão. O painel apresenta o conteúdo
  correspondente ao papel cadastrado na conta.
- Preservar o retorno à página protegida solicitada antes do login.
- Usar o logout por POST disponível no menu autenticado.

## Validação

Conferir o fluxo entrar → painel → sair para os três papéis, a mensagem
visível de login inválido e o retorno à página de origem. Rodar a suíte
Django com --shuffle, medir a cobertura e conferir o login no navegador.
