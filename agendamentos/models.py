from django.db import models
from django.contrib.auth.models import User


class Agendamento(models.Model):
    TURNO_CHOICES = [
        ('MATUTINO', 'Matutino'),
        ('VESPERTINO', 'Vespertino'),
        ('NOTURNO', 'Noturno'),
    ]

    AMBIENTE_CHOICES = [
        ('LAB_INFO', 'Laboratório de Informática'),
        ('SALA_INVER', 'Sala Invertida'),
        ('ANFIT', 'Anfiteatro'),
    ]

    SEGMENTO_CHOICES = [
        ('EF_I', 'EF I'),
        ('EF_II', 'EF II'),
        ('EM', 'EM'),
    ]

    # Subdivisão de horários por categorias
    HORARIO_CHOICES = [
        ('Matutino', (
            ('07:00-07:50', '07:00 às 07:50'),
            ('07:50-08:40', '07:50 às 08:40'),
            ('08:40-09:30', '08:40 às 09:30'),
            ('09:50-10:40', '09:50 às 10:40'),
            ('10:40-11:30', '10:40 às 11:30'),
            ('11:30-12:20', '11:30 às 12:20'),
        )),
        ('Vespertino', (
            ('13:00-13:50', '13:00 às 13:50'),
            ('13:50-14:40', '13:50 às 14:40'),
            ('14:40-15:30', '14:40 às 15:30'),
            ('15:50-16:40', '15:50 às 16:40'),
            ('16:40-17:30', '16:40 às 17:30'),
            ('17:30-18:20', '17:30 às 18:20'),
        )),
        ('Noturno', (
            ('19:00-19:50', '19:00 às 19:50'),
            ('19:50-20:40', '19:50 às 20:40'),
            ('20:40-21:30', '20:40 às 21:30'),
        )),
    ]

    RECORRENCIA_CHOICES = [
        ('NENHUMA', 'Não recorrente'),
        ('DIARIA', 'Diário'),
    ]

    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='agendamentos', null=True, blank=True)
    data = models.DateField()
    ambiente = models.CharField(
        max_length=100, 
        choices=AMBIENTE_CHOICES, 
        default='LAB_INFO'
    )
    quantidade_dias = models.PositiveIntegerField(
        default=1,
        verbose_name='Quantidade de dias (recorrente)',
        help_text='Número de dias para repetição diária (apenas admin)'
    )
    turno = models.CharField(max_length=10, choices=TURNO_CHOICES, default='MATUTINO')
    horario = models.CharField(
        max_length=20, 
        choices=HORARIO_CHOICES
    )
    professor = models.CharField(max_length=100)
    turma = models.CharField(max_length=50)
    aula = models.CharField(max_length=100)
    segmento = models.CharField(
        max_length=10, 
        choices=SEGMENTO_CHOICES,
        default='EF_I'
    )
    recorrencia = models.CharField(
        max_length=10,
        choices=RECORRENCIA_CHOICES,
        default='NENHUMA',
        verbose_name='Recorrência'
    )

    class Meta:
        unique_together = ('data', 'turno', 'horario', 'ambiente')

    def clean(self):
        super().clean()
        from django.utils import timezone
        if self.data and self.data < timezone.localdate():
            from django.core.exceptions import ValidationError
            raise ValidationError('Data não pode ser no passado')

    def __str__(self):
        return f"{self.data} - {self.ambiente} - {self.turno} ({self.horario})"