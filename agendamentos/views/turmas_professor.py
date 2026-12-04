"""Turmas do professor: a tela obrigatória do primeiro acesso (ver turmas_obrigatorias.py).

A escolha é uma vez só: depois, o professor só vê as turmas em Meu perfil e quem muda é o administrador.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from ..models import PerfilUsuario
from ..turmas_obrigatorias import CHAVE, grupos_de_turmas, precisa_escolher, turmas_disponiveis


def salvar_turmas(request):
    """Grava as turmas marcadas (campo "turmas"). Devolve o erro, ou None se salvou."""
    validas = set(turmas_disponiveis().values_list('pk', flat=True))
    marcadas = {int(v) for v in request.POST.getlist('turmas') if str(v).isdigit()} & validas
    if not marcadas:
        return 'Marque pelo menos uma turma.'
    perfil, _ = PerfilUsuario.objects.get_or_create(usuario=request.user)
    # Turmas antigas (desativadas ou de anos passados) continuam ligadas: não aparecem para escolher
    antigas = set(perfil.turmas.exclude(pk__in=validas).values_list('pk', flat=True))
    perfil.turmas.set(marcadas | antigas)
    return None


@login_required
def escolher_turmas(request):
    proximo = request.POST.get('next') or request.GET.get('next') or ''
    if not url_has_allowed_host_and_scheme(proximo, {request.get_host()}, request.is_secure()):
        proximo = ''
    if proximo.split('?')[0] in (reverse('login'), reverse('logout'), reverse('escolher_turmas')):
        proximo = ''
    if not precisa_escolher(request.user):
        # A escolha é só no primeiro acesso; depois, quem muda as turmas é o administrador (Usuários)
        request.session.pop(CHAVE, None)
        return redirect(proximo or 'home')
    erro = None
    marcadas = set()
    if request.method == 'POST':
        erro = salvar_turmas(request)
        if erro is None:
            request.session.pop(CHAVE, None)
            messages.success(request, 'Turmas salvas. Na nova reserva aparecem só as suas turmas; '
                                      'para mudar depois, peça à Tecnologia Educacional.')
            return redirect(proximo or 'home')
        marcadas = {int(v) for v in request.POST.getlist('turmas') if str(v).isdigit()}
    return render(request, 'agendamentos/primeiro_acesso_turmas.html', {
        'grupos': grupos_de_turmas(marcadas), 'erro': erro, 'next': proximo,
    })
