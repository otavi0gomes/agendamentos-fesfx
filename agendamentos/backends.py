from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailOuUsuarioBackend(ModelBackend):
    """Login pelo e-mail para todos; pelo nome de usuário, só para o administrador.

    Usuários comuns não têm nome de usuário próprio: internamente o campo
    username guarda o e-mail (ver agendamentos.usuarios).
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        Usuario = get_user_model()
        if username is None:
            username = kwargs.get(Usuario.USERNAME_FIELD)
        if not username or password is None:
            return None

        termo = username.strip()
        if '@' in termo:
            candidatos = Usuario._default_manager.filter(email__iexact=termo)
        else:
            candidatos = Usuario._default_manager.filter(username=termo, is_superuser=True)

        for usuario in candidatos:
            if usuario.check_password(password) and self.user_can_authenticate(usuario):
                return usuario
        # Mesmo custo de tempo quando ninguém confere, para não revelar quais contas existem
        Usuario().set_password(password)
        return None
