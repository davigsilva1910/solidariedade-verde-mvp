from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .models import EntregaCesta
from .services import (
    ErroNegocioTriagem,
    consultar_elegibilidade_cpf,
    gerar_resumo_mensal,
    listar_lotes_fefo,
    registrar_entrega_com_baixa_fefo,
)


def usuario_eh_coordenacao(user) -> bool:
    return user.is_superuser or user.groups.filter(name='COORDENACAO').exists()


@login_required
def menu_inicial(request):
    hoje = timezone.localdate()
    contexto = {
        'eh_coordenacao': usuario_eh_coordenacao(request.user),
        'ciclo_label': f"{hoje.month:02d}/{hoje.year}",
    }
    return render(request, 'triagem/menu_inicial.html', contexto)


@login_required
def triagem_entrega(request):
    lotes_fefo = listar_lotes_fefo()
    cpf_digitado = ''
    diagnostico = None
    erro_mensagem = None
    bloqueio_mensagem = None

    if request.method == 'POST':
        acao = request.POST.get('acao', 'consultar')
        cpf_digitado = request.POST.get('cpf', '').strip()

        if acao == 'consultar':
            try:
                diagnostico = consultar_elegibilidade_cpf(cpf_digitado)
                if not diagnostico['elegivel']:
                    dt = diagnostico['entrega_anterior'].data_hora_entrega.strftime('%d/%m/%Y')
                    bloqueio_mensagem = (
                        f"Entrega bloqueada: {diagnostico['beneficiario'].nome_responsavel} "
                        f"já retirou cesta em {dt}."
                    )
            except ErroNegocioTriagem as exc:
                erro_mensagem = str(exc)

        elif acao == 'confirmar':
            try:
                entrega = registrar_entrega_com_baixa_fefo(cpf_digitado, request.user)
                return redirect('resultado_atendimento', entrega_id=entrega.id)
            except ErroNegocioTriagem as exc:
                bloqueio_mensagem = str(exc)

    contexto = {
        'cpf_digitado': cpf_digitado,
        'diagnostico': diagnostico,
        'erro_mensagem': erro_mensagem,
        'bloqueio_mensagem': bloqueio_mensagem,
        'lotes_fefo': lotes_fefo,
    }
    return render(request, 'triagem/triagem_cpf.html', contexto)


@login_required
def resultado_atendimento(request, entrega_id: int):
    entrega = get_object_or_404(EntregaCesta.objects.select_related('beneficiario'), pk=entrega_id)
    lotes_fefo = listar_lotes_fefo()
    contexto = {
        'entrega': entrega,
        'lotes_fefo': lotes_fefo,
    }
    return render(request, 'triagem/resultado.html', contexto)


@login_required
def estoque_fefo(request):
    contexto = {
        'lotes_fefo': listar_lotes_fefo(),
    }
    return render(request, 'triagem/estoque_fefo.html', contexto)


@login_required
def relatorio_mensal(request):
    if not usuario_eh_coordenacao(request.user):
        raise PermissionDenied("Acesso restrito ao perfil Coordenação.")
    contexto = {
        'resumo': gerar_resumo_mensal(),
    }
    return render(request, 'triagem/relatorio_mensal.html', contexto)
