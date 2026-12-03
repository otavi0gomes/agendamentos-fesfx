"""Gera o par de chaves VAPID da notificação push (uma vez só, ao ligar o push no servidor).

    python manage.py gerar_chaves_push

Cole as duas linhas no .env e reinicie o site. A chave privada é segredo: não vai para o git nem
para mensagens. Trocar as chaves depois faz todos os aparelhos precisarem ativar o push de novo.
"""
import base64

from django.core.management.base import BaseCommand


def _b64(dados):
    return base64.urlsafe_b64encode(dados).rstrip(b'=').decode()


def gerar():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    privada = ec.generate_private_key(ec.SECP256R1())
    numero = privada.private_numbers().private_value.to_bytes(32, 'big')
    publica = privada.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return _b64(publica), _b64(numero)


class Command(BaseCommand):
    help = 'Gera as chaves da notificação push para colar no .env'

    def handle(self, *args, **opcoes):
        publica, privada = gerar()
        self.stdout.write('Cole no .env (a privada é segredo) e reinicie o site:\n')
        self.stdout.write(f'WEBPUSH_CHAVE_PUBLICA={publica}')
        self.stdout.write(f'WEBPUSH_CHAVE_PRIVADA={privada}')
