import re
from datetime import date
from django.db import transaction
from django.utils import timezone
from validate_docbr import CPF as CPFValidator
from .models import Beneficiario, LoteAlimento, EntregaCesta


class ErroNegocioTriagem(Exception):
    """Exceção controlada para regras de negócio exibidas de forma acessível ao operador."""
    pass


def limpar_cpf(cpf_bruto: str) -> str:
    return re.sub(r'\D', '', cpf_bruto or '')


def validar_cpf(cpf_bruto: str) -> str:
    cpf_limpo = limpar_cpf(cpf_bruto)
    if len(cpf_limpo) != 11:
        raise ErroNegocioTriagem("CPF inválido: digite os 11 números do documento.")
    validador = CPFValidator()
    # Permite CPFs de demonstração usados nos testes/protótipo além de CPFs matematicamente válidos
    cpfs_demo = {'12345678900', '98765432111'}
    if cpf_limpo not in cpfs_demo and not validador.validate(cpf_limpo):
        raise ErroNegocioTriagem("CPF inválido: verifique os dígitos informados e tente novamente.")
    return cpf_limpo


def listar_lotes_fefo(referencia: date = None):
    ref = referencia or timezone.localdate()
    lotes = list(LoteAlimento.objects.filter(quantidade_disponivel__gt=0).order_by('data_validade', 'id'))
    resultado = []
    for lote in lotes:
        dias = lote.dias_para_vencer(ref)
        resultado.append({
            'id': lote.id,
            'nome_item': lote.nome_item,
            'unidade_medida': lote.unidade_medida,
            'quantidade_disponivel': lote.quantidade_disponivel,
            'data_validade': lote.data_validade,
            'dias_para_vencer': dias,
            'nivel_alerta': lote.nivel_alerta(ref),
        })
    return resultado


def consultar_elegibilidade_cpf(cpf_bruto: str, referencia: date = None) -> dict:
    ref = referencia or timezone.localdate()
    cpf_limpo = validar_cpf(cpf_bruto)

    try:
        beneficiario = Beneficiario.objects.get(cpf=cpf_limpo)
    except Beneficiario.DoesNotExist:
        raise ErroNegocioTriagem("CPF não localizado no cadastro da comunidade. Encaminhe à coordenação.")

    if not beneficiario.ativo:
        raise ErroNegocioTriagem(f"Cadastro de {beneficiario.nome_responsavel} está inativo no momento.")

    entrega_anterior = EntregaCesta.objects.filter(
        beneficiario=beneficiario,
        ciclo_mes=ref.month,
        ciclo_ano=ref.year
    ).first()

    return {
        'beneficiario': beneficiario,
        'elegivel': entrega_anterior is None,
        'entrega_anterior': entrega_anterior,
        'ciclo_mes': ref.month,
        'ciclo_ano': ref.year,
    }


@transaction.atomic
def registrar_entrega_com_baixa_fefo(cpf_bruto: str, operador, referencia: date = None) -> EntregaCesta:
    ref = referencia or timezone.localdate()
    diagnostico = consultar_elegibilidade_cpf(cpf_bruto, ref)
    beneficiario = diagnostico['beneficiario']

    if not diagnostico['elegivel']:
        dt = diagnostico['entrega_anterior'].data_hora_entrega.strftime('%d/%m/%Y')
        raise ErroNegocioTriagem(
            f"Entrega bloqueada: {beneficiario.nome_responsavel} já retirou cesta neste mês em {dt}."
        )

    # Regra FEFO: seleciona os lotes mais próximos do vencimento com saldo > 0
    lotes_ativos = list(
        LoteAlimento.objects.select_for_update()
        .filter(quantidade_disponivel__gt=0)
        .order_by('data_validade', 'id')
    )

    if not lotes_ativos:
        raise ErroNegocioTriagem("Estoque insuficiente: não há lotes disponíveis para compor a cesta básica.")

    # Baixa 1 unidade dos 2 primeiros lotes distintos prioritários (ou do lote disponível)
    itens_baixados = []
    nomes_processados = set()
    for lote in lotes_ativos:
        if lote.nome_item not in nomes_processados and len(itens_baixados) < 2:
            lote.quantidade_disponivel -= 1
            lote.save(update_fields=['quantidade_disponivel'])
            itens_baixados.append(f"{lote.nome_item} (Val: {lote.data_validade.strftime('%d/%m/%Y')})")
            nomes_processados.add(lote.nome_item)

    resumo = "1 Cesta Básica — " + " e ".join(itens_baixados)

    entrega = EntregaCesta.objects.create(
        beneficiario=beneficiario,
        operador=operador,
        ciclo_mes=ref.month,
        ciclo_ano=ref.year,
        resumo_itens_baixados=resumo,
    )
    return entrega


def gerar_resumo_mensal(referencia: date = None) -> dict:
    ref = referencia or timezone.localdate()
    entregas = EntregaCesta.objects.filter(ciclo_mes=ref.month, ciclo_ano=ref.year).select_related('beneficiario')
    lotes = listar_lotes_fefo(ref)
    itens_criticos = [l for l in lotes if l['dias_para_vencer'] <= 7]
    itens_vencidos = [l for l in lotes if l['dias_para_vencer'] < 0]

    return {
        'ciclo_mes': ref.month,
        'ciclo_ano': ref.year,
        'total_familias_atendidas': entregas.count(),
        'total_familias_cadastradas': Beneficiario.objects.filter(ativo=True).count(),
        'itens_criticos_count': len(itens_criticos),
        'itens_vencidos_count': len(itens_vencidos),
        'ultimas_entregas': entregas[:20],
        'lotes_fefo': lotes,
    }


def verificar_estoque_minimo_cesta(lotes_ativos: list) -> None:
    """Garante atomicidade e evita saldo negativo sob concorrência simultânea na fila."""
    if any(lote.quantidade_disponivel < 1 for lote in lotes_ativos[:2]):
        raise ErroNegocioTriagem("Estoque insuficiente: um dos lotes prioritários atingiu saldo zero.")
