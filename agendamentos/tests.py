from datetime import date, timedelta

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from .forms import AgendamentoForm
from .models import Agendamento


class AgendamentoModelTest(TestCase):
    """Testes para o modelo Agendamento."""

    def setUp(self):
        """Criar dados de teste para cada teste."""
        self.data_base = date.today() + timedelta(days=30)
        self.agendamento = Agendamento.objects.create(
            data=self.data_base,
            ambiente='LAB_INFO',
            turno='MATUTINO',
            horario='07:00-07:50',
            professor='Prof. Joao',
            turma='1A',
            aula='Introducao a Python',
            segmento='EF_I',
        )

    def test_agendamento_criacao(self):
        """Testar criacao basica de agendamento."""
        self.assertEqual(self.agendamento.professor, 'Prof. Joao')
        self.assertEqual(self.agendamento.turma, '1A')
        self.assertEqual(self.agendamento.ambiente, 'LAB_INFO')

    def test_agendamento_str(self):
        """Testar representacao string do agendamento."""
        expected = f"{self.agendamento.data} - LAB_INFO - MATUTINO (07:00-07:50)"
        self.assertEqual(str(self.agendamento), expected)

    def test_turno_default_matutino(self):
        """Testar se turno padrao e MATUTINO."""
        agendamento = Agendamento(
            data=self.data_base,
            ambiente='LAB_INFO',
            horario='07:00-07:50',
            professor='Prof. Maria',
            turma='2B',
            aula='PHP Avancado',
            segmento='EF_I',
        )
        self.assertEqual(agendamento.turno, 'MATUTINO')

    def test_ambiente_default_lab_info(self):
        """Testar se ambiente padrao e LAB_INFO."""
        agendamento = Agendamento(
            data=self.data_base,
            turno='VESPERTINO',
            horario='13:00-13:50',
            professor='Prof. Ana',
            turma='3C',
            aula='Banco de Dados',
            segmento='EF_I',
        )
        self.assertEqual(agendamento.ambiente, 'LAB_INFO')

    def test_unique_together_constraint(self):
        """Testar restricao de unicidade (data, turno, horario, ambiente)."""
        with self.assertRaises(IntegrityError):
            Agendamento.objects.create(
                data=self.data_base,
                ambiente='LAB_INFO',
                turno='MATUTINO',
                horario='07:00-07:50',
                professor='Prof. Carlos',
                turma='1D',
                aula='Matematica',
                segmento='EF_II',
            )

    def test_turno_choices(self):
        """Testar se as opcoes de turno estao definidas corretamente."""
        valid_turnos = ['MATUTINO', 'VESPERTINO', 'NOTURNO']
        for turno in valid_turnos:
            agendamento = Agendamento(
                data=self.data_base,
                turno=turno,
                horario='07:00-07:50',
                ambiente='LAB_INFO',
                professor='Prof. X',
                turma='XA',
                aula='Test',
                segmento='EM',
            )
            self.assertEqual(agendamento.turno, turno)


class AgendamentoFormTest(TestCase):
    """Testes para o formulario AgendamentoForm."""

    def test_form_valid(self):
        """Testar formulario com dados validos."""
        data_futura = (date.today() + timedelta(days=7)).isoformat()
        form_data = {
            'data': data_futura,
            'ambiente': 'LAB_INFO',
            'turno': 'MATUTINO',
            'horario': '07:00-07:50',
            'professor': 'Prof. Joao',
            'turma': '1A',
            'aula': 'Python 101',
            'segmento': 'EF_I',
            'recorrencia': 'NENHUMA',
        }
        form = AgendamentoForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_form_missing_required_field(self):
        """Testar formulario com campo obrigatorio ausente."""
        data_futura = (date.today() + timedelta(days=7)).isoformat()
        form_data = {
            'data': data_futura,
            'ambiente': 'LAB_INFO',
            'turno': 'MATUTINO',
            # horario ausente (obrigatorio)
            'professor': 'Prof. Joao',
            'turma': '1A',
            'aula': 'Python 101',
            'segmento': 'EF_I',
            'recorrencia': 'NENHUMA',
        }
        form = AgendamentoForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('horario', form.errors)

    def test_form_widgets_have_css_classes(self):
        """Testar se widgets tem classes CSS aplicadas."""
        form = AgendamentoForm()
        self.assertIn('form-control', form.fields['data'].widget.attrs.get('class', ''))
        self.assertIn('form-control', form.fields['turno'].widget.attrs.get('class', ''))
        self.assertIn('form-control', form.fields['ambiente'].widget.attrs.get('class', ''))

    def test_form_saves_to_model(self):
        """Testar se formulario salva dados corretamente no modelo."""
        data_futura = (date.today() + timedelta(days=7)).isoformat()
        form_data = {
            'data': data_futura,
            'ambiente': 'SALA_INVER',
            'turno': 'VESPERTINO',
            'horario': '13:00-13:50',
            'professor': 'Prof. Maria',
            'turma': '2B',
            'aula': 'HTML/CSS',
            'segmento': 'EF_II',
            'recorrencia': 'NENHUMA',
        }
        form = AgendamentoForm(data=form_data)
        self.assertTrue(form.is_valid())

        agendamento = form.save()
        self.assertEqual(agendamento.professor, 'Prof. Maria')
        self.assertEqual(agendamento.ambiente, 'SALA_INVER')


class AuthFlowTest(TestCase):
    """Testes de fluxo de autenticacao."""

    def test_logout_rejects_get(self):
        user = User.objects.create_user(username='usuario_teste', password='senha123')
        self.client.login(username='usuario_teste', password='senha123')

        response = self.client.get(reverse('logout'))
        self.assertEqual(response.status_code, 405)

        response_post = self.client.post(reverse('logout'))
        self.assertEqual(response_post.status_code, 302)


class AgendamentoViewTest(TestCase):
    """Testes para views de agendamento."""

    def setUp(self):
        self.data_futura = date.today() + timedelta(days=10)
        self.user = User.objects.create_user(
            username='professor',
            password='senha123',
            first_name='Professor',
        )
        self.client.login(username='professor', password='senha123')
        self.agendamento = Agendamento.objects.create(
            usuario=self.user,
            data=self.data_futura,
            ambiente='LAB_INFO',
            turno='MATUTINO',
            horario='07:00-07:50',
            professor='Professor',
            turma='1A',
            aula='Aula 1',
            segmento='EF_I',
        )

    def test_editar_agendamento_post_invalido_retorna_form_com_erros(self):
        payload = {
            'data': self.data_futura.isoformat(),
            'ambiente': 'LAB_INFO',
            'turno': 'MATUTINO',
            'horario': '07:00-07:50',
            'professor': 'Professor',
            'turma': '1A',
            'aula': 'Aula 1',
            'segmento': 'INVALIDO',
            'recorrencia': 'NENHUMA',
        }
        response = self.client.post(
            reverse('editar_agendamento', kwargs={'pk': self.agendamento.pk}),
            payload,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('segmento', response.context['form'].errors)


class HomeFiltrosERecorrenciaTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='prof_a',
            password='senha123',
            first_name='ProfA',
        )
        self.user.is_staff = True
        self.user.save(update_fields=['is_staff'])

        self.outro_user = User.objects.create_user(
            username='prof_b',
            password='senha123',
            first_name='ProfB',
        )
        self.outro_user.is_staff = True
        self.outro_user.save(update_fields=['is_staff'])

        self.superuser = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='senha123',
        )

        self.data_futura = date.today() + timedelta(days=5)
        self.data_futura_2 = date.today() + timedelta(days=6)
        self.data_passada = date.today() - timedelta(days=2)

        Agendamento.objects.create(
            usuario=self.user,
            data=self.data_futura,
            ambiente='LAB_INFO',
            turno='MATUTINO',
            horario='07:00-07:50',
            professor='ProfA',
            turma='1A',
            aula='Python Basico',
            segmento='EF_I',
            recorrencia='NENHUMA',
        )
        Agendamento.objects.create(
            usuario=self.user,
            data=self.data_futura_2,
            ambiente='ANFIT',
            turno='NOTURNO',
            horario='19:00-19:50',
            professor='ProfA',
            turma='2B',
            aula='Historia',
            segmento='EF_II',
            recorrencia='NENHUMA',
        )
        Agendamento.objects.create(
            usuario=self.user,
            data=self.data_passada,
            ambiente='LAB_INFO',
            turno='MATUTINO',
            horario='07:50-08:40',
            professor='ProfA',
            turma='HIST',
            aula='Aula Passada',
            segmento='EF_I',
            recorrencia='NENHUMA',
        )
        Agendamento.objects.create(
            usuario=self.outro_user,
            data=self.data_futura,
            ambiente='SALA_INVER',
            turno='VESPERTINO',
            horario='13:00-13:50',
            professor='ProfB',
            turma='9Z',
            aula='Outro Usuario',
            segmento='EM',
            recorrencia='NENHUMA',
        )

    def test_home_restringe_agendamentos_ao_usuario_logado(self):
        self.client.login(username='prof_a', password='senha123')
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        agendamentos = list(response.context['agendamentos'].object_list)
        self.assertTrue(all(a.usuario_id == self.user.id for a in agendamentos))
        self.assertFalse(any(a.usuario_id == self.outro_user.id for a in agendamentos))

    def test_home_filtra_por_busca_data_turno_e_ambiente(self):
        self.client.login(username='prof_a', password='senha123')
        response = self.client.get(
            reverse('home'),
            {
                'busca': 'Python',
                'data_filtro': self.data_futura.isoformat(),
                'turno_filtro': 'MATUTINO',
                'ambiente_filtro': 'LAB_INFO',
            },
        )
        self.assertEqual(response.status_code, 200)
        agendamentos = list(response.context['agendamentos'].object_list)
        self.assertEqual(len(agendamentos), 1)
        self.assertEqual(agendamentos[0].aula, 'Python Basico')

    def test_home_data_filtro_passada_retorna_resultado(self):
        self.client.login(username='prof_a', password='senha123')
        response = self.client.get(
            reverse('home'),
            {'data_filtro': self.data_passada.isoformat()},
        )
        self.assertEqual(response.status_code, 200)
        agendamentos = list(response.context['agendamentos'].object_list)
        self.assertEqual(len(agendamentos), 1)
        self.assertEqual(agendamentos[0].aula, 'Aula Passada')

    def test_home_busca_por_nome_de_ambiente(self):
        self.client.login(username='prof_a', password='senha123')
        response = self.client.get(reverse('home'), {'busca': 'anfiteatro'})
        self.assertEqual(response.status_code, 200)
        agendamentos = list(response.context['agendamentos'].object_list)
        self.assertEqual(len(agendamentos), 1)
        self.assertEqual(agendamentos[0].ambiente, 'ANFIT')

    def test_home_busca_por_nome_de_ambiente_sem_acento(self):
        self.client.login(username='prof_a', password='senha123')
        response = self.client.get(reverse('home'), {'busca': 'informatica'})
        self.assertEqual(response.status_code, 200)
        agendamentos = list(response.context['agendamentos'].object_list)
        self.assertTrue(any(a.ambiente == 'LAB_INFO' for a in agendamentos))

    def test_home_com_filtro_ativo_inclui_passados(self):
        self.client.login(username='prof_a', password='senha123')
        response = self.client.get(reverse('home'), {'busca': 'Passada'})
        self.assertEqual(response.status_code, 200)
        agendamentos = list(response.context['agendamentos'].object_list)
        self.assertEqual(len(agendamentos), 1)
        self.assertEqual(agendamentos[0].aula, 'Aula Passada')

    def test_recorrencia_diaria_bloqueada_para_nao_superuser(self):
        self.client.login(username='prof_a', password='senha123')
        payload = {
            'data': self.data_futura.isoformat(),
            'ambiente': 'LAB_INFO',
            'turno': 'MATUTINO',
            'horario': '08:40-09:30',
            'professor': 'ProfA',
            'turma': '3C',
            'aula': 'Recorrencia Teste',
            'segmento': 'EF_I',
            'recorrencia': 'DIARIA',
        }
        antes = Agendamento.objects.filter(usuario=self.user).count()
        response = self.client.post(reverse('home'), payload, follow=True)
        depois = Agendamento.objects.filter(usuario=self.user).count()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(antes, depois)
        self.assertTrue(response.redirect_chain)

    def test_recorrencia_diaria_cria_agendamento_para_superuser(self):
        self.client.login(username='admin', password='senha123')
        payload = {
            'data': self.data_futura.isoformat(),
            'ambiente': 'LAB_INFO',
            'turno': 'MATUTINO',
            'horario': '09:50-10:40',
            'professor': 'admin',
            'turma': 'ADM',
            'aula': 'Recorrencia Admin',
            'segmento': 'EM',
            'recorrencia': 'DIARIA',
        }
        response = self.client.post(reverse('home'), payload, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            Agendamento.objects.filter(
                usuario=self.superuser,
                aula='Recorrencia Admin',
                recorrencia='DIARIA',
            ).exists()
        )

    def test_recorrencia_diaria_respeita_quantidade_dias(self):
        self.client.login(username='admin', password='senha123')
        payload = {
            'data': self.data_futura.isoformat(),
            'ambiente': 'LAB_INFO',
            'turno': 'MATUTINO',
            'horario': '10:40-11:30',
            'professor': 'admin',
            'turma': 'ADM',
            'aula': 'Recorrencia Varios Dias',
            'segmento': 'EM',
            'recorrencia': 'DIARIA',
            'quantidade_dias': '3',
        }
        self.client.post(reverse('home'), payload)
        datas = list(
            Agendamento.objects.filter(aula='Recorrencia Varios Dias')
            .order_by('data')
            .values_list('data', flat=True)
        )
        self.assertEqual(datas, [self.data_futura + timedelta(days=i) for i in range(3)])


class RegistroMensagensTest(TestCase):
    def test_senha_vazia_mostra_rotulo_e_nao_nome_interno(self):
        response = self.client.post(reverse('registrar'), {
            'username': 'novo',
            'first_name': 'Novo',
            'email': 'novo@example.com',
            'password1': '',
            'password2': '',
        })
        textos = [str(m) for m in response.context['messages']]
        self.assertEqual(textos, ['O campo senha é obrigatório.'])
        form = response.context['form']
        self.assertEqual(form.errors['password1'], ['Este campo é obrigatório.'])
        self.assertEqual(form.errors['password2'], ['Este campo é obrigatório.'])

    def test_so_uma_senha_vazia_mostra_rotulo(self):
        response = self.client.post(reverse('registrar'), {
            'username': 'novo',
            'first_name': 'Novo',
            'email': 'novo@example.com',
            'password1': 'SenhaForte#2026',
            'password2': '',
        })
        textos = [str(m) for m in response.context['messages']]
        self.assertEqual(textos, ['O campo senha é obrigatório.'])

    def test_campo_obrigatorio_usa_nome_do_campo(self):
        response = self.client.post(reverse('registrar'), {
            'username': 'novo',
            'first_name': '',
            'email': 'novo@example.com',
            'password1': 'SenhaForte#2026',
            'password2': 'SenhaForte#2026',
        })
        textos = [str(m) for m in response.context['messages']]
        self.assertEqual(textos, ['O campo nome é obrigatório.'])


class CorrecoesTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='prof', password='senha123', first_name='Prof')
        self.user.is_staff = True
        self.user.save(update_fields=['is_staff'])

    def test_paginas_protegidas_redirecionam_para_login(self):
        for nome in ('relatorios', 'calendario', 'exportar_pdf'):
            response = self.client.get(reverse(nome))
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse('login')), response.url)

    def test_form_com_data_invalida_nao_quebra(self):
        form = AgendamentoForm(data={
            'data': 'invalida',
            'ambiente': 'LAB_INFO',
            'turno': 'MATUTINO',
            'horario': '07:00-07:50',
            'professor': 'Prof',
            'turma': '1A',
            'aula': 'Aula',
            'segmento': 'EF_I',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('data', form.errors)

    def test_quantidade_dias_fora_do_limite(self):
        form = AgendamentoForm(data={
            'data': (date.today() + timedelta(days=1)).isoformat(),
            'ambiente': 'LAB_INFO',
            'turno': 'MATUTINO',
            'horario': '07:00-07:50',
            'professor': 'Prof',
            'turma': '1A',
            'aula': 'Aula',
            'segmento': 'EF_I',
            'quantidade_dias': '400',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('quantidade_dias', form.errors)

    def test_calendario_escapa_script_no_json(self):
        Agendamento.objects.create(
            usuario=self.user,
            data=date.today() + timedelta(days=1),
            ambiente='LAB_INFO',
            turno='MATUTINO',
            horario='07:00-07:50',
            professor='Prof',
            turma='</script><script>alert(1)</script>',
            aula='Aula',
            segmento='EF_I',
        )
        self.client.login(username='prof', password='senha123')
        response = self.client.get(reverse('calendario'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '</script><script>alert(1)')
