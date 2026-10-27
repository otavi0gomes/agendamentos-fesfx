"""Liga os computadores dos ambientes com aula reservada nos próximos minutos (Wake-on-LAN).

Só funciona com o servidor dentro da rede da escola. Com o site publicado fora dela, use
o programa scripts/ligar_computadores.py num computador da escola (docs/LIGAR_COMPUTADORES.md).
Rode a cada 5 minutos (Agendador de Tarefas do Windows ou cron).
"""
from django.core.management.base import BaseCommand

from ...config import regras
from ...services import wol


class Command(BaseCommand):
    help = 'Liga os computadores dos ambientes com aula reservada nos próximos minutos (Wake-on-LAN)'

    def add_arguments(self, parser):
        parser.add_argument('--broadcast', default='255.255.255.255',
                            help='Endereço de broadcast da rede (padrão 255.255.255.255)')
        parser.add_argument('--porta', type=int, default=9)
        parser.add_argument('--mostrar', action='store_true', help='Só mostra o que ligaria, sem mandar o sinal')

    def handle(self, *args, **opcoes):
        if not regras().ligar_computadores:
            self.stdout.write('Desligado em Configurações → Regras ("Ligar os computadores antes da aula").')
            return
        itens = wol.para_ligar()
        if not itens:
            self.stdout.write('Nenhuma aula reservada começando nos próximos minutos.')
            return
        for item in itens:
            if opcoes['mostrar']:
                enviados = len(item['macs'])
            else:
                enviados = wol.enviar(item['macs'], opcoes['broadcast'], opcoes['porta'])
            acao = 'Ligaria' if opcoes['mostrar'] else 'Sinal enviado a'
            self.stdout.write(f"{acao} {enviados} computador(es) do {item['nome']} (aula às {item['inicio']}).")
