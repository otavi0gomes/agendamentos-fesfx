from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden, JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.mail import send_mail
from django.db.models import Q
from datetime import datetime, time, timedelta
import unicodedata
from xml.sax.saxutils import escape
from .models import Agendamento
from .forms import AgendamentoForm, RegistroForm, LoginForm
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import json


def exibir_erros_formulario(request, form):
    """Mostra os erros do formulário usando o rótulo do campo em vez do nome interno.
    Um erro repetido em vários campos (ex.: "Este campo é obrigatório.") aparece uma única vez."""
    rotulos_por_erro = {}
    for field, errors in form.errors.as_data().items():
        campo = form.fields.get(field)
        rotulo = (campo.label if campo and campo.label else field.replace('_', ' ').capitalize())
        for error in errors:
            texto = ' '.join(error.messages)
            if error.code == 'required':
                nome = getattr(form, 'nomes_mensagem', {}).get(field, str(rotulo).lower())
                texto = f'O campo {nome} é obrigatório.'
                rotulos_por_erro.setdefault(texto, []).append(None)
            else:
                rotulos_por_erro.setdefault(texto, []).append(None if field == '__all__' else rotulo)

    for texto, rotulos in rotulos_por_erro.items():
        if len(rotulos) == 1 and rotulos[0]:
            messages.error(request, f'{rotulos[0]}: {texto}')
        else:
            messages.error(request, texto)


def registrar(request):
    """View para registro de novo usuário"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Bem-vindo {user.first_name}! Faça login para continuar.')
            return redirect('login')
        else:
            exibir_erros_formulario(request, form)
    else:
        form = RegistroForm()
    
    return render(request, 'agendamentos/registrar.html', {'form': form})


def fazer_login(request):
    """View para login de usuário"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                messages.success(request, f'Bem-vindo {user.first_name}!')
                return redirect('home')
            else:
                messages.error(request, 'Usuário ou senha inválidos.')
    else:
        form = LoginForm()
    
    return render(request, 'agendamentos/login.html', {'form': form})


@require_POST
def fazer_logout(request):
    """View para logout de usuário"""
    logout(request)
    messages.success(request, 'Desconectado com sucesso!')
    return redirect('login')


@login_required(login_url='login')
def home_agendamento(request):
    """View de agendamento - requer autenticação - mostra apenas agendamentos futuros"""
    hoje = timezone.localdate()
    filtro_busca = request.GET.get('busca', '').strip()
    filtro_data = request.GET.get('data_filtro', '').strip()
    filtro_turno = request.GET.get('turno_filtro', '').strip()
    filtro_ambiente = request.GET.get('ambiente_filtro', '').strip()
    filtro_disparado = request.GET.get('filtrar') == '1'
    filtros_ativos = bool(filtro_busca or filtro_data or filtro_turno or filtro_ambiente)
    if filtro_disparado and not filtros_ativos:
        messages.warning(request, 'Preencha ao menos um campo para filtrar.')

    if request.method == 'POST':
        # Validação de permissão: apenas professores (is_staff) podem criar agendamentos
        if not request.user.is_staff:
            messages.error(request, 'Somente professores podem criar agendamentos.')
            return redirect('home')
        
        form = AgendamentoForm(request.POST, usuario=request.user)
        if form.is_valid():
            agendamento = form.save(commit=False)
            agendamento.usuario = request.user
            agendamento.professor = request.user.first_name or request.user.username
            
            # Recorrência diária só para admin
            if agendamento.recorrencia == 'DIARIA' and not request.user.is_superuser:
                messages.error(request, 'Somente administradores podem criar agendamentos diários.')
                return redirect('home')
            
            # Criar múltiplos agendamentos para recorrência diária
            if agendamento.recorrencia == 'DIARIA' and request.user.is_superuser:
                criados = 0
                quantidade_dias = agendamento.quantidade_dias or 1
                for i in range(quantidade_dias):
                    nova_data = agendamento.data + timedelta(days=i)
                    novo_agendamento = Agendamento(
                        usuario=agendamento.usuario,
                        data=nova_data,
                        ambiente=agendamento.ambiente,
                        turno=agendamento.turno,
                        horario=agendamento.horario,
                        professor=agendamento.professor,
                        turma=agendamento.turma,
                        aula=agendamento.aula,
                        segmento=agendamento.segmento,
                        recorrencia='DIARIA',
                        quantidade_dias=quantidade_dias
                    )
                    try:
                        novo_agendamento.save()
                        criados += 1
                    except Exception as e:
                        if 'unique' in str(e).lower():
                            messages.error(request, f'Já existe agendamento para {nova_data} no mesmo horário e ambiente.')
                        else:
                            messages.error(request, f'Erro ao criar agendamento: {e}')
                
                if criados:
                    messages.success(request, f'{criados} agendamentos diários criados!')

                # Notificação por email
                if criados and request.user.email:
                    try:
                        send_mail(
                            'Agendamentos recorrentes criados',
                            f'{criados} agendamentos diários foram criados para você.',
                            'no-reply@csfx.com',
                            [request.user.email],
                            fail_silently=True
                        )
                    except Exception:
                        pass
            else:
                agendamento.save()
                messages.success(request, 'Agendamento criado com sucesso!')
            
            return redirect('home')
        else:
            exibir_erros_formulario(request, form)
    else:
        form = AgendamentoForm(usuario=request.user)

    # Sem filtro ativo, exibe futuros. Com filtro ativo, pesquisa em todo o histórico do usuário.
    agendamentos_futuros = Agendamento.objects.filter(usuario=request.user)
    if not filtros_ativos:
        agendamentos_futuros = agendamentos_futuros.filter(data__gte=hoje)

    if filtro_busca:
        def normalizar_texto(texto):
            return unicodedata.normalize('NFKD', str(texto)).encode('ascii', 'ignore').decode('ascii').lower().strip()

        busca_norm = normalizar_texto(filtro_busca)
        queryset_base = agendamentos_futuros.filter(
            Q(turma__icontains=filtro_busca) |
            Q(aula__icontains=filtro_busca) |
            Q(professor__icontains=filtro_busca)
        )

        ids_adicionais = []
        for item in agendamentos_futuros:
            texto_item = ' '.join([
                item.turma or '',
                item.aula or '',
                item.professor or '',
                item.get_ambiente_display() or '',
                item.get_turno_display() or '',
                item.ambiente or '',
                item.turno or '',
            ])
            if busca_norm in normalizar_texto(texto_item):
                ids_adicionais.append(item.id)

        agendamentos_futuros = (queryset_base | Agendamento.objects.filter(id__in=ids_adicionais)).distinct()

    if filtro_data:
        try:
            data_obj = datetime.strptime(filtro_data, '%Y-%m-%d').date()
            agendamentos_futuros = agendamentos_futuros.filter(data=data_obj)
        except ValueError:
            messages.warning(request, 'Data de filtro inválida. Exibindo todos os resultados.')
            filtro_data = ''

    turnos_validos = {valor for valor, _ in Agendamento.TURNO_CHOICES}
    if filtro_turno in turnos_validos:
        agendamentos_futuros = agendamentos_futuros.filter(turno=filtro_turno)
    else:
        filtro_turno = ''

    ambientes_validos = {valor for valor, _ in Agendamento.AMBIENTE_CHOICES}
    if filtro_ambiente in ambientes_validos:
        agendamentos_futuros = agendamentos_futuros.filter(ambiente=filtro_ambiente)
    else:
        filtro_ambiente = ''

    agendamentos_futuros = agendamentos_futuros.order_by('data', 'horario')
    amanha = hoje + timedelta(days=1)
    agendamentos_proximos = Agendamento.objects.filter(
        usuario=request.user,
        data__range=(hoje, amanha),
    ).order_by('data', 'horario')[:5]
    
    paginator = Paginator(agendamentos_futuros, 10)
    page = request.GET.get('page')
    
    try:
        agendamentos_page = paginator.page(page or 1)
    except (EmptyPage, PageNotAnInteger):
        agendamentos_page = paginator.page(1)
    
    return render(request, 'agendamentos/form_agendamento.html', {
        'form': form,
        'agendamentos': agendamentos_page,
        'agendamentos_proximos': agendamentos_proximos,
        'filtro_busca': filtro_busca,
        'filtro_data': filtro_data,
        'filtro_turno': filtro_turno,
        'filtro_ambiente': filtro_ambiente,
        'filtros_ativos': filtros_ativos,
    })


@login_required(login_url='login')
def historico_agendamentos(request):
    """View de histórico - mostra apenas agendamentos passados com paginação"""
    agora = timezone.localtime()
    data_atual = agora.date()
    hora_atual = agora.time()
    
    agendamentos_passados = Agendamento.objects.filter(usuario=request.user).filter(
        data__lt=data_atual
    ) | Agendamento.objects.filter(
        usuario=request.user,
        data=data_atual,
        horario__lt=hora_atual
    )
    
    agendamentos_passados = agendamentos_passados.order_by('-data', '-horario')
    
    paginator = Paginator(agendamentos_passados, 10)
    page = request.GET.get('page')
    
    try:
        agendamentos = paginator.page(page)
    except PageNotAnInteger:
        agendamentos = paginator.page(1)
    except EmptyPage:
        agendamentos = paginator.page(paginator.num_pages)
    
    return render(request, 'agendamentos/historico_agendamentos.html', {
        'agendamentos': agendamentos,
        'paginator': paginator,
    })


@login_required(login_url='login')
def editar_agendamento(request, pk):
    """View para editar um agendamento existente"""
    agendamento = get_object_or_404(Agendamento, pk=pk)
    
    if agendamento.usuario != request.user:
        return HttpResponseForbidden('Você não tem permissão para editar este agendamento.')
    
    if request.method == 'GET' and (request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '')):
        return JsonResponse({
            'status': 'success',
            'data': {
                'id': agendamento.id,
                'data': agendamento.data.strftime('%Y-%m-%d'),
                'turno': agendamento.turno,
                'horario': agendamento.horario,
                'ambiente': agendamento.ambiente,
                'professor': agendamento.professor,
                'turma': agendamento.turma,
                'aula': agendamento.aula,
                'segmento': agendamento.segmento
            }
        })
    
    if request.method == 'POST':
        form = AgendamentoForm(request.POST, instance=agendamento, usuario=request.user)
        if form.is_valid():
            agendamento.professor = request.user.first_name or request.user.username
            form.save()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
                return JsonResponse({
                    'status': 'success',
                    'message': 'Agendamento atualizado com sucesso!',
                    'data': {
                        'id': agendamento.id,
                        'data': agendamento.data.strftime('%d/%m/%Y'),
                        'turno': agendamento.turno,
                        'horario': agendamento.horario,
                        'ambiente': agendamento.get_ambiente_display(),
                        'professor': agendamento.professor,
                        'turma': agendamento.turma,
                        'aula': agendamento.aula,
                        'segmento': agendamento.segmento
                    }
                })
            
            messages.success(request, 'Agendamento atualizado com sucesso!')
            return redirect('home')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
                return JsonResponse({
                    'status': 'error',
                    'errors': form.errors
                }, status=400)
            return render(request, 'agendamentos/editar_agendamento.html', {
                'form': form,
                'agendamento': agendamento
            })
    
    form = AgendamentoForm(instance=agendamento, usuario=request.user)
    return render(request, 'agendamentos/editar_agendamento.html', {
        'form': form,
        'agendamento': agendamento
    })


@login_required(login_url='login')
def deletar_agendamento(request, pk):
    """View para deletar um agendamento"""
    agendamento = get_object_or_404(Agendamento, pk=pk)
    
    if agendamento.usuario != request.user:
        return HttpResponseForbidden('Você não tem permissão para deletar este agendamento.')
    
    if request.method == 'POST':
        agendamento.delete()
        messages.success(request, 'Agendamento deletado com sucesso!')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'status': 'success', 'message': 'Agendamento deletado com sucesso!'})
        
        return redirect('home')
    
    return render(request, 'agendamentos/confirmar_delecao.html', {
        'agendamento': agendamento
    })


@login_required(login_url='login')
def perfil_usuario(request):
    """View para editar perfil do usuário"""
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        
        if User.objects.exclude(id=user.id).filter(email=user.email).exists():
            messages.error(request, 'Este email já está em uso!')
            return redirect('perfil')
        
        user.save()
        messages.success(request, 'Perfil atualizado com sucesso!')
        return redirect('perfil')
    
    return render(request, 'agendamentos/perfil_usuario.html', {
        'user': request.user
    })


@login_required
def exportar_pdf(request):
    """View para exportar agendamentos como PDF"""
    agora = timezone.localtime()
    data_atual = agora.date()
    hora_atual = agora.time()
    
    agendamentos = Agendamento.objects.filter(usuario=request.user).exclude(
        data__lt=data_atual
    ).exclude(
        data=data_atual,
        horario__lt=hora_atual
    ).order_by('data', 'horario')
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="agendamentos.pdf"'
    
    doc = SimpleDocTemplate(response, pagesize=A4)
    elements = []
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#027ef2'),
        spaceAfter=12,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    title = Paragraph('Relatório de Agendamentos', title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.3*inch))
    
    user_info = Paragraph(
        f'<b>Usuário:</b> {escape(request.user.first_name)} {escape(request.user.last_name)}<br/>'
        f'<b>Email:</b> {escape(request.user.email)}<br/>'
        f'<b>Data do Relatório:</b> {agora.strftime("%d/%m/%Y %H:%M")}',
        styles['Normal']
    )
    elements.append(user_info)
    elements.append(Spacer(1, 0.3*inch))
    
    if agendamentos.exists():
        data = [['Data', 'Horário', 'Turno', 'Ambiente', 'Turma', 'Aula']]
        
        for agendamento in agendamentos:
            data.append([
                agendamento.data.strftime('%d/%m/%Y'),
                str(agendamento.horario),
                agendamento.get_turno_display(),
                agendamento.get_ambiente_display(),
                agendamento.turma,
                agendamento.aula
            ])
        
        table = Table(data, colWidths=[1.2*inch, 0.8*inch, 1*inch, 1.2*inch, 0.8*inch, 0.8*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#027ef2')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')]),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TOPPADDING', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ]))
        
        elements.append(table)
    else:
        elements.append(Paragraph(
            '<b>Nenhum agendamento futuro encontrado.</b>',
            styles['Normal']
        ))
    
    doc.build(elements)
    return response


@login_required
def relatorios(request):
    """View para exibir relatórios e estatísticas"""
    from collections import Counter
    from django.db.models import Count

    agora = timezone.localtime()
    data_atual = agora.date()
    hora_atual = agora.time()
    
    todos_agendamentos = Agendamento.objects.filter(usuario=request.user)
    total_agendamentos = todos_agendamentos.count()
    
    agendamentos_futuros = todos_agendamentos.exclude(
        data__lt=data_atual
    ).exclude(
        data=data_atual,
        horario__lt=hora_atual
    ).count()
    
    agendamentos_passados = todos_agendamentos.filter(
        data__lt=data_atual
    ) | todos_agendamentos.filter(
        data=data_atual,
        horario__lt=hora_atual
    )
    agendamentos_passados = agendamentos_passados.count()
    
    ambientes_count = todos_agendamentos.values('ambiente').distinct().count()
    
    turnos_dist = todos_agendamentos.values('turno').annotate(count=Count('id')).order_by('-count')
    turnos_labels = [ag['turno'] for ag in turnos_dist] if turnos_dist else []
    turnos_counts = [ag['count'] for ag in turnos_dist] if turnos_dist else []
    
    ambientes_dist = todos_agendamentos.values('ambiente').annotate(count=Count('id')).order_by('-count')
    ambientes_labels = [ag['ambiente'] for ag in ambientes_dist] if ambientes_dist else []
    ambientes_counts = [ag['count'] for ag in ambientes_dist] if ambientes_dist else []
    
    turmas_dist = todos_agendamentos.values('turma').annotate(count=Count('id')).order_by('-count')
    turmas_distribuicao = [(ag['turma'], ag['count']) for ag in turmas_dist]
    
    return render(request, 'agendamentos/relatorios.html', {
        'total_agendamentos': total_agendamentos,
        'agendamentos_futuros': agendamentos_futuros,
        'agendamentos_passados': agendamentos_passados,
        'ambientes_count': ambientes_count,
        'turnos_labels': json.dumps(turnos_labels),
        'turnos_counts': json.dumps(turnos_counts),
        'ambientes_labels': json.dumps(ambientes_labels),
        'ambientes_counts': json.dumps(ambientes_counts),
        'turmas_distribuicao': turmas_distribuicao,
    })


@login_required
def calendario(request):
    """View para exibir calendário visual dos agendamentos"""
    agendamentos = Agendamento.objects.filter(usuario=request.user).order_by('data', 'horario')
    
    agendamentos_dict = {}
    
    for agendamento in agendamentos:
        chave = agendamento.data.strftime('%Y-%m-%d')
        
        if chave not in agendamentos_dict:
            agendamentos_dict[chave] = []
        
        agendamentos_dict[chave].append({
            'horario': str(agendamento.horario),
            'turma': agendamento.turma,
            'aula': agendamento.aula,
            'turno': agendamento.get_turno_display(),
            'ambiente': agendamento.get_ambiente_display(),
        })
    
    return render(request, 'agendamentos/calendario.html', {
        'agendamentos_dados': agendamentos_dict,
    })
