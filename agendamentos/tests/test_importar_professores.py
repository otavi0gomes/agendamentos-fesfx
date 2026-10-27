"""Comando importar_professores: lista de nomes vira contas de professor"""
import os
import tempfile
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.urls import reverse

from ..management.commands.importar_professores import arrumar_nome, ler_linhas
from ..usuarios import DOMINIO_PROVISORIO
from .base import BaseTestCase


class ImportarProfessoresTests(BaseTestCase):
    def importar(self, texto, *extra):
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as arquivo:
            arquivo.write(texto)
        saida = StringIO()
        try:
            call_command('importar_professores', arquivo.name, *extra, stdout=saida, stderr=StringIO())
        finally:
            os.unlink(arquivo.name)
        return saida.getvalue()

    def test_arruma_o_nome(self):
        self.assertEqual(arrumar_nome('JULIANA DE FÁTIMA ALMEIDA FERNANDES.'), 'Juliana de Fátima Almeida Fernandes')
        self.assertEqual(arrumar_nome('JANE LUIZA DOS SANTOS E LIMA'), 'Jane Luiza dos Santos e Lima')
        self.assertEqual(arrumar_nome('CARLOS ALBERTO PEREIRA SANTOS JÚNIOR'), 'Carlos Alberto Pereira Santos Júnior')

    def test_le_nome_e_email_e_ignora_repetidos(self):
        self.assertEqual(ler_linhas('ANA SOUZA\n\nBRUNO LIMA; bruno@csfx.com.br\nana souza\n'),
                         [('Ana Souza', ''), ('Bruno Lima', 'bruno@csfx.com.br')])

    def test_cria_professores_com_email_provisorio(self):
        self.importar('ALCEBÍADES FERNANDO DE OLIVEIRA TRINDADE\nDANIEL LOPES MIRANDA\nDANIEL SOARES MIRANDA\n')
        alcebiades = User.objects.get(first_name='Alcebíades')
        self.assertEqual(alcebiades.last_name, 'Fernando de Oliveira Trindade')
        self.assertEqual(alcebiades.email, f'alcebiades.trindade@{DOMINIO_PROVISORIO}')
        self.assertEqual(alcebiades.username, alcebiades.email)
        self.assertFalse(alcebiades.has_usable_password())
        self.assertTrue(alcebiades.groups.filter(pk=self.grupo_professores.pk).exists())
        self.assertTrue(alcebiades.perfil.email_confirmado)
        # Mesmo primeiro e último nome: o e-mail provisório ganha um número
        self.assertEqual(sorted(User.objects.filter(email__startswith='daniel.miranda').values_list('email', flat=True)),
                         [f'daniel.miranda2@{DOMINIO_PROVISORIO}', f'daniel.miranda@{DOMINIO_PROVISORIO}'])

    def test_rodar_de_novo_atualiza_sem_duplicar_e_troca_o_email(self):
        self.importar('MARINA DE OLIVEIRA PARO\n')
        self.importar('Marina de Oliveira Paro; marina.paro@csfx.com.br\n')
        marina = User.objects.get(first_name='Marina')
        self.assertEqual((marina.email, marina.username), ('marina.paro@csfx.com.br', 'marina.paro@csfx.com.br'))
        self.assertEqual(User.objects.filter(first_name='Marina').count(), 1)

    def test_conta_que_ja_existe_pelo_nome_vira_professor(self):
        self.sem_permissao.last_name = 'Dias'
        self.sem_permissao.save()
        self.importar('CARLA DIAS\n')
        self.sem_permissao.refresh_from_db()
        self.assertEqual(self.sem_permissao.email, 'aluno@example.com')
        self.assertTrue(self.sem_permissao.groups.filter(pk=self.grupo_professores.pk).exists())

    def test_mostrar_nao_grava(self):
        antes = User.objects.count()
        saida = self.importar('FULANO DE TAL\n', '--mostrar')
        self.assertIn('Faria: 1 professor', saida)
        self.assertEqual(User.objects.count(), antes)

    def test_tela_usuarios_mostra_falta_o_email(self):
        self.importar('THALYTA XAVIER\n')
        self.entrar(self.admin)
        resposta = self.client.get(reverse('lista_usuarios'), {'filtro': 'sem_email'})
        self.assertContains(resposta, 'Falta o e-mail (1)')
        self.assertContains(resposta, 'Thalyta Xavier')
        self.assertNotContains(resposta, 'Ana')
