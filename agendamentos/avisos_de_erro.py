"""E-mail ao administrador quando o site dá erro (configurado no LOGGING de core/settings/prod.py).

Igual ao aviso do próprio Django (AdminEmailHandler, sem senhas nem dados da sessão), com duas diferenças:
- sem ADMINS no .env, o e-mail vai para os administradores ativos do sistema (antes, ninguém recebia);
- o mesmo erro (mesmo tipo, no mesmo lugar do código) só é avisado de novo depois de 30 minutos,
  para um problema que se repete a cada página não lotar a caixa de e-mail.
"""
import hashlib

from django.utils.log import AdminEmailHandler

MINUTOS_ENTRE_AVISOS = 30


def chave_do_erro(record):
    """O que identifica "o mesmo erro": o tipo da exceção e o lugar onde ela aconteceu (ou a mensagem)"""
    if record.exc_info and record.exc_info[1] is not None:
        tipo, _, rastro = record.exc_info
        while rastro is not None and rastro.tb_next is not None:
            rastro = rastro.tb_next
        lugar = f'{rastro.tb_frame.f_code.co_filename}:{rastro.tb_lineno}' if rastro else ''
        texto = f'{tipo.__name__}|{lugar}'
    else:
        texto = f'{record.name}|{record.getMessage()[:200]}'
    return hashlib.sha256(texto.encode()).hexdigest()[:32]


def destinatarios():
    """ADMINS do .env ou, sem ele, os administradores ativos com e-mail"""
    from django.conf import settings
    if settings.ADMINS:
        return [email for _, email in settings.ADMINS] if isinstance(settings.ADMINS[0], (list, tuple)) \
            else list(settings.ADMINS)
    try:
        from django.contrib.auth.models import User
        return list(User.objects.filter(is_active=True, is_superuser=True).exclude(email='')
                    .values_list('email', flat=True))
    except Exception:  # noqa: BLE001 - com o banco fora do ar não há como saber; o erro fica no log
        return []


class AvisoDeErroHandler(AdminEmailHandler):
    def emit(self, record):
        try:
            from django.core.cache import cache
            if not cache.add(f'erro-avisado:{chave_do_erro(record)}', 1, MINUTOS_ENTRE_AVISOS * 60):
                return  # já avisado há pouco
        except Exception:  # noqa: BLE001 - sem cache, avisa assim mesmo
            pass
        super().emit(record)

    def send_mail(self, subject, message, *args, **kwargs):
        from django.conf import settings
        from django.core.mail import EmailMultiAlternatives
        destinos = destinatarios()
        if not destinos:
            return
        mensagem = EmailMultiAlternatives(f'{settings.EMAIL_SUBJECT_PREFIX}{subject}', message,
                                          settings.SERVER_EMAIL, destinos, connection=self.connection())
        if kwargs.get('html_message'):
            mensagem.attach_alternative(kwargs['html_message'], 'text/html')
        mensagem.send(fail_silently=True)

