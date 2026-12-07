"""Sugestões de problema e de solução por equipamento, para o "Registrar atendimento" (como a lista do AppSheet,
mas sem prender: um toque preenche o campo e dá para escrever junto). Também padronizam os textos, e o relatório
de chamados conta os problemas que mais se repetem."""

PROBLEMAS = {
    'hdmi': ['Sem imagem no projetor', 'Imagem piscando', 'Cabo com mau contato', 'Sem som pelo cabo'],
    'notebook': ['Não liga', 'Travado', 'Sem bateria', 'Não aparece no projetor', 'Não entra (senha)'],
    'projetor': ['Não liga', 'Sem imagem', 'Imagem cortada ou fora de foco', 'Controle remoto não funciona'],
    'internet': ['Sem internet', 'Wi-Fi não conecta', 'Internet lenta'],
    'lousa': ['Não responde ao toque', 'Toque fora do lugar', 'Não liga'],
    'amplificador': ['Sem som', 'Som baixo ou chiando'],
    'interface_audio': ['Sem som', 'Microfone não funciona'],
    'usb': ['Aparelho não reconhecido', 'Extensor sem energia'],
    'webcam': ['Webcam não aparece', 'Imagem escura ou travada'],
    'software': ['Programa não abre', 'Pede atualização', 'Falta um programa'],
    'outro': [],
}

SOLUCOES = {
    'hdmi': ['Troquei o cabo HDMI', 'Reconectei o cabo', 'Configurei a tela (Windows + P)'],
    'notebook': ['Fiz a reinicialização forçada', 'Coloquei para carregar', 'Reiniciei', 'Configurei a tela (Windows + P)'],
    'projetor': ['Liguei pelo controle', 'Troquei a entrada (fonte)', 'Ajustei o foco e o tamanho',
                 'Troquei as pilhas do controle', 'Foi feita a configuração'],
    'internet': ['Reconectei ao Wi-Fi', 'Esqueci a rede e conectei de novo', 'Reiniciei o roteador'],
    'lousa': ['Calibrei a lousa', 'Reconectei o cabo USB', 'Reiniciei a lousa'],
    'amplificador': ['Liguei o amplificador', 'Ajustei o volume', 'Reconectei o cabo de áudio'],
    'interface_audio': ['Reconectei a interface', 'Configurei o áudio no computador'],
    'usb': ['Reconectei o extensor', 'Troquei a porta USB'],
    'webcam': ['Reconectei a webcam', 'Escolhi a câmera no programa'],
    'software': ['Reinstalei o programa', 'Atualizei o programa', 'Instalei o programa'],
    'outro': ['Reiniciei'],
}

# Valem para qualquer equipamento (no fim da lista)
SOLUCOES_GERAIS = ['Orientei o professor', 'Encaminhei para a manutenção']


def sugestoes():
    """Para o json_script da tela: {'problemas': {tipo: [...]}, 'solucoes': {tipo: [...]}}"""
    return {
        'problemas': PROBLEMAS,
        'solucoes': {tipo: lista + SOLUCOES_GERAIS for tipo, lista in SOLUCOES.items()},
    }


def professores_sugeridos(limite=600):
    """Nomes para o campo Professor: os professores com conta ativa e os nomes já usados em chamados do último ano,
    sem repetir (ignora maiúsculas e espaços)"""
    from datetime import timedelta

    from django.conf import settings
    from django.contrib.auth.models import User
    from django.utils import timezone

    from .models import Chamado
    from .usuarios import nome_exibicao

    nomes = {}
    for usuario in User.objects.filter(is_active=True, groups__name=settings.GRUPO_PROFESSORES).distinct():
        nome = nome_exibicao(usuario)
        nomes.setdefault(' '.join(nome.lower().split()), nome)
    desde = timezone.now() - timedelta(days=365)
    for nome in (Chamado.objects.filter(aberto_em__gte=desde).order_by('-aberto_em')
                 .values_list('professor', flat=True).distinct()[:limite]):
        if nome and nome.strip():
            nomes.setdefault(' '.join(nome.lower().split()), ' '.join(nome.split()))
    return sorted(nomes.values(), key=str.lower)[:limite]
