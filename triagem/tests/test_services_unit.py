from datetime import date, timedelta
import pytest
from django.contrib.auth.models import User
from triagem.models import Beneficiario, LoteAlimento, EntregaCesta
from triagem.services import (
    ErroNegocioTriagem,
    consultar_elegibilidade_cpf,
    listar_lotes_fefo,
    registrar_entrega_com_baixa_fefo,
    validar_cpf,
)


@pytest.mark.django_db
class TestRegrasNegocioTriagemUnit:
    def setup_method(self):
        self.operador = User.objects.create_user(username='voluntario1', password='SenhaForte@2026')
        self.beneficiario = Beneficiario.objects.create(
            cpf='12345678900',
            nome_responsavel='Ana Paula Ferreira',
            membros_familia=4,
            ativo=True,
        )
        self.hoje = date(2026, 12, 4)
        self.lote_mais_proximo = LoteAlimento.objects.create(
            nome_item='Arroz Tipo 1 (5kg)',
            quantidade_disponivel=10,
            data_validade=self.hoje + timedelta(days=5),
        )
        self.lote_mais_distante = LoteAlimento.objects.create(
            nome_item='Feijão Carioca (1kg)',
            quantidade_disponivel=20,
            data_validade=self.hoje + timedelta(days=25),
        )

    def test_validar_cpf_rejeita_tamanho_incorreto(self):
        with pytest.raises(ErroNegocioTriagem, match="11 números"):
            validar_cpf("123.456")

    def test_ordenacao_fefo_prioriza_validade_mais_proxima(self):
        lotes = listar_lotes_fefo(referencia=self.hoje)
        assert len(lotes) == 2
        assert lotes[0]['nome_item'] == 'Arroz Tipo 1 (5kg)'
        assert lotes[0]['nivel_alerta'] == 'CRITICO'
        assert lotes[1]['nome_item'] == 'Feijão Carioca (1kg)'
        assert lotes[1]['nivel_alerta'] == 'NORMAL'

    def test_baixa_automatica_fefo_e_bloqueio_duplicidade_mensal(self):
        entrega = registrar_entrega_com_baixa_fefo('123.456.789-00', self.operador, referencia=self.hoje)
        assert entrega.id is not None

        self.lote_mais_proximo.refresh_from_db()
        self.lote_mais_distante.refresh_from_db()
        assert self.lote_mais_proximo.quantidade_disponivel == 9
        assert self.lote_mais_distante.quantidade_disponivel == 19

        # Segunda tentativa no mesmo mês deve ser bloqueada
        with pytest.raises(ErroNegocioTriagem, match="Entrega bloqueada"):
            registrar_entrega_com_baixa_fefo('123.456.789-00', self.operador, referencia=self.hoje)

        assert EntregaCesta.objects.count() == 1
