from django.contrib import admin
from .models import Beneficiario, LoteAlimento, EntregaCesta


@admin.register(Beneficiario)
class BeneficiarioAdmin(admin.ModelAdmin):
    list_display = ('nome_responsavel', 'cpf_formatado', 'membros_familia', 'ativo')
    search_fields = ('nome_responsavel', 'cpf')
    list_filter = ('ativo',)


@admin.register(LoteAlimento)
class LoteAlimentoAdmin(admin.ModelAdmin):
    list_display = ('nome_item', 'quantidade_disponivel', 'unidade_medida', 'data_validade')
    ordering = ('data_validade',)


@admin.register(EntregaCesta)
class EntregaCestaAdmin(admin.ModelAdmin):
    list_display = ('id', 'beneficiario', 'ciclo_mes', 'ciclo_ano', 'data_hora_entrega', 'operador')
    list_filter = ('ciclo_ano', 'ciclo_mes')
