from datetime import date
from django.conf import settings
from django.db import models


class Beneficiario(models.Model):
    cpf = models.CharField('CPF do Responsável', max_length=11, unique=True, db_index=True)
    nome_responsavel = models.CharField('Nome do Responsável Familiar', max_length=150)
    membros_familia = models.PositiveSmallIntegerField('Membros na Família', default=1)
    ativo = models.BooleanField('Cadastro Ativo', default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Beneficiário'
        verbose_name_plural = 'Beneficiários'
        ordering = ['nome_responsavel']

    def __str__(self):
        return f"{self.nome_responsavel} ({self.cpf_formatado})"

    @property
    def cpf_formatado(self):
        if len(self.cpf) == 11:
            return f"{self.cpf[:3]}.{self.cpf[3:6]}.{self.cpf[6:9]}-{self.cpf[9:]}"
        return self.cpf


class LoteAlimento(models.Model):
    nome_item = models.CharField('Alimento / Item', max_length=120)
    unidade_medida = models.CharField('Unidade', max_length=20, default='un.')
    quantidade_disponivel = models.PositiveIntegerField('Saldo Disponível', default=0)
    data_validade = models.DateField('Data de Validade', db_index=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Lote de Alimento'
        verbose_name_plural = 'Lotes de Alimentos (FEFO)'
        ordering = ['data_validade', 'id']

    def __str__(self):
        return f"{self.nome_item} — Saldo: {self.quantidade_disponivel} {self.unidade_medida} (Val: {self.data_validade})"

    def dias_para_vencer(self, referencia=None):
        ref = referencia or date.today()
        return (self.data_validade - ref).days

    def nivel_alerta(self, referencia=None):
        dias = self.dias_para_vencer(referencia)
        if dias <= 7:
            return 'CRITICO'
        if dias <= 20:
            return 'ATENCAO'
        return 'NORMAL'


class EntregaCesta(models.Model):
    beneficiario = models.ForeignKey(
        Beneficiario,
        on_delete=models.PROTECT,
        related_name='entregas',
        verbose_name='Beneficiário'
    )
    operador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='entregas_realizadas',
        verbose_name='Operador Responsável'
    )
    ciclo_mes = models.PositiveSmallIntegerField('Mês do Ciclo')
    ciclo_ano = models.PositiveSmallIntegerField('Ano do Ciclo')
    data_hora_entrega = models.DateTimeField('Data e Hora da Entrega', auto_now_add=True)
    resumo_itens_baixados = models.CharField('Itens Baixados (FEFO)', max_length=255)

    class Meta:
        verbose_name = 'Entrega de Cesta Básica'
        verbose_name_plural = 'Entregas de Cestas Básicas'
        ordering = ['-data_hora_entrega']
        constraints = [
            models.UniqueConstraint(
                fields=['beneficiario', 'ciclo_mes', 'ciclo_ano'],
                name='unique_entrega_mensal_por_beneficiario'
            )
        ]

    def __str__(self):
        return f"Entrega #{self.id} — {self.beneficiario.nome_responsavel} ({self.ciclo_mes:02d}/{self.ciclo_ano})"
