# Histórico de versões

O projeto segue [versionamento semântico](https://semver.org/lang/pt-BR/):
`MAIOR.MENOR.CORREÇÃO`. Cada versão tem uma tag no git (`git tag` lista todas).

## [Não lançado]

### Removido
- `temp.html`, `output.log` e o `ANALISE_PROJETO.md` desatualizado.
- `criar_usuario_teste.py` com senha fixa, substituído pelo comando
  `python manage.py criar_usuario_teste` (gera senha aleatória).

### Alterado
- `requirements.txt` com versões fixas.
- Documentação movida para `docs/`.

## [1.0.0] - 2026-10-19

Primeira versão sob controle de versão, já com as correções de LOGIN_URL,
recorrência por quantidade de dias, fuso horário, XSS e mensagens de erro do registro.
