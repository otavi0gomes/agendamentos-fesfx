"""Regras de identificação: usuários comuns são identificados só pelo e-mail.

O Django exige um nome de usuário único; para quem não é administrador ele é
preenchido automaticamente com o e-mail e nunca é pedido nem mostrado.
"""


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


def separar_nome(nome_completo):
    """'Ana Maria Souza' -> ('Ana', 'Maria Souza')"""
    partes = (nome_completo or '').split(maxsplit=1)
    if not partes:
        return '', ''
    return partes[0], (partes[1] if len(partes) > 1 else '')
