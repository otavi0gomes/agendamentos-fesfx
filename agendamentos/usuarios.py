"""Regras de identificação: usuários comuns são identificados só pelo e-mail.

O Django exige um nome de usuário único; para quem não é administrador ele é
preenchido automaticamente com o e-mail e nunca é pedido nem mostrado.
"""


# E-mail provisório de quem foi cadastrado só com o nome (comando importar_professores): não recebe nada
DOMINIO_PROVISORIO = 'email-pendente.invalid'


def normalizar_email(email):
    return (email or '').strip().lower()


def sincronizar_username(usuario):
    """Mantém o nome de usuário interno igual ao e-mail (exceto para administradores)"""
    if not usuario.is_superuser and usuario.email:
        usuario.email = normalizar_email(usuario.email)
        usuario.username = usuario.email
    return usuario


def nome_exibicao(usuario):
    return usuario.get_full_name() or usuario.first_name or usuario.email or usuario.username


def primeiro_nome(usuario):
    """Só o primeiro nome, para a saudação ("Ana"); sem nome cadastrado, a parte do e-mail antes do @"""
    nome = (usuario.first_name or usuario.get_full_name() or '').split()
    if nome:
        return nome[0]
    return (usuario.email or usuario.username).split('@')[0]


def saudacao(agora=None):
    """Bom dia (5h às 11h59), Boa tarde (12h às 17h59) ou Boa noite, pela hora local"""
    from django.utils import timezone
    hora = timezone.localtime(agora).hour
    if 5 <= hora < 12:
        return 'Bom dia'
    if 12 <= hora < 18:
        return 'Boa tarde'
    return 'Boa noite'


def separar_nome(nome_completo):
    """'Ana Maria Souza' -> ('Ana', 'Maria Souza')"""
    partes = (nome_completo or '').split(maxsplit=1)
    if not partes:
        return '', ''
    return partes[0], (partes[1] if len(partes) > 1 else '')
