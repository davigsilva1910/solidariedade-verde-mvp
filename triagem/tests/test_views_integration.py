from datetime import timedelta
import pytest
from django.contrib.auth.models import Group, User
from django.urls import reverse
from django.utils import timezone
from triagem.models import Beneficiario, LoteAlimento, EntregaCesta


@pytest.mark.django_db
class TestFluxoIntegracaoTriagem:
    def setup_method(self):
        self.coord_group = Group.objects.create(name='COORDENACAO')
        self.vol_group = Group.objects.create(name='VOLUNTARIO')

        self.voluntario = User.objects.create_user(username='carlos', password='SenhaForte@2026')
        self.voluntario.groups.add(self.vol_group)

        self.coordenadora = User.objects.create_user(username='mariana', password='SenhaForte@2026')
        self.coordenadora.groups.add(self.coord_group)

        self.beneficiario = Beneficiario.objects.create(
            cpf='12345678900',
            nome_responsavel='Ana Paula Ferreira',
            membros_familia=4,
            ativo=True,
        )
        LoteAlimento.objects.create(
            nome_item='Arroz Tipo 1 (5kg)',
            quantidade_disponivel=42,
            data_validade=timezone.localdate() + timedelta(days=6),
        )

    def test_controle_acesso_rbac_bloqueia_relatorio_para_voluntario(self, client):
        client.force_login(self.voluntario)
        resp_vol = client.get(reverse('relatorio_mensal'))
        assert resp_vol.status_code == 403

        client.force_login(self.coordenadora)
        resp_coord = client.get(reverse('relatorio_mensal'))
        assert resp_coord.status_code == 200
        assert "Relatório Mensal" in resp_coord.content.decode('utf-8')

    def test_fluxo_completo_consulta_e_confirmacao_entrega(self, client):
        client.force_login(self.voluntario)
        url_triagem = reverse('triagem_entrega')

        # 1. Consulta CPF
        resp_consulta = client.post(url_triagem, {'acao': 'consultar', 'cpf': '123.456.789-00'})
        assert resp_consulta.status_code == 200
        assert "Ana Paula Ferreira" in resp_consulta.content.decode('utf-8')

        # 2. Confirma entrega
        resp_confirmacao = client.post(url_triagem, {'acao': 'confirmar', 'cpf': '12345678900'})
        assert resp_confirmacao.status_code == 302
        assert EntregaCesta.objects.count() == 1

        # 3. Acessa tela de resultado
        resp_resultado = client.get(resp_confirmacao.url)
        assert resp_resultado.status_code == 200
        assert "Entrega registrada com sucesso!" in resp_resultado.content.decode('utf-8')
