# Acesso e permissões

## Quem pode fazer o quê

| Perfil | Como obter | Pode |
|---|---|---|
| **Usuário registrado** | Cria a conta em `/registrar/` só com nome, e-mail e senha | Entrar, ver a disponibilidade dos ambientes, editar o próprio perfil |
| **Professor** | Coordenação adiciona a conta ao grupo **Professores** no admin | Tudo acima + criar, editar e excluir as próprias reservas. Vê **só as próprias** reservas; na Disponibilidade, as de outras pessoas aparecem apenas como "Reservado" |
| **Coordenação** (`is_staff`) | Marcada como "Membro da equipe" no admin | Ver as reservas de todos pelo seletor "Meus \| Todos" (abre em "Meus"), editar/excluir qualquer reserva, acessar o admin (em **Administração**, no menu do usuário, no canto superior direito) |
| **Administrador** (`is_superuser`) | `python manage.py createsuperuser` | Tudo + abrir as telas já em "Todos", criar reservas recorrentes (diárias ou semanais) e alterar uma reserva clicando nela na grade de Disponibilidade |

Uma conta nova **não agenda** até ser liberada. A tela inicial explica isso para o usuário.

### Liberar um professor

1. Entre com uma conta da coordenação e abra **Administração** no menu do usuário (ou acesse `/admin/`).
2. **Usuários** → escolha a pessoa.
3. Em **Grupos**, adicione **Professores** e salve.

Na migração para a versão 2.0, quem já era professor pela regra antiga (`is_staff`) foi colocado no grupo automaticamente.

## Identificação e login

- Usuários comuns (professores, coordenação, contas aguardando liberação) **não têm nome de usuário**: são identificados pelo **e-mail**. O cadastro pede só nome, e-mail e senha.
- `/login/` com **e-mail e senha** (sem diferenciar maiúsculas).
- Só o **administrador** (superusuário) tem nome de usuário: pode entrar com ele ou com o e-mail. Um nome de usuário digitado por quem não é administrador é recusado.
- Internamente o Django exige um nome de usuário único; para usuários comuns ele é preenchido automaticamente com o e-mail e acompanha o e-mail quando ele muda no perfil. A migração 0012 converteu as contas que já existiam.
- Depois de **5 tentativas erradas** (`LOGIN_MAX_TENTATIVAS`), o login daquele usuário fica bloqueado por **15 minutos** (`LOGIN_BLOQUEIO_MINUTOS`), nesse navegador/IP.
- O bloqueio fica no cache em memória do processo. Com vários processos em produção, troque `CACHES` por um cache compartilhado (Redis ou banco).

## Recuperação de senha

`/senha/recuperar/` envia um link por e-mail para criar uma nova senha.

- Em desenvolvimento, o e-mail aparece no **terminal** do `runserver` (backend de console).
- Em produção, configure o SMTP no `.env` (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`).

## Perfil

Em `/perfil/` o usuário altera o **nome** e o **e-mail** (validado e único; é o que ele usa para entrar) e a própria senha.

## Segurança

- Senhas com hash PBKDF2 (padrão do Django) e validadores de força.
- Token CSRF em todos os formulários; logout só por POST.
- O redirecionamento `?next=` após o login só aceita endereços do próprio site.
- Textos digitados pelos usuários são escapados nas páginas, no calendário e no PDF.
- Em produção (`core.settings.prod`): HTTPS obrigatório, cookies seguros, HSTS e `X-Frame-Options: DENY`.
