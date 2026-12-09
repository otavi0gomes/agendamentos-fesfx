"""Turmas no primeiro acesso (docs/REGRAS.md, "Contas e acesso", item 14).

O professor que ainda não tem nenhuma turma ligada à conta, ao entrar, vai para a tela
"Em quais turmas você dá aula?" e só segue depois de marcar pelo menos uma. Como no
"Confirme o uso", a marca fica na sessão no login (uma consulta por login, não por página)
e sai quando a pessoa escolhe. No "Ver como", a tela não aparece.
"""
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse
from django.utils import timezone
from django.utils.http import urlencode

from .utils import requisicao_ajax

CHAVE = 'escolher_turmas'
# O que funciona enquanto a pessoa não escolhe as turmas
LIBERADOS = {'escolher_turmas', 'logout', 'parar_ver_como', 'manifesto', 'saude', 'privacidade'}


def turmas_disponiveis():
    """As turmas que o professor pode escolher: ativas, do ano atual em diante"""
    from .models import Turma
    return (Turma.objects.filter(ativo=True, ano__gte=timezone.localdate().year)
            .select_related('segmento').order_by('ano', 'segmento__ordem', 'segmento__nome', 'nome'))


def precisa_escolher(usuario):
    """Professor (sem ser coordenação nem administrador) sem nenhuma turma ligada, com turmas para escolher"""
    from .models import PerfilUsuario
    if not usuario.is_authenticated or usuario.is_staff or usuario.is_superuser:
        return False
    if not usuario.groups.filter(name=settings.GRUPO_PROFESSORES).exists():
        return False
    if PerfilUsuario.turmas.through.objects.filter(perfilusuario__usuario=usuario).exists():
        return False
    return turmas_disponiveis().exists()


def grupos_de_turmas(marcadas):
    """As turmas em grupos por segmento (e ano, se não for o atual), para partials/caixas_turmas.html"""
    ano = timezone.localdate().year
    grupos = []
    from .ordem_turmas import ordenar_turmas
    for turma in ordenar_turmas(turmas_disponiveis()):
        nome = turma.segmento.nome if turma.ano == ano else f'{turma.segmento.nome} {turma.ano}'
        if not grupos or grupos[-1]['nome'] != nome:
            grupos.append({'nome': nome, 'cor': turma.segmento.cor, 'turmas': []})
        grupos[-1]['turmas'].append({'id': turma.pk, 'nome': turma.nome, 'marcada': turma.pk in marcadas})
    for grupo in grupos:
        grupo['todas'] = all(t['marcada'] for t in grupo['turmas'])
    return grupos


def marcar_no_login(sender, request, user, **kwargs):
    """Sinal do login: professor sem turmas precisa escolher antes de usar o sistema"""
    if request is None or not getattr(settings, 'TURMAS_NO_PRIMEIRO_ACESSO', True):
        return
    if precisa_escolher(user):
        request.session[CHAVE] = True


class TurmasObrigatoriasMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and request.session.get(CHAVE) and not hasattr(request, 'usuario_real'):
            resposta = self._conferir(request)
            if resposta is not None:
                return resposta
        return self.get_response(request)

    def _conferir(self, request):
        if request.path.startswith(settings.STATIC_URL) or _nome_da_rota(request) in LIBERADOS:
            return None
        if not precisa_escolher(request.user):
            # O administrador ligou turmas à conta nesse meio-tempo
            request.session.pop(CHAVE, None)
            return None
        texto = 'Antes de continuar, escolha as turmas em que você dá aula.'
        if requisicao_ajax(request):
            return JsonResponse({'erro': texto}, status=409)
        destino = reverse('escolher_turmas')
        # Volta para onde a pessoa ia (menos o Início, que é o padrão, e as páginas de entrar)
        if request.method == 'GET' and request.path not in (reverse('home'), reverse('login')):
            destino += '?' + urlencode({'next': request.get_full_path()})
        return redirect(destino)


def _nome_da_rota(request):
    try:
        return resolve(request.path_info).url_name
    except Resolver404:
        return None
