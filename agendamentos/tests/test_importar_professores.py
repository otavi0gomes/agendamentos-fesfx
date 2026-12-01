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
        self.assertEqual(arrumar_nome('LÚCIA DE FÁTIMA ROCHA MENDES.'), 'Lúcia de Fátima Rocha Mendes')
        self.assertEqual(arrumar_nome('RITA HELENA DOS ANJOS E COSTA'), 'Rita Helena dos Anjos e Costa')
        self.assertEqual(arrumar_nome('PAULO HENRIQUE VIEIRA NUNES JÚNIOR'), 'Paulo Henrique Vieira Nunes Júnior')

    def test_le_nome_e_email_e_ignora_repetidos(self):
        self.assertEqual(ler_linhas('ANA SOUZA\n\nBRUNO LIMA; bruno@example.com\nana souza\n'),
                         [('Ana Souza', ''), ('Bruno Lima', 'bruno@example.com')])

    def test_cria_professores_com_email_provisorio(self):
        self.importar('ANÍBAL FERNANDO DE MOURA TEIXEIRA\nJOÃO LOPES SILVA\nJOÃO SOARES SILVA\n')
        anibal = User.objects.get(first_name='Aníbal')
        self.assertEqual(anibal.last_name, 'Fernando de Moura Teixeira')
        self.assertEqual(anibal.email, f'anibal.teixeira@{DOMINIO_PROVISORIO}')
        self.assertEqual(anibal.username, anibal.email)
        self.assertFalse(anibal.has_usable_password())
        self.assertTrue(anibal.groups.filter(pk=self.grupo_professores.pk).exists())
        self.assertTrue(anibal.perfil.email_confirmado)
        # Mesmo primeiro e último nome: o e-mail provisório ganha um número
        self.assertEqual(sorted(User.objects.filter(email__startswith='joao.silva').values_list('email', flat=True)),
                         [f'joao.silva2@{DOMINIO_PROVISORIO}', f'joao.silva@{DOMINIO_PROVISORIO}'])

    def test_rodar_de_novo_atualiza_sem_duplicar_e_troca_o_email(self):
        self.importar('HELENA DE ANDRADE PRADO\n')
        self.importar('Helena de Andrade Prado; helena.prado@example.com\n')
        helena = User.objects.get(first_name='Helena')
        self.assertEqual((helena.email, helena.username), ('helena.prado@example.com', 'helena.prado@example.com'))
        self.assertEqual(User.objects.filter(first_name='Helena').count(), 1)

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
        self.importar('GILBERTO XAVIER\n')
        self.entrar(self.admin)
        resposta = self.client.get(reverse('lista_usuarios'), {'filtro': 'sem_email'})
        self.assertContains(resposta, 'Falta o e-mail (1)')
        self.assertContains(resposta, 'Gilberto Xavier')
        self.assertNotContains(resposta, 'Ana')
